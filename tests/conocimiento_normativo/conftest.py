"""Fixtures compartidas. Todas las pruebas de esta carpeta usan adaptadores SIMULADOS
salvo las marcadas con @pytest.mark.postgres o @pytest.mark.gemini."""

from __future__ import annotations

import sys
from datetime import datetime, timezone
from pathlib import Path

import pytest

# Mientras no exista el pyproject.toml común del equipo (Rol D), se agrega src/ al path aquí.
_SRC = Path(__file__).resolve().parents[2] / "src"
if str(_SRC) not in sys.path:
    sys.path.insert(0, str(_SRC))

from asambleasegura.application.conocimiento_normativo.privacidad import GuardiaPrivacidad
from asambleasegura.adapters.composicion_conocimiento import cargar_documento
from asambleasegura.adapters.rag.embeddings_locales import EmbeddingsHash
from asambleasegura.adapters.rag.repositorios_memoria import (
    ConocimientoEnMemoria,
    EventosEnMemoria,
    ReglasEnMemoria,
)

RAIZ = Path(__file__).resolve().parents[2]
COPROPIEDAD = "conjunto-los-almendros"
NOMBRES = ["Marta Lucía Pérez Gómez"]


class RelojFijo:
    def ahora(self) -> datetime:
        return datetime(2026, 12, 8, 20, 0, tzinfo=timezone.utc)


@pytest.fixture
def ley():
    return cargar_documento(RAIZ / "corpus" / "ley_675_2001_extracto.md")


@pytest.fixture
def reglamento():
    return cargar_documento(RAIZ / "corpus" / "reglamento_ficticio_conjunto_los_almendros.md", COPROPIEDAD)


@pytest.fixture
def guardia():
    return GuardiaPrivacidad(NOMBRES)


@pytest.fixture
def repo_conocimiento():
    return ConocimientoEnMemoria()


@pytest.fixture
def repo_reglas():
    return ReglasEnMemoria()


@pytest.fixture
def eventos():
    return EventosEnMemoria()


@pytest.fixture
def embeddings():
    return EmbeddingsHash()


@pytest.fixture
def reloj():
    return RelojFijo()


@pytest.fixture
def base_indexada(ley, reglamento, repo_conocimiento, embeddings, guardia):
    from asambleasegura.application.conocimiento_normativo.indexar_documento import (
        IndexarDocumentoNormativo,
    )

    indexar = IndexarDocumentoNormativo(repo_conocimiento, embeddings, guardia)
    indexar.ejecutar(ley)
    indexar.ejecutar(reglamento)
    return repo_conocimiento


def pytest_configure(config):
    for marca in (
        "simulado: usa adaptadores simulados (sin servicios externos)",
        "postgres: integración REAL con PostgreSQL + pgvector (requiere TEST_DATABASE_URL)",
        "gemini: llamada REAL a Gemini (requiere GEMINI_API_KEY y ASAMBLEA_PRUEBAS_REALES=1)",
    ):
        config.addinivalue_line("markers", marca)
