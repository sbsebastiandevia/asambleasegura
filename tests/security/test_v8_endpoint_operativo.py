"""V8 · Endpoint operativo sin autorización (STRIDE: Denial of Service,
Elevation of Privilege / OWASP A01:2021, A05:2021).

``POST /ops/llm/caos`` degrada el LLM a propósito (pruebas NFR-06). Si queda
expuesto, cualquiera puede dejar el servicio en modo degradado.
"""

from __future__ import annotations

from fastapi.testclient import TestClient


def test_endpoint_de_caos_exige_token_si_esta_configurado(client: TestClient, monkeypatch) -> None:
    """V8: con ASAMBLEA_OPS_TOKEN definido, sin token o con token errado se rechaza con 403."""
    monkeypatch.setenv("ASAMBLEA_OPS_TOKEN", "token-de-prueba")
    assert client.post("/ops/llm/caos", params={"caido": True}).status_code == 403
    r = client.post("/ops/llm/caos", params={"caido": True}, headers={"X-Ops-Token": "otro"})
    assert r.status_code == 403
    ok = client.post("/ops/llm/caos", params={"caido": False}, headers={"X-Ops-Token": "token-de-prueba"})
    assert ok.status_code == 200
