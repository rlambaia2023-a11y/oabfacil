"""
OAB Fácil — 2ª fase (prova prático-profissional). Prefixo /api/oab/segunda-fase

GET   /areas                              as 7 áreas, propostas disponíveis e meu desempenho
GET   /propostas?area=&tipo=              lista (peças e discursivas) com o que já fiz
GET   /propostas/{id}                     enunciado (o espelho só aparece depois de enviar)
POST  /propostas/nova                     próxima proposta inédita para mim (gera pela IA se acabar)

POST  /respostas                          abre (ou retoma) minha resposta a uma proposta
GET   /respostas/minhas                   minhas respostas
GET   /respostas/{id}                     resposta + proposta + espelho + correção
PATCH /respostas/{id}                     salva o texto (rascunho)
POST  /respostas/{id}/enviar              envia para correção (IA corrige em segundo plano)
POST  /respostas/{id}/recorrigir          tenta a correção da IA de novo

Simulado (1 peça + 4 discursivas, 5 h):
POST  /simulados                          {area}
GET   /simulados/atual
GET   /simulados/{id}
POST  /simulados/{id}/entregar
POST  /simulados/{id}/abandonar

Professor / mentor / admin:
GET   /revisao?status=                    fila de correções dos alunos das minhas turmas
POST  /respostas/{id}/revisar             nota final e comentário do mentor
POST  /propostas                          cadastra proposta (com espelho)
POST  /propostas/gerar                    pede à IA novas propostas
PATCH /propostas/{id}                     ativa/desativa
"""
import asyncio
import json
import logging
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Optional

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from app.api.auth import get_usuario_atual
from app.services.db import get_pool
from app.services.historico import ROLES_DOCENTES, pode_ver_aluno, registrar_atividade
from app.services.oab import (
    AREAS_2F, NOMES_2F, SEGUNDA_FASE, corrigir_resposta, gerar_propostas, hash_texto, salvar_proposta,
)

logger = logging.getLogger(__name__)
router = APIRouter()

TOLERANCIA = timedelta(seconds=30)
_CORRECOES: dict[str, asyncio.Task] = {}


async def _pool():
    pool = await get_pool()
    if not pool:
        raise HTTPException(503, "Banco indisponível")
    return pool


def _docente(usuario=Depends(get_usuario_atual)):
    if usuario["role"] not in ROLES_DOCENTES:
        raise HTTPException(403, "Área exclusiva de professores, mentores e administração.")
    return usuario


def _area(v) -> int:
    try:
        a = int(v)
    except (TypeError, ValueError):
        a = {x[1]: x[0] for x in AREAS_2F}.get(str(v))
    if a not in NOMES_2F:
        raise HTTPException(404, "Área não encontrada")
    return a


def _j(v, padrao):
    if v is None:
        return padrao
    return json.loads(v) if isinstance(v, str) else v


def _num(v):
    return float(v) if v is not None else None


# ─────────────────────────────── áreas e propostas ───────────────────────────────

@router.get("/areas")
async def areas(usuario=Depends(get_usuario_atual)):
    pool = await _pool()
    cont = {(r["area_id"], r["tipo"]): r["n"] for r in await pool.fetch(
        "SELECT area_id, tipo, COUNT(*) AS n FROM oab_2f_propostas WHERE ativo GROUP BY 1, 2")}
    minhas = {(r["area_id"], r["tipo"]): (r["n"], r["media"]) for r in await pool.fetch(
        """SELECT p.area_id, p.tipo, COUNT(*) AS n, AVG(COALESCE(r.nota_final, r.nota_ia) / p.valor * 10) AS media
           FROM oab_2f_respostas r JOIN oab_2f_propostas p ON p.id = r.proposta_id
           WHERE r.usuario_id = $1 AND r.status IN ('corrigida_ia','revisada') GROUP BY 1, 2""", usuario["id"])}
    out = []
    for i, slug, nome in AREAS_2F:
        mp, mq = minhas.get((i, "peca"), (0, None)), minhas.get((i, "discursiva"), (0, None))
        out.append({"id": i, "slug": slug, "nome": nome,
                    "pecas": cont.get((i, "peca"), 0), "discursivas": cont.get((i, "discursiva"), 0),
                    "minhas_pecas": mp[0], "media_pecas": round(float(mp[1]), 1) if mp[1] is not None else None,
                    "minhas_discursivas": mq[0],
                    "media_discursivas": round(float(mq[1]), 1) if mq[1] is not None else None})
    return {"areas": out, "prova": SEGUNDA_FASE}


@router.get("/propostas")
async def propostas(area: str, tipo: Optional[str] = None, usuario=Depends(get_usuario_atual)):
    pool = await _pool()
    a = _area(area)
    args: list[Any] = [usuario["id"], a]
    filtro = ""
    if tipo in ("peca", "discursiva"):
        args.append(tipo)
        filtro = "AND p.tipo = $3"
    rows = await pool.fetch(
        f"""SELECT p.id, p.tipo, p.titulo, p.fonte, p.exame, p.exame_numero, p.numero_questao, p.valor, p.peca_esperada,
                   r.id AS resp_id, r.status AS resp_status, COALESCE(r.nota_final, r.nota_ia) AS nota
            FROM oab_2f_propostas p
            LEFT JOIN LATERAL (SELECT * FROM oab_2f_respostas x WHERE x.proposta_id = p.id AND x.usuario_id = $1
                               AND x.simulado_id IS NULL ORDER BY x.atualizado_em DESC LIMIT 1) r ON TRUE
            WHERE p.area_id = $2 AND p.ativo {filtro}
            ORDER BY p.exame_numero DESC NULLS LAST, p.numero_questao, p.tipo DESC, p.created_at""", *args)
    return {"area": NOMES_2F[a], "propostas": [{
        "id": str(r["id"]), "tipo": r["tipo"], "titulo": r["titulo"], "fonte": r["fonte"], "exame": r["exame"],
        "exame_numero": r["exame_numero"], "numero_questao": r["numero_questao"], "valor": float(r["valor"]),
        "minha_resposta": ({"id": str(r["resp_id"]), "status": r["resp_status"], "nota": _num(r["nota"])}
                           if r["resp_id"] else None),
    } for r in rows]}


async def _proposta(pool, pid: str):
    try:
        p = await pool.fetchrow("SELECT * FROM oab_2f_propostas WHERE id = $1::uuid", pid)
    except Exception:
        p = None
    if not p:
        raise HTTPException(404, "Proposta não encontrada")
    return p


def _proposta_saida(p, com_espelho: bool) -> dict:
    d = {"id": str(p["id"]), "area_id": p["area_id"], "area": NOMES_2F.get(p["area_id"]), "tipo": p["tipo"],
         "titulo": p["titulo"], "enunciado": p["enunciado"], "valor": float(p["valor"]), "fonte": p["fonte"],
         "exame": p["exame"], "fonte_url": p["fonte_url"], "observacao": p["observacao"]}
    if com_espelho:
        d["peca_esperada"] = p["peca_esperada"]
        d["espelho"] = _j(p["espelho"], [])
        d["gabarito_comentado"] = p["gabarito_comentado"]
        d["distribuicao_pontos"] = p["distribuicao_pontos"]
    return d


@router.get("/propostas/{pid}")
async def proposta(pid: str, usuario=Depends(get_usuario_atual)):
    pool = await _pool()
    p = await _proposta(pool, pid)
    enviou = await pool.fetchval(
        """SELECT 1 FROM oab_2f_respostas WHERE proposta_id=$1 AND usuario_id=$2
           AND status NOT IN ('rascunho') LIMIT 1""", p["id"], usuario["id"])
    return _proposta_saida(p, bool(enviou) or usuario["role"] in ROLES_DOCENTES)


class NovaReq(BaseModel):
    area: int
    tipo: str = Field(..., pattern="^(peca|discursiva)$")


@router.post("/propostas/nova")
async def nova(req: NovaReq, usuario=Depends(get_usuario_atual)):
    """Uma proposta que o aluno ainda não fez; se não houver, pede à IA."""
    pool = await _pool()
    a = _area(req.area)
    sql = """SELECT p.id FROM oab_2f_propostas p WHERE p.area_id=$1 AND p.tipo=$2 AND p.ativo
             AND NOT EXISTS (SELECT 1 FROM oab_2f_respostas r WHERE r.proposta_id=p.id AND r.usuario_id=$3)
             ORDER BY random() LIMIT 1"""
    pid = await pool.fetchval(sql, a, req.tipo, usuario["id"])
    if not pid:
        if await gerar_propostas(pool, a, req.tipo, 1):
            pid = await pool.fetchval(sql, a, req.tipo, usuario["id"])
    if not pid:
        raise HTTPException(404, "Você já fez todas as propostas desta área e a IA não respondeu agora. Tente em instantes.")
    return {"id": str(pid)}


# ─────────────────────────────── respostas ───────────────────────────────

class AbrirReq(BaseModel):
    proposta_id: str


@router.post("/respostas")
async def abrir(req: AbrirReq, usuario=Depends(get_usuario_atual)):
    pool = await _pool()
    p = await _proposta(pool, req.proposta_id)
    rid = await pool.fetchval(
        """SELECT id FROM oab_2f_respostas WHERE proposta_id=$1 AND usuario_id=$2 AND simulado_id IS NULL
           AND status='rascunho' ORDER BY atualizado_em DESC LIMIT 1""", p["id"], usuario["id"])
    if not rid:
        rid = await pool.fetchval(
            "INSERT INTO oab_2f_respostas (usuario_id, proposta_id) VALUES ($1,$2) RETURNING id",
            usuario["id"], p["id"])
    return {"id": str(rid)}


async def _resposta(pool, rid: str, usuario, para_editar=False):
    try:
        r = await pool.fetchrow("SELECT * FROM oab_2f_respostas WHERE id=$1::uuid", rid)
    except Exception:
        r = None
    if not r:
        raise HTTPException(404, "Resposta não encontrada")
    dono = str(r["usuario_id"]) == str(usuario["id"])
    if not dono:
        if para_editar or not await pode_ver_aluno(pool, usuario, r["usuario_id"]):
            raise HTTPException(404, "Resposta não encontrada")
    return r


async def _saida_resposta(pool, r, usuario) -> dict:
    p = await pool.fetchrow("SELECT * FROM oab_2f_propostas WHERE id=$1", r["proposta_id"])
    enviada = r["status"] != "rascunho"
    aluno = await pool.fetchval("SELECT nome FROM usuarios WHERE id=$1", r["usuario_id"])
    revisor = await pool.fetchval("SELECT nome FROM usuarios WHERE id=$1", r["revisado_por"]) if r["revisado_por"] else None
    prazo = None
    if r["simulado_id"]:
        s = await pool.fetchrow("SELECT iniciado_em, minutos FROM oab_2f_simulados WHERE id=$1", r["simulado_id"])
        if s:
            prazo = (s["iniciado_em"] + timedelta(minutes=s["minutos"])).isoformat()
    return {
        "id": str(r["id"]), "status": r["status"], "texto": r["texto"], "aluno": aluno,
        "simulado_id": str(r["simulado_id"]) if r["simulado_id"] else None, "ordem": r["ordem"],
        "iniciada_em": r["iniciada_em"].isoformat(), "enviada_em": r["enviada_em"].isoformat() if r["enviada_em"] else None,
        "nota_ia": _num(r["nota_ia"]), "correcao_ia": _j(r["correcao_ia"], None),
        "nota_final": _num(r["nota_final"]), "comentario_mentor": r["comentario_mentor"],
        "revisado_por": revisor, "revisado_em": r["revisado_em"].isoformat() if r["revisado_em"] else None,
        "prazo": prazo, "agora": datetime.now(timezone.utc).isoformat(),
        "proposta": _proposta_saida(p, enviada or usuario["role"] in ROLES_DOCENTES),
        "pode_editar": r["status"] == "rascunho" and str(r["usuario_id"]) == str(usuario["id"]),
    }


@router.get("/respostas/minhas")
async def minhas(usuario=Depends(get_usuario_atual)):
    pool = await _pool()
    rows = await pool.fetch(
        """SELECT r.id, r.status, r.atualizado_em, r.simulado_id, COALESCE(r.nota_final, r.nota_ia) AS nota,
                  p.titulo, p.tipo, p.valor, p.area_id
           FROM oab_2f_respostas r JOIN oab_2f_propostas p ON p.id = r.proposta_id
           WHERE r.usuario_id=$1 ORDER BY r.atualizado_em DESC LIMIT 100""", usuario["id"])
    return {"respostas": [{"id": str(r["id"]), "status": r["status"], "titulo": r["titulo"], "tipo": r["tipo"],
                           "area": NOMES_2F.get(r["area_id"]), "valor": float(r["valor"]), "nota": _num(r["nota"]),
                           "no_simulado": bool(r["simulado_id"]), "data": r["atualizado_em"].isoformat()} for r in rows]}


@router.get("/respostas/{rid}")
async def ver(rid: str, usuario=Depends(get_usuario_atual)):
    pool = await _pool()
    r = await _resposta(pool, rid, usuario)
    if r["simulado_id"]:
        await _expirar_simulado(pool, r["simulado_id"])
        r = await _resposta(pool, rid, usuario)
    return await _saida_resposta(pool, r, usuario)


class TextoReq(BaseModel):
    texto: str = Field(..., max_length=60000)


@router.patch("/respostas/{rid}")
async def salvar(rid: str, req: TextoReq, usuario=Depends(get_usuario_atual)):
    pool = await _pool()
    r = await _resposta(pool, rid, usuario, para_editar=True)
    if r["simulado_id"]:
        await _expirar_simulado(pool, r["simulado_id"])
        r = await _resposta(pool, rid, usuario, para_editar=True)
    if r["status"] != "rascunho":
        raise HTTPException(409, "Esta resposta já foi enviada e não pode mais ser alterada.")
    await pool.execute("UPDATE oab_2f_respostas SET texto=$2, atualizado_em=NOW() WHERE id=$1", r["id"], req.texto)
    return {"ok": True, "salvo_em": datetime.now(timezone.utc).isoformat()}


def _disparar_correcao(pool, rid) -> None:
    chave = str(rid)
    t = _CORRECOES.get(chave)
    if t and not t.done():
        return
    _CORRECOES[chave] = asyncio.create_task(_corrigir(pool, rid))


async def _corrigir(pool, rid) -> None:
    try:
        r = await pool.fetchrow("SELECT * FROM oab_2f_respostas WHERE id=$1", rid)
        p = await pool.fetchrow("SELECT * FROM oab_2f_propostas WHERE id=$1", r["proposta_id"])
        if len((r["texto"] or "").strip()) < 20:
            correcao = {"itens": [{"item": it["item"], "pontos_max": it["pontos"], "pontos": 0, "comentario": "Sem resposta."}
                                  for it in _j(p["espelho"], [])],
                        "nota": 0.0, "peca_adequada": False, "comentario_geral": "Resposta em branco.",
                        "pontos_fortes": [], "melhorar": [], "fonte": "sistema"}
        else:
            correcao = await corrigir_resposta(dict(p), r["texto"])
        if not correcao:
            await pool.execute("UPDATE oab_2f_respostas SET status='erro_correcao', atualizado_em=NOW() WHERE id=$1", rid)
            return
        await pool.execute(
            """UPDATE oab_2f_respostas SET status='corrigida_ia', nota_ia=$2, correcao_ia=$3::jsonb, atualizado_em=NOW()
               WHERE id=$1 AND status IN ('enviada','erro_correcao')""",
            rid, correcao["nota"], json.dumps(correcao, ensure_ascii=False))
        await registrar_atividade(
            pool, r["usuario_id"], "segunda_fase", area_id=p["area_id"], topico=p["tipo"],
            titulo=f"{'Peça' if p['tipo'] == 'peca' else 'Discursiva'}: {p['titulo']} — {correcao['nota']:.2f}/{float(p['valor']):.2f}",
            detalhe={"resposta_id": str(rid), "nota": correcao["nota"], "valor": float(p["valor"])})
        if r["simulado_id"]:
            await _fechar_nota_simulado(pool, r["simulado_id"])
    except Exception:
        logger.exception("Falha na correção da resposta %s", rid)
        try:
            await pool.execute("UPDATE oab_2f_respostas SET status='erro_correcao', atualizado_em=NOW() WHERE id=$1", rid)
        except Exception:
            pass
    finally:
        _CORRECOES.pop(str(rid), None)


@router.post("/respostas/{rid}/enviar")
async def enviar(rid: str, usuario=Depends(get_usuario_atual)):
    pool = await _pool()
    r = await _resposta(pool, rid, usuario, para_editar=True)
    if r["simulado_id"]:
        raise HTTPException(400, "No simulado, as respostas são entregues juntas no botão Entregar prova.")
    if r["status"] != "rascunho":
        return await _saida_resposta(pool, r, usuario)
    if len((r["texto"] or "").strip()) < 20:
        raise HTTPException(400, "Escreva sua resposta antes de enviar.")
    await pool.execute("UPDATE oab_2f_respostas SET status='enviada', enviada_em=NOW(), atualizado_em=NOW() WHERE id=$1",
                       r["id"])
    _disparar_correcao(pool, r["id"])
    return await _saida_resposta(pool, await _resposta(pool, rid, usuario), usuario)


@router.post("/respostas/{rid}/recorrigir")
async def recorrigir(rid: str, usuario=Depends(get_usuario_atual)):
    pool = await _pool()
    r = await _resposta(pool, rid, usuario)
    if r["status"] not in ("erro_correcao", "enviada"):
        raise HTTPException(409, "Esta resposta já foi corrigida.")
    await pool.execute("UPDATE oab_2f_respostas SET status='enviada', atualizado_em=NOW() WHERE id=$1", r["id"])
    _disparar_correcao(pool, r["id"])
    return {"ok": True}


def retomar_correcoes_pendentes(pool) -> None:
    """Na inicialização: correções que ficaram pela metade quando o servidor reiniciou."""
    async def _run():
        try:
            for row in await pool.fetch("SELECT id FROM oab_2f_respostas WHERE status='enviada' LIMIT 200"):
                _disparar_correcao(pool, row["id"])
                await asyncio.sleep(2)
        except Exception as exc:
            logger.warning("Não foi possível retomar correções: %s", exc)
    asyncio.create_task(_run())


# ─────────────────────────────── revisão do mentor ───────────────────────────────

@router.get("/revisao")
async def fila(status: str = "corrigida_ia", usuario=Depends(_docente)):
    pool = await _pool()
    if status not in ("corrigida_ia", "revisada", "enviada", "erro_correcao"):
        status = "corrigida_ia"
    args: list[Any] = [status]
    filtro = ""
    if usuario["role"] != "admin":
        args.append(usuario["id"])
        filtro = """AND r.usuario_id IN (SELECT a.usuario_id FROM turma_membros a JOIN turma_membros d
                    ON d.turma_id = a.turma_id WHERE a.papel='aluno' AND d.papel='docente' AND d.usuario_id=$2)"""
    rows = await pool.fetch(
        f"""SELECT r.id, r.status, r.nota_ia, r.nota_final, r.enviada_em, u.nome AS aluno, p.titulo, p.tipo, p.valor, p.area_id
            FROM oab_2f_respostas r JOIN usuarios u ON u.id = r.usuario_id JOIN oab_2f_propostas p ON p.id = r.proposta_id
            WHERE r.status = $1 {filtro} ORDER BY r.enviada_em NULLS LAST LIMIT 200""", *args)
    return {"respostas": [{"id": str(r["id"]), "status": r["status"], "aluno": r["aluno"], "titulo": r["titulo"],
                           "tipo": r["tipo"], "area": NOMES_2F.get(r["area_id"]), "valor": float(r["valor"]),
                           "nota_ia": _num(r["nota_ia"]), "nota_final": _num(r["nota_final"]),
                           "enviada_em": r["enviada_em"].isoformat() if r["enviada_em"] else None} for r in rows]}


class RevisarReq(BaseModel):
    nota_final: float = Field(..., ge=0, le=5)
    comentario: Optional[str] = Field(default=None, max_length=8000)


@router.post("/respostas/{rid}/revisar")
async def revisar(rid: str, req: RevisarReq, usuario=Depends(_docente)):
    pool = await _pool()
    r = await _resposta(pool, rid, usuario)
    if r["status"] not in ("corrigida_ia", "revisada", "erro_correcao", "enviada"):
        raise HTTPException(409, "A resposta ainda não foi enviada pelo aluno.")
    valor = float(await pool.fetchval("SELECT valor FROM oab_2f_propostas WHERE id=$1", r["proposta_id"]))
    if req.nota_final > valor:
        raise HTTPException(400, f"A nota máxima desta proposta é {valor:.2f}.")
    await pool.execute(
        """UPDATE oab_2f_respostas SET status='revisada', nota_final=$2, comentario_mentor=$3, revisado_por=$4,
                  revisado_em=NOW(), atualizado_em=NOW() WHERE id=$1""",
        r["id"], round(req.nota_final, 2), (req.comentario or "").strip() or None, usuario["id"])
    await registrar_atividade(pool, usuario["id"], "correcao_mentor", titulo=f"Revisou resposta da 2ª fase",
                              detalhe={"resposta_id": str(r["id"]), "aluno_id": str(r["usuario_id"]),
                                       "nota": round(req.nota_final, 2)})
    if r["simulado_id"]:
        await _fechar_nota_simulado(pool, r["simulado_id"])
    return await _saida_resposta(pool, await _resposta(pool, rid, usuario), usuario)


# ─────────────────────────────── simulado ───────────────────────────────

class SimReq(BaseModel):
    area: int
    exame_numero: Optional[int] = Field(default=None, ge=1, le=99)  # prova oficial da FGV daquele exame


async def _sim_saida(pool, s) -> dict:
    rows = await pool.fetch(
        """SELECT r.id, r.ordem, r.status, r.nota_ia, r.nota_final, length(r.texto) AS tamanho,
                  p.titulo, p.tipo, p.valor
           FROM oab_2f_respostas r JOIN oab_2f_propostas p ON p.id = r.proposta_id
           WHERE r.simulado_id=$1 ORDER BY r.ordem""", s["id"])
    prazo = s["iniciado_em"] + timedelta(minutes=s["minutos"])
    return {"id": str(s["id"]), "area": NOMES_2F.get(s["area_id"]), "area_id": s["area_id"], "status": s["status"],
            "minutos": s["minutos"], "prazo": prazo.isoformat(), "agora": datetime.now(timezone.utc).isoformat(),
            "nota_final": _num(s["nota_final"]), "aprovado": s["aprovado"], "nota_minima": SEGUNDA_FASE["nota_minima"],
            "partes": [{"resposta_id": str(r["id"]), "ordem": r["ordem"], "titulo": r["titulo"], "tipo": r["tipo"],
                        "valor": float(r["valor"]), "status": r["status"], "caracteres": r["tamanho"] or 0,
                        "nota": _num(r["nota_final"] if r["nota_final"] is not None else r["nota_ia"])} for r in rows]}


async def _carregar_sim(pool, sid: str, usuario):
    try:
        s = await pool.fetchrow("SELECT * FROM oab_2f_simulados WHERE id=$1::uuid", sid)
    except Exception:
        s = None
    if not s or (str(s["usuario_id"]) != str(usuario["id"]) and not await pode_ver_aluno(pool, usuario, s["usuario_id"])):
        raise HTTPException(404, "Simulado não encontrado")
    return s


async def _entregar_sim(pool, sid) -> None:
    async with pool.acquire() as con:
        async with con.transaction():
            st = await con.fetchval("SELECT status FROM oab_2f_simulados WHERE id=$1 FOR UPDATE", sid)
            if st != "em_andamento":
                return
            await con.execute("UPDATE oab_2f_simulados SET status='entregue', entregue_em=NOW() WHERE id=$1", sid)
            await con.execute(
                """UPDATE oab_2f_respostas SET status='enviada', enviada_em=NOW(), atualizado_em=NOW()
                   WHERE simulado_id=$1 AND status='rascunho'""", sid)
    for row in await pool.fetch("SELECT id FROM oab_2f_respostas WHERE simulado_id=$1 AND status='enviada'", sid):
        _disparar_correcao(pool, row["id"])


async def _expirar_simulado(pool, sid) -> None:
    s = await pool.fetchrow("SELECT * FROM oab_2f_simulados WHERE id=$1", sid)
    if s and s["status"] == "em_andamento" and \
            datetime.now(timezone.utc) > s["iniciado_em"] + timedelta(minutes=s["minutos"]) + TOLERANCIA:
        await _entregar_sim(pool, sid)


async def _fechar_nota_simulado(pool, sid) -> None:
    """Quando todas as partes têm nota: soma (peça 5,0 + 4 × 1,25) e aprovação com 6,0."""
    rows = await pool.fetch("SELECT status, nota_ia, nota_final FROM oab_2f_respostas WHERE simulado_id=$1", sid)
    if not rows or any(r["status"] not in ("corrigida_ia", "revisada") for r in rows):
        return
    total = round(sum(float(r["nota_final"] if r["nota_final"] is not None else r["nota_ia"] or 0) for r in rows), 2)
    aprovado = total >= SEGUNDA_FASE["nota_minima"]
    antes = await pool.fetchrow("SELECT usuario_id, area_id, status FROM oab_2f_simulados WHERE id=$1", sid)
    await pool.execute("UPDATE oab_2f_simulados SET status='corrigido', nota_final=$2, aprovado=$3 WHERE id=$1",
                       sid, total, aprovado)
    if antes and antes["status"] != "corrigido":
        await registrar_atividade(pool, antes["usuario_id"], "simulado_2fase", titulo=
                                  f"Simulado 2ª fase ({NOMES_2F.get(antes['area_id'])}): {total:.2f}",
                                  detalhe={"simulado_id": str(sid), "nota": total, "aprovado": aprovado})


@router.post("/simulados")
async def criar_sim(req: SimReq, usuario=Depends(get_usuario_atual)):
    pool = await _pool()
    a = _area(req.area)
    aberto = await pool.fetchval(
        "SELECT id FROM oab_2f_simulados WHERE usuario_id=$1 AND status='em_andamento' LIMIT 1", usuario["id"])
    if aberto:
        s = await pool.fetchrow("SELECT * FROM oab_2f_simulados WHERE id=$1", aberto)
        await _expirar_simulado(pool, aberto)
        s = await pool.fetchrow("SELECT * FROM oab_2f_simulados WHERE id=$1", aberto)
        if s["status"] == "em_andamento":
            raise HTTPException(409, "Você já tem um simulado da 2ª fase em andamento.")

    async def escolher(tipo: str, n: int) -> list:
        sql = """SELECT p.id FROM oab_2f_propostas p WHERE p.area_id=$1 AND p.tipo=$2 AND p.ativo
                 ORDER BY (EXISTS (SELECT 1 FROM oab_2f_respostas r WHERE r.proposta_id=p.id AND r.usuario_id=$3)),
                          random() LIMIT $4"""
        ids = [r["id"] for r in await pool.fetch(sql, a, tipo, usuario["id"], n)]
        if len(ids) < n:
            await gerar_propostas(pool, a, tipo, n - len(ids))
            ids = [r["id"] for r in await pool.fetch(sql, a, tipo, usuario["id"], n)]
        return ids

    if req.exame_numero:
        oficiais = await pool.fetch(
            """SELECT id, tipo FROM oab_2f_propostas WHERE area_id=$1 AND exame_numero=$2 AND fonte='fgv' AND ativo
               ORDER BY numero_questao""", a, req.exame_numero)
        peca = [r["id"] for r in oficiais if r["tipo"] == "peca"][:1]
        quests = [r["id"] for r in oficiais if r["tipo"] == "discursiva"][:4]
        if len(peca) < 1 or len(quests) < 4:
            raise HTTPException(404, "Esta prova oficial não está completa no acervo para esta área.")
    else:
        peca = await escolher("peca", 1)
        quests = await escolher("discursiva", 4)
    if len(peca) < 1 or len(quests) < 4:
        raise HTTPException(503, "Ainda não há propostas suficientes desta área e a IA não respondeu. Tente em instantes.")
    async with pool.acquire() as con:
        async with con.transaction():
            sid = await con.fetchval(
                "INSERT INTO oab_2f_simulados (usuario_id, area_id, minutos) VALUES ($1,$2,$3) RETURNING id",
                usuario["id"], a, SEGUNDA_FASE["minutos"])
            await con.executemany(
                "INSERT INTO oab_2f_respostas (usuario_id, proposta_id, simulado_id, ordem) VALUES ($1,$2,$3,$4)",
                [(usuario["id"], pid, sid, i) for i, pid in enumerate(peca + quests)])
    return await _sim_saida(pool, await pool.fetchrow("SELECT * FROM oab_2f_simulados WHERE id=$1", sid))


@router.get("/simulados/atual")
async def sim_atual(usuario=Depends(get_usuario_atual)):
    pool = await _pool()
    sid = await pool.fetchval(
        "SELECT id FROM oab_2f_simulados WHERE usuario_id=$1 AND status='em_andamento' ORDER BY created_at DESC LIMIT 1",
        usuario["id"])
    if not sid:
        return {"simulado": None}
    await _expirar_simulado(pool, sid)
    return {"simulado": await _sim_saida(pool, await pool.fetchrow("SELECT * FROM oab_2f_simulados WHERE id=$1", sid))}


@router.get("/simulados/{sid}")
async def sim_ver(sid: str, usuario=Depends(get_usuario_atual)):
    pool = await _pool()
    s = await _carregar_sim(pool, sid, usuario)
    await _expirar_simulado(pool, s["id"])
    return await _sim_saida(pool, await pool.fetchrow("SELECT * FROM oab_2f_simulados WHERE id=$1", s["id"]))


@router.post("/simulados/{sid}/entregar")
async def sim_entregar(sid: str, usuario=Depends(get_usuario_atual)):
    pool = await _pool()
    s = await _carregar_sim(pool, sid, usuario)
    if str(s["usuario_id"]) != str(usuario["id"]):
        raise HTTPException(403, "Só o próprio aluno entrega o simulado.")
    await _entregar_sim(pool, s["id"])
    return await _sim_saida(pool, await pool.fetchrow("SELECT * FROM oab_2f_simulados WHERE id=$1", s["id"]))


@router.post("/simulados/{sid}/abandonar")
async def sim_abandonar(sid: str, usuario=Depends(get_usuario_atual)):
    pool = await _pool()
    s = await _carregar_sim(pool, sid, usuario)
    if str(s["usuario_id"]) == str(usuario["id"]) and s["status"] == "em_andamento":
        await pool.execute("DELETE FROM oab_2f_simulados WHERE id=$1", s["id"])
    return {"ok": True}


# ─────────────────────────────── banco de propostas (docentes) ───────────────────────────────

class PropostaReq(BaseModel):
    area: int
    tipo: str = Field(..., pattern="^(peca|discursiva)$")
    titulo: str = Field(..., min_length=3, max_length=200)
    enunciado: str = Field(..., min_length=80, max_length=20000)
    peca_esperada: Optional[str] = None
    espelho: list[dict]
    fonte: str = Field(default="professor", pattern="^(fgv|professor|inedita)$")
    exame: Optional[str] = None


@router.post("/propostas")
async def criar_proposta(req: PropostaReq, usuario=Depends(_docente)):
    pool = await _pool()
    dados = req.model_dump()
    dados["area_id"] = _area(req.area)
    pid = await salvar_proposta(pool, dados, fonte=req.fonte, autor=usuario["id"])
    if not pid:
        raise HTTPException(400, "Proposta inválida ou repetida. Confira o enunciado e os itens do espelho com a pontuação.")
    return {"id": pid}


class GerarPropReq(BaseModel):
    area: int
    tipo: str = Field(..., pattern="^(peca|discursiva)$")
    quantidade: int = Field(default=1, ge=1, le=4)


@router.post("/propostas/gerar")
async def gerar_prop(req: GerarPropReq, usuario=Depends(_docente)):
    pool = await _pool()
    n = await gerar_propostas(pool, _area(req.area), req.tipo, req.quantidade)
    if not n:
        raise HTTPException(503, "A IA não conseguiu gerar agora. Tente de novo em instantes.")
    return {"geradas": n}


class AtivoReq(BaseModel):
    ativo: bool


@router.patch("/propostas/{pid}")
async def ativar(pid: str, req: AtivoReq, usuario=Depends(_docente)):
    pool = await _pool()
    p = await _proposta(pool, pid)
    await pool.execute("UPDATE oab_2f_propostas SET ativo=$2 WHERE id=$1", p["id"], req.ativo)
    return {"ok": True}


# ─────────────────────────────── provas oficiais (FGV) ───────────────────────────────

ACERVO_2F = Path(__file__).resolve().parent.parent / "seeds" / "fgv_2fase"


@router.get("/exames-oficiais")
async def exames_oficiais(area: str, usuario=Depends(get_usuario_atual)):
    """Provas oficiais completas (1 peça + 4 questões) da área, da mais recente à mais antiga."""
    pool = await _pool()
    rows = await pool.fetch(
        """SELECT exame_numero, MIN(exame) AS exame, COUNT(*) FILTER (WHERE tipo='peca') AS pecas,
                  COUNT(*) FILTER (WHERE tipo='discursiva') AS questoes
           FROM oab_2f_propostas WHERE area_id=$1 AND fonte='fgv' AND ativo AND exame_numero IS NOT NULL
           GROUP BY exame_numero ORDER BY exame_numero DESC""", _area(area))
    return {"exames": [{"numero": r["exame_numero"], "exame": r["exame"],
                        "completo": r["pecas"] >= 1 and r["questoes"] >= 4} for r in rows]}


@router.post("/propostas/importar-oficial/acervo/{numero}")
async def importar_oficial(numero: int, usuario=Depends(get_usuario_atual)):
    """Importa os padrões de resposta oficiais (FGV) de um exame, já lidos dos PDFs e guardados no repositório."""
    if usuario["role"] != "admin":
        raise HTTPException(403, "Só a administração importa provas oficiais.")
    arq = ACERVO_2F / f"{numero:02d}.json"
    if not 1 <= numero <= 99 or not arq.exists():
        raise HTTPException(404, "Exame não encontrado no acervo.")
    dados = json.loads(arq.read_text(encoding="utf-8"))
    slugs = {x[1]: x[0] for x in AREAS_2F}
    pool = await _pool()
    total = 0
    async with pool.acquire() as con:
        async with con.transaction():
            for slug, ar in dados["areas"].items():
                area_id = slugs[slug]
                for p in ar["propostas"]:
                    valor = SEGUNDA_FASE["valor_peca"] if p["tipo"] == "peca" else SEGUNDA_FASE["valor_questao"]
                    if abs(sum(i["pontos"] for i in p["espelho"]) - valor) > 0.051:
                        raise HTTPException(400, f"Espelho fora do valor oficial: {p['titulo']} ({slug})")
                    chave = hash_texto(f"fgv2f {numero} {slug} {p['numero_questao']}")
                    await con.execute(
                        """INSERT INTO oab_2f_propostas (area_id, tipo, titulo, enunciado, peca_esperada, espelho, valor,
                               fonte, exame, exame_numero, numero_questao, gabarito_comentado, distribuicao_pontos,
                               fonte_url, observacao, criada_por, hash_titulo)
                           VALUES ($1,$2,$3,$4,$5,$6::jsonb,$7,'fgv',$8,$9,$10,$11,$12,$13,$14,$15,$16)
                           ON CONFLICT (hash_titulo) DO UPDATE SET titulo=EXCLUDED.titulo, enunciado=EXCLUDED.enunciado,
                               peca_esperada=EXCLUDED.peca_esperada, espelho=EXCLUDED.espelho,
                               gabarito_comentado=EXCLUDED.gabarito_comentado,
                               distribuicao_pontos=EXCLUDED.distribuicao_pontos, fonte_url=EXCLUDED.fonte_url,
                               observacao=EXCLUDED.observacao, ativo=TRUE""",
                        area_id, p["tipo"], p["titulo"], p["enunciado"], p.get("peca_esperada"),
                        json.dumps(p["espelho"], ensure_ascii=False), valor, dados["exame"], numero,
                        p["numero_questao"], p["gabarito_comentado"], p["distribuicao_pontos"], ar["fonte"],
                        ar.get("observacao"), usuario["id"], chave)
                    total += 1
    return {"exame": dados["exame"], "importadas": total}
