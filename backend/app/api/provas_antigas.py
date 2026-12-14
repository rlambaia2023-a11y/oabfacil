"""
OAB Fácil — Provas Antigas (banco de questões históricas FGV). Prefixo /api/oab/provas-antigas

GET  /                          lista todos os exames cadastrados
GET  /{exame}                   questões completas de um exame (com macetes)
GET  /estatisticas/topicos      tópicos que mais caem, por disciplina
GET  /estatisticas/dificeis     questões com maior taxa de erro
POST /importar                  importa texto de prova + gabarito (admin/professor)
POST /gerar-macetes/{questao_id} gera/regenera macete e dicas de eliminação via IA (admin)
POST /gerar-macetes-lote        gera macetes para questões sem macete (admin, background)
"""
import asyncio
import json
import logging
import re
from typing import Optional

from datetime import date as date_type

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException
from pydantic import BaseModel, Field

from app.api.auth import get_usuario_atual
from app.services.db import get_pool
from app.services.ia import _gemini_generate

logger = logging.getLogger(__name__)
router = APIRouter()

ROLES_ADMIN = {"admin", "mentor"}


async def _pool():
    pool = await get_pool()
    if not pool:
        raise HTTPException(503, "Banco indisponível")
    return pool


def _exigir_admin(usuario=Depends(get_usuario_atual)):
    if usuario["role"] not in ROLES_ADMIN:
        raise HTTPException(403, "Acesso restrito a administradores e mentores")
    return usuario


# ─── Listagem ───────────────────────────────────────────────────────────────

@router.get("")
async def listar_provas(usuario=Depends(get_usuario_atual)):
    """Lista todos os exames no banco, com contagem de questões."""
    pool = await _pool()
    rows = await pool.fetch("""
        SELECT p.exame, p.numero, p.ano, p.semestre, p.aplicada_em,
               p.total_questoes, p.taxa_aprovacao, p.importada,
               COUNT(q.id) AS questoes_importadas
        FROM provas_antigas p
        LEFT JOIN oab_questoes q ON q.exame = p.exame AND q.ativo
        GROUP BY p.id
        ORDER BY p.numero DESC
    """)
    return {"provas": [dict(r) for r in rows]}


@router.get("/estatisticas/topicos")
async def topicos_frequentes(
    disciplina_id: Optional[int] = None,
    limite: int = 30,
    usuario=Depends(get_usuario_atual),
):
    """Tópicos que mais aparecem nas provas antigas."""
    pool = await _pool()
    cond = "WHERE disciplina_id = $1" if disciplina_id else ""
    args = [disciplina_id] if disciplina_id else []
    rows = await pool.fetch(f"""
        SELECT tf.disciplina_id, d.nome AS disciplina, tf.topico,
               tf.total_aparicoes, tf.ultimo_exame
        FROM oab_topicos_frequencia tf
        JOIN oab_disciplinas d ON d.id = tf.disciplina_id
        {cond}
        ORDER BY tf.total_aparicoes DESC
        LIMIT {limite}
    """, *args)
    # Também busca via oab_questoes caso a tabela de frequência ainda não esteja populada
    if not rows:
        rows = await pool.fetch(f"""
            SELECT q.disciplina_id, d.nome AS disciplina, q.topico,
                   COUNT(*) AS total_aparicoes,
                   MAX(q.exame) AS ultimo_exame
            FROM oab_questoes q
            JOIN oab_disciplinas d ON d.id = q.disciplina_id
            WHERE q.fonte = 'fgv' AND q.topico IS NOT NULL AND q.ativo
            {"AND q.disciplina_id = $1" if disciplina_id else ""}
            GROUP BY q.disciplina_id, d.nome, q.topico
            ORDER BY total_aparicoes DESC
            LIMIT {limite}
        """, *args)
    return {"topicos": [dict(r) for r in rows]}


@router.get("/estatisticas/dificeis")
async def questoes_mais_dificeis(limite: int = 20, usuario=Depends(get_usuario_atual)):
    """Questões com maior taxa de erro (baseado nas respostas dos alunos)."""
    pool = await _pool()
    rows = await pool.fetch("""
        SELECT q.id, q.enunciado, q.exame, q.topico, q.disciplina_id,
               d.nome AS disciplina,
               q.total_respostas, q.total_acertos,
               CASE WHEN q.total_respostas > 0
                    THEN ROUND((1.0 - q.total_acertos::numeric / q.total_respostas) * 100, 1)
                    ELSE NULL END AS taxa_erro
        FROM oab_questoes q
        JOIN oab_disciplinas d ON d.id = q.disciplina_id
        WHERE q.total_respostas >= 5 AND q.ativo
        ORDER BY taxa_erro DESC NULLS LAST
        LIMIT $1
    """, limite)
    return {"questoes": [dict(r) for r in rows]}


@router.get("/{exame_slug}")
async def questoes_prova(exame_slug: str, usuario=Depends(get_usuario_atual)):
    """Retorna todas as questões de um exame específico com macetes."""
    pool = await _pool()
    # Normaliza slug → nome (ex.: "xlii-exame" → busca ILIKE)
    exame_nome = exame_slug.upper().replace("-", " ")
    rows = await pool.fetch("""
        SELECT q.id, q.numero_questao, q.disciplina_id, d.nome AS disciplina,
               q.topico, q.enunciado,
               q.alternativa_a, q.alternativa_b, q.alternativa_c, q.alternativa_d,
               q.gabarito, q.explicacao, q.fundamento,
               q.macete, q.dicas_eliminacao, q.comentarios,
               q.total_respostas, q.total_acertos,
               CASE WHEN q.total_respostas > 0
                    THEN ROUND(q.total_acertos::numeric / q.total_respostas * 100, 1)
                    ELSE NULL END AS taxa_acerto
        FROM oab_questoes q
        JOIN oab_disciplinas d ON d.id = q.disciplina_id
        WHERE q.exame ILIKE $1 AND q.ativo
        ORDER BY q.numero_questao NULLS LAST, q.created_at
    """, f"%{exame_nome}%")
    if not rows:
        raise HTTPException(404, f"Nenhuma questão encontrada para o exame '{exame_slug}'")
    prova_info = await pool.fetchrow(
        "SELECT * FROM provas_antigas WHERE exame ILIKE $1", f"%{exame_nome}%"
    )
    return {
        "prova": dict(prova_info) if prova_info else {"exame": exame_nome},
        "questoes": [dict(r) for r in rows],
        "total": len(rows),
    }


# ─── Importação ─────────────────────────────────────────────────────────────

class QuestaoImport(BaseModel):
    numero: int = Field(ge=1, le=80)
    disciplina_id: int
    topico: Optional[str] = None
    enunciado: str = Field(min_length=10)
    alternativa_a: str
    alternativa_b: str
    alternativa_c: str
    alternativa_d: str
    gabarito: str = Field(pattern="^[A-D]$")
    explicacao: str = ""
    fundamento: Optional[str] = None


class ProvaImportReq(BaseModel):
    exame: str = Field(min_length=3, max_length=80, description='Ex: "XLII Exame"')
    numero: int = Field(ge=1, le=99)
    ano: int = Field(ge=2010, le=2030)
    semestre: int = Field(ge=1, le=2)
    aplicada_em: Optional[date_type] = None
    taxa_aprovacao: Optional[float] = None
    questoes: list[QuestaoImport] = Field(min_length=1)


@router.post("/importar")
async def importar_prova(req: ProvaImportReq, bg: BackgroundTasks, usuario=Depends(_exigir_admin)):
    """Importa questões de uma prova completa. Duplicatas pelo hash_enunciado são ignoradas."""
    pool = await _pool()
    # Registra ou atualiza a prova
    await pool.execute("""
        INSERT INTO provas_antigas (exame, numero, ano, semestre, aplicada_em,
                                    total_questoes, taxa_aprovacao, importada)
        VALUES ($1, $2, $3, $4, $5, $6, $7, true)
        ON CONFLICT (exame) DO UPDATE SET
            numero = EXCLUDED.numero, ano = EXCLUDED.ano,
            aplicada_em = EXCLUDED.aplicada_em,
            taxa_aprovacao = EXCLUDED.taxa_aprovacao,
            total_questoes = EXCLUDED.total_questoes,
            importada = true
    """, req.exame, req.numero, req.ano, req.semestre,
         req.aplicada_em, len(req.questoes), req.taxa_aprovacao)

    importadas = erros = 0
    for q in req.questoes:
        import hashlib
        h = hashlib.md5(q.enunciado.strip()[:200].encode()).hexdigest()
        try:
            await pool.execute("""
                INSERT INTO oab_questoes
                    (disciplina_id, topico, fonte, exame, dificuldade,
                     enunciado, alternativa_a, alternativa_b, alternativa_c, alternativa_d,
                     gabarito, explicacao, fundamento, numero_questao, hash_enunciado)
                VALUES ($1,$2,'fgv',$3,'medio',$4,$5,$6,$7,$8,$9,$10,$11,$12,$13)
                ON CONFLICT (hash_enunciado) DO NOTHING
            """, q.disciplina_id, q.topico, req.exame, q.enunciado.strip(),
                 q.alternativa_a, q.alternativa_b, q.alternativa_c, q.alternativa_d,
                 q.gabarito, q.explicacao or "", q.fundamento, q.numero, h)
            importadas += 1
        except Exception as exc:
            logger.warning("Erro ao importar questão %s: %s", q.numero, exc)
            erros += 1

    # Atualiza frequência de tópicos em background
    bg.add_task(_atualizar_frequencia, pool, req.exame)
    # Gera macetes em background para questões sem macete
    bg.add_task(_gerar_macetes_lote_bg, pool, req.exame)

    return {"ok": True, "importadas": importadas, "erros": erros, "exame": req.exame}


async def _atualizar_frequencia(pool, exame: str):
    """Recalcula tabela oab_topicos_frequencia após importação."""
    try:
        rows = await pool.fetch("""
            SELECT disciplina_id, topico, COUNT(*) AS cnt, MAX(exame) AS ultimo
            FROM oab_questoes
            WHERE topico IS NOT NULL AND fonte = 'fgv' AND ativo
            GROUP BY disciplina_id, topico
        """)
        for r in rows:
            await pool.execute("""
                INSERT INTO oab_topicos_frequencia (disciplina_id, topico, total_aparicoes, ultimo_exame)
                VALUES ($1, $2, $3, $4)
                ON CONFLICT (disciplina_id, topico) DO UPDATE SET
                    total_aparicoes = EXCLUDED.total_aparicoes,
                    ultimo_exame = EXCLUDED.ultimo_exame
            """, r["disciplina_id"], r["topico"], r["cnt"], r["ultimo"])
    except Exception as exc:
        logger.error("Erro ao atualizar frequência: %s", exc)


# ─── Macetes / Dicas ────────────────────────────────────────────────────────

@router.post("/gerar-macetes/{questao_id}")
async def gerar_macete(questao_id: str, usuario=Depends(_exigir_admin)):
    """Gera ou regenera macete e dicas de eliminação de uma questão via Gemini."""
    pool = await _pool()
    q = await pool.fetchrow(
        """SELECT id, enunciado, alternativa_a, alternativa_b, alternativa_c, alternativa_d,
                  gabarito, explicacao, topico, disciplina_id
           FROM oab_questoes WHERE id = $1::uuid AND ativo""",
        questao_id,
    )
    if not q:
        raise HTTPException(404, "Questão não encontrada")
    macete, dicas = await _gerar_macete_ia(q)
    await pool.execute(
        "UPDATE oab_questoes SET macete = $1, dicas_eliminacao = $2::jsonb WHERE id = $3",
        macete, json.dumps(dicas), q["id"],
    )
    return {"ok": True, "macete": macete, "dicas_eliminacao": dicas}


@router.post("/gerar-macetes-lote")
async def gerar_macetes_lote(bg: BackgroundTasks, usuario=Depends(_exigir_admin)):
    """Dispara geração de macetes para todas as questões sem macete (background)."""
    pool = await _pool()
    total = await pool.fetchval(
        "SELECT COUNT(*) FROM oab_questoes WHERE macete IS NULL AND ativo"
    )
    bg.add_task(_gerar_macetes_lote_bg, pool, None)
    return {"ok": True, "questoes_pendentes": total, "status": "processando_em_background"}


async def _gerar_macetes_lote_bg(pool, exame: Optional[str] = None):
    """Background: gera macetes para questões sem macete (máx 50 por execução)."""
    cond = "AND exame = $1" if exame else ""
    args = [exame] if exame else []
    rows = await pool.fetch(f"""
        SELECT id, enunciado, alternativa_a, alternativa_b, alternativa_c, alternativa_d,
               gabarito, explicacao, topico, disciplina_id
        FROM oab_questoes
        WHERE macete IS NULL AND ativo {cond}
        LIMIT 50
    """, *args)
    for q in rows:
        try:
            macete, dicas = await _gerar_macete_ia(q)
            await pool.execute(
                "UPDATE oab_questoes SET macete = $1, dicas_eliminacao = $2::jsonb WHERE id = $3",
                macete, json.dumps(dicas), q["id"],
            )
            await asyncio.sleep(0.5)  # evita rate-limit do Gemini
        except Exception as exc:
            logger.warning("Macete falhou para %s: %s", q["id"], exc)


@router.post("/seed-fgv")
async def seed_provas_fgv(usuario=Depends(_exigir_admin)):
    """Importa/atualiza questões das provas FGV do arquivo de seed interno (admin)."""
    import hashlib
    from datetime import date as _date
    from app.seeds.provas_fgv import PROVAS
    pool = await _pool()
    total_provas = 0
    total_questoes = 0
    for prova in PROVAS:
        aplicada_raw = prova.get("aplicada_em")
        if isinstance(aplicada_raw, str):
            from datetime import datetime as _dt
            aplicada = _dt.strptime(aplicada_raw, "%Y-%m-%d").date()
        else:
            aplicada = aplicada_raw
        await pool.execute("""
            INSERT INTO provas_antigas (exame, numero, ano, semestre, aplicada_em,
                                        total_questoes, taxa_aprovacao, importada)
            VALUES ($1, $2, $3, $4, $5, $6, $7, true)
            ON CONFLICT (exame) DO UPDATE SET
                importada = true, taxa_aprovacao = EXCLUDED.taxa_aprovacao,
                total_questoes = EXCLUDED.total_questoes
        """, prova["exame"], prova["numero"], prova["ano"], prova["semestre"],
             aplicada, len(prova["questoes"]), prova.get("taxa_aprovacao"))
        for q in prova["questoes"]:
            h = hashlib.md5(q["enunciado"].strip()[:200].encode()).hexdigest()
            await pool.execute("""
                INSERT INTO oab_questoes
                    (disciplina_id, topico, fonte, exame, dificuldade,
                     enunciado, alternativa_a, alternativa_b, alternativa_c, alternativa_d,
                     gabarito, explicacao, fundamento, numero_questao, hash_enunciado)
                VALUES ($1,$2,'fgv',$3,'medio',$4,$5,$6,$7,$8,$9,$10,$11,$12,$13)
                ON CONFLICT (hash_enunciado) DO NOTHING
            """, q["disciplina_id"], q.get("topico"), prova["exame"],
                 q["enunciado"], q["a"], q["b"], q["c"], q["d"],
                 q["gabarito"], q.get("explicacao", ""), q.get("fundamento"),
                 q["numero"], h)
            total_questoes += 1
        rows = await pool.fetch("""
            SELECT disciplina_id, topico, COUNT(*) AS cnt, MAX(exame) AS ultimo
            FROM oab_questoes WHERE topico IS NOT NULL AND fonte = 'fgv' AND ativo
            GROUP BY disciplina_id, topico
        """)
        for r in rows:
            await pool.execute("""
                INSERT INTO oab_topicos_frequencia (disciplina_id, topico, total_aparicoes, ultimo_exame)
                VALUES ($1, $2, $3, $4)
                ON CONFLICT (disciplina_id, topico) DO UPDATE SET
                    total_aparicoes = EXCLUDED.total_aparicoes, ultimo_exame = EXCLUDED.ultimo_exame
            """, r["disciplina_id"], r["topico"], r["cnt"], r["ultimo"])
        total_provas += 1
    return {"ok": True, "provas": total_provas, "questoes_inseridas": total_questoes}


async def _gerar_macete_ia(q) -> tuple[str, dict]:
    """Chama Gemini para gerar macete e dicas de eliminação de uma questão."""
    alts = {
        "A": q["alternativa_a"], "B": q["alternativa_b"],
        "C": q["alternativa_c"], "D": q["alternativa_d"],
    }
    gabarito = q["gabarito"]
    erradas = {k: v for k, v in alts.items() if k != gabarito}

    prompt = f"""Questão OAB (1ª Fase):
{q["enunciado"]}

A) {alts["A"]}
B) {alts["B"]}
C) {alts["C"]}
D) {alts["D"]}

Gabarito: {gabarito}) {alts[gabarito]}

Explicação: {q["explicacao"] or ""}

Retorne JSON com exatamente este formato:
{{
  "macete": "Dica mnemônica de 1-2 linhas para lembrar a resposta certa e nunca mais errar esta questão. Use palavras-chave, associações ou regras práticas.",
  "dicas_eliminacao": {{
    {"".join(f'"{k}": "Explique em 1 linha por que a alternativa {k}) é errada e como eliminá-la rapidamente",' for k in erradas.keys())[:-1]}
  }}
}}"""

    system = (
        "Você é professor especialista em OAB (Exame de Ordem) com 15 anos de experiência. "
        "Seu foco é criar macetes práticos e diretos ao ponto para ajudar candidatos a eliminar "
        "alternativas erradas e memorizar a resposta correta. Responda SOMENTE com JSON válido."
    )

    try:
        raw = await _gemini_generate(prompt, system, max_tokens=600, json_mode=True)
        data = json.loads(raw)
        macete = data.get("macete", "")
        dicas = data.get("dicas_eliminacao", {})
        return macete, dicas
    except Exception as exc:
        logger.warning("Gemini falhou ao gerar macete: %s", exc)
        return "", {}
