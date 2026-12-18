#!/usr/bin/env python3
"""Valida que el Golden Dataset cumpla el contrato de evals/CONTRATO.md.

Comprueba: ≥20 tareas, ids únicos con formato T-NN, campos obligatorios presentes,
tipo dentro del enum, criterios/archivos no vacíos y comando de verificación presente.

Uso:  python evals/validar_golden_dataset.py
Sale con código 1 si el dataset no cumple el contrato.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from _golden_io import CAMPOS, LISTAS, cargar_dataset  # noqa: E402

TIPOS = {"nueva_regla", "correccion_defecto", "prueba_caso_borde", "refactor", "nuevo_endpoint"}
MIN_TAREAS = 20
RE_ID = re.compile(r"^T-\d{2}$")


def validar(carpeta: Path) -> list[str]:
    errores: list[str] = []
    tareas = cargar_dataset(carpeta)
    if len(tareas) < MIN_TAREAS:
        errores.append(f"Se requieren ≥{MIN_TAREAS} tareas; hay {len(tareas)}.")

    ids: set[str] = set()
    for t in tareas:
        tid = t.get("id", "<sin id>")
        for campo in CAMPOS:
            if campo not in t or t[campo] in ("", [], None):
                errores.append(f"{tid}: falta el campo obligatorio '{campo}'.")
        if "id" in t and not RE_ID.match(t["id"]):
            errores.append(f"{tid}: el id no cumple el formato T-NN.")
        if "id" in t:
            if t["id"] in ids:
                errores.append(f"{tid}: id duplicado.")
            ids.add(t["id"])
        if t.get("tipo") not in TIPOS:
            errores.append(f"{tid}: tipo '{t.get('tipo')}' fuera del enum {sorted(TIPOS)}.")
        for campo in LISTAS:
            if campo in t and not isinstance(t[campo], list):
                errores.append(f"{tid}: '{campo}' debe ser una lista.")
    return errores


def main() -> int:
    carpeta = Path(__file__).parent / "golden_dataset"
    errores = validar(carpeta)
    n = len(list(carpeta.glob("T-*.yaml")))
    if errores:
        print(f"Golden Dataset INVÁLIDO ({n} tareas, {len(errores)} problemas):")
        for e in errores:
            print(f"  - {e}")
        return 1
    print(f"Golden Dataset OK: {n} tareas, todas con formato válido.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
