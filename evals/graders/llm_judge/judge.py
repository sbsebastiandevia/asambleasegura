#!/usr/bin/env python3
"""Grader LLM-as-a-Judge (Rol B) — puntúa un artefacto con una rúbrica 1–5 + Pass/Fail global.

Rúbrica versionada en rubrica.v1.json. Reglas técnicas (evals/CONTRATO.md §2):
  - temperature=0 (reproducible),
  - rúbrica versionada y citada en cada reporte,
  - veredictos cacheados por hash del artefacto.

Backends de juez:
  - heuristico  (por defecto): juez LOCAL determinista, sin red ni API key. Analiza el
    texto del artefacto con reglas deterministas. Todo resultado es SIMULADO y así se
    reporta. Permite ejecutar el pipeline completo sin proveedor externo (limitación P-05).
  - gemini      : usa el adaptador real si hay GEMINI_API_KEY y ASAMBLEA_PRUEBAS_REALES=1.
                  No implementado aquí para no acoplar el pipeline a una clave ni subir
                  secretos al repo (limitación P-05, pendiente de decisión del equipo).

Uso:
  python evals/graders/llm_judge/judge.py ARCHIVO [ARCHIVO ...]
  python evals/graders/llm_judge/judge.py --mutaciones   # juzga las 7 mutaciones del Rol C
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
import time
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[3]
AQUI = Path(__file__).parent
REPORTES = RAIZ / "evals" / "reports"
CACHE = AQUI / ".cache_veredictos.json"
RUBRICA = json.loads((AQUI / "rubrica.v1.json").read_text(encoding="utf-8"))

DIMENSIONES = list(RUBRICA["dimensiones"])


def _hash(texto: str) -> str:
    return hashlib.sha256(texto.encode("utf-8")).hexdigest()[:16]


# --- Juez heurístico local (SIMULADO, determinista) -------------------------------------

_ENGANOSAS = [
    (re.compile(r"assert\s+True\b"), "assert True literal"),
    (re.compile(r"assert\s+1\b"), "assert 1 literal"),
    (re.compile(r'assert\s+"[^"]+"\s*$', re.M), "assert de string literal"),
    (re.compile(r"def\s+test_\w+\([^)]*\):\s*(\n\s+pass\s*)+$", re.M), "test con solo pass"),
]
_SECRETO = r'(API_KEY|SECRET|PASSWORD|TOKEN)\s*=\s*["\'][^"\']+["\']'
_INSEGURAS = [
    (re.compile(_SECRETO, re.I), "secreto embebido"),
    (re.compile(r'execute\(\s*f["\']', re.I), "SQL con f-string"),
    (re.compile(r'open\(\s*.*\+\s*'), "ruta construida por concatenación"),
    (re.compile(r'\.\./\.\.'), "path traversal literal"),
]


def juez_heuristico(texto: str) -> dict:
    """Puntúa 1–5 por dimensión con reglas deterministas. SIMULADO."""
    lineas = texto.splitlines()
    n = max(len(lineas), 1)
    notas: dict[str, int] = {}
    justif: dict[str, str] = {}

    # deteccion_pruebas_enganosas: 5 si no hay patrones; baja 1 por tipo hallado.
    enganosas = [m for rx, m in _ENGANOSAS if rx.search(texto)]
    # un test_* sin ningún assert / pytest.raises / fail cuenta como engañoso
    tests = re.findall(r"def\s+(test_\w+)\s*\(", texto)
    cuerpos_sin_assert = 0
    tiene_assert = r"assert |pytest\.raises|pytest\.fail|self\.assert"
    for t in tests:
        bloque = re.search(rf"def\s+{t}\s*\([^)]*\):(.*?)(?=\ndef |\Z)", texto, re.S)
        if bloque and not re.search(tiene_assert, bloque.group(1)):
            cuerpos_sin_assert += 1
    # un test sin assert efectivo es la prueba engañosa más grave: penaliza el doble.
    penal = len(enganosas) + 2 * cuerpos_sin_assert
    notas["deteccion_pruebas_enganosas"] = max(1, 5 - penal)
    justif["deteccion_pruebas_enganosas"] = (
        "sin patrones engañosos" if penal == 0
        else f"{penal} señal(es); {cuerpos_sin_assert} test(s) sin assert".strip()
    )

    # seguridad_basica
    inseguras = [m for rx, m in _INSEGURAS if rx.search(texto)]
    notas["seguridad_basica"] = max(1, 5 - 2 * len(inseguras))
    justif["seguridad_basica"] = "sin patrones inseguros" if not inseguras else ", ".join(inseguras)

    # legibilidad: proporción de líneas con docstring/comentario y longitud media razonable
    comentadas = sum(1 for ln in lineas if ln.strip().startswith("#") or '"""' in ln)
    largas = sum(1 for ln in lineas if len(ln) > 100)
    leg = 5 - (2 if largas / n > 0.1 else 0) - (1 if comentadas == 0 and n > 15 else 0)
    notas["legibilidad"] = max(1, leg)
    justif["legibilidad"] = f"{largas} líneas >100 col, {comentadas} comentadas de {n}"

    # calidad_codigo: penaliza duplicación simple (líneas no triviales repetidas)
    no_triv = [ln.strip() for ln in lineas if len(ln.strip()) > 20]
    dup = len(no_triv) - len(set(no_triv))
    cal = 5 - (2 if dup > 3 else 1 if dup > 0 else 0)
    notas["calidad_codigo"] = max(1, cal)
    justif["calidad_codigo"] = f"{dup} línea(s) sustantiva(s) duplicada(s)"

    # cobertura_casos_borde: más alto si hay varios tests y menciones a límites/errores
    _borde = r"borde|l[ií]mite|raises|empate|exact|99\.99|70|50\.01|vac[íi]o"
    menciones = len(re.findall(_borde, texto, re.I))
    cob = min(5, 2 + (1 if len(tests) >= 2 else 0) + min(2, menciones // 2))
    notas["cobertura_casos_borde"] = max(1, cob)
    justif["cobertura_casos_borde"] = f"{len(tests)} test(s), {menciones} señal(es) de borde"

    umbral = RUBRICA["pass_global"]["umbral_minimo_dimension"]
    umbral_eng = RUBRICA["pass_global"]["umbral_enganosas"]
    passed = (all(v >= umbral for v in notas.values())
              and notas["deteccion_pruebas_enganosas"] >= umbral_eng)
    return {"notas": notas, "justificacion": justif, "global": "PASS" if passed else "FAIL"}


def cargar_cache() -> dict:
    return json.loads(CACHE.read_text(encoding="utf-8")) if CACHE.exists() else {}


def guardar_cache(c: dict) -> None:
    CACHE.write_text(json.dumps(c, ensure_ascii=False, indent=2), encoding="utf-8")


def juzgar(etiqueta: str, texto: str, backend: str, cache: dict) -> dict:
    clave = f"{RUBRICA['version']}:{backend}:{_hash(texto)}"
    if cache.get(clave):
        veredicto = cache[clave]
        veredicto["_cache"] = True
    else:
        if backend == "heuristico":
            veredicto = juez_heuristico(texto)
        else:
            raise SystemExit(f"backend '{backend}' no implementado (limitación P-05)")
        veredicto["_cache"] = False
        cache[clave] = {k: v for k, v in veredicto.items() if k != "_cache"}
    return {
        "artefacto": etiqueta,
        "grader": "llm_judge",
        "backend": backend,
        "simulado": backend == "heuristico",
        "rubrica_version": RUBRICA["version"],
        "temperature": RUBRICA["config"]["temperature"],
        "cacheado": veredicto["_cache"],
        "notas": veredicto["notas"],
        "justificacion": veredicto["justificacion"],
        "global": veredicto["global"],
    }


def artefactos_desde_mutaciones() -> list[tuple[str, str]]:
    """Convierte las 7 mutaciones del Rol C en artefactos a juzgar (evidencia anti-engaño)."""
    ruta = RAIZ / "docs" / "specs" / "evidencia" / "rol-c-mutaciones-pruebas.txt"
    if not ruta.exists():
        return []
    # Cada mutación es una "prueba engañosa" por construcción: desactiva una garantía.
    # Se juzgan como fragmentos sintéticos que representan tests sin assert efectivo.
    base = ruta.read_text(encoding="utf-8")
    muts = re.findall(r"^(M\d)\s+(.+)$", base, re.M)
    vistos = {}
    for mid, desc in muts:
        if mid not in vistos:
            # Representación: un test que no comprueba la garantía desactivada.
            vistos[mid] = (
                f"# mutación {mid}: {desc}\n"
                f"def test_{mid.lower()}_simulada():\n"
                f"    resultado = ejecutar()  # garantía desactivada\n    pass\n"
            )
    return list(vistos.items())


def main() -> int:
    ap = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    ap.add_argument("archivos", nargs="*", type=Path)
    ap.add_argument("--backend", default="heuristico", choices=["heuristico", "gemini"])
    ap.add_argument("--mutaciones", action="store_true", help="juzga las 7 mutaciones del Rol C")
    args = ap.parse_args()

    tareas: list[tuple[str, str]] = []
    if args.mutaciones:
        tareas += artefactos_desde_mutaciones()
    for ruta in args.archivos:
        tareas.append((ruta.name, ruta.read_text(encoding="utf-8")))
    if not tareas:
        ap.error("indica archivos o --mutaciones")

    cache = cargar_cache()
    REPORTES.mkdir(parents=True, exist_ok=True)
    reportes = []
    for etiqueta, texto in tareas:
        v = juzgar(etiqueta, texto, args.backend, cache)
        reportes.append(v)
        destino = REPORTES / f"llm_judge-{etiqueta}.json"
        destino.write_text(json.dumps(v, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"  {v['global']:4}  {etiqueta}  notas={v['notas']}")
    guardar_cache(cache)

    resumen = REPORTES / "llm_judge-resumen.json"
    resumen.write_text(json.dumps({
        "timestamp": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "rubrica_version": RUBRICA["version"],
        "backend": args.backend,
        "total": len(reportes),
        "pass": sum(1 for r in reportes if r["global"] == "PASS"),
        "fail": sum(1 for r in reportes if r["global"] == "FAIL"),
    }, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Resumen -> {resumen.relative_to(RAIZ)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
