"""Regresión RH-S7: auditorías concurrentes sobre el store en memoria.

La API corre los endpoints síncronos en un pool de hilos. En la prueba k6 de
NFR-01 (50 auditorías/s durante 10 min) 15 de 30 000 auditorías no devolvieron
201. FakeEjecutarAuditoria recorría ``store.auditorias`` mientras otros hilos
insertaban, sin candado.
"""

from __future__ import annotations

import sys
import threading
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, date, datetime
from decimal import Decimal

import pytest

from asambleasegura.adapters.fakes.store import InMemoryStore
from asambleasegura.adapters.fakes.use_cases import (
    FakeCrearAsamblea,
    FakeEjecutarAuditoria,
    FakeRegistrarCopropiedad,
)
from asambleasegura.application.dto import (
    ConvocatoriaCmd,
    CrearAsambleaCmd,
    CrearCopropiedadCmd,
    EjecutarAuditoriaCmd,
    ModalidadAsamblea,
    TipoAsamblea,
    UnidadCmd,
    VotacionCmd,
)
from asambleasegura.application.exceptions import Conflicto


@pytest.fixture
def cambio_de_hilo_agresivo():
    """Fuerza cambios de hilo frecuentes para que la carrera aparezca en segundos."""
    anterior = sys.getswitchinterval()
    sys.setswitchinterval(1e-6)
    yield
    sys.setswitchinterval(anterior)


def _crear_asambleas(store: InMemoryStore, n: int) -> list:
    cop = FakeRegistrarCopropiedad(store).ejecutar(
        CrearCopropiedadCmd(
            nombre="Concurrencia",
            unidades=(UnidadCmd("101", Decimal("60")), UnidadCmd("102", Decimal("40"))),
        )
    )
    crear = FakeCrearAsamblea(store)
    cmd = CrearAsambleaCmd(
        copropiedad_id=cop.id,
        tipo=TipoAsamblea.ordinaria,
        modalidad=ModalidadAsamblea.presencial,
        fecha=datetime(2027, 4, 30, 18, tzinfo=UTC),
        convocatoria=ConvocatoriaCmd(fecha_envio=date(2027, 4, 10), orden_del_dia="Presupuesto"),
        votaciones=(VotacionCmd(decision="Presupuesto", coeficientes_a_favor=Decimal("55")),),
    )
    return [crear.ejecutar(cmd).id for _ in range(n)]


def test_auditorias_concurrentes_de_asambleas_distintas_no_fallan(cambio_de_hilo_agresivo):
    store = InMemoryStore()
    ids = _crear_asambleas(store, 3000)
    auditar = FakeEjecutarAuditoria(store)
    errores: list[BaseException] = []

    def tarea(aid):
        try:
            auditar.ejecutar(EjecutarAuditoriaCmd(asamblea_id=aid))
        except BaseException as exc:  # noqa: BLE001 - se reporta en el assert
            errores.append(exc)

    with ThreadPoolExecutor(max_workers=16) as pool:
        list(pool.map(tarea, ids))

    assert errores == [], f"{len(errores)} errores, p. ej. {errores[:1]!r}"
    assert len(store.auditorias) == len(ids)


def test_auditoria_concurrente_de_la_misma_asamblea_se_emite_una_sola_vez(
    cambio_de_hilo_agresivo,
):
    store = InMemoryStore()
    (aid,) = _crear_asambleas(store, 1)
    auditar = FakeEjecutarAuditoria(store)
    hilos = 8
    barrera = threading.Barrier(hilos)
    resultados: list[str] = []

    def tarea():
        barrera.wait()
        try:
            auditar.ejecutar(EjecutarAuditoriaCmd(asamblea_id=aid))
            resultados.append("emitida")
        except Conflicto:
            resultados.append("conflicto")

    ts = [threading.Thread(target=tarea) for _ in range(hilos)]
    for t in ts:
        t.start()
    for t in ts:
        t.join()

    assert resultados.count("emitida") == 1
    assert resultados.count("conflicto") == hilos - 1
    assert len(store.auditorias) == 1
