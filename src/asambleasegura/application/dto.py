"""DTOs (comandos y resultados) que cruzan el borde router → caso de uso.

Son ``dataclasses`` inmutables, sin dependencia de FastAPI ni de SQLAlchemy, de
modo que los casos de uso del dominio puedan recibirlos y devolverlos sin conocer
la capa web. Los routers mapean Pydantic ↔ estos DTOs; nunca pasan modelos ORM.

Los importes monetarios/porcentuales se expresan con ``Decimal`` para no perder
precisión en la suma de coeficientes (invariante del 100 % ± 0,01).
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, datetime
from decimal import Decimal
from enum import Enum
from uuid import UUID


# --------------------------------------------------------------------------- #
# Objetos de valor (enumeraciones) compartidos con el dominio
# --------------------------------------------------------------------------- #
class TipoAsamblea(str, Enum):
    ordinaria = "ordinaria"
    extraordinaria = "extraordinaria"


class ModalidadAsamblea(str, Enum):
    presencial = "presencial"
    no_presencial = "no_presencial"
    mixta = "mixta"


class EstadoRegla(str, Enum):
    pendiente = "pendiente"
    confirmada = "confirmada"
    rechazada = "rechazada"


class Veredicto(str, Enum):
    valida = "valida"
    impugnable = "impugnable"
    nula = "nula"


class NivelRiesgo(str, Enum):
    bajo = "bajo"
    medio = "medio"
    alto = "alto"


# --------------------------------------------------------------------------- #
# RF-01 · Registrar copropiedad
# --------------------------------------------------------------------------- #
@dataclass(frozen=True, slots=True)
class PropietarioCmd:
    nombre: str
    direccion_notificacion: str | None = None
    # Referencia local (del cliente) para enlazar unidad ↔ propietario sin UUIDs.
    ref: str | None = None


@dataclass(frozen=True, slots=True)
class UnidadCmd:
    identificador: str
    coeficiente: Decimal
    en_mora: bool = False
    propietario_ref: str | None = None


@dataclass(frozen=True, slots=True)
class CrearCopropiedadCmd:
    nombre: str
    unidades: tuple[UnidadCmd, ...]
    propietarios: tuple[PropietarioCmd, ...] = ()


@dataclass(frozen=True, slots=True)
class CopropiedadCreada:
    id: UUID
    nombre: str
    total_unidades: int
    suma_coeficientes: Decimal


# --------------------------------------------------------------------------- #
# RF-02 · Reglamento, extracción y confirmación de reglas
# --------------------------------------------------------------------------- #
@dataclass(frozen=True, slots=True)
class CargarReglamentoCmd:
    copropiedad_id: UUID
    # Texto del reglamento o referencia a un objeto ya almacenado (según IA/RAG).
    contenido: str
    nombre_archivo: str | None = None


@dataclass(frozen=True, slots=True)
class ReglamentoCargado:
    reglamento_id: UUID
    copropiedad_id: UUID
    version: int
    # Extracción de reglas es asíncrona; el caso de uso informa que se disparó.
    extraccion_en_curso: bool


@dataclass(frozen=True, slots=True)
class ReglaExtraida:
    id: UUID
    reglamento_id: UUID
    descripcion: str
    cita: str
    estado: EstadoRegla
    umbral: Decimal | None = None


@dataclass(frozen=True, slots=True)
class ConfirmarReglaCmd:
    regla_id: UUID
    # True confirma; False rechaza. Humano en el circuito (RF-02).
    confirmada: bool
    revisor: str | None = None


# --------------------------------------------------------------------------- #
# RF-03..RF-05 · Crear asamblea
# --------------------------------------------------------------------------- #
@dataclass(frozen=True, slots=True)
class ConvocatoriaCmd:
    fecha_envio: date
    orden_del_dia: str | None = None
    segunda_convocatoria: bool = False


@dataclass(frozen=True, slots=True)
class AsistenteCmd:
    unidad_id: UUID
    por_poder: bool = False


@dataclass(frozen=True, slots=True)
class VotacionCmd:
    decision: str
    coeficientes_a_favor: Decimal
    coeficientes_en_contra: Decimal = Decimal("0")
    coeficientes_abstencion: Decimal = Decimal("0")
    requiere_mayoria_calificada: bool = False


@dataclass(frozen=True, slots=True)
class ActaCmd:
    fecha_publicacion: date | None = None
    contenido: str | None = None
    firmas: dict | None = None


@dataclass(frozen=True, slots=True)
class CrearAsambleaCmd:
    copropiedad_id: UUID
    tipo: TipoAsamblea
    modalidad: ModalidadAsamblea
    fecha: datetime
    convocatoria: ConvocatoriaCmd
    asistentes: tuple[AsistenteCmd, ...] = ()
    votaciones: tuple[VotacionCmd, ...] = ()
    acta: ActaCmd | None = None


@dataclass(frozen=True, slots=True)
class AsambleaCreada:
    id: UUID
    copropiedad_id: UUID
    tipo: TipoAsamblea
    modalidad: ModalidadAsamblea
    total_votaciones: int


# --------------------------------------------------------------------------- #
# RF-03..RF-08, RF-10 · Auditoría e informe
# --------------------------------------------------------------------------- #
@dataclass(frozen=True, slots=True)
class EjecutarAuditoriaCmd:
    asamblea_id: UUID


@dataclass(frozen=True, slots=True)
class HallazgoDTO:
    """Hallazgo de la auditoría. ``cita`` es obligatoria (RF-07)."""

    id: UUID
    veredicto: Veredicto
    descripcion: str
    cita: str
    votacion_id: UUID | None = None


@dataclass(frozen=True, slots=True)
class VeredictoDecisionDTO:
    votacion_id: UUID
    decision: str
    veredicto: Veredicto
    hallazgos: tuple[HallazgoDTO, ...]


@dataclass(frozen=True, slots=True)
class VersionesNorma:
    """RF-10: versiones usadas en el informe."""

    version_ley: str
    version_reglamento: str | None = None
    version_reglas: str | None = None


@dataclass(frozen=True, slots=True)
class InformeAuditoria:
    id: UUID
    asamblea_id: UUID
    fecha: datetime
    riesgo: NivelRiesgo
    emitida: bool
    versiones: VersionesNorma
    veredictos_por_decision: tuple[VeredictoDecisionDTO, ...]
    hallazgos_generales: tuple[HallazgoDTO, ...] = ()
    # RF-08: fecha límite de impugnación (dos meses).
    fecha_limite_impugnacion: date | None = None


# --------------------------------------------------------------------------- #
# RF-09 · Consulta RAG con citas
# --------------------------------------------------------------------------- #
@dataclass(frozen=True, slots=True)
class ConsultaCmd:
    pregunta: str
    copropiedad_id: UUID | None = None


@dataclass(frozen=True, slots=True)
class CitaDTO:
    fuente: str
    referencia: str
    fragmento: str | None = None


@dataclass(frozen=True, slots=True)
class RespuestaConsulta:
    respuesta: str
    citas: tuple[CitaDTO, ...] = field(default_factory=tuple)
    # RF-09: se abstiene si no hay fundamento; NFR-06: respuesta degradada.
    se_abstuvo: bool = False
    degradada: bool = False
