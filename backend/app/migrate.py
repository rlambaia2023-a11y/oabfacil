"""Runs SQL migrations on startup — idempotent, safe to repeat."""
import logging
import os
from pathlib import Path

import asyncpg

logger = logging.getLogger(__name__)

MODELS_DIR = Path(__file__).parent / "models"
SQL_FILES = [
    "schema_base.sql",   # usuários, turmas, mentoria, histórico, sistema
    "schema_oab.sql",    # 1ª e 2ª fase do Exame de Ordem
    "schema_auditoria.sql",  # auditoria de acesso e uso (aditivo)
]

# (todos os arquivos são idempotentes — rodam a cada inicialização)
BASE_SCHEMAS: dict[str, str] = {}


async def run_migrations(db_url: str | None = None):
    db_url = db_url or os.getenv("DATABASE_URL")
    if not db_url:
        logger.warning("DATABASE_URL not set — skipping migrations")
        return

    # asyncpg expects postgresql:// not postgres://
    db_url = db_url.replace("postgres://", "postgresql://", 1)

    try:
        conn = await asyncpg.connect(db_url)
    except Exception as exc:
        logger.error("Could not connect to database for migrations: %s", exc)
        return

    try:
        for fname in SQL_FILES:
            sql_path = MODELS_DIR / fname
            if not sql_path.exists():
                logger.warning("Migration file not found: %s", sql_path)
                continue
            sentinela = BASE_SCHEMAS.get(fname)
            if sentinela and await conn.fetchval("SELECT to_regclass($1) IS NOT NULL", sentinela):
                logger.info("Skipped %s (já aplicado)", fname)
                continue
            sql = sql_path.read_text(encoding="utf-8")
            try:
                await conn.execute(sql)
                logger.info("Applied %s", fname)
            except Exception as exc:
                # Many statements use IF NOT EXISTS; log but don't abort
                logger.warning("Error in %s (may be safe to ignore): %s", fname, exc)
    finally:
        await conn.close()
