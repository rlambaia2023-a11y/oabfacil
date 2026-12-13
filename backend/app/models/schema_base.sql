-- OAB Fácil — tabelas de base (usuários, turmas, mentoria, histórico, sistema).
-- Idempotente: roda a cada inicialização e não apaga nada.
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";

-- ── Usuários e acesso ───────────────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS usuarios (
    id               UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    nome             TEXT NOT NULL,
    email            TEXT UNIQUE NOT NULL,
    senha_hash       TEXT NOT NULL,
    role             TEXT NOT NULL DEFAULT 'aluno' CHECK (role IN ('admin', 'professor', 'mentor', 'aluno')),
    ativo            BOOLEAN NOT NULL DEFAULT true,
    bio              TEXT,
    avatar_url       TEXT,
    cadastro_status  TEXT NOT NULL DEFAULT 'aprovado',
    email_confirmado BOOLEAN NOT NULL DEFAULT TRUE,
    created_at       TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at       TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS idx_usuarios_role ON usuarios(role);

CREATE TABLE IF NOT EXISTS email_codigos (
    usuario_id   UUID PRIMARY KEY REFERENCES usuarios(id) ON DELETE CASCADE,
    codigo_hash  TEXT NOT NULL,
    expira_em    TIMESTAMPTZ NOT NULL,
    tentativas   INT NOT NULL DEFAULT 0,
    enviado_em   TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS webauthn_credentials (
    id              UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    usuario_id      UUID NOT NULL REFERENCES usuarios(id) ON DELETE CASCADE,
    credential_id   TEXT NOT NULL UNIQUE,
    public_key      BYTEA NOT NULL,
    sign_count      BIGINT NOT NULL DEFAULT 0,
    device_name     TEXT,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS idx_webauthn_usuario ON webauthn_credentials(usuario_id);

-- Progresso e preferências do aluno (data da prova, área da 2ª fase etc.)
CREATE TABLE IF NOT EXISTS banco_aluno (
    id              UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    usuario_id      UUID UNIQUE NOT NULL REFERENCES usuarios(id) ON DELETE CASCADE,
    sessoes         INT NOT NULL DEFAULT 0,
    acertos         INT NOT NULL DEFAULT 0,
    total           INT NOT NULL DEFAULT 0,
    preferencias    JSONB DEFAULT '{}',
    notas           TEXT,
    updated_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS banco_professor (
    id              UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    usuario_id      UUID UNIQUE NOT NULL REFERENCES usuarios(id) ON DELETE CASCADE,
    especialidades  TEXT[] DEFAULT '{}',
    turmas          TEXT[] DEFAULT '{}',
    materiais       JSONB DEFAULT '[]',
    notas_admin     TEXT,
    updated_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- ── Turmas com código de convite ───────────────────────────────────────────
CREATE TABLE IF NOT EXISTS turmas (
    id          UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    nome        TEXT NOT NULL,
    codigo      TEXT NOT NULL UNIQUE,
    criada_por  UUID REFERENCES usuarios(id) ON DELETE SET NULL,
    ativa       BOOLEAN NOT NULL DEFAULT TRUE,
    created_at  TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE TABLE IF NOT EXISTS turma_membros (
    turma_id    UUID NOT NULL REFERENCES turmas(id) ON DELETE CASCADE,
    usuario_id  UUID NOT NULL REFERENCES usuarios(id) ON DELETE CASCADE,
    papel       TEXT NOT NULL CHECK (papel IN ('aluno', 'docente')),
    entrou_em   TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    PRIMARY KEY (turma_id, usuario_id)
);
CREATE INDEX IF NOT EXISTS idx_turma_membros_usuario ON turma_membros(usuario_id);

-- ── Mentoria ao vivo ───────────────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS salas_mentoria (
    id                UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    nome              TEXT NOT NULL,
    jitsi_room_id     TEXT UNIQUE NOT NULL,
    criada_por        UUID REFERENCES usuarios(id) ON DELETE SET NULL,
    max_participantes INT NOT NULL DEFAULT 12,
    ativa             BOOLEAN NOT NULL DEFAULT true,
    link_externo      TEXT,
    created_at        TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS aulas_mentoria (
    id              UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    usuario_id      UUID NOT NULL REFERENCES usuarios(id) ON DELETE CASCADE,
    sala_id         UUID REFERENCES salas_mentoria(id) ON DELETE SET NULL,
    professor_id    UUID REFERENCES usuarios(id) ON DELETE SET NULL,
    titulo          TEXT NOT NULL,
    assunto         TEXT,
    descricao       TEXT,
    data_aula       TIMESTAMPTZ NOT NULL,
    duracao_min     INT DEFAULT 60,
    status          TEXT DEFAULT 'assistida',
    anotacoes       TEXT,
    arquivos_url    TEXT[],
    avaliacao       INT,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS idx_aulas_usuario   ON aulas_mentoria(usuario_id, data_aula DESC);
CREATE INDEX IF NOT EXISTS idx_aulas_professor ON aulas_mentoria(professor_id);
CREATE INDEX IF NOT EXISTS idx_aulas_sala      ON aulas_mentoria(sala_id);

CREATE TABLE IF NOT EXISTS mentoria_assuntos (
    id              UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    titulo          TEXT NOT NULL,
    descricao       TEXT,
    area_id         SMALLINT,
    ordem           INT DEFAULT 0,
    ativo           BOOLEAN DEFAULT TRUE,
    criado_por      UUID REFERENCES usuarios(id),
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS mentoria_anotacoes (
    id          UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    aluno_id    UUID NOT NULL REFERENCES usuarios(id) ON DELETE CASCADE,
    autor_id    UUID REFERENCES usuarios(id) ON DELETE SET NULL,
    texto       TEXT NOT NULL,
    created_at  TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS idx_anot_aluno ON mentoria_anotacoes(aluno_id, created_at DESC);

-- ── Histórico de estudo ────────────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS atividades_usuario (
    id          UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    usuario_id  UUID NOT NULL REFERENCES usuarios(id) ON DELETE CASCADE,
    tipo        TEXT NOT NULL,
    area_id     SMALLINT,
    topico      TEXT,
    titulo      TEXT,
    detalhe     JSONB NOT NULL DEFAULT '{}',
    created_at  TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS idx_ativ_usuario_data ON atividades_usuario(usuario_id, created_at DESC);
CREATE INDEX IF NOT EXISTS idx_ativ_tipo         ON atividades_usuario(tipo);

CREATE TABLE IF NOT EXISTS cronogramas (
    id            UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    usuario_id    UUID NOT NULL REFERENCES usuarios(id) ON DELETE CASCADE,
    semana_inicio DATE NOT NULL,
    config        JSONB NOT NULL DEFAULT '{}',
    plano         JSONB NOT NULL DEFAULT '[]',
    created_at    TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at    TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    UNIQUE (usuario_id, semana_inicio)
);

-- ── Sistema ────────────────────────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS config_sistema (
    chave         TEXT PRIMARY KEY,
    valor         TEXT,
    atualizado_em TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS pergunte_ia (
    id          UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    usuario_id  UUID NOT NULL REFERENCES usuarios(id) ON DELETE CASCADE,
    pergunta    TEXT NOT NULL,
    resposta    TEXT NOT NULL,
    fontes      JSONB NOT NULL DEFAULT '[]',
    origem      TEXT,
    created_at  TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS idx_pergunte_ia_usuario ON pergunte_ia(usuario_id, created_at DESC);

CREATE TABLE IF NOT EXISTS backup_log (
  id            BIGSERIAL PRIMARY KEY,
  origem        TEXT NOT NULL,
  tamanho_bytes BIGINT,
  total_linhas  BIGINT,
  ok            BOOLEAN NOT NULL DEFAULT true,
  detalhe       TEXT,
  criado_em     TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS idx_backup_log_criado ON backup_log (criado_em DESC);
