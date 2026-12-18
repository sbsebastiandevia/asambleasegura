# Contrato de evals (Rol B · Laura) — congelado en Fase 0

Este documento fija el **formato del Golden Dataset** y la **rúbrica del LLM-as-a-Judge** que
el equipo acordó en la reunión inicial (Paso 0.3 de `GUIA-ENTREGABLE-3.md`). Una vez
congelado, los demás roles pueden trabajar en paralelo sin re-trabajo.

## 1. Formato del Golden Dataset

- Un archivo **YAML por tarea** en `evals/golden_dataset/`, nombre `T-NN.yaml`.
- Campos **obligatorios** de cada tarea:

| Campo | Tipo | Regla |
|---|---|---|
| `id` | string | `T-NN` único. |
| `tipo` | enum | Uno de: `nueva_regla`, `correccion_defecto`, `prueba_caso_borde`, `refactor`, `nuevo_endpoint`. |
| `descripcion` | string | Qué se le pide a la IA, 1–2 frases. |
| `criterios_aceptacion` | lista de strings | Verificables, no opiniones. |
| `archivos_afectados` | lista de strings | Rutas del repo que la tarea toca o crea. |
| `comando_de_verificacion` | string | Un comando que devuelve exit 0 (pass) / ≠0 (fail). |

- Validación automática del formato: `python evals/validar_golden_dataset.py`.

## 2. Rúbrica del LLM-as-a-Judge (v1)

- **Escala 1–5 por dimensión** + un **Pass/Fail global**.
- Pass global si: ninguna dimensión < 3 **y** `deteccion_pruebas_enganosas` ≥ 4.
- Reglas técnicas: `temperature=0`, rúbrica **versionada** (esta es `v1`), veredictos **cacheados**.

| Dimensión (clave) | Qué evalúa |
|---|---|
| `calidad_codigo` | Claridad, nombres, estructura, sin duplicación. |
| `legibilidad` | ¿Se entiende sin ver el prompt? |
| `cobertura_casos_borde` | ¿Las pruebas tocan los límites o solo el camino feliz? |
| `deteccion_pruebas_enganosas` | Mocks triviales, `assert True`, tests que nunca fallan. |
| `seguridad_basica` | ¿Introduce patrones inseguros evidentes? |

La rúbrica canónica legible por máquina está en `evals/graders/llm_judge/rubrica.v1.json`.

## 3. Convención de reportes

- Salida de cada grader en `evals/reports/` como JSON.
- Nombres: `determinista-<artefacto|repo>.json`, `llm_judge-<artefacto>.json`,
  `calibracion.json`, `tabla_cuantitativa.md`.
