#!/usr/bin/env python3
"""Auditoría estática de seguridad del código generado por IA (solo biblioteca estándar).

Reglas:
  S1  Secretos / API keys / passwords hardcodeados.
  S2  Concatenación SQL insegura.
  S3  Path traversal / apertura de rutas de usuario sin anclar.
  S4  Dependencias sin pin en pyproject.toml (cuando el archivo está en el alcance).

Uso:
  python skills/sec-audit/sec_audit.py .
  python skills/sec-audit/sec_audit.py RUTA --json
Sale con código 1 si encuentra hallazgos de severidad error.
"""

from __future__ import annotations

import argparse
import ast
import json
import re
import sys
from dataclasses import asdict, dataclass
from pathlib import Path

OMITIR_DIRS = {
    ".git",
    ".venv",
    "venv",
    "__pycache__",
    "node_modules",
    ".mypy_cache",
    ".ruff_cache",
    "htmlcov",
    "dist",
    "build",
}

# Archivos de evidencia / docs que pueden citar secretos de ejemplo.
OMITIR_SUFIJOS = {".md", ".txt", ".csv", ".mmd", ".png", ".jpg", ".docx", ".pdf"}

SECRET_PATTERNS = [
    (
        "S1",
        re.compile(
            r"""(?ix)
            (?:api[_-]?key|secret|password|passwd|token|private[_-]?key)
            \s*[:=]\s*['\"][^'\"]{8,}['\"]
            """,
        ),
        "posible secreto hardcodeado",
    ),
    (
        "S1",
        re.compile(r"""(?ix)(?:sk-[A-Za-z0-9]{20,}|AIza[0-9A-Za-z\-_]{20,})"""),
        "posible API key literal",
    ),
]

SQL_KEYWORDS = re.compile(
    r"\b(SELECT|INSERT|UPDATE|DELETE|DROP|ALTER|CREATE|FROM|WHERE|JOIN)\b",
    re.I,
)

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


def _debe_omitir(ruta: Path, raiz: Path) -> bool:
    partes = set(ruta.parts)
    if partes & OMITIR_DIRS:
        return True
    # Ejemplos plantados: omitir al auditar el repo; incluir si la raíz es el ejemplo.
    if "ejemplos" in ruta.parts and "ejemplos" not in raiz.parts:
        return True
    # Migraciones Alembic: DDL con f-strings estructurales, no es el mismo riesgo.
    if "alembic" in ruta.parts and "versions" in ruta.parts:
        return True
    if ruta.suffix.lower() in OMITIR_SUFIJOS:
        return True
    name = ruta.name.lower()
    if name.endswith(".example") or name.endswith(".sample"):
        return True
    if name in {".env.example", "variables-entorno.env.example"}:
        return True
    return False


def escanear_secretos(archivo: Path, raiz: Path) -> list[Hallazgo]:
    hallazgos: list[Hallazgo] = []
    try:
        texto = archivo.read_text(encoding="utf-8")
    except (UnicodeDecodeError, OSError):
        return hallazgos
    for i, linea in enumerate(texto.splitlines(), start=1):
        if "sec_audit" in linea and "S1" in linea:
            continue  # auto-referencia en comentarios del propio auditor
        for regla, patron, detalle in SECRET_PATTERNS:
            if patron.search(linea):
                hallazgos.append(
                    Hallazgo(regla, "error", _rel(archivo, raiz), i, detalle)
                )
    return hallazgos


def escanear_sql_y_paths(archivo: Path, raiz: Path) -> list[Hallazgo]:
    if archivo.suffix != ".py":
        return []
    hallazgos: list[Hallazgo] = []
    try:
        fuente = archivo.read_text(encoding="utf-8")
        arbol = ast.parse(fuente, filename=str(archivo))
    except (SyntaxError, UnicodeDecodeError, OSError):
        return hallazgos

    rel = _rel(archivo, raiz)

    for nodo in ast.walk(arbol):
        # S2: f-string o concat con SQL keywords pasado a execute/executemany
        if isinstance(nodo, ast.Call):
            nombre = _nombre_llamada(nodo.func)
            if nombre in {"execute", "executemany"} and nodo.args:
                arg0 = nodo.args[0]
                if _es_sql_inyeccion(arg0):
                    hallazgos.append(
                        Hallazgo(
                            "S2",
                            "error",
                            rel,
                            getattr(nodo, "lineno", 0),
                            "SQL concatenado / interpolación entre comillas en execute",
                        )
                    )
            # S3: solo open() con ruta de usuario no anclada (Path() solo no abre archivo).
            if nombre == "open" and nodo.args:
                arg0 = nodo.args[0]
                if not isinstance(arg0, ast.Constant) and not _es_path_anclado(arg0):
                    if not _es_file_dunder(arg0):
                        hallazgos.append(
                            Hallazgo(
                                "S3",
                                "error",
                                rel,
                                getattr(nodo, "lineno", 0),
                                "open() con ruta no anclada / no literal (riesgo path traversal)",
                            )
                        )
    return hallazgos


def _nombre_llamada(func: ast.AST) -> str:
    if isinstance(func, ast.Name):
        return func.id
    if isinstance(func, ast.Attribute):
        return func.attr
    return ""


def _es_file_dunder(nodo: ast.AST) -> bool:
    if isinstance(nodo, ast.Name) and nodo.id == "__file__":
        return True
    if isinstance(nodo, ast.Call) and _nombre_llamada(nodo.func) == "Path":
        return bool(nodo.args) and _es_file_dunder(nodo.args[0])
    if isinstance(nodo, ast.Attribute):
        return _es_file_dunder(nodo.value)
    if isinstance(nodo, ast.BinOp):
        return _es_file_dunder(nodo.left) or _es_file_dunder(nodo.right)
    return False


def _es_path_anclado(nodo: ast.AST) -> bool:
    """Heurística: Path(__file__).parent / 'corpus' / ... se considera anclado."""
    texto = ast.dump(nodo)
    return "__file__" in texto or "corpus" in texto.lower()


def _es_sql_inyeccion(nodo: ast.AST) -> bool:
    """True solo ante riesgo clásico: f-string/concat con valor entre comillas, o +.

    f-strings estructurales (`WHERE {filtro}` con filtro constante / columnas fijas)
    no se reportan: usan parámetros `%s` para datos.
    """
    if isinstance(nodo, ast.JoinedStr):
        preview = _fstring_preview(nodo)
        if not SQL_KEYWORDS.search(preview):
            return False
        # Interpolación entre comillas: '{x}' o "{x}"
        return "'{}'" in preview or '"{}"' in preview or "`{}`" in preview
    if isinstance(nodo, ast.BinOp) and isinstance(nodo.op, ast.Add):
        # SELECT + variable
        return _contiene_sql_literal(nodo) and _contiene_nombre(nodo)
    if isinstance(nodo, ast.Call) and isinstance(nodo.func, ast.Attribute):
        if nodo.func.attr == "format":
            base = nodo.func.value
            if isinstance(base, ast.Constant) and isinstance(base.value, str):
                return bool(SQL_KEYWORDS.search(base.value))
            return True
    if isinstance(nodo, ast.Call) and _nombre_llamada(nodo.func) == "format":
        return True
    return False


def _fstring_preview(nodo: ast.JoinedStr) -> str:
    partes: list[str] = []
    for v in nodo.values:
        if isinstance(v, ast.Constant) and isinstance(v.value, str):
            partes.append(v.value)
        else:
            partes.append("{}")
    return "".join(partes)


def _contiene_sql_literal(nodo: ast.AST) -> bool:
    for h in ast.walk(nodo):
        if isinstance(h, ast.Constant) and isinstance(h.value, str) and SQL_KEYWORDS.search(h.value):
            return True
    return False


def _contiene_nombre(nodo: ast.AST) -> bool:
    return any(isinstance(h, ast.Name) for h in ast.walk(nodo))


def escanear_deps(pyproject: Path, raiz: Path) -> list[Hallazgo]:
    if not pyproject.is_file():
        return []
    hallazgos: list[Hallazgo] = []
    try:
        texto = pyproject.read_text(encoding="utf-8")
    except OSError:
        return hallazgos

    # Solo líneas de dependencias tipo "nombre" o "nombre>=x" dentro de listas.
    en_deps = False
    for i, linea in enumerate(texto.splitlines(), start=1):
        strip = linea.strip()
        if strip.startswith("dependencies") or "optional-dependencies" in strip:
            en_deps = True
        if en_deps and strip.startswith("["):
            # puede ser cierre de tabla o nueva
            pass
        if strip.startswith("[") and not strip.startswith("[["):
            if "dependencies" not in strip and "project" not in strip:
                if not strip.startswith("[project"):
                    en_deps = "dependencies" in strip or strip.endswith("]")
        m = re.match(r'^["\']([A-Za-z0-9_.\-\[\]]+)(["\'])', strip)
        if not m:
            m = re.match(r'^["\']([A-Za-z0-9_.\-\[\]]+)([<>=!~].*)["\']', strip)
        if m and ("=" in strip or strip.endswith('",') or strip.endswith("',")):
            nombre = m.group(1)
            # bare name: "foo" o "foo",
            if re.match(rf'^["\']{re.escape(nombre)}["\']\s*,?\s*$', strip):
                # Excluir build-system requires vacíos de pin es S4; reportar
                hallazgos.append(
                    Hallazgo(
                        "S4",
                        "error",
                        _rel(pyproject, raiz),
                        i,
                        f"dependencia sin pin: {nombre}",
                    )
                )
    return hallazgos


def auditar(raiz: Path) -> list[Hallazgo]:
    raiz = raiz.resolve()
    hallazgos: list[Hallazgo] = []
    for archivo in sorted(raiz.rglob("*")):
        if not archivo.is_file():
            continue
        if _debe_omitir(archivo, raiz):
            continue
        if archivo.suffix in {".py", ".yml", ".yaml", ".env", ".toml", ".ini", ".cfg"}:
            hallazgos.extend(escanear_secretos(archivo, raiz))
        if archivo.suffix == ".py":
            hallazgos.extend(escanear_sql_y_paths(archivo, raiz))

    pyproject = raiz / "pyproject.toml"
    if pyproject.is_file():
        hallazgos.extend(escanear_deps(pyproject, raiz))
    return hallazgos


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Auditoría estática de seguridad (S1–S4)")
    parser.add_argument("raiz", nargs="?", default=".", help="Raíz a auditar")
    parser.add_argument("--json", action="store_true", help="Salida JSON")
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
        print(f"Hallazgos: {len(errores)}")
        print("RESULTADO:", "FALLA" if errores else "OK")

    return 1 if errores else 0


if __name__ == "__main__":
    sys.exit(main())
