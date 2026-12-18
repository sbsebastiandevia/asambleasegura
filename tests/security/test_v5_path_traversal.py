"""V5 · Path traversal / lectura fuera del corpus (R-08) (STRIDE: Information
Disclosure / OWASP A01:2021)."""

from __future__ import annotations

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from asambleasegura.adapters.api.conocimiento_normativo_referencia import crear_router
from asambleasegura.adapters.composicion_conocimiento import construir_contexto
from asambleasegura.adapters.llm.fake_llm import LLMHeuristicoLocal


@pytest.fixture()
def cliente_referencia(monkeypatch) -> TestClient:
    monkeypatch.delenv("ASAMBLEA_DATABASE_URL", raising=False)
    app = FastAPI()
    app.include_router(crear_router(construir_contexto(llm_base=LLMHeuristicoLocal())), prefix="/api/v1")
    return TestClient(app)


@pytest.mark.parametrize(
    "ruta",
    [
        "/etc/passwd",
        "C:\\Windows\\win.ini",
        "corpus/../../pyproject.toml",
        "corpus/..%2f..%2f.env",
    ],
    ids=["absoluta-posix", "absoluta-windows", "relativa-escape", "codificada"],
)
def test_no_lee_documentos_fuera_del_corpus(cliente_referencia: TestClient, ruta: str) -> None:
    """V5 (R-08): cualquier ruta que salga del directorio de corpus da 400 o 404, nunca contenido."""
    r = cliente_referencia.post("/api/v1/copropiedades/x/reglamento", json={"ruta_documento": ruta})
    assert r.status_code in (400, 404), (ruta, r.status_code)
    assert "[project]" not in r.text and "root:" not in r.text
