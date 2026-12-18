"""Fixtures compartidas de pruebas."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from asambleasegura.adapters.api.app import app
from asambleasegura.adapters.api.conocimiento_bridge import reset_conocimiento_bridge
from asambleasegura.adapters.api.dependencies import get_llm, get_store


@pytest.fixture()
def client(monkeypatch) -> TestClient:
    # Evita que un DATABASE_URL local SQLAlchemy afecte el conocimiento (memoria).
    monkeypatch.delenv("ASAMBLEA_DATABASE_URL", raising=False)
    monkeypatch.setenv("ASAMBLEA_LLM_PROVEEDOR", "simulado")

    store = get_store()
    store.copropiedades.clear()
    store.reglamentos.clear()
    store.reglas.clear()
    store.reglas_por_copropiedad.clear()
    store.asambleas.clear()
    store.auditorias.clear()
    store.auditoria_por_asamblea.clear()
    store.llm_caido = False
    get_llm().caido = False
    reset_conocimiento_bridge()

    with TestClient(app, raise_server_exceptions=False) as c:
        yield c
    app.dependency_overrides.clear()
    reset_conocimiento_bridge()
