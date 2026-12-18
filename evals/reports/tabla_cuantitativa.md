# Sección 3 · Tabla de resultados cuantitativos (evals)

Generada por `evals/construir_tabla.py` a partir de los reportes en `evals/reports/`.

| Métrica | Resultado | Evidencia |
|---|---|---|
| Grader determinista (reglas sobre el repo) | 4/6 reglas PASS · veredicto FAIL | `evals/reports/determinista-repo.json` |
| Grader LLM-as-a-Judge (mutaciones Rol C) | 7/7 detectadas como engañosas (FAIL) | `evals/reports/llm_judge-resumen.json` |
| Calibración humano vs. juez | 84.6% de acuerdo (11/13) | `evals/reports/calibracion.json` |
| Cobertura lógica de negocio | ≥80 % (gate en grader determinista, regla pytest) | `pytest --cov (regla 'pytest' del grader)` |
| P95 / P99 (NFR-01,02,04,06) | latencia OK en 4/4 (p95 1.98–5.31 ms); 2/4 cumplen todos los umbrales; 2 hallazgos de script | `evals/reports/rendimiento-p95-p99.json` |

> El LLM-as-a-Judge corre con backend `heuristico` (SIMULADO, determinista, sin API key).
> La ejecución contra un proveedor real (Gemini) está pendiente de clave; ver `evals/BLOQUEOS.md`.

