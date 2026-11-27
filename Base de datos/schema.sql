-- ============================================================================
-- Esquema de base de datos — MVP de emparejamiento semántico
-- Proyecto: Modelo basado en embeddings de oraciones para el emparejamiento
--           semántico entre perfiles laborales y ofertas de empleo en el Perú
-- 
-- Alineado a:
--   - Arquitectura lógica (ArchiMate) y física del TI
--   - Plantillas canónicas del modelo (Memoria Técnica v2.0 + probar_modelo.py)
--   - RF-01, RF-02, RF-08 y Data Objects (Usuarios, Perfil, Catálogo, Vectores)
--
-- Uso: ejecutar en una base de datos PostgreSQL 15+ (recomendado 16 o 17).
-- Embeddings se guardan como float4[] (dim 384). pgvector queda como evolución.
-- ============================================================================

-- Opcional: crear la base de datos (ejecutar como superusuario si aún no existe)
-- CREATE DATABASE emparejamiento_semantico
--   WITH ENCODING 'UTF8'
--   LC_COLLATE = 'es_PE.UTF-8'
--   LC_CTYPE = 'es_PE.UTF-8'
--   TEMPLATE template0;

-- Conectarse a la base antes de continuar
-- \c emparejamiento_semantico

-- ---------------------------------------------------------------------------
-- 1. Usuarios (autenticación de postulantes — RF-01)
-- ---------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS usuarios (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    email           VARCHAR(255) NOT NULL UNIQUE,
    password_hash   VARCHAR(255) NOT NULL,
    nombre          VARCHAR(150),
    activo          BOOLEAN NOT NULL DEFAULT TRUE,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

COMMENT ON TABLE usuarios IS 'Postulantes registrados. Autenticación (RF-01).';
COMMENT ON COLUMN usuarios.password_hash IS 'Hash de contraseña (bcrypt/argon2). Nunca texto plano.';

-- ---------------------------------------------------------------------------
-- 2. Perfiles (formación + experiencia — RF-02)
-- ---------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS perfiles (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    usuario_id      UUID NOT NULL UNIQUE REFERENCES usuarios(id) ON DELETE CASCADE,
    formacion       TEXT,
    experiencia     TEXT,
    texto_canonico  TEXT GENERATED ALWAYS AS (
                        CASE
                            WHEN formacion IS NOT NULL AND experiencia IS NOT NULL
                                THEN 'Formacion: ' || formacion || '. Experiencia: ' || experiencia
                            WHEN formacion IS NOT NULL
                                THEN 'Formacion: ' || formacion
                            WHEN experiencia IS NOT NULL
                                THEN 'Experiencia: ' || experiencia
                            ELSE NULL
                        END
                    ) STORED,
    embedding       FLOAT4[],          -- vector de 384 dimensiones (normalizado)
    updated_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

COMMENT ON TABLE perfiles IS 'Perfil laboral del postulante. Solo formación y experiencia (RF-02).';
COMMENT ON COLUMN perfiles.texto_canonico IS 'Plantilla canónica con la que se entrenó el modelo.';
COMMENT ON COLUMN perfiles.embedding IS 'Embedding del texto canónico (dim 384). Se recalcula al actualizar el perfil.';

CREATE INDEX IF NOT EXISTS idx_perfiles_usuario ON perfiles(usuario_id);

-- ---------------------------------------------------------------------------
-- 3. Ofertas (catálogo MTPE — RF-08)
-- ---------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS ofertas (
    id              BIGINT PRIMARY KEY,          -- AVISOID original del MTPE
    titulo          TEXT,
    sector          TEXT,
    ocupacion       TEXT,                        -- puede ser NULL (14.9 % sin ESCO)
    competencias    TEXT,
    texto_canonico  TEXT NOT NULL,               -- plantilla: TÍTULO. Sector: … Ocupacion: … Competencias: …
    embedding       FLOAT4[],                    -- vector de 384 dimensiones (normalizado)
    fuente          VARCHAR(50) DEFAULT 'MTPE',
    fecha_ingesta   TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    activo          BOOLEAN NOT NULL DEFAULT TRUE
);

COMMENT ON TABLE ofertas IS 'Catálogo de ofertas de empleo (datos abiertos MTPE). Ingesta batch RF-08.';
COMMENT ON COLUMN ofertas.id IS 'AVISOID del corpus original (53 233 vacantes).';
COMMENT ON COLUMN ofertas.texto_canonico IS 'Texto canónico exacto usado para generar el embedding.';
COMMENT ON COLUMN ofertas.embedding IS 'Embedding precalculado (dim 384).';
COMMENT ON COLUMN ofertas.ocupacion IS 'Puede ser NULL. La plantilla canónica omite secciones vacías.';

CREATE INDEX IF NOT EXISTS idx_ofertas_activo ON ofertas(activo) WHERE activo = TRUE;
CREATE INDEX IF NOT EXISTS idx_ofertas_sector ON ofertas(sector);

-- ---------------------------------------------------------------------------
-- 4. Resultados de consulta (opcional para MVP — útil para auditoría y RNF-02)
-- ---------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS resultados_consulta (
    id              BIGSERIAL PRIMARY KEY,
    perfil_id       UUID NOT NULL REFERENCES perfiles(id) ON DELETE CASCADE,
    oferta_id       BIGINT NOT NULL REFERENCES ofertas(id) ON DELETE CASCADE,
    score           REAL NOT NULL,               -- similitud coseno
    rank            SMALLINT NOT NULL,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

COMMENT ON TABLE resultados_consulta IS 'Histórico opcional de rankings devueltos. Útil para auditoría y medición de latencia.';

CREATE INDEX IF NOT EXISTS idx_resultados_perfil ON resultados_consulta(perfil_id, created_at DESC);

-- ---------------------------------------------------------------------------
-- Trigger simple para updated_at (opcional, mejora trazabilidad)
-- ---------------------------------------------------------------------------
CREATE OR REPLACE FUNCTION set_updated_at()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = NOW();
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

DROP TRIGGER IF EXISTS trg_usuarios_updated ON usuarios;
CREATE TRIGGER trg_usuarios_updated
    BEFORE UPDATE ON usuarios
    FOR EACH ROW EXECUTE FUNCTION set_updated_at();

DROP TRIGGER IF EXISTS trg_perfiles_updated ON perfiles;
CREATE TRIGGER trg_perfiles_updated
    BEFORE UPDATE ON perfiles
    FOR EACH ROW EXECUTE FUNCTION set_updated_at();

-- ---------------------------------------------------------------------------
-- Fin del esquema
-- ---------------------------------------------------------------------------
-- Verificación rápida (ejecutar después):
-- \dt
-- SELECT COUNT(*) FROM ofertas;   -- debe ser 0 hasta que corra la ingesta
