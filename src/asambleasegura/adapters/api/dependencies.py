"""Composition root: cablea los puertos de aplicación.

Por defecto usa fakes en memoria + FakeLLM para que el prototipo levante sin el
motor de dominio ni el RAG reales. Cuando existan implementaciones reales,
sustituir el bloque de ``_USE_CASES`` o fijar ``USE_FAKE_USE_CASES=false``.
"""

from __future__ import annotations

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
from .settings import get_settings

_STORE = InMemoryStore()
_LLM = FakeLLM(caido=False)
_USE_CASES = build_fake_use_cases(store=_STORE, llm=_LLM)


def get_store() -> InMemoryStore:
    return _STORE


def get_llm() -> FakeLLM:
    return _LLM


def get_registrar_copropiedad() -> RegistrarCopropiedad:
    if get_settings().use_fake_use_cases:
        return _USE_CASES["registrar_copropiedad"]
    raise NotImplementedError("Caso de uso real no cableado.")


def get_cargar_reglamento() -> CargarReglamento:
    if get_settings().use_fake_use_cases:
        return _USE_CASES["cargar_reglamento"]
    raise NotImplementedError("Caso de uso real no cableado.")


def get_listar_reglas() -> ListarReglas:
    if get_settings().use_fake_use_cases:
        return _USE_CASES["listar_reglas"]
    raise NotImplementedError("Caso de uso real no cableado.")


def get_confirmar_regla() -> ConfirmarRegla:
    if get_settings().use_fake_use_cases:
        return _USE_CASES["confirmar_regla"]
    raise NotImplementedError("Caso de uso real no cableado.")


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
    if get_settings().use_fake_use_cases:
        return _USE_CASES["responder_consulta"]
    raise NotImplementedError("Caso de uso real no cableado.")
