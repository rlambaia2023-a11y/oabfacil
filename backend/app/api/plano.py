"""
OAB Fácil — plano de estudos semanal e caderno de erros. Prefixo /api/oab

GET   /plano                      plano (OAB 49), semana atual e o que o aluno já concluiu
POST  /plano/ativar               adota o plano: data da prova passa a ser a do plano
POST  /plano/tarefa               marca/desmarca uma tarefa {tarefa_id, concluida}
GET   /plano/turma                progresso dos alunos das minhas turmas (mentor/professor/admin)

GET   /caderno                    caderno de erros: o que revisar hoje e o que vem depois
POST  /caderno/{questao_id}       {revisei?: bool, anotacao?: str}
"""
import json
from datetime import date, datetime, timedelta, timezone
from functools import lru_cache
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from app.api.auth import get_usuario_atual
from app.services.db import get_pool
from app.services.historico import ROLES_DOCENTES
from app.services.oab import DATA_DIR, NOMES, comentarios_de

router = APIRouter()
PLANO_PADRAO = "oab49"
INTERVALOS = (1, 3, 7)          # dias depois do erro
BR = timezone(timedelta(hours=-3))


@lru_cache(maxsize=4)
def carregar_plano(slug: str) -> dict:
    caminho = DATA_DIR / "planos" / f"{slug}.json"
    if not caminho.exists():
        raise HTTPException(404, "Plano não encontrado")
    return json.loads(caminho.read_text(encoding="utf-8"))


async def _pool():
    pool = await get_pool()
    if not pool:
        raise HTTPException(503, "Banco indisponível")
    return pool


def _hoje() -> date:
    return datetime.now(BR).date()


def _semana_atual(plano: dict, hoje: date) -> int:
    for s in plano["semanas"]:
        if date.fromisoformat(s["inicio"]) <= hoje <= date.fromisoformat(s["fim"]):
            return s["semana"]
    return 0 if hoje < date.fromisoformat(plano["semanas"][0]["inicio"]) else len(plano["semanas"]) + 1


def _progresso(plano: dict, feitas: set, ate_semana: int) -> dict:
    total = sum(len(s["tarefas"]) for s in plano["semanas"])
    devidas = [t["id"] for s in plano["semanas"] if s["semana"] < ate_semana for t in s["tarefas"]]
    atrasadas = [t for t in devidas if t not in feitas]
    return {"total": total, "concluidas": len(feitas), "percentual": round(len(feitas) * 100 / total) if total else 0,
            "atrasadas": len(atrasadas)}


@router.get("/plano")
async def ver_plano(usuario=Depends(get_usuario_atual)):
    pool = await _pool()
    plano = carregar_plano(PLANO_PADRAO)
    feitas = {r["tarefa_id"] for r in await pool.fetch(
        "SELECT tarefa_id FROM oab_plano_tarefas WHERE usuario_id=$1 AND plano=$2", usuario["id"], plano["slug"])}
    pref = await pool.fetchval("SELECT preferencias FROM banco_aluno WHERE usuario_id=$1", usuario["id"])
    pref = json.loads(pref) if isinstance(pref, str) else (pref or {})
    hoje = _hoje()
    atual = _semana_atual(plano, hoje)
    semanas = []
    for s in plano["semanas"]:
        tarefas = [{**t, "disciplina_nome": NOMES.get(_disc_id(t.get("disciplina"))), "concluida": t["id"] in feitas}
                   for t in s["tarefas"]]
        semanas.append({**s, "tarefas": tarefas, "concluidas": sum(1 for t in tarefas if t["concluida"]),
                        "situacao": "atual" if s["semana"] == atual else "passada" if s["semana"] < atual else "futura"})
    return {
        **{k: plano[k] for k in ("slug", "titulo", "data_prova", "data_2fase", "meta", "ritmo", "regras", "fonte")},
        "hoje": hoje.isoformat(), "semana_atual": atual,
        "dias_ate_prova": (date.fromisoformat(plano["data_prova"]) - hoje).days,
        "ativo": pref.get("plano") == plano["slug"],
        "progresso": _progresso(plano, feitas, atual), "semanas": semanas,
    }


def _disc_id(slug: Optional[str]) -> Optional[int]:
    from app.services.oab import POR_SLUG
    return POR_SLUG.get(slug) if slug else None


@router.post("/plano/ativar")
async def ativar(usuario=Depends(get_usuario_atual)):
    pool = await _pool()
    plano = carregar_plano(PLANO_PADRAO)
    await pool.execute(
        """INSERT INTO banco_aluno (usuario_id, preferencias) VALUES ($1, $2::jsonb)
           ON CONFLICT (usuario_id) DO UPDATE
             SET preferencias = COALESCE(banco_aluno.preferencias, '{}'::jsonb) || $2::jsonb, updated_at = NOW()""",
        usuario["id"], json.dumps({"plano": plano["slug"], "data_prova": plano["data_prova"]}))
    return {"ok": True}


class TarefaReq(BaseModel):
    tarefa_id: str = Field(..., max_length=20)
    concluida: bool


@router.post("/plano/tarefa")
async def marcar(req: TarefaReq, usuario=Depends(get_usuario_atual)):
    pool = await _pool()
    plano = carregar_plano(PLANO_PADRAO)
    if not any(t["id"] == req.tarefa_id for s in plano["semanas"] for t in s["tarefas"]):
        raise HTTPException(404, "Tarefa não encontrada")
    if req.concluida:
        await pool.execute(
            "INSERT INTO oab_plano_tarefas (usuario_id, plano, tarefa_id) VALUES ($1,$2,$3) ON CONFLICT DO NOTHING",
            usuario["id"], plano["slug"], req.tarefa_id)
    else:
        await pool.execute("DELETE FROM oab_plano_tarefas WHERE usuario_id=$1 AND plano=$2 AND tarefa_id=$3",
                           usuario["id"], plano["slug"], req.tarefa_id)
    return {"ok": True}


@router.get("/plano/turma")
async def turma(usuario=Depends(get_usuario_atual)):
    if usuario["role"] not in ROLES_DOCENTES:
        raise HTTPException(403, "Área de mentores e professores.")
    pool = await _pool()
    plano = carregar_plano(PLANO_PADRAO)
    args, filtro = [], ""
    if usuario["role"] != "admin":
        args.append(usuario["id"])
        filtro = """AND u.id IN (SELECT a.usuario_id FROM turma_membros a JOIN turma_membros d ON d.turma_id = a.turma_id
                    WHERE a.papel='aluno' AND d.papel='docente' AND d.usuario_id=$1)"""
    alunos = await pool.fetch(f"SELECT u.id, u.nome FROM usuarios u WHERE u.role='aluno' AND u.ativo {filtro} ORDER BY u.nome", *args)
    feitas: dict = {}
    for r in await pool.fetch("SELECT usuario_id, tarefa_id FROM oab_plano_tarefas WHERE plano=$1", plano["slug"]):
        feitas.setdefault(str(r["usuario_id"]), set()).add(r["tarefa_id"])
    atual = _semana_atual(plano, _hoje())
    return {"semana_atual": atual, "alunos": [
        {"id": str(a["id"]), "nome": a["nome"], **_progresso(plano, feitas.get(str(a["id"]), set()), atual)} for a in alunos]}


# ─────────────────────────────── caderno de erros ───────────────────────────────

@router.get("/caderno")
async def caderno(usuario=Depends(get_usuario_atual)):
    pool = await _pool()
    # toda questão errada entra no caderno (a primeira vez que o aluno errou)
    await pool.execute(
        """INSERT INTO oab_caderno (usuario_id, questao_id, primeiro_erro)
           SELECT usuario_id, questao_id, MIN(created_at) FROM oab_respostas
           WHERE usuario_id = $1 AND NOT correta AND questao_id IS NOT NULL GROUP BY usuario_id, questao_id
           ON CONFLICT DO NOTHING""", usuario["id"])
    rows = await pool.fetch(
        """SELECT c.*, q.disciplina_id, q.topico, q.enunciado, q.alternativa_a, q.alternativa_b, q.alternativa_c,
                  q.alternativa_d, q.gabarito, q.explicacao, q.fundamento, q.fonte, q.exame, q.comentarios,
                  (SELECT r.resposta FROM oab_respostas r WHERE r.usuario_id = c.usuario_id AND r.questao_id = c.questao_id
                     AND NOT r.correta ORDER BY r.created_at DESC LIMIT 1) AS marcou
           FROM oab_caderno c JOIN oab_questoes q ON q.id = c.questao_id
           WHERE c.usuario_id = $1 ORDER BY c.primeiro_erro""", usuario["id"])
    hoje = _hoje()
    hoje_lista, proximas, concluidas = [], [], 0
    for r in rows:
        if r["revisoes"] >= len(INTERVALOS):
            concluidas += 1
            continue
        quando = r["primeiro_erro"].astimezone(BR).date() + timedelta(days=INTERVALOS[r["revisoes"]])
        item = {"questao_id": str(r["questao_id"]), "disciplina": NOMES.get(r["disciplina_id"]), "topico": r["topico"],
                "enunciado": r["enunciado"], "alternativas": {"A": r["alternativa_a"], "B": r["alternativa_b"],
                "C": r["alternativa_c"], "D": r["alternativa_d"]}, "gabarito": r["gabarito"], "marcou": (r["marcou"] or "").strip() or None,
                "explicacao": r["explicacao"], "fundamento": r["fundamento"], "anotacao": r["anotacao"],
                "fonte": r["fonte"], "exame": r["exame"], "comentarios": comentarios_de(r["comentarios"]),
                "revisoes": r["revisoes"], "proxima": quando.isoformat(), "atrasada": quando < hoje}
        (hoje_lista if quando <= hoje else proximas).append(item)
    proximas.sort(key=lambda x: x["proxima"])
    return {"hoje": hoje_lista, "proximas": proximas[:50], "total_proximas": len(proximas),
            "dominadas": concluidas, "intervalos": list(INTERVALOS)}


class CadernoReq(BaseModel):
    revisei: bool = False
    anotacao: Optional[str] = Field(default=None, max_length=1000)


@router.post("/caderno/{questao_id}")
async def revisar(questao_id: str, req: CadernoReq, usuario=Depends(get_usuario_atual)):
    pool = await _pool()
    try:
        row = await pool.fetchrow("SELECT revisoes FROM oab_caderno WHERE usuario_id=$1 AND questao_id=$2::uuid",
                                  usuario["id"], questao_id)
    except Exception:
        row = None
    if not row:
        raise HTTPException(404, "Questão não está no seu caderno de erros")
    if req.anotacao is not None:
        await pool.execute("UPDATE oab_caderno SET anotacao=$3 WHERE usuario_id=$1 AND questao_id=$2::uuid",
                           usuario["id"], questao_id, req.anotacao.strip() or None)
    if req.revisei:
        await pool.execute(
            """UPDATE oab_caderno SET revisoes = LEAST(revisoes + 1, $3), ultima_revisao = NOW()
               WHERE usuario_id=$1 AND questao_id=$2::uuid""", usuario["id"], questao_id, len(INTERVALOS))
    return {"ok": True}
