# Bloqueos del trabajo de Laura (Rol B · Evals)

Qué quedó **hecho**, qué está **bloqueado** y **de quién depende** cada pieza faltante.
Actualizado tras implementar el pipeline de evals sobre la rama `laura` (merge de `entregable-3`).

## 1. Hecho (entregado por Laura)

| Entregable | Estado | Dónde |
|---|---|---|
| Contrato congelado (formato Golden Dataset + rúbrica v1) | ✅ | `evals/CONTRATO.md` |
| Golden Dataset de 20 tareas | ✅ | `evals/golden_dataset/T-01..T-20.yaml` |
| Validador del dataset | ✅ | `evals/validar_golden_dataset.py` (pasa) |
| Grader determinista (6 reglas, salida JSON, exit≠0) | ✅ corre | `evals/graders/determinista/grade.py` |
| Grader LLM-as-a-Judge (rúbrica v1, temperature=0, caché) | ✅ corre | `evals/graders/llm_judge/judge.py` |
| Rúbrica versionada | ✅ | `evals/graders/llm_judge/rubrica.v1.json` |
| Calibración humano vs. juez (13 artefactos) | ✅ corre | `evals/calibracion.py` → `reports/calibracion.json` |
| Tabla cuantitativa Sección 3 | ✅ | `evals/construir_tabla.py` → `reports/tabla_cuantitativa.md` |
| Reportes de ejecución reales | ✅ | `evals/reports/*.json` |

Resultados reales de esta corrida:
- Grader determinista sobre el repo: **4/6 reglas PASS** (fallan `lint` y `tipos`; ver §2.3).
- LLM-judge sobre las 7 mutaciones del Rol C: **7/7 detectadas como engañosas (FAIL)**.
- Calibración humano vs. juez: **84.6 % de acuerdo (11/13)**.

## 2. Bloqueado / incompleto, con el responsable

### 2.1 P95 / P99 de rendimiento — depende de **Sebastián (Rol A)** 🔴 BLOQUEA la tabla

- La tabla cuantitativa de la Sección 3 debe incluir el cumplimiento de **P95/P99** (NFR-01..04).
- Esos números salen de correr los scripts k6 de `tests/load/` con la API levantada. **Hoy no
  existe ningún reporte guardado** de esas cifras.
- En `reports/tabla_cuantitativa.md` esa fila aparece como `PENDIENTE (Rol A)`.
- **Qué necesito de Sebastián:** un JSON o tabla con P95/P99 por endpoint de los scripts
  `nfr01_motor.js`, `nfr02_auditoria.js`, `nfr03_rag.js`, `nfr04_throughput.js`.

### 2.2 Artefactos reales de IA para calibrar — depende de **Sebastián (Rol A) y Ricardo (Rol C)**

- La calibración ideal se hace sobre **código/pruebas generados durante el E3** por los otros
  roles (motor promovido a dominio, pruebas de seguridad), no solo sobre mutaciones y tests ya
  existentes.
- Hoy calibré con lo disponible: las 7 mutaciones del Rol C, 5 tests reales del repo y el
  ejemplo de violación de `edge-case-gen`. Es una muestra honesta de 13 artefactos, pero crece
  en calidad cuando Sebastián y Ricardo entreguen sus artefactos del E3.
- **Qué necesito:** apuntar el grader a los nuevos archivos cuando existan
  (`python evals/graders/llm_judge/judge.py <archivos>` y volver a correr `calibracion.py`).

### 2.3 Lint y tipos del repo en rojo — depende de **todos los roles** (sobre todo A y C)

- El grader determinista marca **FAIL** en `lint` (ruff: 282 hallazgos) y `tipos` (mypy: 10
  errores). **No son de mis archivos** (`evals/` pasa ruff limpio); son del código base en
  `src/` y `tests/` de otros roles.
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
- [ ] Registrar en `docs/specs/prompt-logbook.md` los prompts que generaron el dataset y los
      graders, y en `skills/revision-humana.md` el falso positivo del juez en los tests BDD
      (ver §4).

## 4. Hallazgo de revisión humana (para la Sección 5)

El LLM-judge heurístico marcó **FAIL** dos tests BDD válidos (`test_quorum_mayorias.py`,
`test_convocatoria.py`): no detecta aserciones dentro de los *steps* de `pytest-bdd`, que no
usan `assert` directo en el cuerpo del `test_`. Es un **falso positivo** del juez, detectado en
la calibración (por eso la concordancia es 84.6 % y no 100 %). Es evidencia honesta de una
limitación del juez automático y debe documentarse en la Sección 5 del PDF.
