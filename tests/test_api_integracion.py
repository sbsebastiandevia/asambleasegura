"""Pruebas de integración del composition root (fakes cableados)."""

from __future__ import annotations

from datetime import date, datetime, timezone

from fastapi.testclient import TestClient


def test_health(client: TestClient) -> None:
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json()["status"] == "ok"
    assert "X-Request-ID" in r.headers


def test_flujo_auditoria_completo(client: TestClient) -> None:
    cop = client.post(
        "/copropiedades",
        json={
            "nombre": "Conjunto Demo",
            "unidades": [
                {"identificador": "101", "coeficiente": "60"},
                {"identificador": "102", "coeficiente": "40"},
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
            "contenido": "Artículo 32. Para aprobar el presupuesto anual se exige el 60 % de los coeficientes."
        },
    )
    assert reg.status_code == 202, reg.text

    reglas = client.get(f"/copropiedades/{cid}/reglas")
    assert reglas.status_code == 200
    assert len(reglas.json()) >= 1
    assert all(r["cita"] for r in reglas.json())

    regla_id = reglas.json()[0]["id"]
    conf = client.post(f"/reglas/{regla_id}/confirmar", json={"confirmada": True})
    assert conf.status_code == 200
    assert conf.json()["estado"] == "confirmada"

    asamblea = client.post(
        "/asambleas",
        json={
            "copropiedad_id": cid,
            "tipo": "ordinaria",
            "modalidad": "presencial",
            "fecha": datetime(2027, 4, 30, 18, 0, tzinfo=timezone.utc).isoformat(),
            "convocatoria": {
                "fecha_envio": date(2027, 4, 10).isoformat(),
                "orden_del_dia": "Presupuesto",
                "segunda_convocatoria": False,
            },
            "asistentes": [],
            "votaciones": [
                {
                    "decision": "Aprobar presupuesto",
                    "coeficientes_a_favor": "55",
                    "requiere_mayoria_calificada": False,
                }
            ],
            "acta": {
                "fecha_publicacion": date(2027, 5, 10).isoformat(),
                "contenido": "Acta con votos de cada decisión",
                "firmas": {"presidente": "A", "secretario": "B"},
            },
        },
    )
    assert asamblea.status_code == 201, asamblea.text
    aid = asamblea.json()["id"]

    aud = client.post(f"/asambleas/{aid}/auditoria")
    assert aud.status_code == 201, aud.text
    body = aud.json()
    assert body["emitida"] is True
    assert body["versiones"]["version_ley"]
    for v in body["veredictos_por_decision"]:
        for h in v["hallazgos"]:
            assert h["cita"]

    informe = client.get(f"/auditorias/{body['id']}")
    assert informe.status_code == 200


def test_consulta_y_degradacion_llm(client: TestClient, monkeypatch) -> None:
    # V8: el endpoint de caos está cerrado por defecto; se abre solo en pruebas.
    monkeypatch.setenv("ASAMBLEA_OPS_ABIERTO", "1")
    ok = client.post(
        "/consultas",
        json={"pregunta": "¿Con cuánta antelación se convoca la asamblea ordinaria?"},
    )
    assert ok.status_code == 200
    assert ok.json()["se_abstuvo"] is False
    assert ok.json()["citas"]

    client.post("/ops/llm/caos", params={"caido": True})
    # Pregunta que sí recupera fragmentos: así se invoca el LLM y degrada (NFR-06).
    deg = client.post(
        "/consultas",
        json={"pregunta": "¿Con cuánta antelación se convoca la asamblea ordinaria?"},
    )
    assert deg.status_code == 200
    assert deg.json()["degradada"] is True

    # Determinista sigue vivo
    health = client.get("/health")
    assert health.status_code == 200
