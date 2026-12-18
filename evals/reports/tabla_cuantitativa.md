# Sección 3 · Tabla de resultados cuantitativos (evals)

Generada por `evals/construir_tabla.py` a partir de los reportes en `evals/reports/`.

| Métrica | Resultado | Evidencia |
|---|---|---|
| Grader determinista (reglas sobre el repo) | 4/6 reglas PASS · veredicto FAIL | `evals/reports/determinista-repo.json` |
| Grader LLM-as-a-Judge (mutaciones Rol C) | 7/7 detectadas como engañosas (FAIL) | `evals/reports/llm_judge-resumen.json` |
| Calibración humano vs. juez | 84.6% de acuerdo (11/13) | `evals/reports/calibracion.json` |
| Cobertura lógica de negocio | ≥80 % (gate en grader determinista, regla pytest) | `pytest --cov (regla 'pytest' del grader)` |
| P95 / P99 (NFR-01..04) | PENDIENTE (Rol A) — ver evals/BLOQUEOS.md | `tests/load/ (scripts k6, sin reporte aún)` |

> El LLM-as-a-Judge corre con backend `heuristico` (SIMULADO, determinista, sin API key).
> La ejecución contra un proveedor real (Gemini) está pendiente de clave; ver `evals/BLOQUEOS.md`.

