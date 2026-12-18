"""Esquemas Pydantic (request/response) del API REST.

Reflejan los cuatro agregados de ``docs/specs/02-dominio-ddd.md``. Las clases
``*In`` son el cuerpo de entrada; las ``*Out`` son la respuesta. El mapeo a los
DTOs de ``application.dto`` lo hacen los routers; estas clases no llevan lógica
de dominio, solo validación de borde (tipos, rangos, formato).

La única validación de negocio que se adelanta en el borde es la suma de
coeficientes de ``CopropiedadIn`` (RF-01), para dar un 400 claro antes de llamar
al caso de uso. El caso de uso del dominio sigue siendo la autoridad sobre la
invariante.
"""

from __future__ import annotations

import re
from datetime import date, datetime
from decimal import Decimal
from uuid import UUID

from pydantic import AfterValidator, BaseModel, ConfigDict, Field, model_validator
from typing import Annotated

from ...application.dto import (
    EstadoRegla,
    ModalidadAsamblea,
    NivelRiesgo,
    TipoAsamblea,
    Veredicto,
)

# Tolerancia de la suma de coeficientes (RF-01): 100 % ± 0,01.
SUMA_COEFICIENTES_OBJETIVO = Decimal("100")
COEFICIENTE_TOLERANCIA = Decimal("0.01")
# Tope de umbral de una regla propia (Ley 675 art. 46): 70 %.
UMBRAL_MAXIMO = Decimal("70")

# --------------------------------------------------------------------------- #
# Validación de borde de seguridad (Rol C · E3, vectores V3 y V4)
# --------------------------------------------------------------------------- #
# Tope del texto de reglamento: evita agotar extracción/embeddings (DoS).
MAX_CONTENIDO_REGLAMENTO = 1_000_000
# Tope de la pregunta RF-09: evita abuso de tokens del LLM.
MAX_PREGUNTA = 2_000
_PATRON_MARCADO_ACTIVO = re.compile(
    r"<\s*/?\s*[a-zA-Z!]|javascript\s*:|data\s*:\s*text/html|\bon[a-z]+\s*=",
    re.IGNORECASE,
)
_PATRON_CONTROL = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")


def _sin_marcado_activo(valor: str) -> str:
    """V4: rechaza HTML/JS en textos que luego se muestran en informes (XSS almacenado)."""
    if _PATRON_MARCADO_ACTIVO.search(valor) or _PATRON_CONTROL.search(valor):
        raise ValueError("El texto no puede contener marcado HTML, scripts ni caracteres de control.")
    return valor


def _nombre_archivo_seguro(valor: str | None) -> str | None:
    """V3/V5: el nombre de archivo es solo un nombre, nunca una ruta."""
    if valor is None:
        return None
    if "/" in valor or "\\" in valor or ".." in valor or _PATRON_CONTROL.search(valor):
        raise ValueError("nombre_archivo no puede contener rutas, '..' ni caracteres de control.")
    return valor


TextoPlano = Annotated[str, AfterValidator(_sin_marcado_activo)]


class _Modelo(BaseModel):
    """Base común: prohíbe campos extra para que el contrato sea estricto."""

    model_config = ConfigDict(extra="forbid")


# --------------------------------------------------------------------------- #
# RF-01 · Copropiedad
# --------------------------------------------------------------------------- #
class PropietarioIn(_Modelo):
    nombre: TextoPlano = Field(min_length=1, max_length=255)
    direccion_notificacion: TextoPlano | None = Field(default=None, max_length=1000)
    ref: TextoPlano | None = Field(
        default=None,
        max_length=64,
        description="Referencia local del cliente para enlazar unidad ↔ propietario.",
    )


class UnidadIn(_Modelo):
    identificador: TextoPlano = Field(min_length=1, max_length=64)
    coeficiente: Decimal = Field(
        gt=Decimal("0"),
        le=Decimal("100"),
        max_digits=7,
        decimal_places=4,
        description="Coeficiente de copropiedad en porcentaje (0 < x ≤ 100).",
    )
    en_mora: bool = False
    propietario_ref: TextoPlano | None = Field(default=None, max_length=64)


class CopropiedadIn(_Modelo):
    nombre: TextoPlano = Field(min_length=1, max_length=255)
    unidades: list[UnidadIn] = Field(min_length=1)
    propietarios: list[PropietarioIn] = Field(default_factory=list)

    @model_validator(mode="after")
    def _coeficientes_suman_cien(self) -> "CopropiedadIn":
        """RF-01: la suma de coeficientes debe ser 100 % (tolerancia 0,01)."""
        suma = sum((u.coeficiente for u in self.unidades), start=Decimal("0"))
        if abs(suma - SUMA_COEFICIENTES_OBJETIVO) > COEFICIENTE_TOLERANCIA:
            raise ValueError(
                f"Los coeficientes deben sumar 100 % (± {COEFICIENTE_TOLERANCIA}); "
                f"suman {suma}."
            )
        return self


class CopropiedadOut(_Modelo):
    id: UUID
    nombre: str
    total_unidades: int
    suma_coeficientes: Decimal


# --------------------------------------------------------------------------- #
# RF-02 · Reglamento y reglas
# --------------------------------------------------------------------------- #
class ReglamentoIn(_Modelo):
    # V4: el HTML activo se rechaza antes de extraer reglas y citas.
    contenido: TextoPlano = Field(
        min_length=1,
        max_length=MAX_CONTENIDO_REGLAMENTO,
        description="Texto del reglamento o referencia al objeto almacenado.",
    )
    nombre_archivo: Annotated[str | None, AfterValidator(_nombre_archivo_seguro)] = Field(
        default=None, max_length=255
    )


class ReglamentoOut(_Modelo):
    reglamento_id: UUID
    copropiedad_id: UUID
    version: int
    extraccion_en_curso: bool = Field(
        description="True si la extracción de reglas por RAG quedó disparada."
    )


class ReglaOut(_Modelo):
    id: UUID
    reglamento_id: UUID
    descripcion: str
    cita: str = Field(description="Cita normativa; toda regla extraída la lleva.")
    estado: EstadoRegla
    umbral: Decimal | None = None


class ConfirmarReglaIn(_Modelo):
    confirmada: bool = Field(
        description="True confirma la regla; False la rechaza (humano en el circuito)."
    )
    revisor: TextoPlano | None = Field(default=None, max_length=255)


# --------------------------------------------------------------------------- #
# RF-03..RF-05 · Asamblea
# --------------------------------------------------------------------------- #
class ConvocatoriaIn(_Modelo):
    fecha_envio: date
    orden_del_dia: TextoPlano | None = Field(default=None, max_length=10_000)
    segunda_convocatoria: bool = False


class AsistenteIn(_Modelo):
    unidad_id: UUID
    por_poder: bool = False


class VotacionIn(_Modelo):
    decision: TextoPlano = Field(min_length=1, max_length=500)
    coeficientes_a_favor: Decimal = Field(
        ge=Decimal("0"), le=Decimal("100"), max_digits=7, decimal_places=4
    )
    coeficientes_en_contra: Decimal = Field(
        default=Decimal("0"), ge=Decimal("0"), le=Decimal("100"),
        max_digits=7, decimal_places=4,
    )
    coeficientes_abstencion: Decimal = Field(
        default=Decimal("0"), ge=Decimal("0"), le=Decimal("100"),
        max_digits=7, decimal_places=4,
    )
    requiere_mayoria_calificada: bool = Field(
        default=False,
        description="True si la decisión está entre las del art. 46 (mayoría 70 %).",
    )

    @model_validator(mode="after")
    def _votos_no_superan_cien(self) -> "VotacionIn":
        """V3: a favor + en contra + abstención no puede superar el 100 % de coeficientes."""
        total = self.coeficientes_a_favor + self.coeficientes_en_contra + self.coeficientes_abstencion
        if total > SUMA_COEFICIENTES_OBJETIVO + COEFICIENTE_TOLERANCIA:
            raise ValueError(f"Los votos suman {total} %, más del 100 % de los coeficientes.")
        return self


class ActaIn(_Modelo):
    fecha_publicacion: date | None = None
    contenido: TextoPlano | None = Field(default=None, max_length=MAX_CONTENIDO_REGLAMENTO)
    firmas: dict | None = None


class AsambleaIn(_Modelo):
    copropiedad_id: UUID
    tipo: TipoAsamblea
    modalidad: ModalidadAsamblea
    fecha: datetime
    convocatoria: ConvocatoriaIn
    asistentes: list[AsistenteIn] = Field(default_factory=list)
    votaciones: list[VotacionIn] = Field(default_factory=list)
    acta: ActaIn | None = None


class AsambleaOut(_Modelo):
    id: UUID
    copropiedad_id: UUID
    tipo: TipoAsamblea
    modalidad: ModalidadAsamblea
    total_votaciones: int


# --------------------------------------------------------------------------- #
# RF-07, RF-08, RF-10 · Informe de auditoría
# --------------------------------------------------------------------------- #
class HallazgoOut(_Modelo):
    id: UUID
    veredicto: Veredicto
    descripcion: str
    # RF-07: todo hallazgo lleva cita; el contrato lo hace obligatorio.
    cita: str = Field(min_length=1, description="Cita normativa del hallazgo.")
    votacion_id: UUID | None = None


class VeredictoDecisionOut(_Modelo):
    votacion_id: UUID
    decision: str
    veredicto: Veredicto
    hallazgos: list[HallazgoOut]


class VersionesNormaOut(_Modelo):
    version_ley: str
    version_reglamento: str | None = None
    version_reglas: str | None = None


class InformeAuditoriaOut(_Modelo):
    id: UUID
    asamblea_id: UUID
    fecha: datetime
    riesgo: NivelRiesgo
    emitida: bool
    versiones: VersionesNormaOut
    veredictos_por_decision: list[VeredictoDecisionOut]
    hallazgos_generales: list[HallazgoOut] = Field(default_factory=list)
    fecha_limite_impugnacion: date | None = None


# --------------------------------------------------------------------------- #
# RF-09 · Consulta RAG
# --------------------------------------------------------------------------- #
class ConsultaIn(_Modelo):
    pregunta: TextoPlano = Field(min_length=1, max_length=MAX_PREGUNTA)
    copropiedad_id: UUID | None = None


class CitaOut(_Modelo):
    fuente: str
    referencia: str
    fragmento: str | None = None


class RespuestaConsultaOut(_Modelo):
    respuesta: str
    citas: list[CitaOut] = Field(default_factory=list)
    se_abstuvo: bool = False
    degradada: bool = Field(
        default=False,
        description="True si el LLM falló y se respondió en modo degradado (NFR-06).",
    )


class ErrorOut(_Modelo):
    """Cuerpo de error uniforme para 400/404/409."""

    detail: str
