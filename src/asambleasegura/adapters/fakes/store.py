"""Almacén en memoria compartido por los fakes del composition root."""

from __future__ import annotations

import threading
from dataclasses import dataclass, field
from datetime import date, datetime
from decimal import Decimal
from uuid import UUID

from ...application.dto import (
    AsambleaCreada,
    CopropiedadCreada,
    EstadoRegla,
    InformeAuditoria,
    ModalidadAsamblea,
    ReglaExtraida,
    TipoAsamblea,
)


@dataclass
class UnidadStored:
    id: UUID
    identificador: str
    coeficiente: Decimal
    en_mora: bool


@dataclass
class CopropiedadStored:
    creada: CopropiedadCreada
    unidades: list[UnidadStored] = field(default_factory=list)


@dataclass
class AsambleaStored:
    creada: AsambleaCreada
    tipo: TipoAsamblea
    modalidad: ModalidadAsamblea
    fecha: datetime
    fecha_envio_convocatoria: date
    orden_del_dia: str | None
    segunda_convocatoria: bool
    coeficientes_asistentes: Decimal
    num_asistentes: int
    votaciones: list[dict]
    acta: dict | None = None
    incluye_relacion_morosos: bool = True
    constancia_segunda: bool = True


@dataclass
class InMemoryStore:
    copropiedades: dict[UUID, CopropiedadStored] = field(default_factory=dict)
    reglamentos: dict[UUID, dict] = field(default_factory=dict)
    reglas: dict[UUID, ReglaExtraida] = field(default_factory=dict)
    reglas_por_copropiedad: dict[UUID, list[UUID]] = field(default_factory=dict)
    asambleas: dict[UUID, AsambleaStored] = field(default_factory=dict)
    auditorias: dict[UUID, InformeAuditoria] = field(default_factory=dict)
    # Índice asamblea -> auditoría (None = reservada mientras se calcula). Evita recorrer
    # todas las auditorías en cada petición y hace atómico el chequeo de duplicados (RH-S7).
    auditoria_por_asamblea: dict[UUID, UUID | None] = field(default_factory=dict)
    # La API ejecuta los endpoints síncronos en un pool de hilos: el acceso concurrente
    # a las auditorías se protege con este candado.
    lock: threading.Lock = field(default_factory=threading.Lock, repr=False, compare=False)
    llm_caido: bool = False

    def reglas_de(self, copropiedad_id: UUID) -> list[ReglaExtraida]:
        ids = self.reglas_por_copropiedad.get(copropiedad_id, [])
        return [self.reglas[i] for i in ids if i in self.reglas]

    def reglas_confirmadas(self, copropiedad_id: UUID) -> list[ReglaExtraida]:
        return [r for r in self.reglas_de(copropiedad_id) if r.estado == EstadoRegla.confirmada]
