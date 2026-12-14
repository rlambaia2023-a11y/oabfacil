-- OAB Fácil — 1ª e 2ª fase do Exame de Ordem. Idempotente.
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";

-- ═══════════════════════════ 1ª FASE (objetiva) ═══════════════════════════
-- As 20 disciplinas e quantas questões cada uma costuma ter nas 80 da prova
CREATE TABLE IF NOT EXISTS oab_disciplinas (
    id              SMALLINT PRIMARY KEY,
    slug            TEXT UNIQUE NOT NULL,
    nome            TEXT NOT NULL,
    questoes_prova  SMALLINT NOT NULL,
    ordem           SMALLINT NOT NULL
);

-- Banco de questões (4 alternativas, padrão FGV)
CREATE TABLE IF NOT EXISTS oab_questoes (
    id              UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    disciplina_id   SMALLINT NOT NULL REFERENCES oab_disciplinas(id),
    topico          TEXT,
    fonte           TEXT NOT NULL DEFAULT 'inedita' CHECK (fonte IN ('fgv', 'inedita', 'ia', 'professor')),
    exame           TEXT,                 -- ex.: "XLII Exame" quando for questão de prova
    dificuldade     TEXT NOT NULL DEFAULT 'medio' CHECK (dificuldade IN ('facil', 'medio', 'dificil')),
    enunciado       TEXT NOT NULL,
    alternativa_a   TEXT NOT NULL,
    alternativa_b   TEXT NOT NULL,
    alternativa_c   TEXT NOT NULL,
    alternativa_d   TEXT NOT NULL,
    gabarito        CHAR(1) NOT NULL CHECK (gabarito IN ('A', 'B', 'C', 'D')),
    explicacao      TEXT NOT NULL,
    fundamento      TEXT,                 -- artigo de lei / súmula
    revisada        BOOLEAN NOT NULL DEFAULT FALSE,   -- conferida por professor
    ativo           BOOLEAN NOT NULL DEFAULT TRUE,
    total_respostas INT NOT NULL DEFAULT 0,
    total_acertos   INT NOT NULL DEFAULT 0,
    criada_por      UUID REFERENCES usuarios(id) ON DELETE SET NULL,
    hash_enunciado  TEXT UNIQUE,          -- evita a mesma questão duas vezes
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
-- comentário de cada alternativa: {"A": "...", "B": ..., "C": ..., "D": ...}
ALTER TABLE oab_questoes ADD COLUMN IF NOT EXISTS comentarios JSONB;
-- macete: dica mnemônica rápida; dicas_eliminacao: como descartar cada alternativa errada
ALTER TABLE oab_questoes ADD COLUMN IF NOT EXISTS macete TEXT;
ALTER TABLE oab_questoes ADD COLUMN IF NOT EXISTS dicas_eliminacao JSONB; -- {"A":"...","B":"...","C":"...","D":"..."}
ALTER TABLE oab_questoes ADD COLUMN IF NOT EXISTS numero_questao SMALLINT; -- posição na prova (1-80)
CREATE INDEX IF NOT EXISTS idx_oab_questoes_disc ON oab_questoes(disciplina_id) WHERE ativo;
CREATE INDEX IF NOT EXISTS idx_oab_questoes_exame ON oab_questoes(exame) WHERE exame IS NOT NULL;

-- ═══════════════════════ PROVAS ANTIGAS (catálogo por exame) ════════════════════════
CREATE TABLE IF NOT EXISTS provas_antigas (
    id          SERIAL PRIMARY KEY,
    exame       TEXT UNIQUE NOT NULL,       -- "XLII Exame", "XLI Exame" …
    numero      SMALLINT NOT NULL,          -- 42, 41 …
    ano         SMALLINT NOT NULL,
    semestre    SMALLINT NOT NULL DEFAULT 1 CHECK (semestre IN (1,2)),
    aplicada_em DATE,
    total_questoes SMALLINT NOT NULL DEFAULT 80,
    taxa_aprovacao NUMERIC(5,2),            -- % de aprovados naquele exame
    observacoes TEXT,
    importada   BOOLEAN NOT NULL DEFAULT FALSE,
    created_at  TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS idx_provas_antigas_numero ON provas_antigas(numero DESC);

-- Estatísticas de frequência de tópicos (atualizada ao importar prova)
CREATE TABLE IF NOT EXISTS oab_topicos_frequencia (
    disciplina_id SMALLINT NOT NULL REFERENCES oab_disciplinas(id),
    topico        TEXT NOT NULL,
    total_aparicoes INT NOT NULL DEFAULT 0,
    ultimo_exame  TEXT,
    PRIMARY KEY (disciplina_id, topico)
);

-- Simulados: por matéria (treino cronometrado) ou completo (80 questões / 5 h)
CREATE TABLE IF NOT EXISTS oab_simulados (
    id                UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    usuario_id        UUID NOT NULL REFERENCES usuarios(id) ON DELETE CASCADE,
    modo              TEXT NOT NULL CHECK (modo IN ('materia', 'completo', 'personalizado')),
    disciplina_id     SMALLINT REFERENCES oab_disciplinas(id),
    total_questoes    INT NOT NULL,
    minutos           INT NOT NULL,
    status            TEXT NOT NULL DEFAULT 'preparando',  -- preparando | pronto | em_andamento | concluido | cancelado | erro
    preparo           JSONB NOT NULL DEFAULT '{}',
    iniciado_em       TIMESTAMPTZ,
    concluido_em      TIMESTAMPTZ,
    total_respondidas INT,
    total_acertos     INT,
    nota_percentual   NUMERIC(5,2),
    aprovado          BOOLEAN,
    created_at        TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    atualizado_em     TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS idx_oab_sim_usuario ON oab_simulados(usuario_id, created_at DESC);

CREATE TABLE IF NOT EXISTS oab_simulado_itens (
    id            UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    simulado_id   UUID NOT NULL REFERENCES oab_simulados(id) ON DELETE CASCADE,
    ordem         INT NOT NULL,
    questao_id    UUID NOT NULL REFERENCES oab_questoes(id) ON DELETE CASCADE,
    disciplina_id SMALLINT NOT NULL,
    resposta      CHAR(1),
    marcada       BOOLEAN NOT NULL DEFAULT FALSE,
    respondida_em TIMESTAMPTZ,
    UNIQUE (simulado_id, ordem)
);
DROP INDEX IF EXISTS idx_oab_itens_sim;   -- duplicava o índice da UNIQUE (simulado_id, ordem)

-- Toda resposta dada (treino ou simulado) — base do histórico e do desempenho
CREATE TABLE IF NOT EXISTS oab_respostas (
    id             UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    usuario_id     UUID NOT NULL REFERENCES usuarios(id) ON DELETE CASCADE,
    questao_id     UUID REFERENCES oab_questoes(id) ON DELETE SET NULL,
    disciplina_id  SMALLINT,
    simulado_id    UUID REFERENCES oab_simulados(id) ON DELETE CASCADE,
    resposta       CHAR(1),
    gabarito       CHAR(1),
    correta        BOOLEAN NOT NULL DEFAULT FALSE,
    topico         TEXT,
    tempo_segundos INT,
    created_at     TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS idx_oab_resp_usuario ON oab_respostas(usuario_id, created_at DESC);
CREATE INDEX IF NOT EXISTS idx_oab_resp_questao ON oab_respostas(questao_id);

-- Resumos de cada matéria (gerados pela IA ou escritos pelo professor), um por tópico
CREATE TABLE IF NOT EXISTS oab_resumos (
    id            UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    disciplina_id SMALLINT NOT NULL REFERENCES oab_disciplinas(id),
    topico        TEXT NOT NULL,
    conteudo      TEXT NOT NULL,
    fonte         TEXT NOT NULL DEFAULT 'ia',
    created_at    TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    UNIQUE (disciplina_id, topico)
);

-- ═══════════════════════ 2ª FASE (prático-profissional) ═══════════════════════
CREATE TABLE IF NOT EXISTS oab_areas_2fase (
    id    SMALLINT PRIMARY KEY,
    slug  TEXT UNIQUE NOT NULL,
    nome  TEXT NOT NULL
);

-- Propostas: peça profissional (vale 5,0) ou questão discursiva (vale 1,25)
CREATE TABLE IF NOT EXISTS oab_2f_propostas (
    id            UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    area_id       SMALLINT NOT NULL REFERENCES oab_areas_2fase(id),
    tipo          TEXT NOT NULL CHECK (tipo IN ('peca', 'discursiva')),
    titulo        TEXT NOT NULL,
    enunciado     TEXT NOT NULL,
    peca_esperada TEXT,                     -- só para peça: ex. "Apelação (art. 593, I, CPP)"
    espelho       JSONB NOT NULL DEFAULT '[]',  -- [{item, pontos, palavras_chave}]
    valor         NUMERIC(4,2) NOT NULL,
    fonte         TEXT NOT NULL DEFAULT 'inedita' CHECK (fonte IN ('fgv', 'inedita', 'ia', 'professor')),
    exame         TEXT,
    ativo         BOOLEAN NOT NULL DEFAULT TRUE,
    criada_por    UUID REFERENCES usuarios(id) ON DELETE SET NULL,
    hash_titulo   TEXT UNIQUE,
    created_at    TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS idx_2f_prop_area ON oab_2f_propostas(area_id, tipo) WHERE ativo;
-- Provas oficiais (FGV): texto publicado no padrão de respostas, exibido depois do envio
ALTER TABLE oab_2f_propostas ADD COLUMN IF NOT EXISTS gabarito_comentado TEXT;
ALTER TABLE oab_2f_propostas ADD COLUMN IF NOT EXISTS distribuicao_pontos TEXT;
ALTER TABLE oab_2f_propostas ADD COLUMN IF NOT EXISTS fonte_url TEXT;
ALTER TABLE oab_2f_propostas ADD COLUMN IF NOT EXISTS observacao TEXT;
ALTER TABLE oab_2f_propostas ADD COLUMN IF NOT EXISTS exame_numero SMALLINT;
ALTER TABLE oab_2f_propostas ADD COLUMN IF NOT EXISTS numero_questao SMALLINT;  -- 0 = peça, 1-4 = questões
CREATE INDEX IF NOT EXISTS idx_2f_prop_exame ON oab_2f_propostas(area_id, exame_numero) WHERE fonte = 'fgv';

-- Simulado da 2ª fase: 1 peça + 4 discursivas em 5 horas
CREATE TABLE IF NOT EXISTS oab_2f_simulados (
    id            UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    usuario_id    UUID NOT NULL REFERENCES usuarios(id) ON DELETE CASCADE,
    area_id       SMALLINT NOT NULL REFERENCES oab_areas_2fase(id),
    minutos       INT NOT NULL DEFAULT 300,
    status        TEXT NOT NULL DEFAULT 'em_andamento',  -- em_andamento | entregue | corrigido | cancelado
    iniciado_em   TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    entregue_em   TIMESTAMPTZ,
    nota_final    NUMERIC(4,2),
    aprovado      BOOLEAN,
    created_at    TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- Resposta do aluno a uma proposta (avulsa ou dentro de um simulado)
CREATE TABLE IF NOT EXISTS oab_2f_respostas (
    id               UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    usuario_id       UUID NOT NULL REFERENCES usuarios(id) ON DELETE CASCADE,
    proposta_id      UUID NOT NULL REFERENCES oab_2f_propostas(id) ON DELETE CASCADE,
    simulado_id      UUID REFERENCES oab_2f_simulados(id) ON DELETE CASCADE,
    ordem            SMALLINT,               -- 0 = peça, 1..4 = questões (no simulado)
    texto            TEXT NOT NULL DEFAULT '',
    status           TEXT NOT NULL DEFAULT 'rascunho',  -- rascunho | enviada | corrigida_ia | revisada | erro_correcao
    iniciada_em      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    enviada_em       TIMESTAMPTZ,
    nota_ia          NUMERIC(4,2),
    correcao_ia      JSONB,                  -- {itens:[{item,pontos_max,pontos,comentario}], peca_correta, comentario_geral}
    nota_final       NUMERIC(4,2),
    comentario_mentor TEXT,
    revisado_por     UUID REFERENCES usuarios(id) ON DELETE SET NULL,
    revisado_em      TIMESTAMPTZ,
    atualizado_em    TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS idx_2f_resp_usuario ON oab_2f_respostas(usuario_id, atualizado_em DESC);
CREATE INDEX IF NOT EXISTS idx_2f_resp_status  ON oab_2f_respostas(status);
CREATE UNIQUE INDEX IF NOT EXISTS uq_2f_resp_sim_ordem ON oab_2f_respostas(simulado_id, ordem) WHERE simulado_id IS NOT NULL;

-- ═══════════════════════ Plano de estudos e caderno de erros ═══════════════════════
CREATE TABLE IF NOT EXISTS oab_plano_tarefas (
    usuario_id   UUID NOT NULL REFERENCES usuarios(id) ON DELETE CASCADE,
    plano        TEXT NOT NULL,
    tarefa_id    TEXT NOT NULL,
    concluida_em TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    PRIMARY KEY (usuario_id, plano, tarefa_id)
);

-- Questões erradas: voltam em revisão 1, 3 e 7 dias depois do erro
CREATE TABLE IF NOT EXISTS oab_caderno (
    usuario_id     UUID NOT NULL REFERENCES usuarios(id) ON DELETE CASCADE,
    questao_id     UUID NOT NULL REFERENCES oab_questoes(id) ON DELETE CASCADE,
    primeiro_erro  TIMESTAMPTZ NOT NULL,
    revisoes       SMALLINT NOT NULL DEFAULT 0,
    ultima_revisao TIMESTAMPTZ,
    anotacao       TEXT,
    PRIMARY KEY (usuario_id, questao_id)
);

-- ═══════════════════════ Mapa do Vade: treino de busca na lei seca ═══════════════════════
CREATE TABLE IF NOT EXISTS oab_vade_treinos (
    id         BIGSERIAL PRIMARY KEY,
    usuario_id UUID NOT NULL REFERENCES usuarios(id) ON DELETE CASCADE,
    area       TEXT NOT NULL,
    item_id    TEXT NOT NULL,
    segundos   NUMERIC(6,1) NOT NULL CHECK (segundos >= 0 AND segundos <= 3600),
    acertou    BOOLEAN NOT NULL,
    criado_em  TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS idx_vade_treinos_usuario ON oab_vade_treinos(usuario_id, area, criado_em DESC);

-- Cruzamentos das provas anteriores ("Dicas para passar"): cada previsão fica salva com a data em que foi feita
CREATE TABLE IF NOT EXISTS oab_cruzamentos (
    id          UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    criado_em   TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    concluido_em TIMESTAMPTZ,
    pedido_por  UUID,
    status      TEXT NOT NULL DEFAULT 'processando' CHECK (status IN ('processando', 'pronto', 'erro')),
    resumo      JSONB,      -- provas e questões usadas + as apostas principais (lista do Histórico)
    dados       JSONB,      -- previsão completa, sem os dados do aluno
    erro        TEXT
);
CREATE INDEX IF NOT EXISTS idx_cruzamentos_data ON oab_cruzamentos(status, criado_em DESC);
