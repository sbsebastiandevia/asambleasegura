#!/usr/bin/env python3
"""Auditoría de dependencias de una arquitectura hexagonal (Python, solo biblioteca estándar).

Clasifica cada módulo por la carpeta de capa en su ruta (domain/, application/,
adapters/) y por su bounded context (la carpeta que contiene esas capas), lee sus
imports con `ast` y aplica estas reglas:

  H1  domain no importa application ni adapters.
  H2  application no importa adapters.
  H3  domain solo importa la biblioteca estándar y su propio dominio (sin librerías externas).
  H4  application no importa librerías externas de E/S (bases de datos, HTTP, SDKs de LLM).
  H5  un bounded context no importa el interior de otro; solo su `application/lenguaje_publicado`.
  H6  import dinámico (importlib / __import__) en domain o application: advertencia.

Uso:
  python3 skills/auditoria-hexagonal/audit_hexagonal.py src/asambleasegura
  python3 skills/auditoria-hexagonal/audit_hexagonal.py RUTA --json
Sale con código 1 si encuentra violaciones (H1..H5).
"""

from __future__ import annotations

import argparse
import ast
import json
import sys
from dataclasses import asdict, dataclass
from pathlib import Path

# Nombre de carpeta -> capa canónica. "adapters" es la convención de la guía del equipo;
# sin este alias, renombrar infrastructure/ a adapters/ dejaba esa capa SIN auditar.
ALIAS_CAPAS = {
    "domain": "domain", "dominio": "domain",
    "application": "application", "aplicacion": "application",
    "ports": "application", "puertos": "application",
    "infrastructure": "infrastructure", "infra": "infrastructure", "adapters": "infrastructure",
    "adaptadores": "infrastructure",
}
CAPAS = tuple(ALIAS_CAPAS)
STDLIB = set(sys.stdlib_module_names) | {"__future__"}
EXTERNAS_IO = {
    "psycopg", "psycopg2", "sqlalchemy", "asyncpg", "pgvector", "requests", "httpx", "urllib3",
    "aiohttp", "google", "openai", "anthropic", "boto3", "redis", "fastapi", "flask", "django",
}
LENGUAJE_PUBLICADO = "lenguaje_publicado"


@dataclass
class Hallazgo:
    regla: str
    severidad: str
    archivo: str
    linea: int
    importa: str
    detalle: str


def ubicar(ruta: Path, raiz: Path) -> tuple[str | None, str | None, tuple[str, ...]]:
    """Devuelve (contexto, capa, partes del módulo relativas a la raíz)."""
    partes = ruta.relative_to(raiz).with_suffix("").parts
    for i, p in enumerate(partes):
        if p in CAPAS:
            return (partes[i - 1] if i > 0 else None), ALIAS_CAPAS[p], partes
    return None, None, partes


def resolver(nodo: ast.ImportFrom, partes_modulo: tuple[str, ...], es_paquete: bool) -> str:
    if nodo.level == 0:
        return nodo.module or ""
    base = list(partes_modulo if es_paquete else partes_modulo[:-1])
    base = base[: len(base) - (nodo.level - 1)] if nodo.level > 1 else base
    return ".".join(base + ([nodo.module] if nodo.module else []))


def destino(modulo: str, paquete_raiz: str) -> tuple[str | None, str | None, list[str]]:
    """Para un import interno, devuelve (contexto, capa, partes) del destino."""
    partes = modulo.split(".")
    if partes and partes[0] == paquete_raiz:
        partes = partes[1:]
    for i, p in enumerate(partes):
        if p in CAPAS:
            return (partes[i - 1] if i > 0 else None), ALIAS_CAPAS[p], partes
    return None, None, partes


def auditar(raiz: Path) -> tuple[list[Hallazgo], int]:
    raiz = raiz.resolve()
    paquete_raiz = raiz.name
    hallazgos: list[Hallazgo] = []
    archivos = sorted(raiz.rglob("*.py"))
    for archivo in archivos:
        ctx, capa, partes = ubicar(archivo, raiz)
        if capa is None:
            continue
        arbol = ast.parse(archivo.read_text(encoding="utf-8"), filename=str(archivo))
        rel = str(archivo.relative_to(raiz.parent))
        es_paquete = archivo.name == "__init__.py"
        for nodo in ast.walk(arbol):
            modulos: list[tuple[str, int]] = []
            if isinstance(nodo, ast.Import):
                modulos = [(a.name, nodo.lineno) for a in nodo.names]
            elif isinstance(nodo, ast.ImportFrom):
                base = resolver(nodo, (paquete_raiz,) + partes, es_paquete)
                modulos = [(base, nodo.lineno)]
                # `from ..application import puertos` también apunta a submódulos
                modulos += [(f"{base}.{a.name}", nodo.lineno) for a in nodo.names]
            elif (
                isinstance(nodo, ast.Call)
                and capa in ("domain", "application")
                and (
                    (isinstance(nodo.func, ast.Name) and nodo.func.id == "__import__")
                    or (isinstance(nodo.func, ast.Attribute) and nodo.func.attr == "import_module")
                )
            ):
                hallazgos.append(Hallazgo("H6", "advertencia", rel, nodo.lineno, "<dinámico>",
                                          "import dinámico: el auditor no puede verificar su destino"))
            vistos = set()
            for modulo, linea in modulos:
                if not modulo or modulo in vistos:
                    continue
                vistos.add(modulo)
                tope = modulo.split(".")[0]
                interno = tope == paquete_raiz
                if not interno:
                    if tope in STDLIB:
                        continue
                    if capa == "domain":
                        hallazgos.append(Hallazgo("H3", "error", rel, linea, modulo,
                                                  "el dominio depende de una librería externa"))
                    elif capa == "application" and tope in EXTERNAS_IO:
                        hallazgos.append(Hallazgo("H4", "error", rel, linea, modulo,
                                                  "la aplicación depende de una librería de E/S; use un puerto"))
                    continue
                ctx_dst, capa_dst, partes_dst = destino(modulo, paquete_raiz)
                if capa_dst is None:
                    continue
                if ctx_dst and ctx and ctx_dst != ctx:
                    if LENGUAJE_PUBLICADO not in partes_dst and not (
                        len(partes_dst) == next(i for i, p in enumerate(partes_dst) if p in CAPAS) + 1
                    ):
                        hallazgos.append(Hallazgo("H5", "error", rel, linea, modulo,
                                                  f"'{ctx}' usa el interior de '{ctx_dst}'"))
                    continue
                if capa == "domain" and capa_dst in ("application", "infrastructure"):
                    hallazgos.append(Hallazgo("H1", "error", rel, linea, modulo,
                                              f"el dominio importa {capa_dst}"))
                elif capa == "application" and capa_dst == "infrastructure":
                    hallazgos.append(Hallazgo("H2", "error", rel, linea, modulo,
                                              "la aplicación importa infraestructura"))
    # Un `from x import y` genera dos candidatos (x y x.y): se informa una vez por línea y regla.
    unicos: dict[tuple[str, int, str], Hallazgo] = {}
    for h in hallazgos:
        unicos.setdefault((h.archivo, h.linea, h.regla), h)
    return list(unicos.values()), len(archivos)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("raiz", type=Path, help="paquete raíz (p. ej. src/asambleasegura)")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()
    hallazgos, n = auditar(args.raiz)
    en_capas = sum(1 for a in args.raiz.resolve().rglob("*.py") if ubicar(a, args.raiz.resolve())[1])
    errores = [h for h in hallazgos if h.severidad == "error"]
    if args.json:
        print(json.dumps([asdict(h) for h in hallazgos], ensure_ascii=False, indent=2))
    else:
        print(f"Archivos analizados: {n} (en capas: {en_capas}) | Violaciones: {len(errores)} | Advertencias: {len(hallazgos) - len(errores)}")
        for h in hallazgos:
            print(f"  {h.severidad.upper()} {h.regla} {h.archivo}:{h.linea} -> {h.importa} ({h.detalle})")
        print("RESULTADO:", "OK" if not errores else "FALLA")
    return 1 if errores else 0


if __name__ == "__main__":
    sys.exit(main())
