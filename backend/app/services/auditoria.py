"""Auditoria de acesso e uso do OAB Fácil (26/12/2026).

Quem entrou, o que buscou/respondeu e buscas sem resultado, para direcionar
o que criar e corrigir. Mesmo molde do piloto Enamed/APROVATEGO, já com as
lições dele:
- Tabela autocurativa: garantir_tabela() cria e completa a tabela comando a
  comando (CREATE/ADD COLUMN IF NOT EXISTS, sem FK para usuarios); um comando
  recusado não desfaz os outros, e tabela antiga/parcial se completa sozinha.
- Nenhuma consulta trata apelido de soma como coluna; ranking que falhar
  volta vazio e o erro aparece em "avisos", sem zerar o painel.
- Falha ao gravar NUNCA quebra login, busca, questão ou simulado: tudo aqui
  é silencioso (try/except, só log de aviso).
- Nunca senha, token nem código de verificação: chaves proibidas são
  descartadas do detalhe mesmo se vierem. IP só como hash, dispositivo
  resumido, sessao_id é hash do token (não o token).
- Leitura só do administrador (api/auditoria.py); aluno não vê tela nova.
- Retenção combinada: eventos crus por ~180 dias, limpeza manual do master.
"""
import hashlib
import hmac
import json
import logging
import os
import re
import time
import unicodedata
from typing import Optional

logger = logging.getLogger(__name__)

TIPOS = {
    "login_sucesso", "login_falha", "logout",
    "cadastro_criado", "cadastro_aprovado", "cadastro_recusado",
    "busca_banco", "busca_vade", "pergunta_ia",
    "questao_respondida", "simulado_iniciado", "simulado_concluido",
}
# O que a tela pode pedir para registrar (autenticado, lista branca curta).
TIPOS_DO_FRONTEND = {"logout"}

_CHAVES_PROIBIDAS = ("senha", "password", "token", "codigo", "código",
                     "secret", "segredo", "hash", "cpf", "telefone", "whatsapp")
_MAX_TEXTO = 160
_JANELA_BUSCA_S = 90

# DDL comando a comando: tabela nova nasce completa; tabela antiga/parcial
# ganha as colunas que faltam. Sem FK: excluir usuário não pode travar nem
# apagar o histórico de auditoria.
_DDL = [
    """CREATE TABLE IF NOT EXISTS eventos_auditoria (
         id BIGSERIAL PRIMARY KEY,
         criado_em TIMESTAMPTZ NOT NULL DEFAULT NOW(),
         usuario_id UUID,
         email TEXT,
         papel TEXT,
         tipo TEXT NOT NULL,
         detalhe JSONB NOT NULL DEFAULT '{}'::jsonb,
         ip_hash TEXT,
         dispositivo TEXT,
         sessao_id TEXT
       )""",
    "ALTER TABLE eventos_auditoria ADD COLUMN IF NOT EXISTS criado_em TIMESTAMPTZ NOT NULL DEFAULT NOW()",
    "ALTER TABLE eventos_auditoria ADD COLUMN IF NOT EXISTS usuario_id UUID",
    "ALTER TABLE eventos_auditoria ADD COLUMN IF NOT EXISTS email TEXT",
    "ALTER TABLE eventos_auditoria ADD COLUMN IF NOT EXISTS papel TEXT",
    "ALTER TABLE eventos_auditoria ADD COLUMN IF NOT EXISTS tipo TEXT",
    "ALTER TABLE eventos_auditoria ADD COLUMN IF NOT EXISTS detalhe JSONB NOT NULL DEFAULT '{}'::jsonb",
    "ALTER TABLE eventos_auditoria ADD COLUMN IF NOT EXISTS ip_hash TEXT",
    "ALTER TABLE eventos_auditoria ADD COLUMN IF NOT EXISTS dispositivo TEXT",
    "ALTER TABLE eventos_auditoria ADD COLUMN IF NOT EXISTS sessao_id TEXT",
    "CREATE INDEX IF NOT EXISTS idx_eventos_auditoria_criado ON eventos_auditoria(criado_em DESC)",
    "CREATE INDEX IF NOT EXISTS idx_eventos_auditoria_tipo_criado ON eventos_auditoria(tipo, criado_em DESC)",
    "CREATE INDEX IF NOT EXISTS idx_eventos_auditoria_email_criado ON eventos_auditoria(email, criado_em DESC)",
]

_tabela_ok = False
_tabela_falha_em = 0.0


async def garantir_tabela(pool) -> bool:
    """Cria/completa a tabela. Sucesso fica em memória; falha só retenta
    depois de 5 min para não pesar em cada login/busca do aluno."""
    global _tabela_ok, _tabela_falha_em
    if pool is None:
        return False
    if _tabela_ok:
        return True
    if time.time() - _tabela_falha_em < 300:
        return False
    erros = []
    for comando in _DDL:
        try:
            await pool.execute(comando)
        except Exception as exc:  # um recusado não desfaz os outros
            erros.append(f"{type(exc).__name__}: {exc}")
    # A prova é a tabela responder à consulta que o insert/resumo usam.
    try:
        await pool.fetchval(
            "SELECT count(*) FROM eventos_auditoria WHERE tipo = $1", "__sonda__")
        _tabela_ok = True
        if erros:
            logger.warning("Auditoria: tabela garantida com avisos: %s", erros)
        return True
    except Exception as exc:
        _tabela_falha_em = time.time()
        logger.error("Auditoria: tabela indisponível: %s | DDL: %s", exc, erros)
        return False


def _segredo() -> bytes:
    return (os.getenv("AUDITORIA_SALT") or os.getenv("JWT_SECRET")
            or os.getenv("SECRET_KEY") or "oab-facil-auditoria").encode()


def ip_hash(ip: Optional[str]) -> Optional[str]:
    if not ip:
        return None
    return hmac.new(_segredo(), ip.strip().encode(), hashlib.sha256).hexdigest()[:32]


def dispositivo_resumido(user_agent: Optional[str]) -> Optional[str]:
    ua = (user_agent or "").lower()
    if not ua:
        return None
    aparelho = ("celular" if any(x in ua for x in ("iphone", "android", "mobile"))
                else "tablet" if "ipad" in ua or "tablet" in ua else "computador")
    navegador = ("Edge" if "edg/" in ua else "Chrome" if "chrome" in ua or "crios" in ua
                 else "Firefox" if "firefox" in ua or "fxios" in ua
                 else "Safari" if "safari" in ua else "outro navegador")
    sistema = ("iOS" if "iphone" in ua or "ipad" in ua else "Android" if "android" in ua
               else "Windows" if "windows" in ua else "macOS" if "mac os" in ua or "macintosh" in ua
               else "Linux" if "linux" in ua else None)
    return " · ".join(p for p in (aparelho, navegador, sistema) if p)


def normalizar_termo(termo: Optional[str]) -> str:
    texto = unicodedata.normalize("NFKD", (termo or "").strip().lower())
    texto = "".join(c for c in texto if not unicodedata.combining(c))
    return re.sub(r"\s+", " ", texto)[:_MAX_TEXTO]


def limpar_detalhe(detalhe: Optional[dict]) -> dict:
    limpo: dict = {}
    for chave, valor in list((detalhe or {}).items())[:12]:
        nome = str(chave)[:40]
        if any(p in nome.lower() for p in _CHAVES_PROIBIDAS) or valor is None:
            continue
        if isinstance(valor, bool) or isinstance(valor, (int, float)):
            limpo[nome] = valor
        elif isinstance(valor, str):
            limpo[nome] = valor.strip()[:_MAX_TEXTO]
    return limpo


def _do_request(request, token: Optional[str] = None):
    """(ip_hash, dispositivo, sessao_id) já transformados, nunca crus."""
    ip = ua = None
    bruto = token
    if request is not None:
        try:
            encaminhado = request.headers.get("x-forwarded-for", "")
            ip = encaminhado.split(",")[0].strip() if encaminhado else (
                request.client.host if request.client else None)
            ua = request.headers.get("user-agent")
            if not bruto:
                auth = request.headers.get("authorization", "")
                if auth.lower().startswith("bearer "):
                    bruto = auth[7:].strip()
        except Exception:
            pass
    sessao = hashlib.sha256(bruto.encode()).hexdigest()[:32] if bruto else None
    return ip_hash(ip), dispositivo_resumido(ua), sessao


async def registrar(pool, tipo: str, usuario=None, email: Optional[str] = None,
                    papel: Optional[str] = None, detalhe: Optional[dict] = None,
                    request=None, token: Optional[str] = None) -> bool:
    """Grava um evento. Silencioso por desenho: nunca levanta exceção."""
    try:
        if pool is None or tipo not in TIPOS:
            return False
        if not await garantir_tabela(pool):
            return False
        usuario_id = None
        if usuario is not None:
            try:
                usuario_id = usuario["id"]
                email = email or usuario.get("email")
                papel = papel or usuario.get("role")
            except Exception:
                usuario_id = None
        ip_h, dispositivo, sessao = _do_request(request, token)
        detalhe_limpo = limpar_detalhe(detalhe)
        # Busca digitada aos poucos vira um evento só: termo que continua o
        # anterior do mesmo usuário em até 90 s atualiza a linha.
        termo = detalhe_limpo.get("termo")
        if tipo.startswith("busca_") and termo and usuario_id:
            anterior = await pool.fetchrow(
                """SELECT id, detalhe->>'termo' AS termo FROM eventos_auditoria
                   WHERE usuario_id = $1::uuid AND tipo = $2
                     AND criado_em > NOW() - make_interval(secs => $3)
                   ORDER BY criado_em DESC LIMIT 1""",
                str(usuario_id), tipo, _JANELA_BUSCA_S)
            if anterior and anterior["termo"] and (
                    termo.startswith(anterior["termo"]) or anterior["termo"].startswith(termo)):
                await pool.execute(
                    "UPDATE eventos_auditoria SET detalhe = $2::jsonb, criado_em = NOW() WHERE id = $1",
                    anterior["id"], json.dumps(detalhe_limpo, ensure_ascii=False))
                return True
        await pool.execute(
            """INSERT INTO eventos_auditoria
                 (usuario_id, email, papel, tipo, detalhe, ip_hash, dispositivo, sessao_id)
               VALUES ($1::uuid, $2, $3, $4, $5::jsonb, $6, $7, $8)""",
            str(usuario_id) if usuario_id else None,
            (email or "")[:254].lower() or None,
            (papel or "")[:40] or None,
            tipo,
            json.dumps(detalhe_limpo, ensure_ascii=False),
            ip_h, dispositivo, sessao,
        )
        return True
    except Exception:
        logger.warning("Evento de auditoria não gravado (%s)", tipo, exc_info=True)
        return False


_PERIODOS = {"hoje": 1, "7d": 7, "30d": 30}


async def resumo(pool, periodo: str = "7d") -> dict:
    """Números e rankings do período. Cada bloco é isolado: um que falhar
    volta vazio e o erro vai em "avisos" (só o master lê), sem zerar tudo."""
    dias = _PERIODOS.get(periodo, 7)
    await garantir_tabela(pool)
    if dias == 1:
        desde_sql = ("date_trunc('day', NOW() AT TIME ZONE 'America/Sao_Paulo') "
                     "AT TIME ZONE 'America/Sao_Paulo'")
        args: list = []
    else:
        desde_sql = "NOW() - make_interval(days => $1)"
        args = [dias]
    saida: dict = {"disponivel": True, "periodo": periodo, "avisos": []}

    async def bloco(nome, sql, padrao, com_args=True):
        try:
            return await pool.fetch(sql, *(args if com_args else []))
        except Exception as exc:
            logger.warning("Auditoria: bloco %s falhou: %s", nome, exc)
            saida["avisos"].append({"bloco": nome, "erro": f"{type(exc).__name__}: {exc}"})
            return padrao

    def linhas(rows):
        return [dict(r) for r in rows] if rows else []

    totais = await bloco("totais", f"""
        SELECT count(*) AS eventos,
          count(*) FILTER (WHERE tipo='login_sucesso') AS logins,
          count(*) FILTER (WHERE tipo='login_falha') AS falhas,
          count(*) FILTER (WHERE tipo LIKE 'busca_%') AS buscas,
          count(*) FILTER (WHERE tipo LIKE 'busca_%' AND (detalhe->>'resultados')::int = 0) AS buscas_sem_resultado,
          count(*) FILTER (WHERE tipo='questao_respondida') AS questoes,
          count(*) FILTER (WHERE tipo='simulado_iniciado') AS simulados_iniciados,
          count(*) FILTER (WHERE tipo='simulado_concluido') AS simulados_concluidos,
          count(*) FILTER (WHERE tipo='cadastro_criado') AS cadastros,
          count(DISTINCT email) FILTER (WHERE email IS NOT NULL AND tipo IN
            ('login_sucesso','logout','busca_banco','busca_vade','pergunta_ia',
             'questao_respondida','simulado_iniciado','simulado_concluido')) AS ativos
        FROM eventos_auditoria WHERE criado_em >= {desde_sql}""", [])
    saida["totais"] = dict(totais[0]) if totais else {}

    for nome, sql in [
        ("logins_recentes", f"""
            SELECT criado_em, email, papel, dispositivo FROM eventos_auditoria
            WHERE tipo='login_sucesso' AND criado_em >= {desde_sql}
            ORDER BY criado_em DESC LIMIT 30"""),
        ("falhas_recentes", f"""
            SELECT criado_em, email, detalhe->>'motivo' AS motivo, dispositivo
            FROM eventos_auditoria
            WHERE tipo='login_falha' AND criado_em >= {desde_sql}
            ORDER BY criado_em DESC LIMIT 30"""),
        ("falhas_por_email", f"""
            SELECT email, count(*) AS falhas, max(criado_em) AS ultima
            FROM eventos_auditoria
            WHERE tipo='login_falha' AND email IS NOT NULL AND criado_em >= {desde_sql}
            GROUP BY email ORDER BY count(*) DESC LIMIT 10"""),
        ("termos_mais_buscados", f"""
            SELECT detalhe->>'termo' AS termo, tipo, count(*) AS buscas,
                   count(*) FILTER (WHERE (detalhe->>'resultados')::int = 0) AS sem_resultado
            FROM eventos_auditoria
            WHERE tipo LIKE 'busca_%' AND detalhe->>'termo' IS NOT NULL
              AND criado_em >= {desde_sql}
            GROUP BY detalhe->>'termo', tipo ORDER BY count(*) DESC LIMIT 20"""),
        ("buscas_sem_resultado", f"""
            SELECT detalhe->>'termo' AS termo, tipo, count(*) AS buscas, max(criado_em) AS ultima
            FROM eventos_auditoria
            WHERE tipo LIKE 'busca_%' AND (detalhe->>'resultados')::int = 0
              AND detalhe->>'termo' IS NOT NULL AND criado_em >= {desde_sql}
            GROUP BY detalhe->>'termo', tipo ORDER BY count(*) DESC LIMIT 20"""),
        ("mais_ativos", f"""
            SELECT email, max(papel) AS papel, count(*) AS eventos,
                   count(*) FILTER (WHERE tipo='login_sucesso') AS logins,
                   count(*) FILTER (WHERE tipo='questao_respondida') AS questoes,
                   count(*) FILTER (WHERE tipo LIKE 'busca_%') AS buscas,
                   max(criado_em) AS ultimo
            FROM eventos_auditoria
            WHERE email IS NOT NULL AND criado_em >= {desde_sql}
              AND tipo IN ('login_sucesso','logout','busca_banco','busca_vade',
                           'pergunta_ia','questao_respondida',
                           'simulado_iniciado','simulado_concluido')
            GROUP BY email ORDER BY count(*) DESC LIMIT 15"""),
        ("por_tipo", f"""
            SELECT tipo, count(*) AS total FROM eventos_auditoria
            WHERE criado_em >= {desde_sql} GROUP BY tipo ORDER BY count(*) DESC"""),
        ("questoes_mais_erradas", f"""
            SELECT * FROM (
              SELECT detalhe->>'questao_id' AS questao_id,
                     max(detalhe->>'materia') AS materia,
                     max(detalhe->>'topico') AS topico,
                     count(*) AS total,
                     count(*) FILTER (WHERE (detalhe->>'acertou')::boolean = false) AS erros
              FROM eventos_auditoria
              WHERE tipo='questao_respondida' AND detalhe->>'questao_id' IS NOT NULL
                AND criado_em >= {desde_sql}
              GROUP BY detalhe->>'questao_id'
              HAVING count(*) >= 3
            ) q ORDER BY q.erros::float / q.total DESC, q.total DESC LIMIT 15"""),
        ("materias_mais_erradas", f"""
            SELECT * FROM (
              SELECT detalhe->>'materia' AS materia, count(*) AS total,
                     count(*) FILTER (WHERE (detalhe->>'acertou')::boolean = false) AS erros
              FROM eventos_auditoria
              WHERE tipo='questao_respondida' AND detalhe->>'materia' IS NOT NULL
                AND criado_em >= {desde_sql}
              GROUP BY detalhe->>'materia'
            ) m ORDER BY m.erros::float / m.total DESC, m.total DESC LIMIT 20"""),
        ("cadastros_recentes", f"""
            SELECT criado_em, tipo, email, papel, detalhe->>'cadastro_email' AS cadastro_email
            FROM eventos_auditoria
            WHERE tipo IN ('cadastro_criado','cadastro_aprovado','cadastro_recusado')
              AND criado_em >= {desde_sql}
            ORDER BY criado_em DESC LIMIT 20"""),
    ]:
        saida[nome] = linhas(await bloco(nome, sql, []))

    # Aprovados que nunca entraram: usuário ativo/aprovado sem login_sucesso
    # registrado desde que a auditoria existe (admin fora da lista).
    saida["nunca_entraram"] = linhas(await bloco("nunca_entraram", """
        SELECT u.nome, u.email, u.role AS papel, u.created_at AS criado_em
        FROM usuarios u
        WHERE u.ativo = true AND u.cadastro_status = 'aprovado' AND u.role <> 'admin'
          AND NOT EXISTS (SELECT 1 FROM eventos_auditoria e
                          WHERE e.tipo = 'login_sucesso' AND e.email = lower(u.email))
        ORDER BY u.created_at LIMIT 50""", [], com_args=False))

    # Ativos hoje/7/30 para os cartões, independente do filtro.
    ativos = await bloco("ativos_janelas", """
        SELECT
          count(DISTINCT email) FILTER (WHERE criado_em >= date_trunc('day', NOW() AT TIME ZONE 'America/Sao_Paulo') AT TIME ZONE 'America/Sao_Paulo') AS hoje,
          count(DISTINCT email) FILTER (WHERE criado_em >= NOW() - INTERVAL '7 days') AS dias7,
          count(DISTINCT email) FILTER (WHERE criado_em >= NOW() - INTERVAL '30 days') AS dias30
        FROM eventos_auditoria
        WHERE email IS NOT NULL AND tipo IN ('login_sucesso','logout','busca_banco',
          'busca_vade','pergunta_ia','questao_respondida','simulado_iniciado','simulado_concluido')""", [], com_args=False)
    saida["ativos_janelas"] = dict(ativos[0]) if ativos else {}
    return saida
