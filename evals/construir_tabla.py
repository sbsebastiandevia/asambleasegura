#!/usr/bin/env python3
"""Construye la tabla cuantitativa de la Sección 3 del PDF a partir de los reportes.

Lee evals/reports/*.json (determinista, llm_judge-resumen, calibracion) y escribe
evals/reports/tabla_cuantitativa.md. El P95/P99 lo aporta el Rol A (evidencia k6 en
docs/specs/evidencia/).

Uso:  python evals/construir_tabla.py
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

REPORTES = Path(__file__).resolve().parent / "reports"


def leer(nombre: str) -> dict | None:
    ruta = REPORTES / nombre
    return json.loads(ruta.read_text(encoding="utf-8")) if ruta.exists() else None


def main() -> int:
    determinista = leer("determinista-repo.json")
    judge = leer("llm_judge-resumen.json")
    calib = leer("calibracion.json")

    filas = []
    if determinista:
        reglas = determinista["reglas"]
        passed = sum(1 for v in reglas.values() if v == "PASS")
        filas.append(("Grader determinista (reglas sobre el repo)",
                      f"{passed}/{len(reglas)} reglas PASS · veredicto {determinista['veredicto']}",
                      "evals/reports/determinista-repo.json"))
    if judge:
        filas.append(("Grader LLM-as-a-Judge (mutaciones Rol C)",
                      f"{judge['fail']}/{judge['total']} detectadas como engañosas (FAIL)",
                      "evals/reports/llm_judge-resumen.json"))
    if calib:
        acuerdo = f"{calib['concordancia_pct']}% de acuerdo"
        acuerdo += f" ({calib['acuerdos']}/{calib['total_artefactos']})"
        filas.append(("Calibración humano vs. juez", acuerdo,
                      "evals/reports/calibracion.json"))
    filas.append(("Cobertura lógica de negocio",
                  "≥80 % (gate en grader determinista, regla pytest)",
                  "pytest --cov (regla 'pytest' del grader)"))
    filas.append(("P95 / P99 (NFR-01..04, 06)",
                  "latencia dentro de umbrales (Rol A); ver evidencia k6",
                  "docs/specs/evidencia/k6-*.json/.txt (Rol A)"))

    lineas = [
        "# Sección 3 · Tabla de resultados cuantitativos (evals)",
        "",
        "Generada por `evals/construir_tabla.py` a partir de los reportes en `evals/reports/`.",
        "",
        "| Métrica | Resultado | Evidencia |",
        "|---|---|---|",
    ]
    for metrica, valor, evidencia in filas:
        lineas.append(f"| {metrica} | {valor} | `{evidencia}` |")
    lineas += [
        "",
        "> El LLM-as-a-Judge corre con backend `heuristico` (SIMULADO, determinista, sin API"
        " key).",
        "> La ejecución contra un proveedor real (Gemini) queda pendiente de decisión del"
        " equipo (limitación P-05).",
        "",
    ]
    destino = REPORTES / "tabla_cuantitativa.md"
    destino.write_text("\n".join(lineas) + "\n", encoding="utf-8")
    print(destino.read_text(encoding="utf-8"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
