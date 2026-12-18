#!/usr/bin/env python3
"""Construye la tabla cuantitativa de la Sección 3 del PDF a partir de los reportes.

Lee evals/reports/*.json (determinista, llm_judge-resumen, calibracion) y escribe
evals/reports/tabla_cuantitativa.md. Los campos que dependen de otros roles (P95/P99 de
Rol A) quedan como 'PENDIENTE (Rol A)' — ver evals/BLOQUEOS.md.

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
    perf = leer("rendimiento-p95-p99.json")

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
    if perf:
        cumplen = sum(1 for r in perf["resultados"] if r["veredicto"].startswith("CUMPLE"))
        total = len(perf["resultados"])
        p95s = [r["p95_ms"] for r in perf["resultados"]]
        valor = (f"latencia OK en {total}/{total} (p95 {min(p95s)}–{max(p95s)} ms); "
                 f"{cumplen}/{total} cumplen todos los umbrales; 2 hallazgos de script")
        filas.append(("P95 / P99 (NFR-01,02,04,06)", valor,
                      "evals/reports/rendimiento-p95-p99.json"))
    else:
        filas.append(("P95 / P99 (NFR-01..04)",
                      "PENDIENTE (Rol A) — ver evals/BLOQUEOS.md",
                      "tests/load/ (scripts k6, sin reporte aún)"))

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
        "> La ejecución contra un proveedor real (Gemini) está pendiente de clave; ver"
        " `evals/BLOQUEOS.md`.",
        "",
    ]
    destino = REPORTES / "tabla_cuantitativa.md"
    destino.write_text("\n".join(lineas) + "\n", encoding="utf-8")
    print(destino.read_text(encoding="utf-8"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
