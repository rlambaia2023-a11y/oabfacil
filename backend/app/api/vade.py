"""
OAB Fácil — Mapa do Vade (2ª fase). Prefixo /api/oab/vade

GET  /areas                    as 7 áreas com o quanto dá para montar a prova pelo Vade
GET  /{area}                   mapa da área: peças, onde está cada parte na lei, súmulas-chave
GET  /{area}/desafio?n=10      sorteio de itens para achar no Vade contra o relógio
POST /{area}/treino            {itens:[{item_id, segundos, acertou}]} registra uma rodada
GET  /{area}/estatisticas      tempo médio, acerto e itens que mais travam o aluno
"""
import json
import random
from functools import lru_cache

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field

from app.api.auth import get_usuario_atual
from app.services import auditoria as _aud
from app.services.db import get_pool
from app.services.oab import DATA_DIR

router = APIRouter()
CAMPOS = ("etapa", "tema", "onde", "nota")


@lru_cache(maxsize=1)
def carregar_mapa() -> dict:
    bruto = json.loads((DATA_DIR / "mapa_vade.json").read_text(encoding="utf-8"))
    areas = {}
    for a in bruto["areas"]:
        pecas = []
        for p in a["pecas"]:
            itens = [{"id": f"{a['slug']}.{p['id']}.{i}", **dict(zip(CAMPOS, it))}
                     for i, it in enumerate(p["itens"], 1)]
            pecas.append({**p, "itens": itens})
        areas[a["slug"]] = {**a, "pecas": pecas,
                            "sumulas": [{"ref": s[0], "tema": s[1]} for s in a["sumulas"]]}
    return {"atualizado": bruto["atualizado"], "aviso": bruto["aviso"], "areas": areas}


def _area(slug: str) -> dict:
    a = carregar_mapa()["areas"].get(slug)
    if not a:
        raise HTTPException(404, "Área não encontrada")
    return a


def _itens(a: dict) -> dict:
    return {it["id"]: {**it, "peca": p["peca"]} for p in a["pecas"] for it in p["itens"]}


async def _pool():
    pool = await get_pool()
    if not pool:
        raise HTTPException(503, "Banco indisponível")
    return pool


@router.get("/areas")
async def areas(usuario=Depends(get_usuario_atual)):
    m = carregar_mapa()
    ordem = {"alta": 0, "média": 1, "baixa": 2}
    lista = [{"slug": a["slug"], "nome": a["nome"], **a["escolha"],
              "pecas": len(a["pecas"]), "itens": sum(len(p["itens"]) for p in a["pecas"])}
             for a in m["areas"].values()]
    lista.sort(key=lambda x: (ordem.get(x["vade"], 3), x["nome"]))
    return {"atualizado": m["atualizado"], "aviso": m["aviso"], "areas": lista,
            "fonte_aprovacao": "Exame de Ordem em Números (CFOAB/FGV), média histórica de aproveitamento por área na 2ª fase"}


@router.get("/{area}")
async def mapa(area: str, usuario=Depends(get_usuario_atual)):
    a = _area(area)
    return {**a, "aviso": carregar_mapa()["aviso"]}


@router.get("/{area}/desafio")
async def desafio(area: str, n: int = Query(10, ge=1, le=40), peca: str | None = None,
                  usuario=Depends(get_usuario_atual)):
    a = _area(area)
    todos = _itens(a)
    if peca:
        todos = {k: v for k, v in todos.items() if k.split(".")[1] == peca}
        if not todos:
            raise HTTPException(404, "Peça não encontrada")
    pool = await _pool()
    # itens em que o aluno errou ou demorou mais voltam com prioridade
    pesos = {r["item_id"]: float(r["peso"]) for r in await pool.fetch(
        """SELECT item_id, AVG(CASE WHEN acertou THEN segundos ELSE segundos + 120 END) AS peso
           FROM oab_vade_treinos WHERE usuario_id=$1 AND area=$2 GROUP BY item_id""", usuario["id"], area)}
    chaves = list(todos)
    w = [1.0 + min(pesos.get(k, 60.0), 300.0) / 60.0 for k in chaves]
    escolhidos: list[str] = []
    while chaves and len(escolhidos) < n:
        k = random.choices(chaves, weights=w)[0]
        i = chaves.index(k)
        chaves.pop(i); w.pop(i)
        escolhidos.append(k)
    return {"area": area, "itens": [
        {"id": k, "peca": todos[k]["peca"], "etapa": todos[k]["etapa"], "tema": todos[k]["tema"],
         "onde": todos[k]["onde"], "nota": todos[k]["nota"]} for k in escolhidos]}


class ItemTreino(BaseModel):
    item_id: str = Field(..., max_length=80)
    segundos: float = Field(..., ge=0, le=3600)
    acertou: bool


class TreinoReq(BaseModel):
    itens: list[ItemTreino] = Field(..., min_length=1, max_length=40)


@router.post("/{area}/treino")
async def treino(area: str, req: TreinoReq, usuario=Depends(get_usuario_atual)):
    validos = _itens(_area(area))
    linhas = [(usuario["id"], area, i.item_id, round(i.segundos, 1), i.acertou)
              for i in req.itens if i.item_id in validos]
    if not linhas:
        raise HTTPException(400, "Nenhum item válido")
    pool = await _pool()
    await pool.executemany(
        "INSERT INTO oab_vade_treinos (usuario_id, area, item_id, segundos, acertou) VALUES ($1,$2,$3,$4,$5)", linhas)
    return {"ok": True, "registrados": len(linhas)}


@router.get("/{area}/estatisticas")
async def estatisticas(area: str, usuario=Depends(get_usuario_atual)):
    todos = _itens(_area(area))
    pool = await _pool()
    geral = await pool.fetchrow(
        """SELECT COUNT(*) AS buscas, COALESCE(AVG(segundos),0) AS media,
                  COALESCE(AVG(CASE WHEN acertou THEN 1 ELSE 0 END),0) AS taxa,
                  COUNT(DISTINCT item_id) AS itens
           FROM oab_vade_treinos WHERE usuario_id=$1 AND area=$2""", usuario["id"], area)
    piores = await pool.fetch(
        """SELECT item_id, COUNT(*) AS vezes, AVG(segundos) AS media,
                  AVG(CASE WHEN acertou THEN 1 ELSE 0 END) AS taxa
           FROM oab_vade_treinos WHERE usuario_id=$1 AND area=$2
           GROUP BY item_id ORDER BY AVG(CASE WHEN acertou THEN 1 ELSE 0 END), AVG(segundos) DESC LIMIT 8""",
        usuario["id"], area)
    return {
        "buscas": geral["buscas"], "media_segundos": round(float(geral["media"]), 1),
        "acerto": round(float(geral["taxa"]) * 100), "itens_treinados": geral["itens"], "itens_total": len(todos),
        "travam": [{"id": r["item_id"], "tema": todos[r["item_id"]]["tema"], "onde": todos[r["item_id"]]["onde"],
                    "peca": todos[r["item_id"]]["peca"], "vezes": r["vezes"],
                    "media_segundos": round(float(r["media"]), 1), "acerto": round(float(r["taxa"]) * 100)}
                   for r in piores if r["item_id"] in todos],
    }


@router.get("/{area}/questoes")
async def questoes_relacionadas(area: str, tema: str = Query("", max_length=200),
                                 usuario=Depends(get_usuario_atual)):
    """Questões do banco relacionadas a um tema/peça do Vade (Lei em Questão)."""
    _area(area)
    pool = await _pool()
    from app.services.oab import AREAS_2F, POR_SLUG
    disc_id = POR_SLUG.get(area)
    if not disc_id:
        area_2f = next((a[0] for a in AREAS_2F if a[1] == area), None)
        if not area_2f:
            return {"questoes": []}
    busca = tema.strip()
    rows = await pool.fetch(
        """SELECT id, enunciado, alternativa_a, alternativa_b, alternativa_c, alternativa_d,
                  gabarito, topico, disciplina_id
           FROM oab_questoes
           WHERE ativo AND (
               ($1::int IS NOT NULL AND disciplina_id = $1::int)
               OR topico ILIKE $2
               OR enunciado ILIKE $2
           )
           ORDER BY RANDOM() LIMIT 5""",
        disc_id,
        f"%{busca}%" if busca else "%%",
    )
    if busca:
        await _aud.registrar(pool, "busca_vade", usuario=usuario, detalhe={
            "termo": _aud.normalizar_termo(busca), "resultados": len(rows), "area": area})
    questoes = []
    for q in rows:
        alts = [
            {"letra": "A", "texto": q["alternativa_a"] or ""},
            {"letra": "B", "texto": q["alternativa_b"] or ""},
            {"letra": "C", "texto": q["alternativa_c"] or ""},
            {"letra": "D", "texto": q["alternativa_d"] or ""},
        ]
        questoes.append({
            "id": str(q["id"]),
            "enunciado": q["enunciado"][:300] + ("…" if len(q["enunciado"]) > 300 else ""),
            "alternativas": alts,
            "gabarito": q["gabarito"],
            "topico": q["topico"],
        })
    return {"questoes": questoes, "tema": busca}
