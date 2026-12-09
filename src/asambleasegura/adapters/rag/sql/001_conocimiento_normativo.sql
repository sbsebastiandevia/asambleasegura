-- Esquema PROVISIONAL del contexto Conocimiento Normativo (Rol C).
-- El esquema definitivo de PostgreSQL es responsabilidad de Laura (Rol B); este archivo
-- es el contrato mínimo que necesita el adaptador PostgresConocimiento y debe revisarse
-- e integrarse en sus migraciones. Ver docs/specs/rol-c/decisiones-provisionales.md (DP-02).

CREATE EXTENSION IF NOT EXISTS vector;
CREATE SCHEMA IF NOT EXISTS conocimiento;

CREATE TABLE IF NOT EXISTS conocimiento.documento_normativo (
    id              text        NOT NULL,
    version         text        NOT NULL,
    tipo            text        NOT NULL CHECK (tipo IN ('LEY', 'REGLAMENTO')),
    titulo          text        NOT NULL,
    huella_sha256   char(64)    NOT NULL,
    fuente          text        NOT NULL,
    fecha_consulta  text        NOT NULL,
    copropiedad_id  text,
    texto           text        NOT NULL,
    cargado_en      timestamptz NOT NULL DEFAULT now(),
    PRIMARY KEY (id, version)
);

CREATE TABLE IF NOT EXISTS conocimiento.fragmento_normativo (
    id                 text PRIMARY KEY,
    documento_id       text NOT NULL,
    version_documento  text NOT NULL,
    documento_titulo   text NOT NULL,
    tipo               text NOT NULL,
    huella_documento   char(64) NOT NULL,
    articulo           text NOT NULL,
    copropiedad_id     text,
    texto              text NOT NULL,
    embedding          vector(256) NOT NULL,
    FOREIGN KEY (documento_id, version_documento)
        REFERENCES conocimiento.documento_normativo (id, version)
);

-- Índice HNSW para similitud coseno (pgvector >= 0.5).
CREATE INDEX IF NOT EXISTS fragmento_embedding_hnsw
    ON conocimiento.fragmento_normativo USING hnsw (embedding vector_cosine_ops);
CREATE INDEX IF NOT EXISTS fragmento_copropiedad_idx
    ON conocimiento.fragmento_normativo (copropiedad_id);

CREATE TABLE IF NOT EXISTS conocimiento.regla_propia (
    id                  text PRIMARY KEY,
    copropiedad_id      text NOT NULL,
    documento_id        text NOT NULL,
    version_reglamento  text NOT NULL,
    tipo                text NOT NULL,
    asunto              text NOT NULL,
    descripcion         text NOT NULL,
    umbral_porcentaje   numeric(5, 2) CHECK (umbral_porcentaje IS NULL OR (umbral_porcentaje > 0 AND umbral_porcentaje <= 100)),
    estado              text NOT NULL CHECK (estado IN ('pendiente de confirmación', 'ambigua', 'confirmada', 'rechazada')),
    origen              text NOT NULL,
    observaciones       jsonb NOT NULL DEFAULT '[]',
    cita                jsonb NOT NULL,           -- fragmento, versión, huella, referencia, texto
    revisor             text,
    revisado_en         timestamptz,
    comentario_revision text,
    -- Invariante RF-02: una regla confirmada siempre tiene revisor humano y fecha.
    CONSTRAINT confirmada_con_revisor CHECK (
        estado NOT IN ('confirmada', 'rechazada') OR (revisor IS NOT NULL AND revisado_en IS NOT NULL)
    ),
    CONSTRAINT cita_con_texto CHECK (length(cita ->> 'texto') > 0)
);

CREATE INDEX IF NOT EXISTS regla_copropiedad_estado_idx
    ON conocimiento.regla_propia (copropiedad_id, version_reglamento, estado);

-- Vista del lenguaje publicado: lo único que debería leer el motor determinista.
CREATE OR REPLACE VIEW conocimiento.reglas_aplicables AS
    SELECT * FROM conocimiento.regla_propia WHERE estado = 'confirmada';
