"""Pruebas de contrato del API (sin BD).

Sustituyen los casos de uso por fakes vía ``app.dependency_overrides``, lo que
demuestra que los routers dependen de puertos inyectables y no de la BD.
Ejecutar: ``pytest -q`` con ``PYTHONPATH=src``.
"""

from __future__ import annotations

from decimal import Decimal
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from asambleasegura.adapters.api import dependencies as deps
from asambleasegura.adapters.api.app import app
from asambleasegura.application import dto
from asambleasegura.application.exceptions import Conflicto, NoEncontrado


class _FakeRegistrar:
    def ejecutar(self, cmd: dto.CrearCopropiedadCmd) -> dto.CopropiedadCreada:
        suma = sum((u.coeficiente for u in cmd.unidades), Decimal("0"))
        return dto.CopropiedadCreada(
            id=uuid4(),
            nombre=cmd.nombre,
            total_unidades=len(cmd.unidades),
            suma_coeficientes=suma,
        )


@pytest.fixture()
def client() -> TestClient:
    c = TestClient(app, raise_server_exceptions=False)
    yield c
    app.dependency_overrides.clear()


def test_crear_copropiedad_ok(client: TestClient) -> None:
    app.dependency_overrides[deps.get_registrar_copropiedad] = _FakeRegistrar
    body = {
        "nombre": "Torre A",
        "unidades": [
            {"identificador": "101", "coeficiente": "60"},
            {"identificador": "102", "coeficiente": "40"},
        ],
    }
    r = client.post("/copropiedades", json=body)
    assert r.status_code == 201, r.text
    assert Decimal(str(r.json()["suma_coeficientes"])) == Decimal("100")


def test_coeficientes_no_suman_cien_devuelve_422(client: TestClient) -> None:
    app.dependency_overrides[deps.get_registrar_copropiedad] = _FakeRegistrar
    body = {
        "nombre": "Torre B",
        "unidades": [
            {"identificador": "101", "coeficiente": "60"},
            {"identificador": "102", "coeficiente": "30"},
        ],
    }
    r = client.post("/copropiedades", json=body)
    assert r.status_code == 422
    assert "100" in r.text


def test_tolerancia_coeficientes(client: TestClient) -> None:
    app.dependency_overrides[deps.get_registrar_copropiedad] = _FakeRegistrar
    body = {
        "nombre": "Torre C",
        "unidades": [
            {"identificador": "101", "coeficiente": "66.6700"},
            {"identificador": "102", "coeficiente": "33.3300"},
        ],
    }
    r = client.post("/copropiedades", json=body)
    assert r.status_code == 201, r.text


def test_error_dominio_se_traduce_a_404(client: TestClient) -> None:
    class _Fake:
        def ejecutar(self, _cid):
            raise NoEncontrado("copropiedad no existe")

    app.dependency_overrides[deps.get_listar_reglas] = _Fake
    cid = str(uuid4())
    r = client.get(f"/copropiedades/{cid}/reglas", headers={"X-Copropiedad-Id": cid})
    assert r.status_code == 404
    assert r.json() == {"detail": "copropiedad no existe"}


def test_conflicto_se_traduce_a_409(client: TestClient) -> None:
    class _Fake:
        def ejecutar(self, _cmd):
            raise Conflicto("regla ya resuelta")

    app.dependency_overrides[deps.get_confirmar_regla] = _Fake
    cid = uuid4()
    app.dependency_overrides[deps.get_resolver_copropiedad_de_regla] = lambda: (lambda _r: cid)
    r = client.post(
        f"/reglas/{uuid4()}/confirmar", json={"confirmada": True}, headers={"X-Copropiedad-Id": str(cid)}
    )
    assert r.status_code == 409


def test_informe_exige_cita_en_cada_hallazgo(client: TestClient) -> None:
    aud_id = uuid4()
    vot_id = uuid4()

    class _Fake:
        def ejecutar(self, _id) -> dto.InformeAuditoria:
            return dto.InformeAuditoria(
                id=aud_id,
                asamblea_id=uuid4(),
                fecha=__import__("datetime").datetime.now(),
                riesgo=dto.NivelRiesgo.medio,
                emitida=True,
                versiones=dto.VersionesNorma(version_ley="675/2001"),
                veredictos_por_decision=(
                    dto.VeredictoDecisionDTO(
                        votacion_id=vot_id,
                        decision="Aprobar presupuesto",
                        veredicto=dto.Veredicto.impugnable,
                        hallazgos=(
                            dto.HallazgoDTO(
                                id=uuid4(),
                                veredicto=dto.Veredicto.impugnable,
                                descripcion="Mayoría insuficiente",
                                cita="Ley 675/2001 art. 45",
                                votacion_id=vot_id,
                            ),
                        ),
                    ),
                ),
            )

    app.dependency_overrides[deps.get_obtener_informe_auditoria] = _Fake
    cid = uuid4()
    app.dependency_overrides[deps.get_copropiedad_de_asamblea] = lambda: (lambda _a: cid)
    r = client.get(f"/auditorias/{aud_id}", headers={"X-Copropiedad-Id": str(cid)})
    assert r.status_code == 200, r.text
    hallazgos = r.json()["veredictos_por_decision"][0]["hallazgos"]
    assert all(h["cita"] for h in hallazgos)
