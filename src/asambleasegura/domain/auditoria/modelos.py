"""Tipos y constantes del motor determinista (sin dependencias externas)."""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal
from enum import Enum
from uuid import UUID, uuid4

CITA_ART_39 = "Ley 675 de 2001, art. 39"
CITA_ART_39_P1 = "Ley 675 de 2001, art. 39, parágrafo 1"
CITA_ART_39_P2 = "Ley 675 de 2001, art. 39, parágrafo 2"
CITA_ART_41 = "Ley 675 de 2001, art. 41"
CITA_ART_42 = "Ley 675 de 2001, art. 42, parágrafo"
CITA_ART_45 = "Ley 675 de 2001, art. 45"
CITA_ART_46 = "Ley 675 de 2001, art. 46"
CITA_ART_46_N5 = "Ley 675 de 2001, art. 46, numeral 5"
CITA_ART_46_PAR = "Ley 675 de 2001, art. 46, parágrafo"
CITA_ART_47 = "Ley 675 de 2001, art. 47"
CITA_ART_49 = "Ley 675 de 2001, art. 49"

UMBRAL_QUORUM_PRIMERA = Decimal("50")
UMBRAL_CALIFICADA = Decimal("70")
ANTELACION_MINIMA = 15
PLAZO_ACTA_HABILES = 20


class Veredicto(str, Enum):
    valida = "valida"
    impugnable = "impugnable"
    nula = "nula"


class NivelRiesgo(str, Enum):
    bajo = "bajo"
    medio = "medio"
    alto = "alto"


@dataclass(frozen=True)
class Hallazgo:
    id: UUID
    veredicto: Veredicto
    descripcion: str
    cita: str
    votacion_id: UUID | None = None


def nuevo_hallazgo(
    veredicto: Veredicto,
    descripcion: str,
    cita: str,
    votacion_id: UUID | None = None,
) -> Hallazgo:
    return Hallazgo(uuid4(), veredicto, descripcion, cita, votacion_id)


@dataclass(frozen=True)
class ResultadoQuorum:
    valido: bool
    descripcion: str
    cita: str
    segunda: datetime | None = None


@dataclass(frozen=True)
class ResultadoMayoria:
    aprobada: bool
    invalida: bool
    descripcion: str
    cita: str
    porcentaje_representados: Decimal | None = None
