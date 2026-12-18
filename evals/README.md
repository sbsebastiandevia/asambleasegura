# Evals (Entregable 3)

Pipeline de evaluación de artefactos generados por IA.

| Carpeta | Responsable | Contenido |
|---|---|---|
| `golden_dataset/` | Rol B (Laura) | ≥20 tareas de ingeniería con criterios de aceptación |
| `graders/determinista/` | Rol B | Lint, tipos, arquitectura, pytest, contratos OpenAPI |
| `graders/llm_judge/` | Rol B | Rúbrica 1–5 + script LLM-as-a-Judge |
| `reports/` | Rol B / CI | Salidas JSON de cada corrida |

Scaffold creado por Rol D (Juan David) para desbloquear trabajo en paralelo.
Los graders se enganchan en CI cuando existan scripts ejecutables.
