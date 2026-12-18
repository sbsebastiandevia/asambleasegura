# Bloqueos del trabajo de Laura (Rol B · Evals)

Qué quedó **hecho**, qué está **bloqueado** y **de quién depende** cada pieza faltante.
Actualizado tras traer a `laura` el motor determinista promovido a `domain/auditoria/`
(commits `afbb19b`/`c58e225` del Rol A) y reapuntar el Golden Dataset a esa nueva ubicación.

## 1. Hecho (entregado por Laura)

| Entregable | Estado | Dónde |
|---|---|---|
| Contrato congelado (formato Golden Dataset + rúbrica v1) | ✅ | `evals/CONTRATO.md` |
| Golden Dataset de 20 tareas (reapuntado a `domain/auditoria/`) | ✅ | `evals/golden_dataset/T-01..T-20.yaml` |
| Validador del dataset | ✅ | `evals/validar_golden_dataset.py` (pasa) |
| Grader determinista (6 reglas, salida JSON, exit≠0) | ✅ corre | `evals/graders/determinista/grade.py` |
| Grader LLM-as-a-Judge (rúbrica v1, temperature=0, caché) | ✅ corre | `evals/graders/llm_judge/judge.py` |
| Rúbrica versionada | ✅ | `evals/graders/llm_judge/rubrica.v1.json` |
| Calibración humano vs. juez (13 artefactos) | ✅ corre | `evals/calibracion.py` → `reports/calibracion.json` |
| Tabla cuantitativa Sección 3 | ✅ | `evals/construir_tabla.py` → `reports/tabla_cuantitativa.md` |
| Reportes de ejecución reales | ✅ | `evals/reports/*.json` |

Resultados reales de esta corrida (repo con el motor ya en `domain/auditoria/`):
- Grader determinista sobre el repo: **4/6 reglas PASS** (fallan `lint` y `tipos`; ver §2.3).
- LLM-judge sobre las 7 mutaciones del Rol C: **7/7 detectadas como engañosas (FAIL)**.
- Calibración humano vs. juez: **84.6 % de acuerdo (11/13)**.
- Suite completa: **160 pruebas pasan, 2 skipped, 0 fallos** (el dominio nuevo del Rol A sumó
  44 pruebas; `tests/unit/test_dominio_auditoria.py` = 43 de ellas, todas verdes).

## 2. Bloqueado / incompleto, con el responsable

### 2.1 P95 / P99 de rendimiento — 🟢 RESUELTO (corrido localmente), pendiente de validar Rol A

- **Hecho:** se instaló k6 v0.54.0 (binario local en `.tools/`, no versionado) y se corrieron los
  4 scripts que funcionan en modo simulado (NFR-01, 02, 04, 06) contra la API en `uvicorn`
  (`ASAMBLEA_LLM_PROVEEDOR=simulado`, sin Postgres ni Gemini). Reporte:
  `reports/rendimiento-p95-p99.json`, ya enganchado a la tabla de la Sección 3.
- **Cifras:** latencia excelente en los 4 (p95 entre 1.98 y 5.31 ms). NFR-01 y NFR-04 cumplen
  todos los umbrales; NFR-02 y NFR-06 tienen 2 hallazgos **del script de prueba** (no de la API):
  - H-PERF-1 (NFR-02): `http_req_failed` 99 % porque todas las VUs auditan la misma asamblea
    (1 da 201, el resto 409 esperado); el umbral del script no excluye el 409.
  - H-PERF-2 (NFR-06): el check de "degradación" no se observa con `FakeLLM` (limitación P-05).
- **Qué falta todavía (Rol A):** (a) validar estas cifras y, si quiere, correr la carga real del
  enunciado (50 RPS × 10–30 min); (b) **NFR-03 (RAG + Gemini real)** no se corrió por requerir
  API key; (c) ajustar los 2 scripts con hallazgos o declararlos como limitación en la Sección 6.
  La fila de la tabla ya no está en blanco, pero el dato definitivo es responsabilidad de A.

### 2.2 Artefactos reales de IA para calibrar — 🟡 PARCIALMENTE RESUELTO (llegó el Rol A)

- **Novedad:** Sebastián ya promovió el motor a `domain/auditoria/` (`quorum_mayorias.py`,
  `convocatoria_acta.py`, `riesgo.py`, `calendario.py`, `modelos.py`) con 43 pruebas nuevas en
  `tests/unit/test_dominio_auditoria.py`. Eso son **artefactos reales de IA del E3** que antes
  no existían, disponibles ya para alimentar la calibración.
- **Hecho de mi lado:** el Golden Dataset se reapuntó a esos módulos (12 tareas: T-01..T-04,
  T-07..T-11, T-14, T-18, T-19). Sus `comando_de_verificacion` ahora corren contra el dominio
  real y pasan.
- **Qué falta todavía:** (a) ampliar la muestra de calibración con los módulos de dominio y sus
  pruebas, con `python evals/graders/llm_judge/judge.py src/asambleasegura/domain/auditoria/*.py`
  y volver a correr `calibracion.py`; (b) incorporar los **artefactos de seguridad de Ricardo
  (Rol C)**, que aún no están en el repo.

### 2.3 Lint y tipos del repo en rojo — depende de **todos los roles** (sobre todo A y C)

- El grader determinista marca **FAIL** en `lint` (ruff: 284 hallazgos, 2 más tras el merge del
  dominio) y `tipos` (mypy: 10 errores en 3 archivos). **No son de mis archivos** (`evals/` pasa
  ruff limpio); son del código base en `src/` y `tests/` de otros roles.
- Esto no bloquea *mi* entrega, pero sí hace que el grader (y el CI) den rojo. Para que el
  pipeline quede verde, A y C deben limpiar ruff/mypy de su código, o el equipo debe decidir
  degradar esas reglas a advertencia. Detalle en `reports/determinista-repo.json`.

### 2.4 LLM-judge contra proveedor real (Gemini) — decisión de **equipo** + clave

- El juez corre con backend `heuristico` (SIMULADO, determinista, sin red). Es reproducible y
  suficiente para el pipeline, pero **nunca se ha ejecutado contra Gemini** (limitación P-05 ya
  conocida del proyecto).
- El backend `gemini` está declarado pero **no implementado** a propósito, para no acoplar el
  pipeline a una API key ni subir secretos al repo.
- **Qué falta:** que el equipo decida si se ejecuta con Gemini real (requiere `GEMINI_API_KEY`
  en `.env`, nunca versionada, y `ASAMBLEA_PRUEBAS_REALES=1`) o si se declara la limitación en
  la Sección 6 del PDF. Si se activa, hay que implementar la rama `gemini` en `judge.py`.

### 2.5 Umbral de cobertura exacto — coordinar con **Sebastián (Rol A)**

- La cobertura está al borde del 80 %. El grader usa `--cov-fail-under=80`. Si A cambia qué
  paquetes entran en el `--cov` (hay archivos en 0 %), mi gate puede volverse inestable.
- **Qué necesito:** que A fije en `pyproject.toml` qué paquetes cuentan, para que el número sea
  estable y defendible. Decisión abierta registrada en `GUIA-ENTREGABLE-3.md` §0.

## 3. Pendiente mío (no bloqueado, lo puedo cerrar yo)

- [ ] Borrador de la **Sección 3 (parte evals)** del PDF para Juan David (Rol D). Insumo listo:
      `reports/tabla_cuantitativa.md`.
- [x] Registrado en `docs/specs/prompt-logbook.md` (entradas 18–20) y en
      `skills/revision-humana.md` (RH-12, RH-13 en la nueva sección 6). ✅
- [ ] (Opcional) Ampliar la calibración con los módulos de dominio del Rol A (ver §2.2).

## 4. Hallazgo de revisión humana (para la Sección 5)

El LLM-judge heurístico marcó **FAIL** dos tests BDD válidos (`test_quorum_mayorias.py`,
`test_convocatoria.py`): no detecta aserciones dentro de los *steps* de `pytest-bdd`, que no
usan `assert` directo en el cuerpo del `test_`. Es un **falso positivo** del juez, detectado en
la calibración (por eso la concordancia es 84.6 % y no 100 %). Es evidencia honesta de una
limitación del juez automático y debe documentarse en la Sección 5 del PDF.
