# Evals (Entregable 3)

Pipeline de evaluación de artefactos generados por IA (Rol B · Laura).

| Carpeta / archivo | Responsable | Contenido |
|---|---|---|
| `CONTRATO.md` | Rol B | Formato del Golden Dataset y rúbrica del juez (congelados). |
| `golden_dataset/` | Rol B | 20 tareas de ingeniería (`T-01..T-20.yaml`). |
| `validar_golden_dataset.py` | Rol B | Valida el dataset contra el contrato. |
| `graders/determinista/grade.py` | Rol B | Imports, lint, tipos, capas, pytest+cobertura, contratos. |
| `graders/llm_judge/judge.py` | Rol B | Rúbrica 1–5 + Pass/Fail, `temperature=0`, caché. |
| `graders/llm_judge/rubrica.v1.json` | Rol B | Rúbrica versionada. |
| `calibracion.py` | Rol B | Concordancia humano vs. juez. |
| `construir_tabla.py` | Rol B | Tabla cuantitativa de la Sección 3. |
| `reports/` | Rol B / CI | Salidas JSON de cada corrida + tabla. |

## Cómo correr el pipeline

Requiere el entorno de dev (`uv pip install -e ".[dev]"`).

```bash
python evals/validar_golden_dataset.py          # valida las 20 tareas
python evals/graders/determinista/grade.py      # grader determinista sobre el repo
python evals/graders/llm_judge/judge.py --mutaciones   # juez sobre las 7 mutaciones del Rol C
python evals/calibracion.py                      # concordancia humano vs. juez
python evals/construir_tabla.py                  # tabla cuantitativa (Sección 3)
```

Los reportes quedan en `evals/reports/`. El grader determinista sale con código ≠0 si alguna
regla falla, para servir de barrera en CI.

## Notas

- El LLM-as-a-Judge usa por defecto un backend **heurístico local y determinista** (SIMULADO,
  sin API key). La ejecución contra Gemini real está pendiente de decisión del equipo
  (limitación P-05).
- El P95/P99 de la tabla lo aporta el Rol A (evidencia k6 en `docs/specs/evidencia/`).
- Las skills `auditoria-hexagonal` y `validacion-rag` (de E2) se **reutilizan** dentro del
  grader determinista; **no** cuentan como las skills nuevas del E3.
