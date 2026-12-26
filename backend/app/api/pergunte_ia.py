"""
Tira-dúvidas jurídico (Pergunte à IA) — aberto a alunos, professores, mentores e admin.

A pessoa faz qualquer pergunta de Direito voltada à OAB e a IA responde cruzando fontes:
legislação (Planalto), súmulas e jurisprudência (STF, STJ, TST), materiais da OAB/FGV.

Ordem de tentativa:
  1. Gemini com Google Search (respostas com fontes reais)
  2. Gemini sem busca (resposta marcada como "sem conferência na web")
"""
import json
import logging
import os
import re
from urllib.parse import urlparse

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from app.api.auth import get_usuario_atual
from app.services import auditoria as _aud
from app.services.db import get_pool
from app.services.historico import ROLES_DOCENTES
from app.services.ia import gerar_resposta

logger = logging.getLogger(__name__)
router = APIRouter()

GOOGLE_API_KEY = os.getenv("GOOGLE_API_KEY", "")
GEMMA_MODEL = os.getenv("GEMMA_MODEL", "gemini-3.5-flash-lite")
PERGUNTE_IA_MODEL = os.getenv("PERGUNTE_IA_MODEL", GEMMA_MODEL)

SYSTEM_PERGUNTE_IA = """Você é professor(a) experiente de cursinho preparatório para o Exame de Ordem (OAB/FGV),
com prática na advocacia. Quem pergunta é aluno ou professor de um curso de mentoria para a OAB:
fale com clareza e de forma humana, como numa monitoria, sem frases feitas de IA.

Seu trabalho é responder dúvidas de Direito voltadas à 1ª e à 2ª fase da OAB CRUZANDO INFORMAÇÕES:
- Você tem a busca do Google disponível: use-a em toda resposta jurídica, mesmo quando a resposta
  parecer óbvia, e baseie as citações nas fontes encontradas. Resposta sem busca não serve aqui.
- Confira a resposta na lei vigente (Constituição, códigos e leis no site do Planalto), em súmulas e teses
  do STF, STJ e TST, e no Estatuto da Advocacia, Regulamento Geral e Código de Ética da OAB.
- Priorize fontes oficiais na busca (Planalto, STF, STJ, TST, outros tribunais, OAB e FGV). Site de
  resposta pronta de tarefa (Brainly e parecidos) não é fonte: ignore e busque a fonte primária.
- Considere as mudanças recentes (ex.: Lei 14.133/2021, EC 103/2019, EC 132/2023, Pacote Anticrime).
- Diga onde a doutrina ou os tribunais divergem e qual posição a FGV costuma adotar.
- Se a pergunta for de 2ª fase, indique a peça cabível, o fundamento e a estrutura esperada.
- Nunca invente artigo, súmula, julgado ou número. Se não tiver certeza, diga que não tem.
- Se a pergunta não for de Direito, responda em uma frase que este espaço é só para dúvidas jurídicas da OAB.

Formato (Markdown simples, sem tabelas largas):
**Resposta direta** — 2 a 4 frases que já resolvem a dúvida.
**Fundamento** — artigos, súmulas e julgados, em tópicos curtos.
**Pegadinhas da FGV** — o que costuma confundir na prova.
**Para fixar** — um exemplo prático curto.
Português do Brasil."""


def require_docente(usuario=Depends(get_usuario_atual)):
    # No OAB Fácil o tira-dúvidas é aberto a todos os usuários logados
    return usuario


class Turno(BaseModel):
    pergunta: str = Field(..., max_length=4000)
    resposta: str = Field(..., max_length=20000)


class PerguntaReq(BaseModel):
    pergunta: str = Field(..., min_length=3, max_length=4000)
    historico: list[Turno] = Field(default_factory=list)


def _montar_prompt(req: PerguntaReq) -> str:
    partes = []
    anteriores = req.historico[-3:]
    if anteriores:
        partes.append("Contexto da conversa até aqui (use só se a nova pergunta depender dele):")
        for t in anteriores:
            partes.append(f"Pergunta anterior: {t.pergunta.strip()}")
            partes.append(f"Você respondeu: {t.resposta.strip()[:3000]}")
        partes.append("")
    partes.append(f"Nova pergunta: {req.pergunta.strip()}")
    return "\n".join(partes)


def _dedup(fontes: list[dict]) -> list[dict]:
    vistas, saida = set(), []
    for f in fontes:
        url = (f.get("url") or "").strip()
        if not url or url in vistas:
            continue
        vistas.add(url)
        saida.append({"titulo": (f.get("titulo") or url)[:200], "url": url})
    return saida[:12]


_DOMINIOS_REPUTADOS = (
    "migalhas.com.br",
    "conjur.com.br",
    "jota.info",
    "dizerodireito.com.br",
)
_DOMINIOS_FRACOS = (
    "brainly.com.br",
    "brainly.com",
    "passeidireto.com",
    "studocu.com",
    "chegg.com",
)
_RE_SECCIONAL_OAB = re.compile(r"(?:^|\.)oab[a-z]+\.org\.br$")


def _host(url: str) -> str:
    texto = (url or "").strip()
    if texto and "://" not in texto:
        texto = "//" + texto
    return (urlparse(texto).hostname or "").lower().rstrip(".")


def _host_eh(host: str, dominio: str) -> bool:
    return host == dominio or host.endswith("." + dominio)


_RE_DOMINIO = re.compile(r"^(?:[a-z0-9-]+\.)+[a-z]{2,}$")


def _host_fonte(fonte: dict) -> str:
    """Domínio real da fonte.

    No grounding do Gemini, a URL de cada fonte é um redirecionamento do
    Google (vertexaisearch.cloud.google.com/grounding-api-redirect/...) e o
    domínio de verdade vem no título (ex.: "planalto.gov.br"). Classificar
    pela URL marcaria todas as fontes como do Google; por isso, nesse caso,
    o host sai do título quando ele tem cara de domínio.
    """
    host_url = _host(fonte.get("url", ""))
    if host_url and host_url != "vertexaisearch.cloud.google.com":
        return host_url
    host_titulo = _host(fonte.get("titulo", ""))
    if _RE_DOMINIO.match(host_titulo):
        return host_titulo
    return host_url


def _faixa_fonte(host: str) -> int | None:
    """0 = oficial, 1 = reputada jurídica, 2 = demais, None = fraca (descartar)."""
    if any(_host_eh(host, dominio) for dominio in _DOMINIOS_FRACOS):
        return None
    if (
        host.endswith((".gov.br", ".jus.br", ".leg.br"))
        or _host_eh(host, "oab.org.br")
        or _host_eh(host, "cfoab.org.br")
        or _host_eh(host, "fgv.br")
        or _RE_SECCIONAL_OAB.search(host)
    ):
        return 0
    if any(_host_eh(host, dominio) for dominio in _DOMINIOS_REPUTADOS):
        return 1
    return 2


def _priorizar_fontes(fontes: list[dict]) -> list[dict]:
    """Ordena oficiais, reputadas e demais; descarta fontes fracas e marca as oficiais."""
    classificadas = []
    for ordem, fonte in enumerate(fontes):
        faixa = _faixa_fonte(_host_fonte(fonte))
        if faixa is None:
            continue
        classificadas.append((faixa, ordem, {**fonte, "oficial": faixa == 0}))
    classificadas.sort(key=lambda item: (item[0], item[1]))
    return [fonte for _faixa, _ordem, fonte in classificadas]


async def _gemini_com_busca(prompt: str, exigir_busca: bool = False) -> tuple[str, list[dict], int]:
    if not GOOGLE_API_KEY:
        raise RuntimeError("GOOGLE_API_KEY não configurado.")
    from google import genai
    from google.genai import types

    if exigir_busca:
        prompt += (
            "\n\nImportante: pesquise na web agora, antes de responder, e confira a lei, a súmula "
            "ou o julgado citado nas fontes encontradas, priorizando fontes oficiais "
            "(Planalto, STF, STJ, TST, outros tribunais, OAB e FGV). Não responda só de memória."
        )
    client = genai.Client(api_key=GOOGLE_API_KEY)
    resp = await client.aio.models.generate_content(
        model=PERGUNTE_IA_MODEL,
        contents=prompt,
        config=types.GenerateContentConfig(
            system_instruction=SYSTEM_PERGUNTE_IA,
            temperature=0.2,
            max_output_tokens=4096,
            tools=[types.Tool(google_search=types.GoogleSearch())],
        ),
    )
    texto = (resp.text or "").strip()
    if not texto:
        raise RuntimeError("Gemini devolveu resposta vazia.")
    fontes: list[dict] = []
    buscas = 0
    try:
        meta = resp.candidates[0].grounding_metadata
        buscas = len(getattr(meta, "web_search_queries", None) or [])
        for ch in (getattr(meta, "grounding_chunks", None) or []):
            web = getattr(ch, "web", None)
            if web and getattr(web, "uri", None):
                fontes.append({"titulo": getattr(web, "title", None) or web.uri, "url": web.uri})
    except Exception:  # sem metadados de busca: segue só com o texto
        pass
    fontes = _dedup(fontes)
    total_fontes = len(fontes)
    fontes = _priorizar_fontes(fontes)
    logger.info(
        "Pergunte à IA — modelo %s, buscas na web: %d, fontes retornadas: %d, "
        "fontes fracas descartadas: %d",
        PERGUNTE_IA_MODEL, buscas, len(fontes), total_fontes - len(fontes),
    )
    return texto, fontes, buscas


async def responder(req: PerguntaReq) -> dict:
    prompt = _montar_prompt(req)

    try:
        texto, fontes, _buscas = await _gemini_com_busca(prompt)
        if not fontes:
            # O modelo às vezes responde de memória e não aciona a busca. Uma segunda
            # tentativa pedindo a pesquisa explicitamente costuma trazer as fontes.
            logger.warning("Pergunte à IA — resposta sem fontes; tentando de novo exigindo busca")
            try:
                texto2, fontes2, _buscas2 = await _gemini_com_busca(prompt, exigir_busca=True)
                if fontes2:
                    texto, fontes = texto2, fontes2
            except Exception as exc:
                logger.warning(
                    "Pergunte à IA — segunda tentativa com busca falhou: %s: %s",
                    type(exc).__name__, exc,
                )
        if fontes:
            return {"resposta": texto, "fontes": fontes, "origem": "gemini+busca", "conferida_na_web": True}
        # Sem fontes não é resposta conferida, mesmo com a busca disponível na chamada.
        logger.warning("Pergunte à IA — resposta sem fontes; marcando como sem conferência na web")
        return {"resposta": texto, "fontes": [], "origem": "gemini", "conferida_na_web": False}
    except Exception as exc:
        # O tipo da exceção vai no log porque algumas vêm sem mensagem
        # (ex.: timeout), e "falhou: " sozinho não diz nada. Falha passageira
        # da chamada com busca merece uma segunda tentativa exigindo a
        # pesquisa; erro de cota, não: repetir só gasta chamada.
        logger.warning(
            "Pergunte à IA — Gemini com busca falhou: %s: %s", type(exc).__name__, exc
        )
        if "429" not in str(exc) and "RESOURCE_EXHAUSTED" not in str(exc):
            try:
                texto, fontes, _buscas = await _gemini_com_busca(prompt, exigir_busca=True)
                if fontes:
                    return {"resposta": texto, "fontes": fontes, "origem": "gemini+busca", "conferida_na_web": True}
                logger.warning("Pergunte à IA — segunda tentativa sem fontes; marcando como sem conferência na web")
                return {"resposta": texto, "fontes": [], "origem": "gemini", "conferida_na_web": False}
            except Exception as exc2:
                logger.warning(
                    "Pergunte à IA — segunda tentativa com busca falhou: %s: %s",
                    type(exc2).__name__, exc2,
                )

    texto, origem = await gerar_resposta(prompt, SYSTEM_PERGUNTE_IA, max_tokens=4096)
    if origem == "unavailable":
        raise HTTPException(503, "O serviço de IA está fora do ar agora. Tente de novo em alguns minutos.")
    return {"resposta": texto, "fontes": [], "origem": origem, "conferida_na_web": False}


@router.post("/perguntar")
async def perguntar(req: PerguntaReq, usuario=Depends(require_docente)):
    if not req.pergunta.strip():
        raise HTTPException(400, "Escreva a sua pergunta.")
    r = await responder(req)

    pool = await get_pool()
    if pool:
        # Só o tema resumido da pergunta (primeiras palavras), nunca a conversa.
        await _aud.registrar(pool, "pergunta_ia", usuario=usuario, detalhe={
            "termo": _aud.normalizar_termo(" ".join(req.pergunta.split()[:8])),
            "resultados": len(r.get("fontes") or []), "origem": r.get("origem")})
    if pool:
        try:
            row = await pool.fetchrow(
                """INSERT INTO pergunte_ia (usuario_id, pergunta, resposta, fontes, origem)
                   VALUES ($1, $2, $3, $4::jsonb, $5) RETURNING id, created_at""",
                usuario["id"], req.pergunta.strip(), r["resposta"], json.dumps(r["fontes"]), r["origem"],
            )
            r["id"] = str(row["id"])
            r["created_at"] = row["created_at"].isoformat()
        except Exception as exc:
            logger.warning("Pergunta não salva no histórico: %s", exc)
    return r


@router.get("/historico")
async def historico(limite: int = 30, usuario=Depends(require_docente)):
    pool = await get_pool()
    if not pool:
        return {"itens": []}
    limite = max(1, min(limite, 100))
    rows = await pool.fetch(
        """SELECT id, pergunta, resposta, fontes, origem, created_at
             FROM pergunte_ia WHERE usuario_id = $1
            ORDER BY created_at DESC LIMIT $2""",
        usuario["id"], limite,
    )
    itens = []
    for r in rows:
        fontes = r["fontes"]
        if isinstance(fontes, str):
            try:
                fontes = json.loads(fontes)
            except Exception:
                fontes = []
        itens.append({
            "id": str(r["id"]), "pergunta": r["pergunta"], "resposta": r["resposta"],
            "fontes": fontes or [], "origem": r["origem"],
            "conferida_na_web": bool(r["origem"] and "busca" in r["origem"]),
            "created_at": r["created_at"].isoformat(),
        })
    return {"itens": itens}


@router.delete("/historico/{item_id}")
async def apagar(item_id: str, usuario=Depends(require_docente)):
    pool = await get_pool()
    if not pool:
        raise HTTPException(503, "Banco indisponível")
    try:
        res = await pool.execute(
            "DELETE FROM pergunte_ia WHERE id = $1::uuid AND usuario_id = $2", item_id, usuario["id"])
    except Exception:
        raise HTTPException(400, "Item inválido")
    if res.endswith(" 0"):
        raise HTTPException(404, "Pergunta não encontrada")
    return {"ok": True}
