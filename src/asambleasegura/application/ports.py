"""Puertos de entrada (interfaces de casos de uso) que consumen los routers.

Cada puerto es un ``Protocol``: la capa de dominio implementa los casos de uso
concretos (que a su vez hablan con los puertos de salida / repositorios), y el
composition root los inyecta vía las dependencias de FastAPI. Los routers tipan
contra estos protocolos, de modo que la capa web no conoce ni el dominio
concreto ni la BD.

Convención de errores: los métodos lanzan las excepciones de
``application.exceptions`` (``NoEncontrado``, ``ReglaDeDominioViolada``,
``Conflicto``); los routers las traducen a HTTP.
"""

from __future__ import annotations

from typing import Protocol, runtime_checkable
from uuid import UUID

from .dto import (
    AsambleaCreada,
    CargarReglamentoCmd,
    ConfirmarReglaCmd,
    ConsultaCmd,
    CopropiedadCreada,
    CrearAsambleaCmd,
    CrearCopropiedadCmd,
    EjecutarAuditoriaCmd,
    InformeAuditoria,
    ReglaExtraida,
    ReglamentoCargado,
    RespuestaConsulta,
)


@runtime_checkable
class RegistrarCopropiedad(Protocol):
    """RF-01. Debe rechazar con ``ReglaDeDominioViolada`` si la suma de
    coeficientes no es 100 % (tolerancia 0,01)."""

    def ejecutar(self, cmd: CrearCopropiedadCmd) -> CopropiedadCreada: ...


@runtime_checkable
class CargarReglamento(Protocol):
    """RF-02. Persiste el reglamento y dispara la extracción de reglas (RAG)."""

    def ejecutar(self, cmd: CargarReglamentoCmd) -> ReglamentoCargado: ...


@runtime_checkable
class ListarReglas(Protocol):
    """RF-02. Devuelve las reglas extraídas de la copropiedad, con estado y cita."""

    def ejecutar(self, copropiedad_id: UUID) -> list[ReglaExtraida]: ...


@runtime_checkable
class ConfirmarRegla(Protocol):
    """RF-02. Humano confirma o rechaza una regla extraída."""

    def ejecutar(self, cmd: ConfirmarReglaCmd) -> ReglaExtraida: ...


@runtime_checkable
class CrearAsamblea(Protocol):
    """RF-03..RF-05. Crea la asamblea con convocatoria, asistentes y votaciones."""

    def ejecutar(self, cmd: CrearAsambleaCmd) -> AsambleaCreada: ...


@runtime_checkable
class EjecutarAuditoria(Protocol):
    """RF-03..RF-08. Corre la auditoría determinista completa de una asamblea."""

    def ejecutar(self, cmd: EjecutarAuditoriaCmd) -> InformeAuditoria: ...


@runtime_checkable
class ObtenerInformeAuditoria(Protocol):
    """RF-07, RF-08, RF-10. Devuelve el informe; cada hallazgo incluye su cita."""

    def ejecutar(self, auditoria_id: UUID) -> InformeAuditoria: ...


@runtime_checkable
class ResponderConsulta(Protocol):
    """RF-09. Responde con citas o se abstiene si no hay fundamento."""

    def ejecutar(self, cmd: ConsultaCmd) -> RespuestaConsulta: ...


@runtime_checkable
class CopropiedadDeAsamblea(Protocol):
    """V2/IDOR: copropiedad dueña de una asamblea (None si no existe)."""

    def ejecutar(self, asamblea_id: UUID) -> UUID | None: ...
