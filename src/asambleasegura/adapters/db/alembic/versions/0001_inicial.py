"""Migración inicial: esquema de AsambleaSegura (PostgreSQL 16 + pgvector).

Crea la extensión ``vector``, las tablas de los cuatro agregados y los
invariantes que no pueden expresarse con un ``CHECK`` de una sola fila:

- Suma de coeficientes de las unidades de una copropiedad = 100 % (± 0,01),
  validada con un trigger diferido ``CONSTRAINT TRIGGER`` a fin de transacción.
- Inmutabilidad de una auditoría ``emitida`` (y de sus hallazgos) mediante
  triggers que rechazan UPDATE/DELETE una vez emitida.

Revision ID: 0001_inicial
Revises:
Create Date: 2025-01-01 00:00:00.000000
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from pgvector.sqlalchemy import Vector
from sqlalchemy.dialects import postgresql

# Identificadores de la revisión usados por Alembic.
revision: str = "0001_inicial"
down_revision: str | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

EMBEDDING_DIM = 1536

# Enumeraciones nativas de PostgreSQL.
estado_regla = postgresql.ENUM(
    "pendiente", "confirmada", "rechazada", name="estado_regla"
)
tipo_asamblea = postgresql.ENUM("ordinaria", "extraordinaria", name="tipo_asamblea")
modalidad_asamblea = postgresql.ENUM(
    "presencial", "no_presencial", "mixta", name="modalidad_asamblea"
)
veredicto = postgresql.ENUM("valida", "impugnable", "nula", name="veredicto")
nivel_riesgo = postgresql.ENUM("bajo", "medio", "alto", name="nivel_riesgo")
estado_auditoria = postgresql.ENUM("borrador", "emitida", name="estado_auditoria")


def upgrade() -> None:
    bind = op.get_bind()

    # pgvector debe existir antes de crear la columna Vector.
    op.execute("CREATE EXTENSION IF NOT EXISTS vector")

    # Tipos enum.
    for enum_type in (
        estado_regla,
        tipo_asamblea,
        modalidad_asamblea,
        veredicto,
        nivel_riesgo,
        estado_auditoria,
    ):
        enum_type.create(bind, checkfirst=True)

    # --------------------------------------------------------------------- #
    # Copropiedad
    # --------------------------------------------------------------------- #
    op.create_table(
        "copropiedad",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("nombre", sa.String(length=255), nullable=False),
        sa.Column(
            "creada_en",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
    )

    op.create_table(
        "propietario",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("copropiedad_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("nombre", sa.String(length=255), nullable=False),
        sa.Column("direccion_notificacion", sa.Text(), nullable=True),
        sa.ForeignKeyConstraint(
            ["copropiedad_id"], ["copropiedad.id"], ondelete="CASCADE"
        ),
    )
    op.create_index("ix_propietario_copropiedad_id", "propietario", ["copropiedad_id"])

    op.create_table(
        "unidad_privada",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("copropiedad_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("propietario_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("identificador", sa.String(length=64), nullable=False),
        sa.Column("coeficiente", sa.Numeric(precision=7, scale=4), nullable=False),
        sa.Column(
            "en_mora", sa.Boolean(), nullable=False, server_default=sa.false()
        ),
        sa.ForeignKeyConstraint(
            ["copropiedad_id"], ["copropiedad.id"], ondelete="CASCADE"
        ),
        sa.ForeignKeyConstraint(
            ["propietario_id"], ["propietario.id"], ondelete="SET NULL"
        ),
        sa.UniqueConstraint(
            "copropiedad_id", "identificador", name="uq_unidad_identificador"
        ),
        sa.CheckConstraint(
            "coeficiente > 0 AND coeficiente <= 100",
            name="ck_unidad_coeficiente_rango",
        ),
    )
    op.create_index(
        "ix_unidad_privada_copropiedad_id", "unidad_privada", ["copropiedad_id"]
    )
    op.create_index(
        "ix_unidad_privada_propietario_id", "unidad_privada", ["propietario_id"]
    )

    # --------------------------------------------------------------------- #
    # Reglamento versionado
    # --------------------------------------------------------------------- #
    op.create_table(
        "reglamento_versionado",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("copropiedad_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("version", sa.Integer(), nullable=False),
        sa.Column(
            "cargado_en",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(
            ["copropiedad_id"], ["copropiedad.id"], ondelete="CASCADE"
        ),
        sa.UniqueConstraint(
            "copropiedad_id", "version", name="uq_reglamento_version"
        ),
    )
    op.create_index(
        "ix_reglamento_versionado_copropiedad_id",
        "reglamento_versionado",
        ["copropiedad_id"],
    )

    op.create_table(
        "regla_propia",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("reglamento_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("descripcion", sa.Text(), nullable=False),
        sa.Column("umbral", sa.Numeric(precision=6, scale=3), nullable=True),
        sa.Column("cita", sa.Text(), nullable=False),
        sa.Column(
            "estado",
            estado_regla,
            nullable=False,
            server_default="pendiente",
        ),
        sa.ForeignKeyConstraint(
            ["reglamento_id"], ["reglamento_versionado.id"], ondelete="CASCADE"
        ),
        sa.CheckConstraint(
            "umbral IS NULL OR (umbral >= 0 AND umbral <= 70)",
            name="ck_regla_umbral_maximo",
        ),
        sa.CheckConstraint("length(trim(cita)) > 0", name="ck_regla_cita_no_vacia"),
    )
    op.create_index("ix_regla_propia_reglamento_id", "regla_propia", ["reglamento_id"])

    op.create_table(
        "fragmento_normativo",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("reglamento_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("fuente", sa.String(length=32), nullable=False),
        sa.Column("cita", sa.Text(), nullable=False),
        sa.Column("contenido", sa.Text(), nullable=False),
        sa.Column("embedding", Vector(EMBEDDING_DIM), nullable=False),
        sa.Column("metadatos", postgresql.JSONB(), nullable=True),
        sa.ForeignKeyConstraint(
            ["reglamento_id"], ["reglamento_versionado.id"], ondelete="CASCADE"
        ),
    )
    op.create_index(
        "ix_fragmento_normativo_reglamento_id",
        "fragmento_normativo",
        ["reglamento_id"],
    )
    # Índice ANN para búsqueda por similitud coseno (HNSW).
    op.execute(
        "CREATE INDEX ix_fragmento_normativo_embedding "
        "ON fragmento_normativo USING hnsw (embedding vector_cosine_ops)"
    )

    # --------------------------------------------------------------------- #
    # Asamblea
    # --------------------------------------------------------------------- #
    op.create_table(
        "asamblea",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("copropiedad_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("tipo", tipo_asamblea, nullable=False),
        sa.Column("modalidad", modalidad_asamblea, nullable=False),
        sa.Column("fecha", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(
            ["copropiedad_id"], ["copropiedad.id"], ondelete="CASCADE"
        ),
    )
    op.create_index("ix_asamblea_copropiedad_id", "asamblea", ["copropiedad_id"])

    op.create_table(
        "convocatoria",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("asamblea_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("fecha_envio", sa.Date(), nullable=False),
        sa.Column("orden_del_dia", sa.Text(), nullable=True),
        sa.Column(
            "segunda_convocatoria",
            sa.Boolean(),
            nullable=False,
            server_default=sa.false(),
        ),
        sa.ForeignKeyConstraint(["asamblea_id"], ["asamblea.id"], ondelete="CASCADE"),
        sa.UniqueConstraint("asamblea_id", name="uq_convocatoria_asamblea"),
    )
    op.create_index("ix_convocatoria_asamblea_id", "convocatoria", ["asamblea_id"])

    op.create_table(
        "asistente",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("asamblea_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("unidad_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column(
            "por_poder", sa.Boolean(), nullable=False, server_default=sa.false()
        ),
        sa.ForeignKeyConstraint(["asamblea_id"], ["asamblea.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(
            ["unidad_id"], ["unidad_privada.id"], ondelete="RESTRICT"
        ),
        sa.UniqueConstraint("asamblea_id", "unidad_id", name="uq_asistente_unidad"),
    )
    op.create_index("ix_asistente_asamblea_id", "asistente", ["asamblea_id"])
    op.create_index("ix_asistente_unidad_id", "asistente", ["unidad_id"])

    op.create_table(
        "votacion",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("asamblea_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("decision", sa.Text(), nullable=False),
        sa.Column(
            "coeficientes_a_favor", sa.Numeric(precision=7, scale=4), nullable=False
        ),
        sa.Column(
            "coeficientes_en_contra",
            sa.Numeric(precision=7, scale=4),
            nullable=False,
            server_default="0",
        ),
        sa.Column(
            "coeficientes_abstencion",
            sa.Numeric(precision=7, scale=4),
            nullable=False,
            server_default="0",
        ),
        sa.Column(
            "requiere_mayoria_calificada",
            sa.Boolean(),
            nullable=False,
            server_default=sa.false(),
        ),
        sa.ForeignKeyConstraint(["asamblea_id"], ["asamblea.id"], ondelete="CASCADE"),
    )
    op.create_index("ix_votacion_asamblea_id", "votacion", ["asamblea_id"])

    op.create_table(
        "acta",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("asamblea_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("fecha_publicacion", sa.Date(), nullable=True),
        sa.Column("firmas", postgresql.JSONB(), nullable=True),
        sa.Column("contenido", sa.Text(), nullable=True),
        sa.ForeignKeyConstraint(["asamblea_id"], ["asamblea.id"], ondelete="CASCADE"),
        sa.UniqueConstraint("asamblea_id", name="uq_acta_asamblea"),
    )
    op.create_index("ix_acta_asamblea_id", "acta", ["asamblea_id"])

    # --------------------------------------------------------------------- #
    # Auditoría de validez
    # --------------------------------------------------------------------- #
    op.create_table(
        "auditoria_validez",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("asamblea_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column(
            "fecha",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.Column("version_norma", sa.String(length=64), nullable=False),
        sa.Column("riesgo", nivel_riesgo, nullable=False),
        sa.Column(
            "estado", estado_auditoria, nullable=False, server_default="borrador"
        ),
        sa.Column("emitida_en", sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(
            ["asamblea_id"], ["asamblea.id"], ondelete="RESTRICT"
        ),
    )
    op.create_index(
        "ix_auditoria_validez_asamblea_id", "auditoria_validez", ["asamblea_id"]
    )

    op.create_table(
        "hallazgo",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("auditoria_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("votacion_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("veredicto", veredicto, nullable=False),
        sa.Column("descripcion", sa.Text(), nullable=False),
        sa.Column("cita", sa.Text(), nullable=False),
        sa.ForeignKeyConstraint(
            ["auditoria_id"], ["auditoria_validez.id"], ondelete="CASCADE"
        ),
        sa.ForeignKeyConstraint(
            ["votacion_id"], ["votacion.id"], ondelete="SET NULL"
        ),
        sa.CheckConstraint("length(trim(cita)) > 0", name="ck_hallazgo_cita_no_vacia"),
    )
    op.create_index("ix_hallazgo_auditoria_id", "hallazgo", ["auditoria_id"])
    op.create_index("ix_hallazgo_votacion_id", "hallazgo", ["votacion_id"])

    # --------------------------------------------------------------------- #
    # Invariante: los coeficientes de una copropiedad suman 100 % (± 0,01).
    #
    # No puede ser un CHECK (requiere agregar varias filas). Se valida a fin de
    # transacción con un CONSTRAINT TRIGGER diferido, de modo que las inserciones
    # intermedias de unidades no fallen. Una copropiedad sin unidades se permite.
    # --------------------------------------------------------------------- #
    op.execute(
        """
        CREATE OR REPLACE FUNCTION fn_valida_suma_coeficientes()
        RETURNS trigger
        LANGUAGE plpgsql
        AS $$
        DECLARE
            v_copropiedad_id uuid;
            v_suma numeric(12,4);
        BEGIN
            v_copropiedad_id := COALESCE(NEW.copropiedad_id, OLD.copropiedad_id);

            SELECT COALESCE(SUM(coeficiente), 0)
              INTO v_suma
              FROM unidad_privada
             WHERE copropiedad_id = v_copropiedad_id;

            -- Copropiedad sin unidades (0) es un estado válido en construcción.
            IF v_suma <> 0 AND ABS(v_suma - 100) > 0.01 THEN
                RAISE EXCEPTION
                    'Los coeficientes de la copropiedad % suman %, deben sumar 100%% (tolerancia 0,01)',
                    v_copropiedad_id, v_suma
                    USING ERRCODE = 'check_violation';
            END IF;

            RETURN NULL;
        END;
        $$;
        """
    )
    op.execute(
        """
        CREATE CONSTRAINT TRIGGER trg_valida_suma_coeficientes
        AFTER INSERT OR UPDATE OR DELETE ON unidad_privada
        DEFERRABLE INITIALLY DEFERRED
        FOR EACH ROW
        EXECUTE FUNCTION fn_valida_suma_coeficientes();
        """
    )

    # --------------------------------------------------------------------- #
    # Invariante: una auditoría emitida es inmutable.
    #
    # - Al pasar a 'emitida' se sella 'emitida_en'.
    # - Una fila ya 'emitida' no admite UPDATE (salvo no-op) ni DELETE.
    # - Sus hallazgos no admiten INSERT/UPDATE/DELETE una vez emitida.
    # --------------------------------------------------------------------- #
    op.execute(
        """
        CREATE OR REPLACE FUNCTION fn_auditoria_inmutable()
        RETURNS trigger
        LANGUAGE plpgsql
        AS $$
        BEGIN
            IF TG_OP = 'DELETE' THEN
                IF OLD.estado = 'emitida' THEN
                    RAISE EXCEPTION 'No se puede borrar una auditoría emitida (id %)', OLD.id
                        USING ERRCODE = 'integrity_constraint_violation';
                END IF;
                RETURN OLD;
            END IF;

            IF TG_OP = 'UPDATE' THEN
                -- Ya estaba emitida: nada puede cambiar.
                IF OLD.estado = 'emitida' THEN
                    RAISE EXCEPTION 'La auditoría % está emitida y es inmutable', OLD.id
                        USING ERRCODE = 'integrity_constraint_violation';
                END IF;
                -- Transición borrador -> emitida: sella la marca de tiempo.
                IF NEW.estado = 'emitida' AND NEW.emitida_en IS NULL THEN
                    NEW.emitida_en := now();
                END IF;
            END IF;

            RETURN NEW;
        END;
        $$;
        """
    )
    op.execute(
        """
        CREATE TRIGGER trg_auditoria_inmutable
        BEFORE UPDATE OR DELETE ON auditoria_validez
        FOR EACH ROW
        EXECUTE FUNCTION fn_auditoria_inmutable();
        """
    )

    op.execute(
        """
        CREATE OR REPLACE FUNCTION fn_hallazgo_inmutable()
        RETURNS trigger
        LANGUAGE plpgsql
        AS $$
        DECLARE
            v_estado text;
            v_auditoria_id uuid;
        BEGIN
            v_auditoria_id := COALESCE(NEW.auditoria_id, OLD.auditoria_id);

            SELECT estado INTO v_estado
              FROM auditoria_validez
             WHERE id = v_auditoria_id;

            IF v_estado = 'emitida' THEN
                RAISE EXCEPTION
                    'La auditoría % está emitida; sus hallazgos son inmutables',
                    v_auditoria_id
                    USING ERRCODE = 'integrity_constraint_violation';
            END IF;

            IF TG_OP = 'DELETE' THEN
                RETURN OLD;
            END IF;
            RETURN NEW;
        END;
        $$;
        """
    )
    op.execute(
        """
        CREATE TRIGGER trg_hallazgo_inmutable
        BEFORE INSERT OR UPDATE OR DELETE ON hallazgo
        FOR EACH ROW
        EXECUTE FUNCTION fn_hallazgo_inmutable();
        """
    )


def downgrade() -> None:
    op.execute("DROP TRIGGER IF EXISTS trg_hallazgo_inmutable ON hallazgo")
    op.execute("DROP FUNCTION IF EXISTS fn_hallazgo_inmutable()")
    op.execute(
        "DROP TRIGGER IF EXISTS trg_auditoria_inmutable ON auditoria_validez"
    )
    op.execute("DROP FUNCTION IF EXISTS fn_auditoria_inmutable()")
    op.execute(
        "DROP TRIGGER IF EXISTS trg_valida_suma_coeficientes ON unidad_privada"
    )
    op.execute("DROP FUNCTION IF EXISTS fn_valida_suma_coeficientes()")

    op.drop_table("hallazgo")
    op.drop_table("auditoria_validez")
    op.drop_table("acta")
    op.drop_table("votacion")
    op.drop_table("asistente")
    op.drop_table("convocatoria")
    op.drop_table("asamblea")
    op.execute("DROP INDEX IF EXISTS ix_fragmento_normativo_embedding")
    op.drop_table("fragmento_normativo")
    op.drop_table("regla_propia")
    op.drop_table("reglamento_versionado")
    op.drop_table("unidad_privada")
    op.drop_table("propietario")
    op.drop_table("copropiedad")

    for enum_name in (
        "estado_auditoria",
        "nivel_riesgo",
        "veredicto",
        "modalidad_asamblea",
        "tipo_asamblea",
        "estado_regla",
    ):
        op.execute(f"DROP TYPE IF EXISTS {enum_name}")
