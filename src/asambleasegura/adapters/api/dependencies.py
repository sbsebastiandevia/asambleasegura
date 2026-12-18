"""Composition root: cablea los puertos de aplicación.

RF-02/RF-09 usan el módulo de conocimiento normativo (memoria + LLM simulado por
defecto). Copropiedad, asamblea y auditoría siguen en fakes hasta el motor real.
"""

from __future__ import annotations

from uuid import UUID

from ...application.ports import (
    CargarReglamento,
    ConfirmarRegla,
    CrearAsamblea,
    EjecutarAuditoria,
    ListarReglas,
    ObtenerInformeAuditoria,
    RegistrarCopropiedad,
    ResponderConsulta,
)
from ..fakes import FakeLLM, InMemoryStore, build_fake_use_cases
from .conocimiento_bridge import get_conocimiento_bridge
from .settings import get_settings

_STORE = InMemoryStore()
_LLM = FakeLLM(caido=False)
_USE_CASES = build_fake_use_cases(store=_STORE, llm=_LLM)


def get_store() -> InMemoryStore:
    return _STORE


def get_llm() -> FakeLLM:
    """FakeLLM del stack de motor (auditoría). El LLM de consultas es el del bridge."""
    return _LLM


def get_registrar_copropiedad() -> RegistrarCopropiedad:
    if get_settings().use_fake_use_cases:
        return _USE_CASES["registrar_copropiedad"]
    raise NotImplementedError("Caso de uso real no cableado.")


def get_cargar_reglamento() -> CargarReglamento:
    return get_conocimiento_bridge().cargar


def get_listar_reglas() -> ListarReglas:
    return get_conocimiento_bridge().listar


def get_confirmar_regla() -> ConfirmarRegla:
    return get_conocimiento_bridge().confirmar


def get_crear_asamblea() -> CrearAsamblea:
    if get_settings().use_fake_use_cases:
        return _USE_CASES["crear_asamblea"]
    raise NotImplementedError("Caso de uso real no cableado.")


def get_ejecutar_auditoria() -> EjecutarAuditoria:
    if get_settings().use_fake_use_cases:
        return _USE_CASES["ejecutar_auditoria"]
    raise NotImplementedError("Caso de uso real no cableado.")


def get_obtener_informe_auditoria() -> ObtenerInformeAuditoria:
    if get_settings().use_fake_use_cases:
        return _USE_CASES["obtener_informe"]
    raise NotImplementedError("Caso de uso real no cableado.")


def get_responder_consulta() -> ResponderConsulta:
    bridge = get_conocimiento_bridge()
    bridge.asegurar_ley_corpus()
    return bridge.consultar


def get_copropiedad_de_asamblea():
    """V2/IDOR: puerto ``CopropiedadDeAsamblea`` cableado como los demás casos de uso.

    Devuelve un callable ``asamblea_id -> copropiedad_id | None``; ``None`` hace
    que el control falle cerrado (404).
    """
    if get_settings().use_fake_use_cases:
        return _USE_CASES["copropiedad_de_asamblea"].ejecutar
    raise NotImplementedError("Caso de uso real no cableado.")


def get_resolver_copropiedad_de_regla():
    """V2/IDOR: devuelve la copropiedad dueña de una regla extraída (None si no existe)."""
    return get_conocimiento_bridge().copropiedad_de_regla
