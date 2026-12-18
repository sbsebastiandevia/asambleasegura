"""V2 · Control de acceso roto / IDOR entre copropiedades (STRIDE: Elevation of
Privilege, Information Disclosure / OWASP A01:2021).

El prototipo no autentica usuarios. El control de E3 es un primer nivel: la
cabecera ``X-Copropiedad-Id`` declara la copropiedad del solicitante y toda
operación sobre un recurso de otra copropiedad se rechaza con 403 sin revelar
datos.
"""

from __future__ import annotations

from fastapi.testclient import TestClient

from .conftest import HEADER_COPROPIEDAD, REGLAMENTO_BASICO, cuerpo_asamblea


def test_idor_listar_reglas_de_otra_copropiedad(client: TestClient, dos_copropiedades: dict) -> None:
    """V2: A no puede leer las reglas extraídas del reglamento de B."""
    d = dos_copropiedades
    r = client.get(f"/copropiedades/{d['b']}/reglas", headers={HEADER_COPROPIEDAD: d["a"]})
    assert r.status_code == 403
    assert "Artículo 32" not in r.text


def test_idor_cargar_reglamento_en_otra_copropiedad(client: TestClient, dos_copropiedades: dict) -> None:
    """V2: A no puede sobrescribir el reglamento de B."""
    d = dos_copropiedades
    r = client.post(
        f"/copropiedades/{d['b']}/reglamento",
        json={"contenido": REGLAMENTO_BASICO.replace("60", "10")},
        headers={HEADER_COPROPIEDAD: d["a"]},
    )
    assert r.status_code == 403


def test_idor_confirmar_regla_de_otra_copropiedad(client: TestClient, dos_copropiedades: dict) -> None:
    """V2: A no puede confirmar (ni rechazar) una regla de B; la regla sigue pendiente."""
    d = dos_copropiedades
    r = client.post(
        f"/reglas/{d['regla_b']}/confirmar",
        json={"confirmada": True, "revisor": "atacante"},
        headers={HEADER_COPROPIEDAD: d["a"]},
    )
    assert r.status_code == 403
    reglas = client.get(f"/copropiedades/{d['b']}/reglas", headers={HEADER_COPROPIEDAD: d["b"]}).json()
    assert all(x["estado"] != "confirmada" for x in reglas)


def test_idor_leer_auditoria_de_otra_copropiedad(client: TestClient, dos_copropiedades: dict) -> None:
    """V2: A no puede leer el informe de auditoría de una asamblea de B."""
    d = dos_copropiedades
    r = client.get(f"/auditorias/{d['auditoria_b']}", headers={HEADER_COPROPIEDAD: d["a"]})
    assert r.status_code == 403
    assert "veredictos_por_decision" not in r.text


def test_idor_auditar_o_crear_asamblea_de_otra_copropiedad(client: TestClient, dos_copropiedades: dict) -> None:
    """V2: A no puede disparar auditorías ni crear asambleas a nombre de B."""
    d = dos_copropiedades
    h_a = {HEADER_COPROPIEDAD: d["a"]}
    assert client.post(f"/asambleas/{d['asamblea_b']}/auditoria", headers=h_a).status_code == 403
    assert client.post("/asambleas", json=cuerpo_asamblea(d["b"]), headers=h_a).status_code == 403


def test_idor_el_propietario_legitimo_si_accede(client: TestClient, dos_copropiedades: dict) -> None:
    """V2 (control positivo): con la cabecera correcta B opera normalmente."""
    d = dos_copropiedades
    h_b = {HEADER_COPROPIEDAD: d["b"]}
    assert client.get(f"/copropiedades/{d['b']}/reglas", headers=h_b).status_code == 200
    assert client.get(f"/auditorias/{d['auditoria_b']}", headers=h_b).status_code == 200
    r = client.post(f"/reglas/{d['regla_b']}/confirmar", json={"confirmada": True}, headers=h_b)
    assert r.status_code == 200


def test_idor_cabecera_malformada_se_rechaza(client: TestClient, dos_copropiedades: dict) -> None:
    """V2: una cabecera de copropiedad que no es UUID no se acepta como identidad."""
    d = dos_copropiedades
    r = client.get(f"/copropiedades/{d['b']}/reglas", headers={HEADER_COPROPIEDAD: "' OR 1=1 --"})
    assert r.status_code in (400, 422)
