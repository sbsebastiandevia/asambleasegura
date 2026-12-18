"""V3 · Manipulación de parámetros y validación en el borde (STRIDE: Tampering,
Denial of Service / OWASP A04:2021 Insecure Design)."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from .conftest import crear_copropiedad, cuerpo_asamblea


@pytest.mark.parametrize(
    "unidades",
    [
        [{"identificador": "101", "coeficiente": "-10"}, {"identificador": "102", "coeficiente": "110"}],
        [{"identificador": "101", "coeficiente": "0"}, {"identificador": "102", "coeficiente": "100"}],
        [{"identificador": "101", "coeficiente": "60"}, {"identificador": "102", "coeficiente": "60"}],
    ],
    ids=["coeficiente-negativo", "coeficiente-cero", "suma-120"],
)
def test_coeficientes_manipulados_se_rechazan(client: TestClient, unidades: list) -> None:
    """V3: RF-01 — coeficientes fuera de rango o que no suman 100 % dan 4xx, nunca 500."""
    r = client.post("/copropiedades", json={"nombre": "X", "unidades": unidades})
    assert r.status_code == 422


def test_votos_que_suman_mas_de_100_se_rechazan(client: TestClient) -> None:
    """V3: a favor + en contra + abstención no puede superar el 100 % de los coeficientes."""
    cid = crear_copropiedad(client, "Conjunto C")
    client.headers["X-Copropiedad-Id"] = cid
    cuerpo = cuerpo_asamblea(cid)
    cuerpo["votaciones"] = [
        {
            "decision": "Cambiar destinación de bienes comunes",
            "coeficientes_a_favor": "80",
            "coeficientes_en_contra": "70",
            "requiere_mayoria_calificada": True,
        }
    ]
    r = client.post("/asambleas", json=cuerpo)
    assert r.status_code == 422


def test_umbral_mayor_al_70_por_ciento_no_se_confirma_como_regla_valida(client: TestClient) -> None:
    """V3: una regla propia con umbral > 70 % (tope art. 46) no queda confirmada como válida."""
    cid = crear_copropiedad(client, "Conjunto D")
    client.headers["X-Copropiedad-Id"] = cid
    texto = "Artículo 40. Para aprobar obras voluntarias se exige el 95 % de los coeficientes."
    assert client.post(f"/copropiedades/{cid}/reglamento", json={"contenido": texto}).status_code == 202
    reglas = client.get(f"/copropiedades/{cid}/reglas").json()
    for regla in reglas:
        if regla.get("umbral") is not None and float(regla["umbral"]) > 70:
            r = client.post(f"/reglas/{regla['id']}/confirmar", json={"confirmada": True})
            assert r.status_code in (400, 409, 422), r.text


@pytest.mark.parametrize(
    "nombre_archivo",
    ["../../etc/passwd", "..\\..\\Windows\\win.ini", "reglamento\x00.md"],
    ids=["traversal-posix", "traversal-windows", "byte-nulo"],
)
def test_nombre_de_archivo_con_rutas_o_bytes_nulos_se_rechaza(client: TestClient, nombre_archivo: str) -> None:
    """V3/V5: el nombre de archivo del reglamento no puede traer rutas ni bytes de control."""
    cid = crear_copropiedad(client, "Conjunto E")
    client.headers["X-Copropiedad-Id"] = cid
    r = client.post(
        f"/copropiedades/{cid}/reglamento",
        json={"contenido": "Artículo 1. Texto.", "nombre_archivo": nombre_archivo},
    )
    assert r.status_code == 422


def test_reglamento_gigante_se_rechaza_sin_procesarlo(client: TestClient) -> None:
    """V3: un cuerpo de más de 1 MB de texto (DoS sobre extracción/embeddings) da 422."""
    cid = crear_copropiedad(client, "Conjunto F")
    client.headers["X-Copropiedad-Id"] = cid
    r = client.post(f"/copropiedades/{cid}/reglamento", json={"contenido": "A" * 1_200_000})
    assert r.status_code == 422


def test_pregunta_gigante_se_rechaza(client: TestClient) -> None:
    """V3: una pregunta de RF-09 de 50 000 caracteres (abuso de tokens del LLM) da 422."""
    r = client.post("/consultas", json={"pregunta": "¿quórum? " * 5_000})
    assert r.status_code == 422
