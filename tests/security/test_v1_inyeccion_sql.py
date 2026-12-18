"""V1 · Inyección SQL (STRIDE: Tampering / OWASP A03:2021)."""

from __future__ import annotations

import ast
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from asambleasegura.adapters.rag.repositorios_pgvector import PostgresReglas

RAIZ = Path(__file__).resolve().parents[2]
PAYLOADS_SQL = [
    "' OR 1=1 --",
    "1; DROP TABLE conocimiento.regla_propia;--",
    "x' UNION SELECT id, texto FROM conocimiento.documento_normativo --",
]


@pytest.mark.parametrize("payload", PAYLOADS_SQL)
def test_sqli_en_parametro_de_ruta_uuid_se_rechaza_con_422(client: TestClient, payload: str) -> None:
    """V1: el identificador de ruta se valida como UUID antes de llegar a la capa de datos."""
    cabecera = {"X-Copropiedad-Id": "00000000-0000-0000-0000-000000000001"}
    for ruta in (f"/copropiedades/{payload}/reglas", f"/auditorias/{payload}"):
        r = client.get(ruta, headers=cabecera)
        assert r.status_code == 422, (ruta, r.status_code)


@pytest.mark.parametrize("payload", PAYLOADS_SQL)
def test_sqli_en_texto_de_consulta_se_trata_como_dato(client: TestClient, payload: str) -> None:
    """V1: el texto libre de la consulta RAG (RF-09) no rompe el servicio ni filtra datos."""
    r = client.post("/consultas", json={"pregunta": payload})
    assert r.status_code == 200, r.text
    assert "regla_propia" not in r.text and "documento_normativo" not in r.text


class _CursorEspia:
    def __init__(self) -> None:
        self.llamadas: list[tuple[str, object]] = []

    def __enter__(self):
        return self

    def __exit__(self, *exc) -> None:
        return None

    def execute(self, sql, params=None) -> None:
        self.llamadas.append((sql, params))

    def fetchall(self) -> list:
        return []

    def fetchone(self):
        return None


class _ConexionEspia:
    def __init__(self) -> None:
        self.cursor_espia = _CursorEspia()

    def cursor(self) -> _CursorEspia:
        return self.cursor_espia

    def commit(self) -> None:
        return None


@pytest.mark.parametrize("payload", PAYLOADS_SQL)
def test_repositorio_pgvector_liga_parametros_y_no_concatena(payload: str) -> None:
    """V1: el payload viaja como parámetro ligado (%s), nunca dentro del texto SQL."""
    con = _ConexionEspia()
    repo = PostgresReglas(con)
    repo.listar(payload, version_reglamento=payload)
    repo.obtener(payload)
    for sql, params in con.cursor_espia.llamadas:
        assert payload not in sql
        assert payload in list(params)


def _consultas_sql_dinamicas(archivo: Path) -> list[str]:
    """Devuelve las líneas donde se arma SQL con f-string, % o concatenación."""
    arbol = ast.parse(archivo.read_text(encoding="utf-8"))
    hallazgos: list[str] = []
    for nodo in ast.walk(arbol):
        texto = None
        if isinstance(nodo, ast.JoinedStr):
            texto = "".join(
                v.value for v in nodo.values if isinstance(v, ast.Constant) and isinstance(v.value, str)
            )
        elif isinstance(nodo, ast.BinOp) and isinstance(nodo.op, (ast.Add, ast.Mod)):
            partes = [n for n in (nodo.left, nodo.right) if isinstance(n, ast.Constant) and isinstance(n.value, str)]
            texto = " ".join(p.value for p in partes)
        # Solo sentencias DML/consultas; los CHECK de DDL con constantes no aplican.
        if texto and (
            texto.lstrip().upper().startswith(("SELECT ", "INSERT ", "UPDATE ", "DELETE ", "WITH "))
            or " WHERE " in texto.upper()
        ):
            hallazgos.append(f"{archivo.name}:{nodo.lineno}")
    return hallazgos


def test_no_hay_sql_armado_dinamicamente_en_adaptadores_de_datos() -> None:
    """V1: ninguna consulta SQL se construye con f-strings, % o concatenación (bandit B608)."""
    archivos = [
        RAIZ / "src/asambleasegura/adapters/rag/repositorios_pgvector.py",
        *sorted((RAIZ / "src/asambleasegura/adapters/db").glob("*.py")),
    ]
    hallazgos = [h for a in archivos for h in _consultas_sql_dinamicas(a)]
    assert hallazgos == []
