"""
Serviço de IA do OAB Fácil — somente Google Gemini (Google AI Studio, variável GOOGLE_API_KEY).
Regra permanente: nada de OpenAI; outros modelos só com decisão expressa do Harrison.
"""
import httpx
import os
import logging

logger = logging.getLogger(__name__)

GOOGLE_API_KEY = os.getenv("GOOGLE_API_KEY", "")
GEMMA_MODEL = os.getenv("GEMMA_MODEL", "gemini-3.5-flash-lite")

_MSG_UNAVAILABLE = (
    "⚠️ Serviço de IA não disponível. "
    "Configure GOOGLE_API_KEY (Google AI Studio) no Railway para ativar a IA do OAB Fácil."
)


async def _gemini_generate(prompt: str, system: str, max_tokens: int = 2048, json_mode: bool = False) -> str:
    """Google AI Studio — usa google.genai SDK (substitui google.generativeai deprecado)."""
    if not GOOGLE_API_KEY:
        raise RuntimeError("GOOGLE_API_KEY não configurado.")
    from google import genai
    from google.genai import types
    client = genai.Client(api_key=GOOGLE_API_KEY)
    response = await client.aio.models.generate_content(
        model=GEMMA_MODEL,
        contents=prompt,
        config=types.GenerateContentConfig(
            system_instruction=system,
            temperature=0.4 if json_mode else 0.2,
            max_output_tokens=max_tokens,
            **({"response_mime_type": "application/json"} if json_mode else {}),
        ),
    )
    if not (response.text or "").strip():
        raise RuntimeError("Gemini devolveu resposta vazia (possível bloqueio de conteúdo).")
    return response.text


async def gerar_resposta(prompt: str, system: str, max_tokens: int = 2048, json_mode: bool = False) -> tuple[str, str]:
    """
    Retorna (texto_resposta, fonte) onde fonte é 'gemini' ou 'unavailable'.
    Regra do produto: a IA do OAB Fácil é só Gemini (sem OpenAI, Claude ou outros modelos).
    Nunca lança exceção — faz fallback gracioso para mensagem estruturada.
    """
    try:
        texto = await _gemini_generate(prompt, system, max_tokens, json_mode)
        return texto, "gemini"
    except Exception as e:
        logger.warning("Gemini indisponível: %s", e)

    return _MSG_UNAVAILABLE, "unavailable"
