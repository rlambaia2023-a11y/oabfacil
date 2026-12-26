import asyncio
import logging
import os
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api import auth, admin, auditoria, video, mentoria, historico, cronograma, turmas, pergunte_ia, primeira_fase, segunda_fase, plano, vade, provas_antigas
from app.migrate import run_migrations

import sys

# Logs no stdout: o Railway marca tudo que sai no stderr como "error", o que escondia os erros reais
logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s", stream=sys.stdout)
for _nome in ("uvicorn", "uvicorn.error", "uvicorn.access"):
    _lg = logging.getLogger(_nome)
    _lg.handlers = []
    _lg.propagate = True
logging.getLogger("httpx").setLevel(logging.WARNING)
logging.getLogger("google_genai.models").setLevel(logging.WARNING)
logger = logging.getLogger(__name__)


async def _seed_admin():
    """Cria usuário master se ainda não existir. Lê credenciais de env vars."""
    master_email = os.getenv("MASTER_EMAIL", "").strip().lower()
    master_senha = os.getenv("MASTER_SENHA", "").strip()
    if not master_email or not master_senha:
        logger.warning("MASTER_EMAIL / MASTER_SENHA não configurados — seed admin ignorado")
        return

    from app.services.db import get_pool
    from passlib.context import CryptContext

    pool = await get_pool()
    if not pool:
        logger.warning("Banco indisponível — seed admin ignorado")
        return

    exists = await pool.fetchval(
        "SELECT id FROM usuarios WHERE email = $1", master_email
    )
    if exists:
        logger.info("Admin já existe: %s", master_email)
        return

    pwd_ctx = CryptContext(schemes=["bcrypt"], deprecated="auto")
    h = pwd_ctx.hash(master_senha)
    await pool.execute(
        "INSERT INTO usuarios (nome, email, senha_hash, role) VALUES ($1, $2, $3, 'admin')",
        "Administrador Master", master_email, h,
    )
    logger.info("Usuário admin criado: %s", master_email)


async def _trocar_para_banco_novo():
    """NOVO_DATABASE_URL: copia os dados uma única vez e passa a usar o banco novo (com disco e backup)."""
    novo = os.getenv("NOVO_DATABASE_URL", "").strip()
    antigo = os.getenv("DATABASE_URL", "").strip()
    if not novo or novo == antigo:
        return
    from app.services import migracao_banco
    try:
        if await migracao_banco.ja_migrado(novo):
            logger.info("Banco novo já migrado — usando o banco novo.")
            os.environ["DATABASE_URL"] = novo
            return
        await run_migrations(novo)          # cria as tabelas no banco novo
        if antigo and await migracao_banco.copiar(antigo, novo):
            os.environ["DATABASE_URL"] = novo
            logger.info("Sistema passou a usar o banco novo.")
    except Exception as exc:
        logger.error("Não foi possível usar o banco novo (continua no antigo): %s", exc)


@asynccontextmanager
async def lifespan(app: FastAPI):
    await _trocar_para_banco_novo()
    await run_migrations()
    try:
        from app.services import auditoria as _auditoria
        from app.services.db import get_pool as _gp_aud
        await _auditoria.garantir_tabela(await _gp_aud())
    except Exception as exc:
        logger.warning("Auditoria: garantia da tabela na subida falhou: %s", exc)
    await _seed_admin()
    from app.services.db import get_pool as _gp
    pool = await _gp()
    if pool:
        try:
            from app.services.oab import semear
            await semear(pool)
        except Exception as exc:
            logger.error("Carga inicial do OAB Fácil falhou: %s", exc)
        segunda_fase.retomar_correcoes_pendentes(pool)
    from app.services.backup import rotina_diaria
    from app.services.db import get_pool
    tarefa_backup = asyncio.create_task(rotina_diaria(get_pool))
    yield
    tarefa_backup.cancel()


# Documentação automática da API (/docs, /redoc, /openapi.json) só fica aberta com DOCS_PUBLICAS=1:
# em produção ela mostrava a lista completa de rotas para qualquer pessoa.
_docs = os.getenv("DOCS_PUBLICAS", "") == "1"

app = FastAPI(
    docs_url="/docs" if _docs else None,
    redoc_url="/redoc" if _docs else None,
    openapi_url="/openapi.json" if _docs else None,
    title="OAB Fácil API",
    description="Backend do OAB Fácil — mentoria para a 1ª e a 2ª fase do Exame de Ordem",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:3000",
        "https://oabfacil.vercel.app",
        *[o.strip() for o in os.getenv("CORS_EXTRA", "").split(",") if o.strip()],
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router,       prefix="/api/auth",        tags=["autenticação"])
app.include_router(admin.router,      prefix="/api/admin",       tags=["admin"])
app.include_router(auditoria.router,  prefix="/api/auditoria",   tags=["auditoria"])
app.include_router(video.router,      prefix="/api/video",       tags=["mentoria vídeo"])
app.include_router(mentoria.router,   prefix="/api/mentoria",    tags=["mentoria"])
app.include_router(historico.router,  prefix="/api/historico",   tags=["histórico"])
app.include_router(cronograma.router, prefix="/api/cronograma",  tags=["cronograma"])
app.include_router(turmas.router,     prefix="/api/turmas",      tags=["turmas"])
app.include_router(pergunte_ia.router, prefix="/api/pergunte-ia", tags=["tira-dúvidas"])
app.include_router(vade.router,         prefix="/api/oab/vade",  tags=["mapa do vade"])
app.include_router(segunda_fase.router, prefix="/api/oab/segunda-fase", tags=["2ª fase"])
app.include_router(plano.router,       prefix="/api/oab",       tags=["plano e caderno de erros"])
app.include_router(primeira_fase.router, prefix="/api/oab",       tags=["1ª fase"])
app.include_router(provas_antigas.router, prefix="/api/oab/provas-antigas", tags=["provas antigas"])


@app.get("/health")
async def health():
    return {"status": "ok", "version": "1.0.0", "app": "OAB Fácil"}
