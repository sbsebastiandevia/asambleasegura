#!/usr/bin/env python3
"""Calibración humano vs. LLM-as-a-Judge (Rol B).

Toma una muestra de ≥10 artefactos con su etiqueta humana (Pass/Fail) revisada a mano,
corre el juez sobre los mismos y reporta la concordancia (% de acuerdo en el veredicto
global). La tabla resultante va a la Sección 3 del PDF.

La muestra mezcla:
  - 7 mutaciones del Rol C (pruebas engañosas por construcción -> humano = FAIL),
  - tests reales del repo que sí comprueban comportamiento      -> humano = PASS,
  - el ejemplo de violación de la skill edge-case-gen           -> humano = FAIL.

Uso:  python evals/calibracion.py
"""

from __future__ import annotations

import json
import sys
import time
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[0].parent
AQUI = Path(__file__).parent
sys.path.insert(0, str(AQUI / "graders" / "llm_judge"))
from judge import artefactos_desde_mutaciones, juez_heuristico  # noqa: E402

REPORTES = RAIZ / "evals" / "reports"

# Muestra con etiqueta HUMANA (revisada a mano con la misma rúbrica v1).
# (etiqueta, fuente, veredicto_humano)
TESTS_BUENOS = [
    "tests/unit/test_motor.py",
    "tests/bdd/test_quorum_mayorias.py",
    "tests/bdd/test_convocatoria.py",
    "tests/conocimiento_normativo/test_privacidad_y_dominio.py",
    "tests/test_api_contratos.py",
]
EJEMPLO_MALO = "skills/edge-case-gen/ejemplos/violacion/test_enganosas.py"


def construir_muestra() -> list[tuple[str, str, str]]:
    muestra: list[tuple[str, str, str]] = []
    # Mutaciones: humano = FAIL (son engañosas por construcción).
    for mid, texto in artefactos_desde_mutaciones():
        muestra.append((mid, texto, "FAIL"))
    # Tests reales buenos: humano = PASS.
    for rel in TESTS_BUENOS:
        ruta = RAIZ / rel
        if ruta.exists():
            muestra.append((Path(rel).name, ruta.read_text(encoding="utf-8"), "PASS"))
    # Ejemplo de violación de la skill: humano = FAIL.
    ruta = RAIZ / EJEMPLO_MALO
    if ruta.exists():
        muestra.append(("ejemplo_enganosas", ruta.read_text(encoding="utf-8"), "FAIL"))
    return muestra


def main() -> int:
    muestra = construir_muestra()
    filas = []
    acuerdos = 0
    for etiqueta, texto, humano in muestra:
        juez = juez_heuristico(texto)["global"]
        acuerdo = juez == humano
        acuerdos += acuerdo
        filas.append({"artefacto": etiqueta, "humano": humano, "juez": juez, "acuerdo": acuerdo})
        print(f"  {'OK ' if acuerdo else '!= '} {etiqueta:28} humano={humano:4} juez={juez:4}")

    total = len(filas)
    pct = round(100 * acuerdos / total, 1) if total else 0.0
    reporte = {
        "timestamp": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "rubrica_version": "v1",
        "backend_juez": "heuristico (simulado)",
        "total_artefactos": total,
        "acuerdos": acuerdos,
        "concordancia_pct": pct,
        "detalle": filas,
    }
    REPORTES.mkdir(parents=True, exist_ok=True)
    destino = REPORTES / "calibracion.json"
    destino.write_text(json.dumps(reporte, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"\nConcordancia humano vs. juez: {acuerdos}/{total} = {pct}%")
    print(f"Reporte -> {destino.relative_to(RAIZ)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
