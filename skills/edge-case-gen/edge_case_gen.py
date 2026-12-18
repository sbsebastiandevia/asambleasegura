#!/usr/bin/env python3
"""Detección de pruebas engañosas en suites pytest (solo biblioteca estándar).

Reglas:
  E1  assert True / literales triviales.
  E2  test_* sin assert ni pytest.raises / pytest.fail.
  E3  test_* cuyo cuerpo es solo `pass`.
  E4  MagicMock/Mock sin aserción sobre el mock (advertencia).

Uso:
  python skills/edge-case-gen/edge_case_gen.py tests
  python skills/edge-case-gen/edge_case_gen.py RUTA --json
Sale con código 1 si encuentra engañosas de severidad error (E1–E3).
"""

from __future__ import annotations

import argparse
import ast
import json
import sys
from dataclasses import asdict, dataclass
from pathlib import Path

OMITIR_DIRS = {".git", ".venv", "venv", "__pycache__"}

ASSERT_HELPERS = {
    "raises",
    "warns",
    "deprecated_call",
    "fail",
    "approx",
    "raises_regexp",
}


@dataclass
class Hallazgo:
    regla: str
    severidad: str
    archivo: str
    linea: int
    detalle: str


def _rel(ruta: Path, raiz: Path) -> str:
    try:
        return str(ruta.resolve().relative_to(raiz.resolve()))
    except ValueError:
        return str(ruta)


def _es_trivial(nodo: ast.AST) -> bool:
    if isinstance(nodo, ast.Constant):
        return nodo.value in (True, 1, "ok", "OK", "pass", None)
    if isinstance(nodo, ast.Name) and nodo.id in {"True"}:
        return True
    return False


def _llama_pytest_helper(nodo: ast.AST) -> bool:
    if not isinstance(nodo, ast.Call):
        return False
    func = nodo.func
    if isinstance(func, ast.Attribute) and isinstance(func.value, ast.Name):
        if func.value.id == "pytest" and func.attr in ASSERT_HELPERS:
            return True
    if isinstance(func, ast.Name) and func.id in {"raises", "fail"}:
        return True
    # unittest: self.assert*
    if isinstance(func, ast.Attribute) and func.attr.startswith("assert"):
        return True
    return False


def _tiene_assert_util(nodo: ast.AST) -> bool:
    for hijo in ast.walk(nodo):
        if isinstance(hijo, ast.Assert):
            return True
        if _llama_pytest_helper(hijo):
            return True
        # expectativas estilo hypothesis / matchers no cubiertas; OK
        if isinstance(hijo, ast.Call):
            nombre = ""
            if isinstance(hijo.func, ast.Attribute):
                nombre = hijo.func.attr
            elif isinstance(hijo.func, ast.Name):
                nombre = hijo.func.id
            if nombre.startswith("assert_") or nombre in {"assertEqual", "assertRaises"}:
                return True
    return False


def _cuerpo_solo_pass(fn: ast.FunctionDef) -> bool:
    stmts = list(fn.body)
    if (
        stmts
        and isinstance(stmts[0], ast.Expr)
        and isinstance(stmts[0].value, ast.Constant)
        and isinstance(stmts[0].value.value, str)
    ):
        stmts = stmts[1:]
    return len(stmts) == 1 and isinstance(stmts[0], ast.Pass)


def _usa_mock_sin_assert(fn: ast.FunctionDef) -> bool:
    crea_mock = False
    aserta_mock = False
    for nodo in ast.walk(fn):
        if isinstance(nodo, ast.Call):
            nombre = ""
            if isinstance(nodo.func, ast.Name):
                nombre = nodo.func.id
            elif isinstance(nodo.func, ast.Attribute):
                nombre = nodo.func.attr
            if nombre in {"Mock", "MagicMock", "AsyncMock"}:
                crea_mock = True
            if nombre.startswith("assert_"):
                aserta_mock = True
        if isinstance(nodo, ast.Attribute) and nodo.attr.startswith("assert_"):
            aserta_mock = True
    return crea_mock and not aserta_mock and not _tiene_assert_util(fn)


def auditar_archivo(archivo: Path, raiz: Path) -> list[Hallazgo]:
    hallazgos: list[Hallazgo] = []
    try:
        fuente = archivo.read_text(encoding="utf-8")
        arbol = ast.parse(fuente, filename=str(archivo))
    except (SyntaxError, UnicodeDecodeError, OSError):
        return hallazgos

    rel = _rel(archivo, raiz)

    for nodo in ast.walk(arbol):
        if not isinstance(nodo, (ast.FunctionDef, ast.AsyncFunctionDef)):
            continue
        if not nodo.name.startswith("test_"):
            continue

        if _cuerpo_solo_pass(nodo):
            hallazgos.append(
                Hallazgo("E3", "error", rel, nodo.lineno, f"{nodo.name}: cuerpo solo pass")
            )
            continue

        # E1: asserts triviales
        for hijo in ast.walk(nodo):
            if isinstance(hijo, ast.Assert) and _es_trivial(hijo.test):
                hallazgos.append(
                    Hallazgo(
                        "E1",
                        "error",
                        rel,
                        getattr(hijo, "lineno", nodo.lineno),
                        f"{nodo.name}: assert trivial (True/literal)",
                    )
                )

        if not _tiene_assert_util(nodo):
            hallazgos.append(
                Hallazgo(
                    "E2",
                    "error",
                    rel,
                    nodo.lineno,
                    f"{nodo.name}: sin assert ni pytest.raises/fail",
                )
            )

        if _usa_mock_sin_assert(nodo):
            hallazgos.append(
                Hallazgo(
                    "E4",
                    "advertencia",
                    rel,
                    nodo.lineno,
                    f"{nodo.name}: Mock/MagicMock sin assert_called*",
                )
            )

    return hallazgos


def _omitir(archivo: Path, raiz: Path) -> bool:
    if set(archivo.parts) & OMITIR_DIRS:
        return True
    if "ejemplos" in archivo.parts and "ejemplos" not in raiz.parts:
        return True
    return False


def auditar(raiz: Path) -> list[Hallazgo]:
    raiz = raiz.resolve()
    hallazgos: list[Hallazgo] = []
    for archivo in sorted(raiz.rglob("test_*.py")):
        if _omitir(archivo, raiz):
            continue
        hallazgos.extend(auditar_archivo(archivo, raiz))
    for archivo in sorted(raiz.rglob("*_test.py")):
        if _omitir(archivo, raiz):
            continue
        if archivo.name.startswith("test_"):
            continue
        hallazgos.extend(auditar_archivo(archivo, raiz))
    return hallazgos


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Detección de pruebas engañosas (E1–E4)")
    parser.add_argument("raiz", nargs="?", default="tests", help="Raíz de tests a auditar")
    parser.add_argument("--json", action="store_true", help="Salida JSON")
    parser.add_argument(
        "--sugerir",
        action="store_true",
        help="Imprime sugerencias genéricas de casos borde (no afecta exit code)",
    )
    args = parser.parse_args(argv)

    raiz = Path(args.raiz)
    if not raiz.exists():
        print(f"No existe: {raiz}", file=sys.stderr)
        return 2

    hallazgos = auditar(raiz)
    errores = [h for h in hallazgos if h.severidad == "error"]

    if args.json:
        print(json.dumps([asdict(h) for h in hallazgos], ensure_ascii=False, indent=2))
    else:
        for h in hallazgos:
            print(f"[{h.regla}] {h.archivo}:{h.linea} — {h.detalle}")
        print(f"Engañosas: {len(errores)}")
        print("RESULTADO:", "FALLA" if errores else "OK")
        if args.sugerir:
            print(
                "\nSugerencias de casos borde: coeficientes en límite ±0,01, "
                "umbral 70 %, empates de quórum, segunda convocatoria, UUID malformado."
            )

    return 1 if errores else 0


if __name__ == "__main__":
    sys.exit(main())
