"""Integración API: RF-02/RF-09 cableados al módulo de conocimiento (memoria + simulado)."""

from __future__ import annotations

from fastapi.testclient import TestClient


def test_flujo_reglamento_reglas_consulta(client: TestClient) -> None:
    cop = client.post(
        "/copropiedades",
        json={
            "nombre": "Los Almendros",
            "unidades": [
                {"identificador": "101", "coeficiente": "50"},
                {"identificador": "102", "coeficiente": "50"},
            ],
        },
    )
    assert cop.status_code == 201, cop.text
    cid = cop.json()["id"]
    # V2/IDOR: toda operación sobre la copropiedad declara quién la pide.
    client.headers["X-Copropiedad-Id"] = cid

    reg = client.post(
        f"/copropiedades/{cid}/reglamento",
        json={
            "contenido": (
                "Artículo 32. Para aprobar el presupuesto anual se exige el 60 % "
                "de los coeficientes."
            ),
            "nombre_archivo": "reglamento.md",
        },
    )
    assert reg.status_code == 202, reg.text
    assert reg.json()["version"] == 1

    reglas = client.get(f"/copropiedades/{cid}/reglas")
    assert reglas.status_code == 200
    body = reglas.json()
    assert len(body) >= 1
    assert all(r["estado"] == "pendiente" for r in body)
    assert any("32" in r["cita"] for r in body)

    conf = client.post(
        f"/reglas/{body[0]['id']}/confirmar",
        json={"confirmada": True, "revisor": "juan"},
    )
    assert conf.status_code == 200, conf.text
    assert conf.json()["estado"] == "confirmada"

    consulta = client.post(
        "/consultas",
        json={
            "pregunta": "¿Con cuánta antelación se convoca la asamblea ordinaria?",
            "copropiedad_id": cid,
        },
    )
    assert consulta.status_code == 200, consulta.text
    payload = consulta.json()
    assert payload["se_abstuvo"] is False
    assert payload["citas"]
    assert "15" in payload["respuesta"]
