"""Integración REAL con PostgreSQL + pgvector (no simulada).

Se ejecuta solo si existe TEST_DATABASE_URL (p. ej. el contenedor de Juan David).
Usa una base de datos desechable: borra el esquema 'conocimiento' al empezar.
"""

from __future__ import annotations

import os

import pytest

from asambleasegura.application.conocimiento_normativo.consultar_normativa import ConsultarNormativa
from asambleasegura.application.conocimiento_normativo.extraer_reglas import ExtraerReglasDelReglamento
from asambleasegura.application.conocimiento_normativo.indexar_documento import IndexarDocumentoNormativo
from asambleasegura.application.conocimiento_normativo.lenguaje_publicado import ConsultarReglasAplicables
from asambleasegura.application.conocimiento_normativo.revisar_reglas import RevisarReglaPropia
from asambleasegura.domain.conocimiento_normativo.modelos import EstadoRegla
from asambleasegura.adapters.llm.fake_llm import LLMHeuristicoLocal

from .conftest import COPROPIEDAD

URL = os.getenv("TEST_DATABASE_URL")
pytestmark = [pytest.mark.postgres, pytest.mark.skipif(not URL, reason="requiere TEST_DATABASE_URL")]


@pytest.fixture
def conexion():
    psycopg = pytest.importorskip("psycopg")
    from asambleasegura.adapters.rag.repositorios_pgvector import aplicar_esquema

    c = psycopg.connect(URL)
    with c.cursor() as cur:
        cur.execute("DROP SCHEMA IF EXISTS conocimiento CASCADE")
    c.commit()
    aplicar_esquema(c)
    yield c
    c.close()


def test_flujo_completo_en_postgres(conexion, ley, reglamento, embeddings, guardia, reloj):
    from asambleasegura.adapters.rag.repositorios_pgvector import (
        PostgresConocimiento,
        PostgresReglas,
    )

    repo, reglas = PostgresConocimiento(conexion), PostgresReglas(conexion)
    indexar = IndexarDocumentoNormativo(repo, embeddings, guardia)
    indexar.ejecutar(ley)
    indexar.ejecutar(reglamento)

    vector = embeddings.embeber(["¿Con cuánta antelación se convoca la asamblea ordinaria?"])[0]
    ids = [r.fragmento.id for r in repo.buscar_similares(vector, 4, COPROPIEDAD)]
    assert "ley_675_2001_extracto@senado-consulta-2026-12-08#art-39" in ids
    # Aislamiento: el reglamento de una copropiedad no aparece para otra.
    otros = repo.buscar_similares(vector, 20, "otra-copropiedad")
    assert all(r.fragmento.copropiedad_id is None for r in otros)

    res = ExtraerReglasDelReglamento(LLMHeuristicoLocal(), reglas, guardia).ejecutar(reglamento)
    assert reglas.listar(COPROPIEDAD, "2025-01", EstadoRegla.CONFIRMADA) == []
    regla = next(r for r in res.reglas if r.umbral_porcentaje == 60.0)
    RevisarReglaPropia(reglas, reloj).confirmar(regla.id, revisor="ricardo")
    conjunto = ConsultarReglasAplicables(reglas).ejecutar(COPROPIEDAD, "2025-01")
    assert [r.regla_id for r in conjunto.reglas] == [regla.id]

    with conexion.cursor() as cur:
        cur.execute("SELECT count(*) FROM conocimiento.reglas_aplicables")
        assert cur.fetchone()[0] == 1

    r = ConsultarNormativa(repo, embeddings, LLMHeuristicoLocal(), guardia).ejecutar(
        "¿Qué tasa de interés de mora puede cobrar el conjunto?", COPROPIEDAD)
    assert r.abstencion


def test_la_base_impide_confirmar_sin_revisor(conexion):
    with conexion.cursor() as cur, pytest.raises(Exception):
        cur.execute(
            """INSERT INTO conocimiento.regla_propia (id, copropiedad_id, documento_id, version_reglamento,
               tipo, asunto, descripcion, estado, origen, cita)
               VALUES ('x','c','d','v','otra','a','d','confirmada','test','{"texto":"abc"}')""")
    conexion.rollback()


def test_postgres_conserva_la_revision_al_reextraer_y_no_reescribe_versiones(
    conexion, reglamento, embeddings, guardia, reloj
):
    """Regresión de la revisión del PR #1, contra la base real."""
    from dataclasses import replace

    from asambleasegura.adapters.rag.repositorios_pgvector import PostgresConocimiento, PostgresReglas
    from asambleasegura.domain.conocimiento_normativo.errores import VersionDocumentoModificada

    repo, reglas = PostgresConocimiento(conexion), PostgresReglas(conexion)
    indexar = IndexarDocumentoNormativo(repo, embeddings, guardia)
    indexar.ejecutar(reglamento)
    extraer = ExtraerReglasDelReglamento(LLMHeuristicoLocal(), reglas, guardia)
    regla_60 = next(r for r in extraer.ejecutar(reglamento).reglas if r.umbral_porcentaje == 60.0)
    RevisarReglaPropia(reglas, reloj).confirmar(regla_60.id, revisor="revisor-1")

    extraer.ejecutar(reglamento)
    # Aunque la aplicación lo intentara, la base no deja volver una regla confirmada a pendiente.
    reglas.guardar(replace(regla_60, estado=EstadoRegla.PENDIENTE, revision=None))

    assert reglas.obtener(regla_60.id).estado is EstadoRegla.CONFIRMADA
    conjunto = ConsultarReglasAplicables(reglas).ejecutar(COPROPIEDAD, "2025-01")
    assert [r.regla_id for r in conjunto.reglas] == [regla_60.id]
    with pytest.raises(VersionDocumentoModificada):
        indexar.ejecutar(replace(reglamento, texto=reglamento.texto.replace("sesenta", "cincuenta")))


def test_postgres_dos_cargas_simultaneas_de_la_misma_version_no_se_mezclan(conexion, reglamento, embeddings, guardia):
    """Carrera de inmutabilidad: dos conexiones cargan la misma versión con textos distintos a la vez."""
    import threading
    from dataclasses import replace

    import psycopg

    from asambleasegura.adapters.rag.repositorios_pgvector import PostgresConocimiento
    from asambleasegura.domain.conocimiento_normativo.errores import VersionDocumentoModificada

    variantes = [reglamento, replace(reglamento, texto=reglamento.texto.replace("sesenta", "cincuenta"))]
    barrera, resultados = threading.Barrier(2), []

    def cargar(doc):
        with psycopg.connect(URL) as c:
            indexar = IndexarDocumentoNormativo(PostgresConocimiento(c), embeddings, guardia)
            barrera.wait()
            try:
                indexar.ejecutar(doc)
                resultados.append(("ok", doc.huella))
            except VersionDocumentoModificada:
                resultados.append(("rechazada", doc.huella))

    hilos = [threading.Thread(target=cargar, args=(d,)) for d in variantes]
    for h in hilos:
        h.start()
    for h in hilos:
        h.join()
    assert sorted(r[0] for r in resultados) == ["ok", "rechazada"]
    ganadora = next(h for estado, h in resultados if estado == "ok")
    with conexion.cursor() as cur:
        cur.execute("SELECT DISTINCT huella_documento FROM conocimiento.fragmento_normativo WHERE copropiedad_id = %s",
                    (reglamento.copropiedad_id,))
        assert [f[0] for f in cur.fetchall()] == [ganadora]
