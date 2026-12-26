-- Auditoria de acesso e uso do OAB Fácil (26/12/2026): quem entrou, o que
-- buscou/respondeu e buscas sem resultado, para direcionar o que criar.
-- EXCLUSIVAMENTE ADITIVO e idempotente: só a tabela própria dos eventos,
-- sem FK para usuarios (excluir conta não apaga nem trava o histórico).
-- A garantia de verdade é services/auditoria.py:garantir_tabela(), comando
-- a comando, que também completa tabela antiga/parcial. Este arquivo é o
-- mesmo DDL para a subida/migração. Falha ao gravar nunca quebra login,
-- busca nem questão. Nunca senha/token/código; IP só como hash.
-- Retenção: eventos crus por ~180 dias, limpeza manual do master:
--   DELETE FROM eventos_auditoria WHERE criado_em < NOW() - INTERVAL '180 days';

CREATE TABLE IF NOT EXISTS eventos_auditoria (
    id          BIGSERIAL PRIMARY KEY,
    criado_em   TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    usuario_id  UUID,
    email       TEXT,
    papel       TEXT,
    tipo        TEXT NOT NULL,
    detalhe     JSONB NOT NULL DEFAULT '{}'::jsonb,
    ip_hash     TEXT,
    dispositivo TEXT,
    sessao_id   TEXT
);
ALTER TABLE eventos_auditoria ADD COLUMN IF NOT EXISTS criado_em TIMESTAMPTZ NOT NULL DEFAULT NOW();
ALTER TABLE eventos_auditoria ADD COLUMN IF NOT EXISTS usuario_id UUID;
ALTER TABLE eventos_auditoria ADD COLUMN IF NOT EXISTS email TEXT;
ALTER TABLE eventos_auditoria ADD COLUMN IF NOT EXISTS papel TEXT;
ALTER TABLE eventos_auditoria ADD COLUMN IF NOT EXISTS tipo TEXT;
ALTER TABLE eventos_auditoria ADD COLUMN IF NOT EXISTS detalhe JSONB NOT NULL DEFAULT '{}'::jsonb;
ALTER TABLE eventos_auditoria ADD COLUMN IF NOT EXISTS ip_hash TEXT;
ALTER TABLE eventos_auditoria ADD COLUMN IF NOT EXISTS dispositivo TEXT;
ALTER TABLE eventos_auditoria ADD COLUMN IF NOT EXISTS sessao_id TEXT;
CREATE INDEX IF NOT EXISTS idx_eventos_auditoria_criado ON eventos_auditoria(criado_em DESC);
CREATE INDEX IF NOT EXISTS idx_eventos_auditoria_tipo_criado ON eventos_auditoria(tipo, criado_em DESC);
CREATE INDEX IF NOT EXISTS idx_eventos_auditoria_email_criado ON eventos_auditoria(email, criado_em DESC);
