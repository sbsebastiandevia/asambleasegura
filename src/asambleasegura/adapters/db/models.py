"""Modelos SQLAlchemy 2.x para AsambleaSegura (PostgreSQL 16 + pgvector).

Mapea los cuatro agregados descritos en ``docs/specs/02-dominio-ddd.md``:

- Copropiedad (Unidad privada, Propietario)
- Reglamento versionado (Regla propia, Fragmento normativo con embedding)
- Asamblea (Convocatoria, Asistente, Votación, Acta)
- Auditoría de validez (Hallazgo)

Las invariantes que pueden expresarse de forma declarativa se definen aquí como
``CheckConstraint``; las que requieren agregación entre filas (suma de
coeficientes = 100 %, inmutabilidad de una auditoría emitida) se implementan
mediante triggers en la migración de Alembic, porque un ``CHECK`` de PostgreSQL
no puede consultar varias filas ni el estado anterior de una fila.
"""

from __future__ import annotations

import enum
import uuid
from datetime import date, datetime

from pgvector.sqlalchemy import Vector
from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Date,
    DateTime,
    Enum,
    ForeignKey,
    Integer,
    Numeric,
    String,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship

# Dimensión del embedding de los fragmentos normativos. Ajustar al modelo de
# embeddings que use el adaptador RAG (p. ej. 1536 para text-embedding-3-small).
EMBEDDING_DIM = 1536

# Tolerancia permitida para la suma de coeficientes (± 0,01 %).
COEFICIENTE_TOLERANCIA = "0.01"

# Umbral máximo que puede fijar una regla propia del reglamento (70 %).
UMBRAL_MAXIMO = "70"


class Base(DeclarativeBase):
    """Base declarativa compartida por todos los modelos."""


def _uuid_pk() -> Mapped[uuid.UUID]:
    return mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)


# --------------------------------------------------------------------------- #
# Enumeraciones (objetos de valor con dominio cerrado)
# --------------------------------------------------------------------------- #
class EstadoRegla(str, enum.Enum):
    pendiente = "pendiente"
    confirmada = "confirmada"
    rechazada = "rechazada"


class TipoAsamblea(str, enum.Enum):
    ordinaria = "ordinaria"
    extraordinaria = "extraordinaria"


class ModalidadAsamblea(str, enum.Enum):
    presencial = "presencial"
    no_presencial = "no_presencial"
    mixta = "mixta"


class Veredicto(str, enum.Enum):
    valida = "valida"
    impugnable = "impugnable"
    nula = "nula"


class NivelRiesgo(str, enum.Enum):
    bajo = "bajo"
    medio = "medio"
    alto = "alto"


class EstadoAuditoria(str, enum.Enum):
    """Una auditoría ``emitida`` es inmutable (trigger en la migración)."""

    borrador = "borrador"
    emitida = "emitida"


# --------------------------------------------------------------------------- #
# Agregado: Copropiedad
# --------------------------------------------------------------------------- #
class Copropiedad(Base):
    __tablename__ = "copropiedad"

    id: Mapped[uuid.UUID] = _uuid_pk()
    nombre: Mapped[str] = mapped_column(String(255), nullable=False)
    creada_en: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    unidades: Mapped[list["UnidadPrivada"]] = relationship(
        back_populates="copropiedad",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )
    propietarios: Mapped[list["Propietario"]] = relationship(
        back_populates="copropiedad",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )
    reglamentos: Mapped[list["ReglamentoVersionado"]] = relationship(
        back_populates="copropiedad",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )
    asambleas: Mapped[list["Asamblea"]] = relationship(
        back_populates="copropiedad",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )


class Propietario(Base):
    __tablename__ = "propietario"

    id: Mapped[uuid.UUID] = _uuid_pk()
    copropiedad_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("copropiedad.id", ondelete="CASCADE"), nullable=False, index=True
    )
    nombre: Mapped[str] = mapped_column(String(255), nullable=False)
    direccion_notificacion: Mapped[str | None] = mapped_column(Text, nullable=True)

    copropiedad: Mapped["Copropiedad"] = relationship(back_populates="propietarios")
    unidades: Mapped[list["UnidadPrivada"]] = relationship(back_populates="propietario")


class UnidadPrivada(Base):
    __tablename__ = "unidad_privada"
    __table_args__ = (
        UniqueConstraint("copropiedad_id", "identificador", name="uq_unidad_identificador"),
        # Un coeficiente individual está en el rango (0, 100].
        CheckConstraint(
            "coeficiente > 0 AND coeficiente <= 100",
            name="ck_unidad_coeficiente_rango",
        ),
    )

    id: Mapped[uuid.UUID] = _uuid_pk()
    copropiedad_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("copropiedad.id", ondelete="CASCADE"), nullable=False, index=True
    )
    propietario_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("propietario.id", ondelete="SET NULL"), nullable=True, index=True
    )
    identificador: Mapped[str] = mapped_column(String(64), nullable=False)
    # Coeficiente de copropiedad como porcentaje con 4 decimales (0,0001 %).
    coeficiente: Mapped[float] = mapped_column(Numeric(7, 4), nullable=False)
    en_mora: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)

    copropiedad: Mapped["Copropiedad"] = relationship(back_populates="unidades")
    propietario: Mapped["Propietario | None"] = relationship(back_populates="unidades")


# --------------------------------------------------------------------------- #
# Agregado: Reglamento versionado
# --------------------------------------------------------------------------- #
class ReglamentoVersionado(Base):
    __tablename__ = "reglamento_versionado"
    __table_args__ = (
        UniqueConstraint("copropiedad_id", "version", name="uq_reglamento_version"),
    )

    id: Mapped[uuid.UUID] = _uuid_pk()
    copropiedad_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("copropiedad.id", ondelete="CASCADE"), nullable=False, index=True
    )
    version: Mapped[int] = mapped_column(Integer, nullable=False)
    cargado_en: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    copropiedad: Mapped["Copropiedad"] = relationship(back_populates="reglamentos")
    reglas: Mapped[list["ReglaPropia"]] = relationship(
        back_populates="reglamento",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )
    fragmentos: Mapped[list["FragmentoNormativo"]] = relationship(
        back_populates="reglamento",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )


class ReglaPropia(Base):
    """Regla extraída del reglamento; no se aplica hasta ser confirmada.

    Invariantes declarativas:

    - ``umbral`` no supera 70 % (``ck_regla_umbral_maximo``).
    - ``cita`` NOT NULL y no vacía (``ck_regla_cita_no_vacia``).
    - ``estado`` en {pendiente, confirmada, rechazada} (enum).
    """

    __tablename__ = "regla_propia"
    __table_args__ = (
        CheckConstraint(
            f"umbral IS NULL OR (umbral >= 0 AND umbral <= {UMBRAL_MAXIMO})",
            name="ck_regla_umbral_maximo",
        ),
        CheckConstraint("length(trim(cita)) > 0", name="ck_regla_cita_no_vacia"),
    )

    id: Mapped[uuid.UUID] = _uuid_pk()
    reglamento_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("reglamento_versionado.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    descripcion: Mapped[str] = mapped_column(Text, nullable=False)
    # Umbral en porcentaje; opcional (hay reglas sin umbral numérico).
    umbral: Mapped[float | None] = mapped_column(Numeric(6, 3), nullable=True)
    # Cita normativa obligatoria: artículo, parágrafo, fuente, etc.
    cita: Mapped[str] = mapped_column(Text, nullable=False)
    estado: Mapped[EstadoRegla] = mapped_column(
        Enum(EstadoRegla, name="estado_regla", native_enum=True),
        nullable=False,
        default=EstadoRegla.pendiente,
    )

    reglamento: Mapped["ReglamentoVersionado"] = relationship(back_populates="reglas")


class FragmentoNormativo(Base):
    """Fragmento (chunk) de la ley o del reglamento para el RAG, con embedding."""

    __tablename__ = "fragmento_normativo"

    id: Mapped[uuid.UUID] = _uuid_pk()
    # Nullable: los fragmentos de la ley (general) no cuelgan de un reglamento
    # de una copropiedad concreta.
    reglamento_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("reglamento_versionado.id", ondelete="CASCADE"),
        nullable=True,
        index=True,
    )
    # "ley" | "reglamento": origen del fragmento.
    fuente: Mapped[str] = mapped_column(String(32), nullable=False)
    # Referencia estable para construir la cita (p. ej. "Ley 675/2001 art. 46").
    cita: Mapped[str] = mapped_column(Text, nullable=False)
    contenido: Mapped[str] = mapped_column(Text, nullable=False)
    embedding: Mapped[list[float]] = mapped_column(Vector(EMBEDDING_DIM), nullable=False)
    metadatos: Mapped[dict | None] = mapped_column(JSONB, nullable=True)

    reglamento: Mapped["ReglamentoVersionado | None"] = relationship(
        back_populates="fragmentos"
    )


# --------------------------------------------------------------------------- #
# Agregado: Asamblea
# --------------------------------------------------------------------------- #
class Asamblea(Base):
    __tablename__ = "asamblea"

    id: Mapped[uuid.UUID] = _uuid_pk()
    copropiedad_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("copropiedad.id", ondelete="CASCADE"), nullable=False, index=True
    )
    tipo: Mapped[TipoAsamblea] = mapped_column(
        Enum(TipoAsamblea, name="tipo_asamblea", native_enum=True), nullable=False
    )
    modalidad: Mapped[ModalidadAsamblea] = mapped_column(
        Enum(ModalidadAsamblea, name="modalidad_asamblea", native_enum=True),
        nullable=False,
    )
    fecha: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)

    copropiedad: Mapped["Copropiedad"] = relationship(back_populates="asambleas")
    convocatoria: Mapped["Convocatoria | None"] = relationship(
        back_populates="asamblea",
        cascade="all, delete-orphan",
        passive_deletes=True,
        uselist=False,
    )
    asistentes: Mapped[list["Asistente"]] = relationship(
        back_populates="asamblea",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )
    votaciones: Mapped[list["Votacion"]] = relationship(
        back_populates="asamblea",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )
    acta: Mapped["Acta | None"] = relationship(
        back_populates="asamblea",
        cascade="all, delete-orphan",
        passive_deletes=True,
        uselist=False,
    )


class Convocatoria(Base):
    __tablename__ = "convocatoria"

    id: Mapped[uuid.UUID] = _uuid_pk()
    # 1:1 con Asamblea.
    asamblea_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("asamblea.id", ondelete="CASCADE"),
        nullable=False,
        unique=True,
        index=True,
    )
    fecha_envio: Mapped[date] = mapped_column(Date, nullable=False)
    orden_del_dia: Mapped[str | None] = mapped_column(Text, nullable=True)
    segunda_convocatoria: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False
    )

    asamblea: Mapped["Asamblea"] = relationship(back_populates="convocatoria")


class Asistente(Base):
    __tablename__ = "asistente"
    __table_args__ = (
        UniqueConstraint("asamblea_id", "unidad_id", name="uq_asistente_unidad"),
    )

    id: Mapped[uuid.UUID] = _uuid_pk()
    asamblea_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("asamblea.id", ondelete="CASCADE"), nullable=False, index=True
    )
    unidad_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("unidad_privada.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    # True si asiste mediante poder/apoderado.
    por_poder: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)

    asamblea: Mapped["Asamblea"] = relationship(back_populates="asistentes")
    unidad: Mapped["UnidadPrivada"] = relationship()


class Votacion(Base):
    __tablename__ = "votacion"

    id: Mapped[uuid.UUID] = _uuid_pk()
    asamblea_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("asamblea.id", ondelete="CASCADE"), nullable=False, index=True
    )
    decision: Mapped[str] = mapped_column(Text, nullable=False)
    coeficientes_a_favor: Mapped[float] = mapped_column(Numeric(7, 4), nullable=False)
    coeficientes_en_contra: Mapped[float] = mapped_column(
        Numeric(7, 4), nullable=False, default=0
    )
    coeficientes_abstencion: Mapped[float] = mapped_column(
        Numeric(7, 4), nullable=False, default=0
    )
    # True si la decisión está entre las del art. 46 (requiere mayoría calificada).
    requiere_mayoria_calificada: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False
    )

    asamblea: Mapped["Asamblea"] = relationship(back_populates="votaciones")


class Acta(Base):
    __tablename__ = "acta"

    id: Mapped[uuid.UUID] = _uuid_pk()
    # 0..1 con Asamblea.
    asamblea_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("asamblea.id", ondelete="CASCADE"),
        nullable=False,
        unique=True,
        index=True,
    )
    fecha_publicacion: Mapped[date | None] = mapped_column(Date, nullable=True)
    firmas: Mapped[dict | None] = mapped_column(JSONB, nullable=True)
    contenido: Mapped[str | None] = mapped_column(Text, nullable=True)

    asamblea: Mapped["Asamblea"] = relationship(back_populates="acta")


# --------------------------------------------------------------------------- #
# Agregado: Auditoría de validez
# --------------------------------------------------------------------------- #
class AuditoriaDeValidez(Base):
    """Auditoría de una asamblea.

    Inmutabilidad: una auditoría con ``estado = 'emitida'`` no puede modificarse
    ni borrarse, ni pueden alterarse sus hallazgos. Se impone con triggers en la
    migración (``emitida_en`` se sella al emitir).
    """

    __tablename__ = "auditoria_validez"

    id: Mapped[uuid.UUID] = _uuid_pk()
    asamblea_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("asamblea.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    fecha: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    # Versión de la norma (ley/reglamento) evaluada; parte del veredicto.
    version_norma: Mapped[str] = mapped_column(String(64), nullable=False)
    riesgo: Mapped[NivelRiesgo] = mapped_column(
        Enum(NivelRiesgo, name="nivel_riesgo", native_enum=True), nullable=False
    )
    estado: Mapped[EstadoAuditoria] = mapped_column(
        Enum(EstadoAuditoria, name="estado_auditoria", native_enum=True),
        nullable=False,
        default=EstadoAuditoria.borrador,
    )
    emitida_en: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

    asamblea: Mapped["Asamblea"] = relationship()
    hallazgos: Mapped[list["Hallazgo"]] = relationship(
        back_populates="auditoria",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )


class Hallazgo(Base):
    """Incumplimiento o riesgo detectado; todo hallazgo tiene cita (NOT NULL)."""

    __tablename__ = "hallazgo"
    __table_args__ = (
        CheckConstraint("length(trim(cita)) > 0", name="ck_hallazgo_cita_no_vacia"),
    )

    id: Mapped[uuid.UUID] = _uuid_pk()
    auditoria_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("auditoria_validez.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    # Veredicto puede referirse a una votación concreta o a la asamblea entera.
    votacion_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("votacion.id", ondelete="SET NULL"), nullable=True, index=True
    )
    veredicto: Mapped[Veredicto] = mapped_column(
        Enum(Veredicto, name="veredicto", native_enum=True), nullable=False
    )
    descripcion: Mapped[str] = mapped_column(Text, nullable=False)
    cita: Mapped[str] = mapped_column(Text, nullable=False)

    auditoria: Mapped["AuditoriaDeValidez"] = relationship(back_populates="hallazgos")
    votacion: Mapped["Votacion | None"] = relationship()
