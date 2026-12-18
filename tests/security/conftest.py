"""Fixtures del Rol C · pruebas negativas de seguridad (Entregable 3).

Todas las pruebas son offline y deterministas: usan el composition root con
fakes en memoria y el LLM simulado (fixture ``client`` de ``tests/conftest.py``).
Cada prueba lleva en su docstring el vector del modelo de amenazas
(``docs/specs/sdd/05-modelado-amenazas.md``) que cubre.
"""

from __future__ import annotations

from datetime import date, datetime, timezone

import pytest
from fastapi.testclient import TestClient

HEADER_COPROPIEDAD = "X-Copropiedad-Id"

REGLAMENTO_BASICO = (
    "Artículo 32. Para aprobar el presupuesto anual se exige el 60 % de los coeficientes."
)


def crear_copropiedad(client: TestClient, nombre: str) -> str:
    r = client.post(
        "/copropiedades",
        json={
            "nombre": nombre,
            "unidades": [
                {"identificador": "101", "coeficiente": "60"},
                {"identificador": "102", "coeficiente": "40"},
            ],
        },
    )
    assert r.status_code == 201, r.text
    return r.json()["id"]


def cuerpo_asamblea(copropiedad_id: str) -> dict:
    return {
        "copropiedad_id": copropiedad_id,
        "tipo": "ordinaria",
        "modalidad": "presencial",
        "fecha": datetime(2027, 4, 30, 18, 0, tzinfo=timezone.utc).isoformat(),
        "convocatoria": {
            "fecha_envio": date(2027, 4, 10).isoformat(),
            "orden_del_dia": "Presupuesto",
            "segunda_convocatoria": False,
        },
        "votaciones": [
            {"decision": "Aprobar presupuesto", "coeficientes_a_favor": "55"}
        ],
    }


@pytest.fixture()
def dos_copropiedades(client: TestClient) -> dict:
    """Copropiedad A (atacante) y B (víctima), B con reglamento, regla y auditoría."""
    a = crear_copropiedad(client, "Conjunto A")
    b = crear_copropiedad(client, "Conjunto B")
    h_b = {HEADER_COPROPIEDAD: b}
    r = client.post(f"/copropiedades/{b}/reglamento", json={"contenido": REGLAMENTO_BASICO}, headers=h_b)
    assert r.status_code == 202, r.text
    reglas = client.get(f"/copropiedades/{b}/reglas", headers=h_b).json()
    assert reglas, "el reglamento de B debe producir al menos una regla"
    asamblea = client.post("/asambleas", json=cuerpo_asamblea(b), headers=h_b)
    assert asamblea.status_code == 201, asamblea.text
    aud = client.post(f"/asambleas/{asamblea.json()['id']}/auditoria", headers=h_b)
    assert aud.status_code == 201, aud.text
    return {
        "a": a,
        "b": b,
        "regla_b": reglas[0]["id"],
        "asamblea_b": asamblea.json()["id"],
        "auditoria_b": aud.json()["id"],
    }
