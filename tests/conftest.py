"""Fixtures compartidas de pruebas."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from asambleasegura.adapters.api.app import app
from asambleasegura.adapters.api.dependencies import get_llm, get_store


@pytest.fixture()
def client() -> TestClient:
    store = get_store()
    store.copropiedades.clear()
    store.reglamentos.clear()
    store.reglas.clear()
    store.reglas_por_copropiedad.clear()
    store.asambleas.clear()
    store.auditorias.clear()
    store.llm_caido = False
    get_llm().caido = False
    with TestClient(app, raise_server_exceptions=False) as c:
        yield c
    app.dependency_overrides.clear()
