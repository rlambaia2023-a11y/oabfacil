"""Auditoria de acesso e uso — /api/auditoria (26/12/2026).

POST /evento   evento que só a tela sabe (hoje: logout). Autenticado, lista
               branca curta; a tela chama sem travar (fire-and-forget).
GET  /resumo   números e rankings do período (hoje | 7d | 30d), só admin.
               Aluno/professor/mentor recebem 403 e não veem tela nova.
"""
import logging
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from pydantic import BaseModel, Field

from app.api.auth import get_usuario_atual
from app.services import auditoria as svc
from app.services.db import get_pool

logger = logging.getLogger(__name__)
router = APIRouter()


class EventoReq(BaseModel):
    tipo: str = Field(max_length=40)
    detalhe: Optional[dict] = None


@router.post("/evento")
async def registrar_evento(req: EventoReq, request: Request,
                           usuario=Depends(get_usuario_atual)):
    if req.tipo not in svc.TIPOS_DO_FRONTEND:
        raise HTTPException(400, "Tipo de evento não aceito.")
    pool = await get_pool()
    gravado = await svc.registrar(pool, req.tipo, usuario=usuario,
                                  detalhe=req.detalhe, request=request)
    return {"ok": True, "registrado": gravado}


@router.get("/resumo")
async def resumo(periodo: str = Query(default="7d", pattern="^(hoje|7d|30d)$"),
                 usuario=Depends(get_usuario_atual)):
    if usuario["role"] != "admin":
        raise HTTPException(403, "Acesso restrito ao administrador master")
    pool = await get_pool()
    if not pool:
        raise HTTPException(503, "Banco indisponível")
    try:
        return await svc.resumo(pool, periodo)
    except Exception as exc:
        logger.warning("Resumo de auditoria indisponível: %s", exc)
        return {"disponivel": False, "periodo": periodo,
                "mensagem": "A auditoria ainda não está registrando neste banco. "
                            f"Erro real: {type(exc).__name__}: {exc}"}
