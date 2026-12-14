"""
OAB Fácil — Provas Antigas (banco de questões históricas FGV). Prefixo /api/oab/provas-antigas

GET  /                          lista todos os exames cadastrados
GET  /{exame}                   questões completas de um exame (com macetes)
GET  /estatisticas/topicos      tópicos que mais caem, por disciplina
GET  /estatisticas/dificeis     questões com maior taxa de erro
POST /importar                  importa texto de prova + gabarito (admin/professor)
POST /importar-oficial          importa um exame lido do caderno Tipo 1 + gabarito oficiais da FGV (admin)
POST /reclassificar-seed        tira do catálogo de provas as questões do seed (escritas no estilo FGV)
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
               p.total_questoes, p.taxa_aprovacao, p.importada, p.observacoes,
               COUNT(q.id) AS questoes_importadas
        FROM provas_antigas p
        LEFT JOIN oab_questoes q ON q.exame = p.exame AND q.ativo AND q.fonte = 'fgv'
        GROUP BY p.id
        ORDER BY p.numero DESC
    """)
    return {"provas": [dict(r) for r in rows]}


@router.get("/auditoria")
async def auditoria(usuario=Depends(_exigir_admin)):
    """Contagem do acervo: o que está no ar (ativo) e fora do ar, por fonte, nas duas fases."""
    pool = await _pool()
    f1 = await pool.fetch("""
        SELECT fonte, ativo, COUNT(*) AS n,
               COUNT(*) FILTER (WHERE explicacao LIKE 'Gabarito oficial FGV%' AND macete IS NULL) AS sem_comentario,
               COUNT(*) FILTER (WHERE topico IS NULL OR topico = '') AS sem_topico,
               COUNT(DISTINCT exame) AS exames
        FROM oab_questoes GROUP BY fonte, ativo ORDER BY fonte, ativo DESC""")
    f2 = await pool.fetch("""
        SELECT fonte, ativo, COUNT(*) AS n, COUNT(DISTINCT exame_numero) AS exames,
               COUNT(*) FILTER (WHERE tipo = 'peca') AS pecas, COUNT(*) FILTER (WHERE tipo = 'discursiva') AS discursivas
        FROM oab_2f_propostas GROUP BY fonte, ativo ORDER BY fonte, ativo DESC""")
    sem_questoes = await pool.fetch("""
        SELECT p.exame FROM provas_antigas p
        WHERE NOT EXISTS (SELECT 1 FROM oab_questoes q WHERE q.exame = p.exame AND q.ativo AND q.fonte = 'fgv')""")
    return {"primeira_fase": [dict(r) for r in f1], "segunda_fase": [dict(r) for r in f2],
            "exames_sem_questoes": [r["exame"] for r in sem_questoes]}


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
    # Normaliza slug → nome (ex.: "xlii-exame" → "XLII EXAME"); igualdade exata, senão "XX" casaria com "XXX"
    exame_nome = exame_slug.upper().replace("-", " ").strip()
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
        WHERE UPPER(q.exame) = $1 AND q.ativo AND q.fonte = 'fgv'
        ORDER BY q.numero_questao NULLS LAST, q.created_at
    """, exame_nome)
    if not rows:
        raise HTTPException(404, f"Nenhuma questão encontrada para o exame '{exame_slug}'")
    prova_info = await pool.fetchrow(
        "SELECT * FROM provas_antigas WHERE UPPER(exame) = $1", exame_nome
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
    bg.add_task(_recalcular_frequencia, pool)
    # Gera macetes em background para questões sem macete
    bg.add_task(_gerar_macetes_lote_bg, pool, req.exame)

    return {"ok": True, "importadas": importadas, "erros": erros, "exame": req.exame}


async def _recalcular_frequencia(pool):
    """Refaz oab_topicos_frequencia só com questões oficiais (fonte fgv)."""
    try:
        async with pool.acquire() as con, con.transaction():
            await con.execute("DELETE FROM oab_topicos_frequencia")
            await con.execute("""
                INSERT INTO oab_topicos_frequencia (disciplina_id, topico, total_aparicoes, ultimo_exame)
                SELECT q.disciplina_id, q.topico, COUNT(*),
                       (ARRAY_AGG(q.exame ORDER BY p.numero DESC NULLS LAST))[1]
                FROM oab_questoes q
                LEFT JOIN provas_antigas p ON p.exame = q.exame
                WHERE q.topico IS NOT NULL AND q.fonte = 'fgv' AND q.ativo
                GROUP BY q.disciplina_id, q.topico
            """)
    except Exception as exc:
        logger.error("Erro ao recalcular frequência de tópicos: %s", exc)


# ─── Importação dos cadernos oficiais da FGV ───────────────────────────────

EXPLICACAO_PENDENTE = "Gabarito oficial FGV: letra {g}. Comentário em preparação."


class QuestaoOficial(BaseModel):
    numero: int = Field(ge=1, le=100)  # 2010.2 teve 100 questões
    gabarito: str = Field(pattern="^[A-D]$")
    enunciado: str = Field(min_length=40, max_length=12000)
    a: str = Field(min_length=1, max_length=3000)
    b: str = Field(min_length=1, max_length=3000)
    c: str = Field(min_length=1, max_length=3000)
    d: str = Field(min_length=1, max_length=3000)


class ProvaOficialReq(BaseModel):
    exame: str = Field(pattern=r"^[IVXL]+ Exame$")
    numero: int = Field(ge=1, le=99)
    aplicada_em: date_type
    gabarito_definitivo: bool
    tipo_caderno: int = Field(1, ge=1, le=4)
    # FGV, ou o espelho oficial da OAB (Conselho Federal / OAB-RJ) quando a FGV tirou o arquivo do ar
    fonte_caderno: str = Field(pattern=r"^https?://(oab\.fgv\.br|www\.oabrj\.org\.br|s\.oab\.org\.br)/")
    fonte_gabarito: str = Field(pattern=r"^https?://(oab\.fgv\.br|www\.oabrj\.org\.br|s\.oab\.org\.br)/")
    anuladas: list[int] = []
    questoes: list[QuestaoOficial] = Field(min_length=1, max_length=100)


async def _classificar(pool, questoes: list[QuestaoOficial]) -> dict[int, tuple[int, str]]:
    """Gemini aponta a disciplina (id da tabela) e o tópico de cada questão. Lotes de 20."""
    discs = await pool.fetch("SELECT id, nome FROM oab_disciplinas ORDER BY id")
    validos = {r["id"] for r in discs}
    lista = "\n".join(f"{r['id']}: {r['nome']}" for r in discs)
    system = (
        "Você classifica questões da 1ª fase do Exame de Ordem (OAB/FGV) por disciplina e tópico. "
        "Responda SOMENTE com JSON válido."
    )
    saida: dict[int, tuple[int, str]] = {}
    # lotes de 20; o que a IA deixar sem classificar volta em lotes de 5
    lotes = [questoes[i:i + 20] for i in range(0, len(questoes), 20)]
    for _rodada in range(2):
        for lote in lotes:
            await _classificar_lote(lote, lista, system, validos, saida)
        faltam = [q for q in questoes if q.numero not in saida]
        lotes = [faltam[i:i + 5] for i in range(0, len(faltam), 5)]
        if not faltam:
            break
    return saida


async def _classificar_lote(lote, lista, system, validos, saida) -> None:
    """Classifica um lote (até 3 tentativas) e grava em saida o que veio válido."""
    corpo = "\n\n".join(
        f"[{q.numero}] {q.enunciado[:700]}\n(A) {q.a[:160]}\n(B) {q.b[:160]}\n(C) {q.c[:160]}\n(D) {q.d[:160]}"
        for q in lote
    )
    prompt = (
        f"Disciplinas (id: nome):\n{lista}\n\nQuestões:\n{corpo}\n\n"
        'Devolva {"itens": [{"n": <número da questão>, "d": <id da disciplina>, '
        '"t": "<tópico curto, 2 a 5 palavras>"}]} com um item por questão. '
        "Use o id da disciplina mais próxima da lista."
    )
    for tentativa in range(3):
        try:
            data = json.loads(await _gemini_generate(prompt, system, max_tokens=3000, json_mode=True))
            for it in data.get("itens", []):
                n, d = int(it.get("n", 0)), int(it.get("d", 0))
                t = str(it.get("t") or "").strip()[:80]
                # sem tópico a questão some das estatísticas: conta como não classificada e tenta de novo
                if d in validos and t and any(q.numero == n for q in lote):
                    saida[n] = (d, t)
            if all(q.numero in saida for q in lote):
                break
        except Exception as exc:
            logger.warning("Classificação falhou (tentativa %s): %s", tentativa + 1, exc)
        await asyncio.sleep(2)


@router.post("/importar-oficial")
async def importar_prova_oficial(req: ProvaOficialReq, bg: BackgroundTasks, usuario=Depends(_exigir_admin)):
    """Importa um exame lido do caderno Tipo 1 + gabarito publicados pela FGV.
    A IA só classifica disciplina/tópico; enunciado, alternativas e gabarito são os oficiais."""
    import hashlib
    pool = await _pool()
    classes = await _classificar(pool, req.questoes)
    faltam = [q.numero for q in req.questoes if q.numero not in classes]
    if faltam:
        raise HTTPException(503, f"A IA não classificou as questões {faltam}. Tente de novo.")

    obs = (
        f"Fonte oficial — caderno Tipo {req.tipo_caderno}: {req.fonte_caderno} | gabarito: {req.fonte_gabarito}. "
        + (f"Numeração das questões conforme o caderno Tipo {req.tipo_caderno}. " if req.tipo_caderno != 1 else "")
        + ("Gabarito definitivo." if req.gabarito_definitivo else
           "A FGV publicou só o gabarito preliminar neste exame; anulações posteriores podem não constar.")
        + (f" Questões anuladas (fora do banco): {', '.join(map(str, req.anuladas))}." if req.anuladas else "")
    )
    async with pool.acquire() as con, con.transaction():
        await con.execute("""
            INSERT INTO provas_antigas (exame, numero, ano, semestre, aplicada_em,
                                        total_questoes, taxa_aprovacao, observacoes, importada)
            VALUES ($1, $2, $3, $4, $5, $6, NULL, $7, true)
            ON CONFLICT (exame) DO UPDATE SET
                numero = EXCLUDED.numero, ano = EXCLUDED.ano, semestre = EXCLUDED.semestre,
                aplicada_em = EXCLUDED.aplicada_em, total_questoes = EXCLUDED.total_questoes,
                taxa_aprovacao = NULL, observacoes = EXCLUDED.observacoes, importada = true
        """, req.exame, req.numero, req.aplicada_em.year, 1 if req.aplicada_em.month <= 6 else 2,
             req.aplicada_em, len(req.questoes), obs)
        hashes_oficiais = []
        for q in req.questoes:
            disc, topico = classes[q.numero]
            h = hashlib.md5(q.enunciado.strip()[:200].encode()).hexdigest()
            hashes_oficiais.append(h)
            await con.execute("""
                INSERT INTO oab_questoes
                    (disciplina_id, topico, fonte, exame, dificuldade,
                     enunciado, alternativa_a, alternativa_b, alternativa_c, alternativa_d,
                     gabarito, explicacao, numero_questao, hash_enunciado)
                VALUES ($1,$2,'fgv',$3,'medio',$4,$5,$6,$7,$8,$9,$10,$11,$12)
                ON CONFLICT (hash_enunciado) DO UPDATE SET
                    disciplina_id = EXCLUDED.disciplina_id, topico = EXCLUDED.topico,
                    fonte = 'fgv', exame = EXCLUDED.exame, numero_questao = EXCLUDED.numero_questao,
                    gabarito = EXCLUDED.gabarito, enunciado = EXCLUDED.enunciado,
                    alternativa_a = EXCLUDED.alternativa_a, alternativa_b = EXCLUDED.alternativa_b,
                    alternativa_c = EXCLUDED.alternativa_c, alternativa_d = EXCLUDED.alternativa_d
            """, disc, topico, req.exame, q.enunciado.strip(), q.a, q.b, q.c, q.d,
                 q.gabarito, EXPLICACAO_PENDENTE.format(g=q.gabarito), q.numero, h)
        # O exame oficial só contém o que está no caderno. Versão anterior de questão oficial
        # (texto lido de novo, agora corrigido) sai do ar; o resto vira questão inédita, sem exame.
        await con.execute("""
            UPDATE oab_questoes SET ativo = false
            WHERE exame = $1 AND fonte = 'fgv' AND NOT (hash_enunciado = ANY($2::text[]))
              AND explicacao LIKE 'Gabarito oficial FGV%' AND macete IS NULL
        """, req.exame, hashes_oficiais)
        await con.execute("""
            UPDATE oab_questoes SET ativo = false
            WHERE exame = $1 AND fonte = 'fgv' AND NOT (hash_enunciado = ANY($2::text[]))
              AND numero_questao = ANY($3::int[]) AND ativo
              AND EXISTS (SELECT 1 FROM oab_questoes o WHERE o.exame = $1 AND o.fonte = 'fgv'
                          AND o.hash_enunciado = ANY($2::text[]) AND o.numero_questao = oab_questoes.numero_questao)
        """, req.exame, hashes_oficiais, [q.numero for q in req.questoes])
        fora = await con.execute("""
            UPDATE oab_questoes SET fonte = 'inedita', exame = NULL, numero_questao = NULL
            WHERE exame = $1 AND fonte = 'fgv' AND ativo AND NOT (hash_enunciado = ANY($2::text[]))
        """, req.exame, hashes_oficiais)
    bg.add_task(_recalcular_frequencia, pool)
    return {"ok": True, "exame": req.exame, "questoes": len(req.questoes), "anuladas": req.anuladas,
            "nao_oficiais_retiradas": int(fora.split()[-1])}


@router.post("/importar-oficial/acervo/{numero}")
async def importar_acervo_oficial(numero: int, bg: BackgroundTasks, usuario=Depends(_exigir_admin)):
    """Importa um exame do acervo versionado em app/seeds/fgv_oficial/NN.json
    (gerado dos PDFs oficiais da FGV pelo leitor de cadernos)."""
    from pathlib import Path
    arq = Path(__file__).resolve().parent.parent / "seeds" / "fgv_oficial" / f"{numero:02d}.json"
    if not arq.is_file():
        raise HTTPException(404, f"O acervo não tem o exame nº {numero}.")
    req = ProvaOficialReq(**json.loads(arq.read_text(encoding="utf-8")))
    return await importar_prova_oficial(req, bg, usuario)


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
    macete, dicas, explicacao = await _gerar_macete_ia(q)
    if not macete:
        raise HTTPException(503, "A IA não conseguiu gerar agora. Tente de novo em instantes.")
    await pool.execute(
        """UPDATE oab_questoes SET macete = $1, dicas_eliminacao = $2::jsonb,
                  explicacao = COALESCE($3, explicacao) WHERE id = $4""",
        macete, json.dumps(dicas), explicacao, q["id"],
    )
    return {"ok": True, "macete": macete, "dicas_eliminacao": dicas}


@router.post("/gerar-macetes-lote")
async def gerar_macetes_lote(bg: BackgroundTasks, limite: int = 50, usuario=Depends(_exigir_admin)):
    """Dispara geração de macetes para questões sem macete (background, até `limite` por chamada)."""
    pool = await _pool()
    total = await pool.fetchval(
        "SELECT COUNT(*) FROM oab_questoes WHERE macete IS NULL AND ativo"
    )
    bg.add_task(_gerar_macetes_lote_bg, pool, None, max(1, min(limite, 500)))
    return {"ok": True, "questoes_pendentes": total, "status": "processando_em_background"}


async def _gerar_macetes_lote_bg(pool, exame: Optional[str] = None, limite: int = 50):
    """Background: gera macetes (e o comentário, se ainda pendente) para questões sem macete."""
    cond = "AND exame = $2" if exame else ""
    args = [exame] if exame else []
    rows = await pool.fetch(f"""
        SELECT id, enunciado, alternativa_a, alternativa_b, alternativa_c, alternativa_d,
               gabarito, explicacao, topico, disciplina_id
        FROM oab_questoes
        WHERE macete IS NULL AND ativo {cond}
        ORDER BY (fonte = 'fgv') DESC, created_at
        LIMIT $1
    """, limite, *args)
    for q in rows:
        try:
            macete, dicas, explicacao = await _gerar_macete_ia(q)
            if not macete:
                continue
            await pool.execute(
                """UPDATE oab_questoes SET macete = $1, dicas_eliminacao = $2::jsonb,
                          explicacao = COALESCE($3, explicacao) WHERE id = $4""",
                macete, json.dumps(dicas), explicacao, q["id"],
            )
            await asyncio.sleep(0.5)  # evita rate-limit do Gemini
        except Exception as exc:
            logger.warning("Macete falhou para %s: %s", q["id"], exc)


@router.post("/reclassificar-seed")
async def reclassificar_seed(usuario=Depends(_exigir_admin)):
    """As questões do seed interno foram escritas no estilo FGV, não copiadas dos cadernos:
    deixam de constar como prova oficial e passam a 'inedita', sem exame vinculado."""
    import hashlib
    from app.seeds.provas_fgv import PROVAS
    pool = await _pool()
    hashes = [hashlib.md5(q["enunciado"].strip()[:200].encode()).hexdigest()
              for p in PROVAS for q in p["questoes"]]
    exames = [p["exame"] for p in PROVAS]
    async with pool.acquire() as con, con.transaction():
        r = await con.execute("""
            UPDATE oab_questoes SET fonte = 'inedita', exame = NULL, numero_questao = NULL
            WHERE hash_enunciado = ANY($1::text[]) AND fonte = 'fgv'
        """, hashes)
        apagadas = await con.execute("""
            DELETE FROM provas_antigas p
            WHERE p.exame = ANY($1::text[])
              AND NOT EXISTS (SELECT 1 FROM oab_questoes q WHERE q.exame = p.exame AND q.fonte = 'fgv')
        """, exames)
    await _recalcular_frequencia(pool)
    return {"ok": True, "questoes_reclassificadas": int(r.split()[-1]),
            "exames_removidos_do_catalogo": int(apagadas.split()[-1])}


async def _gerar_macete_ia(q) -> tuple[str, dict, Optional[str]]:
    """Chama Gemini para gerar macete, dicas de eliminação e, se pendente, o comentário."""
    alts = {
        "A": q["alternativa_a"], "B": q["alternativa_b"],
        "C": q["alternativa_c"], "D": q["alternativa_d"],
    }
    gabarito = q["gabarito"]
    erradas = {k: v for k, v in alts.items() if k != gabarito}
    pede_explicacao = (q["explicacao"] or "").startswith("Gabarito oficial FGV")
    campo_explicacao = (
        '\n  "explicacao": "Comentário de 3 a 6 linhas explicando por que a alternativa correta está certa, '
        'citando o artigo de lei, súmula ou tese aplicável.",' if pede_explicacao else ""
    )

    prompt = f"""Questão OAB (1ª Fase):
{q["enunciado"]}

A) {alts["A"]}
B) {alts["B"]}
C) {alts["C"]}
D) {alts["D"]}

Gabarito oficial: {gabarito}) {alts[gabarito]}

Explicação: {"" if pede_explicacao else (q["explicacao"] or "")}

Retorne JSON com exatamente este formato:
{{{campo_explicacao}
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
        raw = await _gemini_generate(prompt, system, max_tokens=1200 if pede_explicacao else 600, json_mode=True)
        data = json.loads(raw)
        macete = data.get("macete", "")
        dicas = data.get("dicas_eliminacao", {})
        explicacao = (data.get("explicacao") or "").strip() if pede_explicacao else ""
        return macete, dicas, (explicacao or None)
    except Exception as exc:
        logger.warning("Gemini falhou ao gerar macete: %s", exc)
        return "", {}, None
