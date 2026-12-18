# Guía personal · Laura · Rol B · Evals, Golden Dataset y Graders (Entregable 3)

> Esta guía es solo para ti. Resume **qué te toca a ti**, en qué orden y con qué entregable concreto. Para el contexto completo del equipo mira `GUIA-ENTREGABLE-3.md`. El estado real del repo (verificado ejecutándolo) está en su sección 0.

- **Integrante:** Laura Nataly Cetina Siqueira — lcetina@unal.edu.co
- **Rol:** B · Evals, Golden Dataset y Graders.
- **Sección del PDF que lideras:** **Sección 3 — Estrategia de Pruebas y Pipeline de Evals** (la parte de *evals*: Golden Dataset, los 2 graders y la tabla de resultados/calibración). La parte de "cobertura y P95/P99" de esa misma sección 3 la lidera Sebastián (Rol A); te la pasa como insumo.
- **Regla dura:** no escribes código a mano. Todo lo genera la IA bajo tu supervisión, y registras prompt + corrección en `docs/specs/prompt-logbook.md`.

---

## 1. Qué tienes que entregar tú (definición de "terminado")

Tu trabajo vive en una carpeta **`/evals`** nueva (hoy no existe). Al final debe tener:

1. **Golden Dataset** de **≥20 tareas de ingeniería** sobre *este* sistema, cada una con criterios de aceptación exactos y verificables.
2. **Grader determinista** (basado en reglas y código): script que corre compilación/imports, linter, tipos, arquitectura por capas, pruebas y contratos, y da Pass/Fail por regla.
3. **Grader LLM-as-a-Judge**: script que manda el artefacto generado a un LLM con una **rúbrica explícita** (escala 1–5 y Pass/Fail global) y guarda el veredicto.
4. **Reportes de ejecución** de ambos graders en `/evals/reports/`.
5. **Tabla de resultados cuantitativos** para el PDF: tasa de aprobación de artefactos, cumplimiento P95/P99 (te lo da Sebastián) y **calibración humano vs. juez**.

Checklist de "hecho":
- [ ] `/evals/golden_dataset/` con **≥20** archivos de tarea.
- [ ] `/evals/graders/determinista/` ejecutable y con salida JSON.
- [ ] `/evals/graders/llm_judge/` ejecutable, con rúbrica versionada y `temperature=0`.
- [ ] `/evals/reports/` con al menos una corrida real de cada grader.
- [ ] Tabla de calibración humano vs. juez (mínimo 10 artefactos revisados a mano).
- [ ] Todo lo nuevo registrado en `docs/specs/prompt-logbook.md`.
- [ ] Tu borrador de la Sección 3 (parte evals) entregado a Juan David (Rol D, que arma el PDF).

---

## 2. Antes de empezar (depende del equipo, no bloquees tu avance)

Estas dos cosas las coordina el equipo en la reunión inicial; tú necesitas que estén listas:

1. **Rama `entregable-3` creada** (desde `main`, que ya tiene todo el E2 fusionado). La crea quien coordine la Fase 0. Tú trabajas sobre ella.
2. **Dependencias de dev en `pyproject.toml`**: faltan `pytest-cov`, `ruff`, `mypy` (las usa tu grader determinista) y `bandit`/`pip-audit` (las usa Ricardo). Si no están cuando llegues al grader determinista, pídelas o genéralas tú con IA y fija versiones (riesgo de dependencias alucinadas).

Mientras tanto, **el Golden Dataset (paso 3) no depende de nadie**: arranca por ahí.

> **Contrato común que debes acordar tú con el equipo antes de generar código** (Paso 0.3 de la guía general): el **formato del Golden Dataset** (campos de cada tarea) y la **rúbrica del LLM-judge**. Son tuyos; propónlos tú. Abajo tienes una propuesta lista para aprobar.

---

## 3. Golden Dataset — ≥20 tareas de ingeniería (empieza por aquí)

**Dónde:** `/evals/golden_dataset/`, un archivo por tarea (YAML o JSON; elige uno y mantenlo).

**Formato propuesto de cada tarea** (campos obligatorios):

```yaml
id: T-01
tipo: nueva_regla        # nueva_regla | correccion_defecto | prueba_caso_borde | refactor | nuevo_endpoint
descripcion: >
  Qué se le pide a la IA, en una o dos frases.
criterios_aceptacion:    # verificables, no opiniones
  - "pytest pasa sin fallos"
  - "la auditoría no emite hallazgo sin cita"
archivos_afectados:
  - src/asambleasegura/...
comando_de_verificacion: "pytest tests/unit/test_motor.py -q"
```

**Las ≥20 tareas deben ser representativas sobre ESTE sistema.** Mézclalas así (usa el dominio real, no inventes módulos):

| tipo | Ejemplos concretos del proyecto |
|---|---|
| `nueva_regla` | Mayoría calificada para una decisión nueva; umbral ≤70 % de coeficientes; quórum de segunda convocatoria |
| `correccion_defecto` | Sembrar un defecto (ej. hallazgo sin cita, coeficientes que no suman 100 %) y pedir que lo arregle |
| `prueba_caso_borde` | Coeficientes 33,33 ×3 (suman 99,99); empate en votación; umbral exacto en el límite |
| `refactor` | Reordenar un módulo de `application/conocimiento_normativo/` sin romper contratos |
| `nuevo_endpoint` | Añadir un endpoint a la API y su prueba de contrato contra `docs/entrega2/openapi.json` |

**Insumos que ya existen y debes aprovechar** (no reinventes):
- Los 35 escenarios Gherkin en `docs/specs/features/*.feature` (convocatoria, quórum/mayorías, acta/impugnación, reglamento, NFR). Cada escenario es una fuente directa de criterios de aceptación.
- Las invariantes del dominio en `docs/specs/02-dominio-ddd.md` (coeficientes = 100 %±0,01, umbral ≤70 %, cita obligatoria, auditoría inmutable).
- Los requisitos RF-01..RF-11 y NFR en `docs/specs/sdd/requisitos.md`.
- El corpus en `corpus/` (Ley 675 + reglamento ficticio) como datos de entrada.

**Prompt sugerido para la IA** (ajústalo y guárdalo en la bitácora):
> "A partir de los escenarios en `docs/specs/features/*.feature` y las invariantes de `docs/specs/02-dominio-ddd.md`, genera 20 tareas de ingeniería de software sobre el proyecto AsambleaSegura en el formato YAML [pega el formato de arriba]. Cubre los 5 tipos: nueva_regla, correccion_defecto, prueba_caso_borde, refactor, nuevo_endpoint. Criterios de aceptación verificables por comando, sin opiniones."

Luego **revisa a mano** que cada criterio sea comprobable con un comando real. Ese filtro humano es parte de tu trabajo y de la evidencia de revisión humana.

---

## 4. Grader determinista (basado en reglas y código)

**Dónde:** `/evals/graders/determinista/`. Un script en Python que, dado un artefacto o el repo completo, corre en orden y reporta Pass/Fail de cada regla, y escribe un JSON en `/evals/reports/`:

| Orden | Chequeo | Herramienta |
|---|---|---|
| 1 | Compilación / imports sin error | `python -c "import ..."` / `python -m compileall` |
| 2 | Linter | `ruff check` |
| 3 | Tipos | `mypy` |
| 4 | **Arquitectura por capas** | **Reusa la skill `auditoria-hexagonal`** (ya existe): `python skills/auditoria-hexagonal/audit_hexagonal.py src/asambleasegura --json` |
| 5 | Pruebas + umbral de cobertura | `pytest --cov=src/asambleasegura --cov-fail-under=80` |
| 6 | Contratos | validar esquemas Pydantic / `docs/entrega2/openapi.json` |

**Punto clave:** no construyas la verificación de capas desde cero. La skill `auditoria-hexagonal` ya hace eso y tiene salida `--json`; tu grader solo la invoca y lee el resultado. Igual, `validacion-rag` sirve de insumo. Ninguna de las dos cuenta como "skill nueva" (son de E2), pero sí se reutilizan aquí.

**Salida esperada:** un JSON por corrida, ej.:
```json
{"artefacto": "T-01", "reglas": {"lint": "PASS", "tipos": "PASS", "capas": "PASS", "pytest": "PASS", "contratos": "FAIL"}, "veredicto": "FAIL"}
```

El código de salida debe ser ≠0 si algo falla, para que el CI lo use como barrera.

---

## 5. Grader LLM-as-a-Judge (juez basado en modelo)

**Dónde:** `/evals/graders/llm_judge/`. Script que envía el código/pruebas generados a un LLM con una **rúbrica explícita** y persiste la nota en `/evals/reports/`.

**Rúbrica propuesta** (escala 1–5 por dimensión + Pass/Fail global; versiónala en el repo):

| Dimensión | Qué evalúa |
|---|---|
| Calidad del código | Claridad, nombres, estructura, sin duplicación |
| Legibilidad | ¿Se entiende sin ver el prompt? |
| Cobertura real de casos borde | ¿Las pruebas tocan los límites o solo el camino feliz? |
| Detección de "pruebas engañosas" | Mocks triviales, `assert True`, tests que nunca fallan |
| Seguridad básica | ¿Introduce patrones inseguros evidentes? |

**Reglas técnicas obligatorias** (van en la sección 6 de riesgos de la guía general):
- `temperature=0` para que sea reproducible.
- **Versiona la rúbrica** en el repo y cita su versión en cada reporte.
- **Cachea los veredictos** (no re-llamar al LLM por el mismo artefacto) para no encarecer ni inestabilizar el pipeline.
- El veredicto se guarda como JSON en `/evals/reports/`, con la nota por dimensión y el Pass/Fail global.

**Munición que ya tienes:** las **7 mutaciones de prueba** en `docs/specs/evidencia/rol-c-mutaciones-pruebas.txt`. Son pruebas deliberadamente "rotas"; pásalas por tu LLM-judge para demostrar que detecta pruebas engañosas. Es evidencia directa para el PDF.

---

## 6. Calibración humano vs. juez

El enunciado la exige en la tabla cuantitativa. Pasos:
1. Toma una **muestra de ≥10 artefactos** (código/pruebas generados por IA en el E3).
2. Tú (o el equipo) los calificas a mano con la **misma rúbrica** del LLM-judge.
3. Corre el LLM-judge sobre los mismos 10.
4. Reporta la **concordancia**: % de acuerdo en el Pass/Fail global y/o diferencia media de la nota 1–5.
5. Esa tabla va directo a la Sección 3 del PDF.

---

## 7. Tabla de resultados cuantitativos (tu entregable estrella para la Sección 3)

Reúne en una sola tabla:
- **Tasa de aprobación de artefactos** por el grader determinista (cuántos PASS / total).
- **Resultado del LLM-judge** (notas por dimensión, cuántos Pass/Fail).
- **Cumplimiento P95/P99** de los NFR — **lo genera Sebastián (Rol A)** corriendo los scripts k6 que ya están en `tests/load/` (`nfr01_motor.js`, `nfr02_auditoria.js`, `nfr03_rag.js`, `nfr04_throughput.js`, `nfr06_chaos_llm.js`). Pídeselo con tiempo; hoy no hay reporte de cifras guardado.
- **Calibración humano vs. juez** (del paso 6).

---

## 8. Orden recomendado de tu trabajo

1. **Acuerda el contrato** (formato Golden Dataset + rúbrica) en la reunión inicial. — no te bloquea nadie.
2. **Golden Dataset ≥20 tareas** (sección 3 de esta guía). — independiente, empieza ya.
3. **Grader determinista** (sección 4). — necesita `ruff`/`mypy` declaradas; reusa `auditoria-hexagonal`.
4. **Grader LLM-as-a-Judge** (sección 5). — necesita acceso al LLM (ver nota de clave abajo).
5. **Corridas reales** de ambos graders → `/evals/reports/`.
6. **Calibración** humano vs. juez (sección 6).
7. **Tabla cuantitativa** + pide a Sebastián el P95/P99 (sección 7).
8. **Borrador de la Sección 3** (parte evals) para Juan David.
9. A lo largo de todo: **registra en `docs/specs/prompt-logbook.md`** cada prompt y cada corrección, y anota en `skills/revision-humana.md` cualquier defecto o prueba falsa que la IA te genere.

---

## 9. Cosas que te pueden morder (riesgos de tu rol)

| Riesgo | Qué hacer |
|---|---|
| El LLM-judge pide una API key (ej. Gemini) que el repo nunca ha ejecutado de verdad (P-05) | Confirma con el equipo qué proveedor usar; **nunca** subas la clave al repo (va en `.env`, no versionado). Si no hay clave, documenta el grader con el `FakeLLM` y declara la limitación |
| Veredictos del LLM no reproducibles | `temperature=0` + caché + rúbrica versionada |
| Criterios de aceptación "opinables" en el Golden Dataset | Cada criterio debe tener un `comando_de_verificacion` que dé Pass/Fail objetivo |
| El grader determinista falla por cobertura al 80 % exacto | Coordina con Sebastián qué paquetes entran en el `--cov`; hoy está justo en el umbral |
| Reconstruir la verificación de capas | No: reusa `auditoria-hexagonal` con `--json` |
| Dependencias alucinadas por la IA (`ruff`, `mypy`, cliente LLM) | Fija versiones exactas en `pyproject.toml`; que Ricardo las pase por `pip-audit` |

---

## 10. Para la Sección 1 del PDF (quién lideró qué)

Tu frase lista para el PDF:
> **Laura Nataly Cetina Siqueira** — lideró el pipeline de *evals*: diseño del Golden Dataset de ≥20 tareas de ingeniería, el grader determinista, el grader LLM-as-a-Judge y la calibración humano vs. juez.
