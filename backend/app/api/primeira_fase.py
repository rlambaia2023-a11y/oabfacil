"""
OAB Fácil — 1ª fase (prova objetiva). Prefixo /api/oab

GET    /disciplinas                       as 20 matérias, banco de questões e desempenho do aluno
GET    /disciplinas/{id}                  detalhe da matéria: tópicos, desempenho por tópico
GET    /disciplinas/{id}/resumo?topico=   resumo do tópico (gerado pela IA uma vez e guardado)
PUT    /disciplinas/{id}/resumo           professor escreve/corrige o resumo

GET    /treino/proxima?disciplina=&topico=  próxima questão para treinar (sem gabarito)
POST   /treino/{questao_id}/responder       corrige na hora e grava no histórico

POST   /simulados                          cria simulado (materia | completo | personalizado)
GET    /simulados/atual                    simulado em andamento
GET    /simulados/meus                     simulados concluídos
GET    /simulados/{id}                     estado + questões (sem gabarito)
POST   /simulados/{id}/comecar             liga o cronômetro (do servidor)
POST   /simulados/{id}/responder           salva resposta / marcação
POST   /simulados/{id}/entregar            entrega antes do tempo
GET    /simulados/{id}/resultado           nota, por matéria e gabarito comentado
POST   /simulados/{id}/abandonar           cancela

Professor / mentor / admin:
GET    /questoes?disciplina=&busca=&pagina=   banco de questões
POST   /questoes                              cadastra uma questão
PATCH  /questoes/{id}                         edita, marca como revisada ou desativa
POST   /questoes/importar                     importa questões em texto (provas da FGV ou do professor)
POST   /questoes/gerar                        pede à IA novas questões de uma matéria
"""
import json
import logging
import re
from datetime import datetime, timedelta, timezone
from typing import Optional

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException
from pydantic import BaseModel, Field

from app.api.auth import get_usuario_atual
from app.services import auditoria as _aud
from app.services.db import get_pool
from app.services.historico import ROLES_DOCENTES, registrar_atividade
from app.services.oab import (
    DISCIPLINAS, NOMES, POR_SLUG, PRIMEIRA_FASE, QTD_PROVA, TOPICOS, comentarios_de, gerar_questoes, gerar_resumo, salvar_questao,
)
from app.services.simulado_oab import (
    QTD_MATERIA, QTD_PERSONALIZADO, cancelar_preparo, disparar_preparo, minutos_para, preparo_em_andamento, selecionar,
)

logger = logging.getLogger(__name__)
router = APIRouter()

ATIVOS = ("preparando", "pronto", "em_andamento")
TOLERANCIA = timedelta(seconds=20)


async def _pool():
    pool = await get_pool()
    if not pool:
        raise HTTPException(503, "Banco indisponível")
    return pool


def _docente(usuario=Depends(get_usuario_atual)):
    if usuario["role"] not in ROLES_DOCENTES:
        raise HTTPException(403, "Área exclusiva de professores, mentores e administração.")
    return usuario


def _disc(valor) -> int:
    if isinstance(valor, str) and not valor.isdigit():
        d = POR_SLUG.get(valor)
    else:
        d = int(valor)
    if d not in NOMES:
        raise HTTPException(404, "Matéria não encontrada")
    return d


def _taxa(a, t):
    return round(a * 100.0 / t, 1) if t else None


# ─────────────────────────────── matérias ───────────────────────────────

@router.get("/disciplinas")
async def disciplinas(usuario=Depends(get_usuario_atual)):
    pool = await _pool()
    banco = {r["disciplina_id"]: r["n"] for r in await pool.fetch(
        "SELECT disciplina_id, COUNT(*) AS n FROM oab_questoes WHERE ativo GROUP BY disciplina_id")}
    meu = {r["disciplina_id"]: (r["t"], r["a"]) for r in await pool.fetch(
        """SELECT disciplina_id, COUNT(*) AS t, COUNT(*) FILTER (WHERE correta) AS a
           FROM oab_respostas WHERE usuario_id = $1 GROUP BY disciplina_id""", usuario["id"])}
    out = []
    for i, slug, nome, qtd in DISCIPLINAS:
        t, a = meu.get(i, (0, 0))
        out.append({"id": i, "slug": slug, "nome": nome, "questoes_prova": qtd, "banco": banco.get(i, 0),
                    "respondidas": t, "acertos": a, "taxa": _taxa(a, t), "topicos": len(TOPICOS.get(i, []))})
    return {"disciplinas": out, "prova": PRIMEIRA_FASE}


@router.get("/disciplinas/{disc}")
async def disciplina(disc: str, usuario=Depends(get_usuario_atual)):
    pool = await _pool()
    d = _disc(disc)
    por_topico = {r["topico"]: (r["t"], r["a"]) for r in await pool.fetch(
        """SELECT COALESCE(topico, '') AS topico, COUNT(*) AS t, COUNT(*) FILTER (WHERE correta) AS a
           FROM oab_respostas WHERE usuario_id = $1 AND disciplina_id = $2 GROUP BY 1""", usuario["id"], d)}
    resumos = {r["topico"] for r in await pool.fetch("SELECT topico FROM oab_resumos WHERE disciplina_id = $1", d)}
    topicos = []
    for t in TOPICOS.get(d, []):
        tt, aa = por_topico.get(t, (0, 0))
        topicos.append({"nome": t, "respondidas": tt, "acertos": aa, "taxa": _taxa(aa, tt), "tem_resumo": t in resumos})
    tot = await pool.fetchrow(
        """SELECT COUNT(*) AS t, COUNT(*) FILTER (WHERE correta) AS a FROM oab_respostas
           WHERE usuario_id = $1 AND disciplina_id = $2""", usuario["id"], d)
    banco = await pool.fetchval("SELECT COUNT(*) FROM oab_questoes WHERE disciplina_id = $1 AND ativo", d)
    slug = next(x[1] for x in DISCIPLINAS if x[0] == d)
    return {"id": d, "slug": slug, "nome": NOMES[d], "questoes_prova": QTD_PROVA[d], "banco": banco,
            "respondidas": tot["t"], "acertos": tot["a"], "taxa": _taxa(tot["a"], tot["t"]),
            "topicos": topicos, "quantidades_simulado": list(QTD_MATERIA)}


@router.get("/disciplinas/{disc}/resumo")
async def resumo(disc: str, topico: str, usuario=Depends(get_usuario_atual)):
    pool = await _pool()
    d = _disc(disc)
    topico = topico.strip()[:200]
    row = await pool.fetchrow("SELECT conteudo, fonte FROM oab_resumos WHERE disciplina_id=$1 AND topico=$2", d, topico)
    if row:
        conteudo, fonte = row["conteudo"], row["fonte"]
    else:
        conteudo = await gerar_resumo(d, topico)
        if not conteudo:
            raise HTTPException(503, "A IA está indisponível agora. Tente de novo em alguns minutos.")
        fonte = "ia"
        await pool.execute(
            """INSERT INTO oab_resumos (disciplina_id, topico, conteudo, fonte) VALUES ($1,$2,$3,'ia')
               ON CONFLICT (disciplina_id, topico) DO NOTHING""", d, topico, conteudo)
    await registrar_atividade(pool, usuario["id"], "resumo", area_id=d, topico=topico, titulo=f"Resumo: {topico}")
    return {"disciplina": NOMES[d], "topico": topico, "conteudo": conteudo, "fonte": fonte}


class ResumoReq(BaseModel):
    topico: str = Field(..., min_length=2, max_length=200)
    conteudo: str = Field(..., min_length=20, max_length=40000)


@router.put("/disciplinas/{disc}/resumo")
async def salvar_resumo(disc: str, req: ResumoReq, usuario=Depends(_docente)):
    pool = await _pool()
    d = _disc(disc)
    await pool.execute(
        """INSERT INTO oab_resumos (disciplina_id, topico, conteudo, fonte) VALUES ($1,$2,$3,'professor')
           ON CONFLICT (disciplina_id, topico) DO UPDATE SET conteudo = EXCLUDED.conteudo, fonte = 'professor'""",
        d, req.topico.strip(), req.conteudo.strip())
    return {"ok": True}


# ─────────────────────────────── treino ───────────────────────────────

def _questao_publica(r) -> dict:
    return {"id": str(r["id"]), "disciplina_id": r["disciplina_id"], "disciplina": NOMES.get(r["disciplina_id"]),
            "topico": r["topico"], "fonte": r["fonte"], "exame": r["exame"], "enunciado": r["enunciado"],
            "alternativas": {"A": r["alternativa_a"], "B": r["alternativa_b"],
                             "C": r["alternativa_c"], "D": r["alternativa_d"]}}


@router.get("/treino/proxima")
async def proxima(disciplina: str, topico: Optional[str] = None, usuario=Depends(get_usuario_atual)):
    pool = await _pool()
    d = _disc(disciplina)
    filtro_topico = "AND q.topico = $3" if topico else ""
    args = [usuario["id"], d] + ([topico] if topico else [])
    sql = f"""SELECT q.* FROM oab_questoes q WHERE q.disciplina_id = $2 AND q.ativo {filtro_topico}
              AND NOT EXISTS (SELECT 1 FROM oab_respostas r WHERE r.usuario_id = $1 AND r.questao_id = q.id)
              ORDER BY random() LIMIT 1"""
    row = await pool.fetchrow(sql, *args)
    gerada = False
    if not row:
        # acabaram as inéditas: pede mais à IA
        if await gerar_questoes(pool, d, 5, topico):
            gerada = True
            row = await pool.fetchrow(sql, *args)
    if not row:
        # sem IA: volta a uma que o aluno errou (ou qualquer uma)
        row = await pool.fetchrow(
            f"""SELECT q.* FROM oab_questoes q
                LEFT JOIN LATERAL (SELECT bool_or(correta) AS ok FROM oab_respostas r
                                   WHERE r.usuario_id = $1 AND r.questao_id = q.id) x ON TRUE
                WHERE q.disciplina_id = $2 AND q.ativo {filtro_topico}
                ORDER BY COALESCE(x.ok, false), random() LIMIT 1""", *args)
        if not row:
            raise HTTPException(404, "Ainda não há questões desta matéria e a IA não respondeu. Tente de novo em instantes.")
        return {"questao": _questao_publica(row), "repetida": True}
    return {"questao": _questao_publica(row), "repetida": False, "gerada_agora": gerada}


class RespTreino(BaseModel):
    resposta: str = Field(..., min_length=1, max_length=1)
    tempo_segundos: Optional[int] = Field(default=None, ge=0, le=7200)


@router.post("/treino/{questao_id}/responder")
async def responder_treino(questao_id: str, req: RespTreino, usuario=Depends(get_usuario_atual)):
    pool = await _pool()
    resp = req.resposta.strip().upper()
    if resp not in ("A", "B", "C", "D"):
        raise HTTPException(400, "Resposta inválida")
    try:
        q = await pool.fetchrow("SELECT * FROM oab_questoes WHERE id = $1::uuid", questao_id)
    except Exception:
        q = None
    if not q:
        raise HTTPException(404, "Questão não encontrada")
    certa = resp == q["gabarito"]
    await pool.execute(
        """INSERT INTO oab_respostas (usuario_id, questao_id, disciplina_id, resposta, gabarito, correta, topico, tempo_segundos)
           VALUES ($1,$2,$3,$4,$5,$6,$7,$8)""",
        usuario["id"], q["id"], q["disciplina_id"], resp, q["gabarito"], certa, q["topico"], req.tempo_segundos)
    await pool.execute(
        "UPDATE oab_questoes SET total_respostas = total_respostas + 1, total_acertos = total_acertos + $2 WHERE id = $1",
        q["id"], 1 if certa else 0)
    await _aud.registrar(pool, "questao_respondida", usuario=usuario, detalhe={
        "questao_id": str(q["id"]), "materia": NOMES.get(q["disciplina_id"]),
        "topico": q["topico"], "acertou": certa, "origem": "treino"})
    taxa = _taxa(q["total_acertos"] + (1 if certa else 0), q["total_respostas"] + 1)
    return {"correta": certa, "gabarito": q["gabarito"], "explicacao": q["explicacao"],
            "comentarios": comentarios_de(q["comentarios"]),
            "fundamento": q["fundamento"], "taxa_acerto_geral": taxa}


# ─────────────────────────────── simulados ───────────────────────────────

class CriarSimulado(BaseModel):
    modo: str = Field(..., pattern="^(materia|completo|personalizado)$")
    disciplina: Optional[str] = None
    quantidade: Optional[int] = None


async def _carregar(pool, sid: str, usuario):
    try:
        s = await pool.fetchrow("SELECT * FROM oab_simulados WHERE id = $1::uuid", sid)
    except Exception:
        s = None
    if not s or str(s["usuario_id"]) != str(usuario["id"]):
        raise HTTPException(404, "Simulado não encontrado")
    return s


def _prazo(s) -> Optional[datetime]:
    return s["iniciado_em"] + timedelta(minutes=s["minutos"]) if s["iniciado_em"] else None


async def _expirar(pool, s):
    if s["status"] == "em_andamento" and datetime.now(timezone.utc) > _prazo(s) + TOLERANCIA:
        await _finalizar(pool, s)
        return await pool.fetchrow("SELECT * FROM oab_simulados WHERE id=$1", s["id"])
    return s


async def _estado(pool, s, usuario) -> dict:
    s = await _expirar(pool, s)
    if s["status"] == "preparando" and not preparo_em_andamento(str(s["id"])):
        if (datetime.now(timezone.utc) - s["atualizado_em"]).total_seconds() > 60:
            disparar_preparo(pool, str(s["id"]), usuario["id"])
    preparo = s["preparo"] or {}
    if isinstance(preparo, str):
        preparo = json.loads(preparo)
    itens = []
    if s["status"] == "em_andamento":
        rows = await pool.fetch(
            """SELECT i.ordem, i.resposta, i.marcada, i.disciplina_id, q.enunciado, q.fonte, q.exame,
                      q.alternativa_a, q.alternativa_b, q.alternativa_c, q.alternativa_d
               FROM oab_simulado_itens i JOIN oab_questoes q ON q.id = i.questao_id
               WHERE i.simulado_id = $1 ORDER BY i.ordem""", s["id"])
        itens = [{"ordem": r["ordem"], "disciplina": NOMES.get(r["disciplina_id"]),
                  "resposta": (r["resposta"] or "").strip() or None, "marcada": r["marcada"],
                  "enunciado": r["enunciado"], "fonte": r["fonte"], "exame": r["exame"],
                  "alternativas": {"A": r["alternativa_a"], "B": r["alternativa_b"],
                                   "C": r["alternativa_c"], "D": r["alternativa_d"]}} for r in rows]
    prazo = _prazo(s)
    return {"id": str(s["id"]), "modo": s["modo"], "status": s["status"],
            "disciplina": NOMES.get(s["disciplina_id"]) if s["disciplina_id"] else None,
            "total_questoes": s["total_questoes"], "minutos": s["minutos"],
            "agora": datetime.now(timezone.utc).isoformat(), "prazo": prazo.isoformat() if prazo else None,
            "preparo": preparo, "itens": itens}


@router.post("/simulados")
async def criar(req: CriarSimulado, usuario=Depends(get_usuario_atual)):
    pool = await _pool()
    ativo = await pool.fetchrow(
        "SELECT * FROM oab_simulados WHERE usuario_id=$1 AND status = ANY($2::text[]) ORDER BY created_at DESC LIMIT 1",
        usuario["id"], list(ATIVOS))
    if ativo:
        raise HTTPException(409, "Você já tem um simulado aberto. Termine ou abandone antes de começar outro.")
    disc = None
    if req.modo == "completo":
        total, minutos = 80, PRIMEIRA_FASE["minutos"]
    elif req.modo == "materia":
        disc = _disc(req.disciplina or "")
        total = req.quantidade or 10
        if total not in QTD_MATERIA:
            raise HTTPException(400, f"Escolha {', '.join(map(str, QTD_MATERIA))} questões.")
        minutos = minutos_para(total)
    else:
        total = req.quantidade or 20
        if total not in QTD_PERSONALIZADO:
            raise HTTPException(400, "Escolha 20, 40 ou 80 questões.")
        minutos = minutos_para(total)
    row = await pool.fetchrow(
        """INSERT INTO oab_simulados (usuario_id, modo, disciplina_id, total_questoes, minutos, status, preparo)
           VALUES ($1,$2,$3,$4,$5,'preparando','{"etapa":"iniciando"}'::jsonb) RETURNING *""",
        usuario["id"], req.modo, disc, total, minutos)
    disparar_preparo(pool, str(row["id"]), usuario["id"])
    await _aud.registrar(pool, "simulado_iniciado", usuario=usuario, detalhe={
        "simulado_id": str(row["id"]), "modo": req.modo,
        "materia": NOMES.get(disc) if disc else None, "total": total})
    return await _estado(pool, row, usuario)


@router.get("/simulados/atual")
async def atual(usuario=Depends(get_usuario_atual)):
    pool = await _pool()
    s = await pool.fetchrow(
        "SELECT * FROM oab_simulados WHERE usuario_id=$1 AND status = ANY($2::text[]) ORDER BY created_at DESC LIMIT 1",
        usuario["id"], list(ATIVOS + ("erro",)))
    return {"simulado": await _estado(pool, s, usuario) if s else None}


@router.get("/simulados/meus")
async def meus(usuario=Depends(get_usuario_atual)):
    pool = await _pool()
    rows = await pool.fetch(
        """SELECT id, modo, disciplina_id, total_questoes, total_acertos, nota_percentual, aprovado,
                  COALESCE(concluido_em, created_at) AS data
           FROM oab_simulados WHERE usuario_id=$1 AND status='concluido' ORDER BY created_at DESC LIMIT 50""",
        usuario["id"])
    return {"simulados": [{"id": str(r["id"]), "modo": r["modo"],
                           "disciplina": NOMES.get(r["disciplina_id"]) if r["disciplina_id"] else None,
                           "total_questoes": r["total_questoes"], "acertos": r["total_acertos"],
                           "nota": float(r["nota_percentual"]) if r["nota_percentual"] is not None else None,
                           "aprovado": r["aprovado"], "data": r["data"].isoformat()} for r in rows]}


@router.get("/simulados/{sid}")
async def estado(sid: str, usuario=Depends(get_usuario_atual)):
    pool = await _pool()
    return await _estado(pool, await _carregar(pool, sid, usuario), usuario)


@router.post("/simulados/{sid}/comecar")
async def comecar(sid: str, usuario=Depends(get_usuario_atual)):
    pool = await _pool()
    s = await _carregar(pool, sid, usuario)
    if s["status"] == "pronto":
        await pool.execute(
            "UPDATE oab_simulados SET status='em_andamento', iniciado_em=NOW(), atualizado_em=NOW() WHERE id=$1", s["id"])
    elif s["status"] != "em_andamento":
        raise HTTPException(409, "O simulado ainda não está pronto ou já terminou.")
    return await _estado(pool, await _carregar(pool, sid, usuario), usuario)


class RespSimulado(BaseModel):
    ordem: int = Field(ge=1, le=80)
    resposta: Optional[str] = None
    marcada: Optional[bool] = None


@router.post("/simulados/{sid}/responder")
async def responder(sid: str, req: RespSimulado, usuario=Depends(get_usuario_atual)):
    pool = await _pool()
    s = await _expirar(pool, await _carregar(pool, sid, usuario))
    if s["status"] != "em_andamento":
        raise HTTPException(409, "O tempo acabou ou o simulado não foi iniciado.")
    item = await pool.fetchval("SELECT id FROM oab_simulado_itens WHERE simulado_id=$1 AND ordem=$2", s["id"], req.ordem)
    if not item:
        raise HTTPException(400, "Questão fora do simulado.")
    sets, vals = [], [item]
    if "resposta" in req.model_fields_set:
        r = (req.resposta or "").strip().upper()[:1] or None
        if r and r not in "ABCD":
            raise HTTPException(400, "Resposta inválida")
        vals.append(r)
        sets.append(f"resposta = ${len(vals)}")
        sets.append("respondida_em = NOW()")
    if req.marcada is not None:
        vals.append(req.marcada)
        sets.append(f"marcada = ${len(vals)}")
    if sets:
        await pool.execute(f"UPDATE oab_simulado_itens SET {', '.join(sets)} WHERE id = $1", *vals)
    return {"ok": True}


@router.post("/simulados/{sid}/entregar")
async def entregar(sid: str, usuario=Depends(get_usuario_atual)):
    pool = await _pool()
    s = await _carregar(pool, sid, usuario)
    if s["status"] == "em_andamento":
        await _finalizar(pool, s)
    return await _estado(pool, await _carregar(pool, sid, usuario), usuario)


@router.post("/simulados/{sid}/abandonar")
async def abandonar(sid: str, usuario=Depends(get_usuario_atual)):
    pool = await _pool()
    s = await _carregar(pool, sid, usuario)
    if s["status"] in ATIVOS or s["status"] == "erro":
        cancelar_preparo(str(s["id"]))
        await pool.execute("UPDATE oab_simulados SET status='cancelado', atualizado_em=NOW() WHERE id=$1", s["id"])
    return {"ok": True}


async def _finalizar(pool, s):
    """Corrige, grava no histórico e calcula a nota. Completo: aprovado com 40 acertos (50%)."""
    async with pool.acquire() as con:
        async with con.transaction():
            st = await con.fetchval("SELECT status FROM oab_simulados WHERE id=$1 FOR UPDATE", s["id"])
            if st != "em_andamento":
                return
            itens = await con.fetch(
                """SELECT i.questao_id, i.disciplina_id, i.resposta, q.gabarito, q.topico
                   FROM oab_simulado_itens i JOIN oab_questoes q ON q.id = i.questao_id WHERE i.simulado_id=$1""",
                s["id"])
            linhas = []
            for it in itens:
                resp = (it["resposta"] or "").strip() or None
                linhas.append((s["usuario_id"], it["questao_id"], it["disciplina_id"], s["id"], resp,
                               it["gabarito"], resp == it["gabarito"], it["topico"]))
            await con.executemany(
                """INSERT INTO oab_respostas (usuario_id, questao_id, disciplina_id, simulado_id, resposta, gabarito, correta, topico)
                   VALUES ($1,$2,$3,$4,$5,$6,$7,$8)""", linhas)
            await con.executemany(
                "UPDATE oab_questoes SET total_respostas = total_respostas + 1, total_acertos = total_acertos + $2 WHERE id=$1",
                [(l[1], 1 if l[6] else 0) for l in linhas])
            total = len(linhas)
            acertos = sum(1 for l in linhas if l[6])
            respondidas = sum(1 for l in linhas if l[4])
            nota = round(acertos * 100 / total, 2) if total else 0
            aprovado = nota >= 50
            await con.execute(
                """UPDATE oab_simulados SET status='concluido', concluido_em=NOW(), atualizado_em=NOW(),
                          total_respondidas=$2, total_acertos=$3, nota_percentual=$4, aprovado=$5 WHERE id=$1""",
                s["id"], respondidas, acertos, nota, aprovado)
            await con.execute(
                """INSERT INTO banco_aluno (usuario_id, sessoes, acertos, total) VALUES ($1, 1, $2, $3)
                   ON CONFLICT (usuario_id) DO UPDATE SET sessoes = banco_aluno.sessoes + 1,
                     acertos = banco_aluno.acertos + $2, total = banco_aluno.total + $3, updated_at = NOW()""",
                s["usuario_id"], acertos, total)
    rotulo = {"completo": "Simulado completo", "materia": f"Simulado de {NOMES.get(s['disciplina_id'], '')}",
              "personalizado": "Simulado misto"}[s["modo"]]
    _u = await pool.fetchrow("SELECT email, role FROM usuarios WHERE id = $1", s["usuario_id"])
    await _aud.registrar(pool, "simulado_concluido",
                         usuario={"id": s["usuario_id"],
                                  "email": _u["email"] if _u else None,
                                  "role": _u["role"] if _u else None},
                         detalhe={"simulado_id": str(s["id"]), "modo": s["modo"],
                                  "acertos": acertos, "total": total, "nota": nota,
                                  "aprovado": aprovado})
    await registrar_atividade(pool, s["usuario_id"], "simulado", area_id=s["disciplina_id"],
                              titulo=f"{rotulo}: {acertos}/{total} ({nota}%)",
                              detalhe={"simulado_id": str(s["id"]), "nota": nota, "acertos": acertos,
                                       "total": total, "aprovado": aprovado})


@router.get("/simulados/{sid}/resultado")
async def resultado(sid: str, usuario=Depends(get_usuario_atual)):
    pool = await _pool()
    s = await _expirar(pool, await _carregar(pool, sid, usuario))
    if s["status"] != "concluido":
        raise HTTPException(409, "O resultado sai quando você entregar ou o tempo acabar.")
    rows = await pool.fetch(
        """SELECT i.ordem, i.disciplina_id, i.resposta, i.marcada, q.id AS questao_id, q.enunciado, q.alternativa_a,
                  q.alternativa_b, q.alternativa_c, q.alternativa_d, q.gabarito, q.explicacao, q.fundamento, q.topico,
                  q.fonte, q.exame, q.comentarios
           FROM oab_simulado_itens i JOIN oab_questoes q ON q.id = i.questao_id
           WHERE i.simulado_id=$1 ORDER BY i.ordem""", s["id"])
    por: dict[int, list[int]] = {}
    itens = []
    for r in rows:
        resp = (r["resposta"] or "").strip() or None
        par = por.setdefault(r["disciplina_id"], [0, 0])
        par[0] += 1
        par[1] += 1 if resp == r["gabarito"] else 0
        itens.append({"ordem": r["ordem"], "questao_id": str(r["questao_id"]), "disciplina": NOMES.get(r["disciplina_id"]),
                      "topico": r["topico"], "enunciado": r["enunciado"], "fonte": r["fonte"], "exame": r["exame"],
                      "alternativas": {"A": r["alternativa_a"], "B": r["alternativa_b"],
                                       "C": r["alternativa_c"], "D": r["alternativa_d"]},
                      "resposta": resp, "gabarito": r["gabarito"], "correta": resp == r["gabarito"],
                      "explicacao": r["explicacao"], "fundamento": r["fundamento"],
                      "comentarios": comentarios_de(r["comentarios"])})
    por_disc = [{"disciplina": NOMES[d], "total": t, "acertos": a, "taxa": _taxa(a, t)}
                for d, (t, a) in sorted(por.items())]
    return {"id": str(s["id"]), "modo": s["modo"], "total": s["total_questoes"], "acertos": s["total_acertos"],
            "respondidas": s["total_respondidas"], "nota": float(s["nota_percentual"] or 0), "aprovado": s["aprovado"],
            "meta": "40 acertos (50%)" if s["modo"] == "completo" else "50% de acertos",
            "por_disciplina": por_disc, "itens": itens}


# ─────────────────────────── dicas para passar ───────────────────────────

INTERVALO_ALUNO = timedelta(minutes=30)   # aluno pede novo cruzamento no máximo a cada 30 min; docente quando quiser


def _resumo_cruzamento(dados: dict) -> dict:
    return {"provas": dados["base"]["provas_importadas"], "questoes": dados["base"]["questoes_fgv"],
            "apostas": [{"tema": a["tema"], "disciplina": a["disciplina"], "chance": a["chance"],
                         "questoes_esperadas": a["questoes_esperadas"]} for a in dados["apostas"][:10]]}


async def _rodar_cruzamento(cid, usuario_id) -> None:
    """Faz o cruzamento em segundo plano e grava o resultado com a data."""
    from app.services.predicao import calcular
    pool = await get_pool()
    try:
        dados = await calcular(pool)
        await pool.execute(
            """UPDATE oab_cruzamentos SET status='pronto', concluido_em=NOW(), dados=$2::jsonb, resumo=$3::jsonb
               WHERE id=$1""", cid, json.dumps(dados, default=str), json.dumps(_resumo_cruzamento(dados)))
        if usuario_id:
            top = ", ".join(a["tema"] for a in dados["apostas"][:3])
            await registrar_atividade(pool, usuario_id, "cruzamento",
                                      titulo=f"Novo cruzamento das provas: {top}",
                                      detalhe={"cruzamento_id": str(cid)})
    except Exception as exc:   # o erro fica salvo no próprio cruzamento
        logger.exception("Cruzamento %s falhou", cid)
        await pool.execute("UPDATE oab_cruzamentos SET status='erro', concluido_em=NOW(), erro=$2 WHERE id=$1",
                           cid, str(exc)[:500])


async def _iniciar_cruzamento(pool, bg: BackgroundTasks, usuario_id) -> str:
    andamento = await pool.fetchval(
        "SELECT id FROM oab_cruzamentos WHERE status='processando' AND criado_em > NOW() - INTERVAL '15 minutes'")
    if andamento:
        return str(andamento)
    cid = await pool.fetchval("INSERT INTO oab_cruzamentos (pedido_por) VALUES ($1) RETURNING id", usuario_id)
    bg.add_task(_rodar_cruzamento, cid, usuario_id)
    return str(cid)


def _meta_cruzamento(r) -> dict:
    return {"id": str(r["id"]), "criado_em": r["criado_em"].isoformat(),
            "concluido_em": r["concluido_em"].isoformat() if r["concluido_em"] else None,
            "status": r["status"], "resumo": r["resumo"] if isinstance(r["resumo"], dict) else json.loads(r["resumo"] or "null"),
            "erro": r["erro"]}


@router.get("/dicas")
async def dicas(bg: BackgroundTasks, id: Optional[str] = None, usuario=Depends(get_usuario_atual)):
    """Previsão do que mais deve cair: o cruzamento salvo mais recente (ou o pedido por id), com a data em que foi feito.
    Se ainda não houver nenhum, começa o primeiro."""
    from app.services.predicao import desempenho, personalizar
    pool = await _pool()
    if id:
        try:
            r = await pool.fetchrow("SELECT * FROM oab_cruzamentos WHERE id=$1::uuid AND status='pronto'", id)
        except Exception:
            r = None
        if not r:
            raise HTTPException(404, "Cruzamento não encontrado.")
    else:
        r = await pool.fetchrow("SELECT * FROM oab_cruzamentos WHERE status='pronto' ORDER BY criado_em DESC LIMIT 1")
    andamento = await pool.fetchval(
        "SELECT id FROM oab_cruzamentos WHERE status='processando' AND criado_em > NOW() - INTERVAL '15 minutes'")
    if not r:
        cid = andamento or await _iniciar_cruzamento(pool, bg, usuario["id"])
        return {"processando": True, "cruzamento": None, "em_andamento": str(cid)}
    dados = json.loads(r["dados"]) if isinstance(r["dados"], str) else r["dados"]
    dados = personalizar(dados, await desempenho(pool, usuario["id"]))
    return {**dados, "processando": False, "cruzamento": _meta_cruzamento(r),
            "em_andamento": str(andamento) if andamento else None}


@router.post("/dicas/cruzamentos")
async def novo_cruzamento(bg: BackgroundTasks, usuario=Depends(get_usuario_atual)):
    """Pede um novo cruzamento das provas anteriores. Ele roda em segundo plano e fica salvo com a data."""
    pool = await _pool()
    if usuario["role"] not in ROLES_DOCENTES:
        ultimo = await pool.fetchval("SELECT MAX(criado_em) FROM oab_cruzamentos WHERE pedido_por=$1", usuario["id"])
        if ultimo and datetime.now(timezone.utc) - ultimo < INTERVALO_ALUNO:
            raise HTTPException(429, "Você já pediu um cruzamento há pouco. Tente de novo em alguns minutos.")
    return {"id": await _iniciar_cruzamento(pool, bg, usuario["id"])}


@router.get("/dicas/cruzamentos")
async def listar_cruzamentos(usuario=Depends(get_usuario_atual)):
    """Todos os cruzamentos salvos, do mais novo ao mais antigo (para o Histórico)."""
    pool = await _pool()
    rows = await pool.fetch(
        """SELECT id, criado_em, concluido_em, status, resumo, erro FROM oab_cruzamentos
           ORDER BY criado_em DESC LIMIT 100""")
    return {"cruzamentos": [_meta_cruzamento(r) for r in rows]}


@router.get("/dicas/cruzamentos/{cid}")
async def status_cruzamento(cid: str, usuario=Depends(get_usuario_atual)):
    pool = await _pool()
    try:
        r = await pool.fetchrow(
            "SELECT id, criado_em, concluido_em, status, resumo, erro FROM oab_cruzamentos WHERE id=$1::uuid", cid)
    except Exception:
        r = None
    if not r:
        raise HTTPException(404, "Cruzamento não encontrado.")
    return _meta_cruzamento(r)


@router.get("/calendario")
async def calendario(usuario=Depends(get_usuario_atual)):
    """Próximas datas do Exame de Ordem (calendário oficial), com contagem regressiva."""
    from datetime import date
    from app.services.oab import DATA_DIR
    dados = json.loads((DATA_DIR / "calendario_oab.json").read_text(encoding="utf-8"))
    hoje = datetime.now(timezone(timedelta(hours=-3))).date()
    eventos = []
    for e in dados["eventos"]:
        ini = date.fromisoformat(e["inicio"])
        fim = date.fromisoformat(e["fim"]) if e["fim"] else ini
        if fim < hoje:
            continue
        eventos.append({**e, "dias": (ini - hoje).days, "em_andamento": ini <= hoje <= fim})
    eventos.sort(key=lambda e: e["inicio"])
    proxima = next((e for e in eventos if e["tipo"] == "prova1"), None)
    return {"fonte": dados["fonte"], "hoje": hoje.isoformat(), "eventos": eventos, "proxima_prova": proxima}


# ─────────────────────────── banco (professores) ───────────────────────────

@router.get("/questoes")
async def listar_questoes(disciplina: Optional[str] = None, busca: Optional[str] = None, pagina: int = 1,
                          usuario=Depends(_docente)):
    pool = await _pool()
    filtros, args = [], []
    if disciplina:
        args.append(_disc(disciplina))
        filtros.append(f"disciplina_id = ${len(args)}")
    if busca:
        args.append(f"%{busca.strip()}%")
        filtros.append(f"(enunciado ILIKE ${len(args)} OR topico ILIKE ${len(args)})")
    where = ("WHERE " + " AND ".join(filtros)) if filtros else ""
    total = await pool.fetchval(f"SELECT COUNT(*) FROM oab_questoes {where}", *args)
    if busca and busca.strip():
        await _aud.registrar(pool, "busca_banco", usuario=usuario, detalhe={
            "termo": _aud.normalizar_termo(busca), "resultados": int(total or 0),
            "materia": NOMES.get(_disc(disciplina)) if disciplina else None})
    pagina = max(1, pagina)
    args += [30, (pagina - 1) * 30]
    rows = await pool.fetch(
        f"""SELECT * FROM oab_questoes {where} ORDER BY created_at DESC LIMIT ${len(args) - 1} OFFSET ${len(args)}""",
        *args)
    return {"total": total, "pagina": pagina, "questoes": [{
        **_questao_publica(r), "gabarito": r["gabarito"], "explicacao": r["explicacao"], "fundamento": r["fundamento"],
        "comentarios": comentarios_de(r["comentarios"]),
        "dificuldade": r["dificuldade"], "revisada": r["revisada"], "ativo": r["ativo"],
        "total_respostas": r["total_respostas"], "taxa": _taxa(r["total_acertos"], r["total_respostas"]),
    } for r in rows]}


class QuestaoReq(BaseModel):
    disciplina: str
    topico: Optional[str] = None
    enunciado: str = Field(..., min_length=40, max_length=8000)
    alternativas: dict[str, str]
    gabarito: str
    explicacao: str = Field(..., min_length=5, max_length=8000)
    fundamento: Optional[str] = None
    fonte: str = Field(default="professor", pattern="^(fgv|professor|inedita)$")
    exame: Optional[str] = None
    dificuldade: str = "medio"


@router.post("/questoes")
async def criar_questao(req: QuestaoReq, usuario=Depends(_docente)):
    pool = await _pool()
    dados = req.model_dump()
    dados["disciplina_id"] = _disc(req.disciplina)
    qid = await salvar_questao(pool, dados, fonte=req.fonte, revisada=True, autor=usuario["id"])
    if not qid:
        raise HTTPException(400, "Questão inválida ou já cadastrada. Confira as 4 alternativas e o gabarito (A a D).")
    return {"id": qid}


class EditarQuestao(BaseModel):
    enunciado: Optional[str] = None
    alternativas: Optional[dict[str, str]] = None
    gabarito: Optional[str] = None
    explicacao: Optional[str] = None
    fundamento: Optional[str] = None
    topico: Optional[str] = None
    revisada: Optional[bool] = None
    ativo: Optional[bool] = None


@router.patch("/questoes/{qid}")
async def editar_questao(qid: str, req: EditarQuestao, usuario=Depends(_docente)):
    pool = await _pool()
    sets, vals = [], []

    def add(col, val):
        vals.append(val)
        sets.append(f"{col} = ${len(vals) + 1}")

    for campo in ("enunciado", "explicacao", "fundamento", "topico", "revisada", "ativo"):
        v = getattr(req, campo)
        if v is not None:
            add(campo, v.strip() if isinstance(v, str) else v)
    if req.gabarito is not None:
        g = req.gabarito.strip().upper()
        if g not in ("A", "B", "C", "D"):
            raise HTTPException(400, "Gabarito deve ser A, B, C ou D")
        add("gabarito", g)
    if req.alternativas:
        for k in "ABCD":
            if req.alternativas.get(k):
                add(f"alternativa_{k.lower()}", req.alternativas[k].strip())
    if not sets:
        return {"ok": True}
    r = await pool.execute(f"UPDATE oab_questoes SET {', '.join(sets)} WHERE id = $1::uuid", qid, *vals)
    if r.endswith(" 0"):
        raise HTTPException(404, "Questão não encontrada")
    return {"ok": True}


class ImportarReq(BaseModel):
    texto: str = Field(..., min_length=50, max_length=400000)
    disciplina: Optional[str] = None
    fonte: str = Field(default="fgv", pattern="^(fgv|professor|inedita)$")
    exame: Optional[str] = None


_RE_ALT = re.compile(r"^\s*\(?([A-Da-d])[\)\.\-–]\s*(.+)$")


def interpretar_texto(texto: str, disciplina: Optional[int], exame: Optional[str]) -> list[dict]:
    """Lê questões no formato:
        DISCIPLINA: penal            (opcional; vale até a próxima)
        EXAME: XLII Exame            (opcional)
        1. Enunciado...
        A) ...  B) ...  C) ...  D) ...
        GABARITO: B
        COMENTÁRIO: ...               (opcional)
        FUNDAMENTO: art. 121 do CP    (opcional)
    """
    disc_atual, exame_atual = disciplina, exame
    questoes, atual, campo = [], None, None

    def fechar():
        if atual and atual.get("gabarito"):
            questoes.append(atual)

    for linha in texto.replace("\r", "").split("\n"):
        l = linha.strip()
        if not l:
            continue
        m = re.match(r"^(DISCIPLINA|MAT[ÉE]RIA)\s*:\s*(.+)$", l, re.I)
        if m:
            nome = m.group(2).strip().lower()
            disc_atual = POR_SLUG.get(nome) or next((i for i, n in NOMES.items() if nome in n.lower()), disc_atual)
            continue
        m = re.match(r"^EXAME\s*:\s*(.+)$", l, re.I)
        if m:
            exame_atual = m.group(1).strip()
            continue
        m = re.match(r"^(T[ÓO]PICO|ASSUNTO)\s*:\s*(.+)$", l, re.I)
        if m and atual is not None:
            atual["topico"] = m.group(2).strip()
            continue
        m = re.match(r"^(?:QUEST[ÃA]O\s*)?(\d{1,3})\s*[\.\)\-–]\s*(.+)$", l, re.I)
        if m and (atual is None or atual.get("gabarito") or campo in (None, "explicacao", "fundamento")):
            fechar()
            atual = {"disciplina_id": disc_atual, "exame": exame_atual, "enunciado": m.group(2), "alternativas": {}}
            campo = "enunciado"
            continue
        if atual is None:
            continue
        m = re.match(r"^GABARITO\s*:?\s*([A-Da-d])\b", l, re.I)
        if m:
            atual["gabarito"] = m.group(1).upper()
            campo = None
            continue
        m = re.match(r"^(COMENT[ÁA]RIO|EXPLICA[ÇC][ÃA]O)\s*:\s*(.*)$", l, re.I)
        if m:
            atual["explicacao"] = m.group(2)
            campo = "explicacao"
            continue
        m = re.match(r"^FUNDAMENTO\s*:\s*(.*)$", l, re.I)
        if m:
            atual["fundamento"] = m.group(1)
            campo = "fundamento"
            continue
        m = _RE_ALT.match(l)
        if m and campo in ("enunciado", "alt"):
            atual["alternativas"][m.group(1).upper()] = m.group(2)
            campo, atual["_ult"] = "alt", m.group(1).upper()
            continue
        if campo == "enunciado":
            atual["enunciado"] += "\n" + l
        elif campo == "alt":
            atual["alternativas"][atual["_ult"]] += " " + l
        elif campo in ("explicacao", "fundamento"):
            atual[campo] = (atual.get(campo) or "") + " " + l
    fechar()
    for q in questoes:
        q.pop("_ult", None)
        q.setdefault("explicacao", "Gabarito oficial.")
    return questoes


@router.post("/questoes/importar")
async def importar(req: ImportarReq, usuario=Depends(_docente)):
    pool = await _pool()
    disc = _disc(req.disciplina) if req.disciplina else None
    lidas = interpretar_texto(req.texto, disc, req.exame)
    salvas, invalidas = 0, 0
    for q in lidas:
        if await salvar_questao(pool, q, fonte=req.fonte, revisada=True, autor=usuario["id"]):
            salvas += 1
        else:
            invalidas += 1
    return {"lidas": len(lidas), "salvas": salvas, "ignoradas": invalidas}


class GerarReq(BaseModel):
    disciplina: str
    quantidade: int = Field(default=5, ge=1, le=10)
    topico: Optional[str] = None


@router.post("/questoes/gerar")
async def gerar(req: GerarReq, usuario=Depends(_docente)):
    pool = await _pool()
    n = await gerar_questoes(pool, _disc(req.disciplina), req.quantidade, req.topico)
    if not n:
        raise HTTPException(503, "A IA não conseguiu gerar agora. Tente de novo em instantes.")
    return {"geradas": n}


# ═══════════════════════════════ RAIO-X ═══════════════════════════════

@router.get("/raio-x")
async def raio_x(usuario=Depends(get_usuario_atual)):
    """Análise de desempenho: por disciplina, tópico, evolução semanal e resumo de horas."""
    pool = await _pool()
    uid = usuario["id"]

    rows = await pool.fetch(
        """SELECT disciplina_id, topico,
                  COUNT(*) AS total,
                  SUM(CASE WHEN correta THEN 1 ELSE 0 END) AS corretas
           FROM oab_respostas
           WHERE usuario_id = $1 AND disciplina_id IS NOT NULL
           GROUP BY disciplina_id, topico
           ORDER BY disciplina_id, topico""",
        uid,
    )

    disc_map: dict[int, dict] = {}
    for r in rows:
        did = r["disciplina_id"]
        if did not in disc_map:
            nome = NOMES.get(did, f"Disciplina {did}")
            slug = next((d[1] for d in DISCIPLINAS if d[0] == did), str(did))
            disc_map[did] = {"id": did, "slug": slug, "nome": nome, "total": 0, "corretas": 0, "topicos": []}
        d = disc_map[did]
        tot, cor = int(r["total"]), int(r["corretas"] or 0)
        d["total"] += tot
        d["corretas"] += cor
        if r["topico"]:
            d["topicos"].append({
                "topico": r["topico"],
                "total": tot,
                "corretas": cor,
                "taxa": round(cor / tot * 100, 1) if tot else 0,
            })

    por_disciplina = []
    for d in disc_map.values():
        d["taxa"] = round(d["corretas"] / d["total"] * 100, 1) if d["total"] else 0
        por_disciplina.append(d)

    semanas = await pool.fetch(
        """SELECT date_trunc('week', created_at) AS semana,
                  COUNT(*) AS total,
                  SUM(CASE WHEN correta THEN 1 ELSE 0 END) AS corretas
           FROM oab_respostas
           WHERE usuario_id = $1 AND created_at > NOW() - INTERVAL '10 weeks'
           GROUP BY 1 ORDER BY 1""",
        uid,
    )
    evolucao = [
        {
            "semana": s["semana"].strftime("%d/%m"),
            "total": int(s["total"]),
            "corretas": int(s["corretas"] or 0),
            "taxa": round(int(s["corretas"] or 0) / int(s["total"]) * 100, 1) if s["total"] else 0,
        }
        for s in semanas
    ]

    total_g = sum(d["total"] for d in por_disciplina)
    corretas_g = sum(d["corretas"] for d in por_disciplina)
    taxa_global = round(corretas_g / total_g * 100, 1) if total_g else 0

    horas = await pool.fetchval(
        """SELECT COALESCE(SUM((detalhe->>'minutos')::int), 0)
           FROM atividades_usuario
           WHERE usuario_id = $1 AND tipo = 'sessao_estudo'""",
        uid,
    ) or 0

    return {
        "total_questoes": total_g,
        "corretas": corretas_g,
        "taxa_global": taxa_global,
        "minutos_estudo": int(horas),
        "por_disciplina": sorted(por_disciplina, key=lambda x: x["id"]),
        "pontos_fortes": sorted(por_disciplina, key=lambda x: -x["taxa"])[:3] if por_disciplina else [],
        "pontos_fracos": [d for d in sorted(por_disciplina, key=lambda x: x["taxa"]) if d["total"] >= 5][:3],
        "evolucao": evolucao,
    }


# ═══════════════════════════════ FLASHCARDS ════════════════════════════

@router.get("/flashcards")
async def flashcards(disciplina: Optional[str] = None, topico: Optional[str] = None,
                     limite: int = 10, usuario=Depends(get_usuario_atual)):
    """Questões em modo flashcard — priorizando as menos vistas recentemente."""
    pool = await _pool()
    uid = usuario["id"]

    cond = ["q.ativo"]
    params: list = [uid]

    if disciplina:
        did = _disc(disciplina)
        cond.append(f"q.disciplina_id = ${len(params)+1}")
        params.append(did)
    if topico:
        cond.append(f"q.topico = ${len(params)+1}")
        params.append(topico)

    limite = max(1, min(limite, 30))
    params.append(limite)

    where = " AND ".join(cond)
    rows = await pool.fetch(
        f"""SELECT q.id, q.disciplina_id, q.topico, q.enunciado,
                   q.alternativa_a, q.alternativa_b, q.alternativa_c, q.alternativa_d, q.gabarito
            FROM oab_questoes q
            LEFT JOIN (
                SELECT questao_id, MAX(created_at) AS ultima
                FROM oab_respostas WHERE usuario_id = $1
                GROUP BY questao_id
            ) r ON r.questao_id = q.id
            WHERE {where}
            ORDER BY r.ultima NULLS FIRST, RANDOM()
            LIMIT ${len(params)}""",
        *params,
    )

    cards = []
    for q in rows:
        alts = [
            {"letra": "A", "texto": q["alternativa_a"] or ""},
            {"letra": "B", "texto": q["alternativa_b"] or ""},
            {"letra": "C", "texto": q["alternativa_c"] or ""},
            {"letra": "D", "texto": q["alternativa_d"] or ""},
        ]
        cards.append({
            "id": str(q["id"]),
            "disciplina_id": q["disciplina_id"],
            "disciplina_nome": NOMES.get(q["disciplina_id"], ""),
            "topico": q["topico"],
            "enunciado": q["enunciado"],
            "alternativas": alts,
            "gabarito": q["gabarito"],
        })
    return {"flashcards": cards, "total": len(cards)}
