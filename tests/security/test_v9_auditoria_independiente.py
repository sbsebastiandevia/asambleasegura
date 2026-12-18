"""Hallazgos de la auditoría independiente del diff de E3 (Rol C).

La primera versión de los controles pasaba sus pruebas porque solo cubría al
cliente que se porta bien (envía la cabecera, el dueño siempre se resuelve).
Estas pruebas cubren al cliente que omite la cabecera, el recurso cuyo dueño no
se puede resolver, el endpoint operativo sin configurar, los campos de texto
libre que quedaron sin filtro y la consulta RAG cruzada entre copropiedades.
"""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from asambleasegura.adapters.api.conocimiento_bridge import get_conocimiento_bridge
from asambleasegura.adapters.api.dependencies import get_store

from .conftest import HEADER_COPROPIEDAD, REGLAMENTO_BASICO, crear_copropiedad, cuerpo_asamblea

# --------------------------------------------------------------------------- #
# A-1 · V2: la cabecera de copropiedad es obligatoria
# --------------------------------------------------------------------------- #


def _peticiones_sin_cabecera(d: dict) -> list[tuple[str, str, dict | None]]:
    return [
        ("GET", f"/copropiedades/{d['b']}/reglas", None),
        ("POST", f"/copropiedades/{d['b']}/reglamento", {"contenido": REGLAMENTO_BASICO}),
        ("POST", f"/reglas/{d['regla_b']}/confirmar", {"confirmada": True}),
        ("POST", "/asambleas", cuerpo_asamblea(d["b"])),
        ("POST", f"/asambleas/{d['asamblea_b']}/auditoria", None),
        ("GET", f"/auditorias/{d['auditoria_b']}", None),
        ("POST", "/consultas", {"pregunta": "¿quórum?", "copropiedad_id": d["b"]}),
    ]


@pytest.mark.parametrize(
    "indice",
    range(7),
    ids=["listar-reglas", "cargar-reglamento", "confirmar-regla", "crear-asamblea",
         "ejecutar-auditoria", "leer-auditoria", "consulta-rag"],
)
def test_sin_cabecera_de_copropiedad_se_niega_el_acceso(
    client: TestClient, dos_copropiedades: dict, indice: int
) -> None:
    """A-1/V2: sin X-Copropiedad-Id no se accede a recursos de una copropiedad (401)."""
    metodo, ruta, cuerpo = _peticiones_sin_cabecera(dos_copropiedades)[indice]
    r = client.request(metodo, ruta, json=cuerpo)
    assert r.status_code == 401, (ruta, r.status_code)


# --------------------------------------------------------------------------- #
# A-2/A-3 · V2: si no se puede resolver el dueño, se niega
# --------------------------------------------------------------------------- #


def test_regla_con_dueno_no_resuelto_no_se_confirma_desde_otra_copropiedad(
    client: TestClient, dos_copropiedades: dict
) -> None:
    """A-3/V2: si el mapa de identidades perdió la regla, el control no debe abrirse."""
    d = dos_copropiedades
    get_conocimiento_bridge().identities.regla_uuid_a_str.clear()
    r = client.post(
        f"/reglas/{d['regla_b']}/confirmar",
        json={"confirmada": True},
        headers={HEADER_COPROPIEDAD: d["a"]},
    )
    assert r.status_code in (403, 404), r.status_code


def test_auditoria_con_dueno_no_resuelto_no_se_entrega(client: TestClient, dos_copropiedades: dict) -> None:
    """A-2/V2: si la asamblea dueña del informe no se encuentra, el informe no se entrega."""
    d = dos_copropiedades
    from uuid import UUID

    get_store().asambleas.pop(UUID(d["asamblea_b"]))
    r = client.get(f"/auditorias/{d['auditoria_b']}", headers={HEADER_COPROPIEDAD: d["a"]})
    assert r.status_code in (403, 404), r.status_code
    assert "veredictos_por_decision" not in r.text


def test_consulta_rag_de_otra_copropiedad_se_niega(client: TestClient, dos_copropiedades: dict) -> None:
    """A-6/V2: A no puede consultar el reglamento de B poniendo su id en el cuerpo."""
    d = dos_copropiedades
    r = client.post(
        "/consultas",
        json={"pregunta": "¿Qué mayoría se exige para el presupuesto?", "copropiedad_id": d["b"]},
        headers={HEADER_COPROPIEDAD: d["a"]},
    )
    assert r.status_code == 403
    assert "Artículo 32" not in r.text


# --------------------------------------------------------------------------- #
# A-4 · V8: el endpoint operativo queda cerrado por defecto
# --------------------------------------------------------------------------- #


def test_ops_sin_token_configurado_se_niega(client: TestClient, monkeypatch) -> None:
    """A-4/V8: sin ASAMBLEA_OPS_TOKEN (ni el flag explícito de desarrollo) el endpoint da 403."""
    monkeypatch.delenv("ASAMBLEA_OPS_TOKEN", raising=False)
    monkeypatch.delenv("ASAMBLEA_OPS_ABIERTO", raising=False)
    assert client.post("/ops/llm/caos", params={"caido": True}).status_code == 403


def test_ops_con_token_no_ascii_da_403_y_no_500(client: TestClient, monkeypatch) -> None:
    """A-4/V8: un token con tildes no rompe la comparación (antes: TypeError → 500)."""
    monkeypatch.setenv("ASAMBLEA_OPS_TOKEN", "contraseña-de-operación")
    r = client.post("/ops/llm/caos", params={"caido": True}, headers={"X-Ops-Token": "contraseña".encode("latin-1")})
    assert r.status_code == 403


# --------------------------------------------------------------------------- #
# A-5 · V4: todos los textos libres que se guardan y devuelven, sin HTML activo
# --------------------------------------------------------------------------- #
XSS = "<script>alert(1)</script>"


def test_xss_en_el_texto_del_reglamento_se_rechaza(client: TestClient) -> None:
    """A-5/V4: el HTML activo del reglamento se rechaza antes de extraer reglas y citas."""
    cid = crear_copropiedad(client, "Conjunto X1")
    r = client.post(
        f"/copropiedades/{cid}/reglamento",
        json={"contenido": f"Artículo 32. Presupuesto con el 60 % {XSS} de los coeficientes."},
        headers={HEADER_COPROPIEDAD: cid},
    )
    assert r.status_code == 422


@pytest.mark.parametrize("campo", ["orden_del_dia", "acta"], ids=["orden-del-dia", "contenido-acta"])
def test_xss_en_campos_de_la_asamblea_se_rechaza(client: TestClient, campo: str) -> None:
    """A-5/V4: orden del día y contenido del acta no admiten HTML activo."""
    cid = crear_copropiedad(client, "Conjunto X2")
    cuerpo = cuerpo_asamblea(cid)
    if campo == "orden_del_dia":
        cuerpo["convocatoria"]["orden_del_dia"] = XSS
    else:
        cuerpo["acta"] = {"contenido": XSS}
    assert client.post("/asambleas", json=cuerpo, headers={HEADER_COPROPIEDAD: cid}).status_code == 422


def test_xss_en_direccion_de_notificacion_se_rechaza(client: TestClient) -> None:
    """A-5/V4: la dirección de notificación del propietario no admite HTML activo."""
    r = client.post(
        "/copropiedades",
        json={
            "nombre": "Conjunto X3",
            "unidades": [{"identificador": "101", "coeficiente": "100", "propietario_ref": "p1"}],
            "propietarios": [{"nombre": "Ana", "ref": "p1", "direccion_notificacion": XSS}],
        },
    )
    assert r.status_code == 422


def test_xss_en_revisor_de_regla_se_rechaza(client: TestClient, dos_copropiedades: dict) -> None:
    """A-5/V4: el nombre del revisor queda en la traza de la regla: sin HTML activo."""
    d = dos_copropiedades
    r = client.post(
        f"/reglas/{d['regla_b']}/confirmar",
        json={"confirmada": True, "revisor": XSS},
        headers={HEADER_COPROPIEDAD: d["b"]},
    )
    assert r.status_code == 422
