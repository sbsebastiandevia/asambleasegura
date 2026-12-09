"""Modelo de dominio del contexto Conocimiento Normativo.

Este módulo no depende de ninguna librería externa ni de las capas de aplicación o
infraestructura. Contiene las entidades y objetos de valor del agregado
"Reglamento versionado" (ver docs/specs/02-dominio-ddd.md) y de la base de
conocimiento usada por el RAG.
"""

from __future__ import annotations

import hashlib
import re
import unicodedata
from dataclasses import dataclass, field, replace
from datetime import datetime
from enum import Enum

from asambleasegura.domain.conocimiento_normativo.errores import TransicionInvalida, ReglaInvalida


class TipoDocumento(str, Enum):
    LEY = "LEY"
    REGLAMENTO = "REGLAMENTO"


def normalizar_texto(texto: str) -> str:
    """Normaliza Unicode y espacios para comparar citas de forma estable."""
    texto = unicodedata.normalize("NFC", texto)
    texto = texto.replace(" ", " ")
    return re.sub(r"\s+", " ", texto).strip()


@dataclass(frozen=True)
class DocumentoNormativo:
    """Fuente normativa versionada: la ley o el reglamento de una copropiedad."""

    id: str
    tipo: TipoDocumento
    titulo: str
    version: str
    texto: str
    fuente: str
    fecha_consulta: str
    copropiedad_id: str | None = None

    @property
    def clave(self) -> str:
        """Identidad del documento: el reglamento se aísla por copropiedad (dos conjuntos
        pueden cargar archivos con el mismo nombre y versión)."""
        return self.id if self.copropiedad_id is None else f"{self.copropiedad_id}/{self.id}"

    @property
    def huella(self) -> str:
        """SHA-256 del texto: identifica de forma verificable la versión exacta usada."""
        return hashlib.sha256(normalizar_texto(self.texto).encode("utf-8")).hexdigest()


@dataclass(frozen=True)
class Fragmento:
    """Porción recuperable de un documento (normalmente un artículo)."""

    id: str
    documento_id: str
    documento_titulo: str
    tipo: TipoDocumento
    version_documento: str
    huella_documento: str
    articulo: str
    texto: str
    copropiedad_id: str | None = None

    @property
    def referencia(self) -> str:
        return f"{self.documento_titulo}, art. {self.articulo}"


@dataclass(frozen=True)
class Cita:
    """Cita verificable: texto literal que existe en un fragmento de una fuente versionada."""

    fragmento_id: str
    documento_id: str
    version_documento: str
    huella_documento: str
    articulo: str
    referencia: str
    texto: str


class EstadoRegla(str, Enum):
    PENDIENTE = "pendiente de confirmación"
    AMBIGUA = "ambigua"
    CONFIRMADA = "confirmada"
    RECHAZADA = "rechazada"


class TipoRegla(str, Enum):
    UMBRAL_MAYORIA = "umbral_mayoria"
    CONVOCATORIA = "convocatoria"
    ELEGIBILIDAD = "elegibilidad"
    QUORUM = "quorum"
    OTRA = "otra"


TOPE_MAYORIA_LEY_675 = 70.0  # art. 45, inc. 2, Ley 675 de 2001 (salvo extinción)


@dataclass(frozen=True)
class RevisionHumana:
    revisor: str
    fecha: datetime
    decision: EstadoRegla
    comentario: str


@dataclass(frozen=True)
class ReglaPropia:
    """Regla extraída del reglamento. Solo se aplica cuando un humano la confirma (RF-02)."""

    id: str
    copropiedad_id: str
    documento_id: str
    version_reglamento: str
    tipo: TipoRegla
    descripcion: str
    asunto: str
    umbral_porcentaje: float | None
    cita: Cita
    estado: EstadoRegla
    origen: str  # p. ej. "extraida-por-llm:<modelo>"
    observaciones: tuple[str, ...] = ()
    revision: RevisionHumana | None = None

    def __post_init__(self) -> None:
        if not self.cita or not self.cita.texto.strip():
            raise ReglaInvalida("Toda regla propia debe tener una cita verificable.")
        if self.umbral_porcentaje is not None and not (0 < self.umbral_porcentaje <= 100):
            raise ReglaInvalida(f"Umbral fuera de rango: {self.umbral_porcentaje}")

    @property
    def es_aplicable(self) -> bool:
        return self.estado is EstadoRegla.CONFIRMADA

    @property
    def supera_tope_legal(self) -> bool:
        return (
            self.umbral_porcentaje is not None
            and self.umbral_porcentaje > TOPE_MAYORIA_LEY_675
        )

    def confirmar(
        self,
        revisor: str,
        fecha: datetime,
        comentario: str = "",
        umbral_porcentaje: float | None = None,
    ) -> "ReglaPropia":
        """Confirmación humana. Una regla ambigua exige que el revisor fije el umbral."""
        self._exigir_revisable()
        if not revisor.strip():
            raise TransicionInvalida("La confirmación exige identificar al revisor humano.")
        umbral = umbral_porcentaje if umbral_porcentaje is not None else self.umbral_porcentaje
        if self.estado is EstadoRegla.AMBIGUA and self.tipo is TipoRegla.UMBRAL_MAYORIA and umbral is None:
            raise TransicionInvalida(
                "Una regla ambigua de mayoría solo se confirma si el revisor fija el umbral."
            )
        if umbral is not None and umbral > TOPE_MAYORIA_LEY_675:
            # Ley 675, art. 45: las mayorías superiores al 70 % se entienden por no escritas
            # (salvo la extinción de la propiedad horizontal, fuera del alcance de este prototipo).
            raise TransicionInvalida(
                f"Umbral de {umbral:g} %: supera el 70 % del art. 45 de la Ley 675 y se entiende por no "
                "escrito. Confírmela con umbral_porcentaje=70 o recházela."
            )
        return replace(
            self,
            estado=EstadoRegla.CONFIRMADA,
            umbral_porcentaje=umbral,
            revision=RevisionHumana(revisor, fecha, EstadoRegla.CONFIRMADA, comentario),
        )

    def rechazar(self, revisor: str, fecha: datetime, comentario: str) -> "ReglaPropia":
        self._exigir_revisable()
        if not revisor.strip():
            raise TransicionInvalida("El rechazo exige identificar al revisor humano.")
        return replace(
            self,
            estado=EstadoRegla.RECHAZADA,
            revision=RevisionHumana(revisor, fecha, EstadoRegla.RECHAZADA, comentario),
        )

    def _exigir_revisable(self) -> None:
        if self.estado not in (EstadoRegla.PENDIENTE, EstadoRegla.AMBIGUA):
            raise TransicionInvalida(
                f"La regla {self.id} ya fue revisada (estado: {self.estado.value})."
            )


@dataclass(frozen=True)
class RespuestaConsulta:
    """Respuesta del RAG (RF-09)."""

    pregunta: str
    texto: str
    citas: tuple[Cita, ...]
    abstencion: bool
    degradada: bool
    motivo: str = ""
    advertencias: tuple[str, ...] = field(default_factory=tuple)

    @property
    def fundamentada(self) -> bool:
        return not self.abstencion and len(self.citas) > 0
