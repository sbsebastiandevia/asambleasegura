#!/usr/bin/env python3
"""Grader determinista (Rol B) — evalúa un artefacto o el repo con reglas objetivas, sin modelo.

Corre en orden y reporta Pass/Fail por regla:

  1. imports      compileall del paquete (compila sin errores de sintaxis/import).
  2. lint         ruff check.
  3. tipos        mypy.
  4. capas        reutiliza la skill auditoria-hexagonal (salida --json).
  5. pytest       suite + umbral de cobertura (--cov-fail-under=80).
  6. contratos    valida el Golden Dataset contra el contrato (proxy de "esquemas estables").

Escribe un JSON en evals/reports/ y sale con código ≠0 si alguna regla falla,
para que el CI lo use como barrera.

Uso:
  python evals/graders/determinista/grade.py            # evalúa el repo completo
  python evals/graders/determinista/grade.py --artefacto T-07
  python evals/graders/determinista/grade.py --rapido   # omite pytest+cobertura (iteración)
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
import time
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[3]
PAQUETE = RAIZ / "src" / "asambleasegura"
SKILL_CAPAS = RAIZ / "skills" / "auditoria-hexagonal" / "audit_hexagonal.py"
REPORTES = RAIZ / "evals" / "reports"


def _correr(cmd: list[str], cwd: Path = RAIZ) -> tuple[int, str]:
    try:
        p = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, timeout=1200)
        salida = (p.stdout + p.stderr).strip()
        return p.returncode, salida[-4000:]
    except FileNotFoundError:
        return 127, f"herramienta no instalada: {cmd[0]} (¿falta pip install -e '.[dev]'?)"
    except subprocess.TimeoutExpired:
        return 124, "tiempo de espera agotado"


def regla_imports() -> tuple[str, str]:
    cod, out = _correr([sys.executable, "-m", "compileall", "-q", str(PAQUETE)])
    return ("PASS" if cod == 0 else "FAIL"), out


def regla_lint() -> tuple[str, str]:
    cod, out = _correr([sys.executable, "-m", "ruff", "check", "src", "tests"])
    return ("PASS" if cod == 0 else "FAIL"), out


def regla_tipos() -> tuple[str, str]:
    cod, out = _correr([sys.executable, "-m", "mypy", "src/asambleasegura"])
    return ("PASS" if cod == 0 else "FAIL"), out


def regla_capas() -> tuple[str, str]:
    # Reutiliza la skill de E2 (NO cuenta como skill nueva; es insumo del grader).
    cod, out = _correr([sys.executable, str(SKILL_CAPAS), "src/asambleasegura", "--json"])
    try:
        hallazgos = json.loads(out)
        errores = [h for h in hallazgos if h.get("severidad") == "error"]
        resumen = f"{len(errores)} violaciones de capas" if errores else "sin violaciones H1..H5"
        return ("PASS" if not errores else "FAIL"), resumen
    except json.JSONDecodeError:
        return ("PASS" if cod == 0 else "FAIL"), out


def regla_pytest() -> tuple[str, str]:
    cod, out = _correr([
        sys.executable, "-m", "pytest", "-q",
        "-m", "not postgres and not gemini",
        "--cov=src/asambleasegura", "--cov-fail-under=80",
    ])
    return ("PASS" if cod == 0 else "FAIL"), out[-1500:]


def regla_contratos() -> tuple[str, str]:
    cod, out = _correr([sys.executable, str(RAIZ / "evals" / "validar_golden_dataset.py")])
    return ("PASS" if cod == 0 else "FAIL"), out


REGLAS = {
    "imports": regla_imports,
    "lint": regla_lint,
    "tipos": regla_tipos,
    "capas": regla_capas,
    "pytest": regla_pytest,
    "contratos": regla_contratos,
}


def main() -> int:
    ap = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    ap.add_argument("--artefacto", default="repo", help="etiqueta del artefacto evaluado")
    ap.add_argument("--rapido", action="store_true", help="omite pytest+cobertura")
    args = ap.parse_args()

    orden = ["imports", "lint", "tipos", "capas", "pytest", "contratos"]
    if args.rapido:
        orden.remove("pytest")

    resultados: dict[str, str] = {}
    detalles: dict[str, str] = {}
    for nombre in orden:
        estado, detalle = REGLAS[nombre]()
        resultados[nombre] = estado
        detalles[nombre] = detalle
        print(f"  {estado:4}  {nombre}")

    veredicto = "PASS" if all(v == "PASS" for v in resultados.values()) else "FAIL"
    reporte = {
        "artefacto": args.artefacto,
        "grader": "determinista",
        "timestamp": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "reglas": resultados,
        "detalles": detalles,
        "veredicto": veredicto,
    }
    REPORTES.mkdir(parents=True, exist_ok=True)
    destino = REPORTES / f"determinista-{args.artefacto}.json"
    destino.write_text(json.dumps(reporte, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"VEREDICTO: {veredicto}  ->  {destino.relative_to(RAIZ)}")
    return 0 if veredicto == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main())
