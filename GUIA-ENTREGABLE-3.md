# Guía paso a paso · Entregable 3 · AsambleaSegura (Grupo 05)

Guía operativa para consolidar el prototipo de la Entrega 2 con **verificación, validación y aseguramiento de calidad**: suite de pruebas automatizadas, pipeline de *evals* con *graders*, seguridad del código generado por IA y skills nuevas de calidad/seguridad.

- **Fecha límite:** martes 15 de diciembre de 2026, 23:59 (COT). Envío por Google Classroom (un solo integrante sube `grupo-5-e3.pdf` + URL del repo).
- **Entregables:** (1) PDF `grupo-5-e3.pdf` de **máximo estricto 25 páginas** (lo que pase de la 25 no se califica) con **6 secciones exactas**; (2) repositorio público con rama exacta `entregable-3` y **tag `v1.0.0`**.
- **Regla dura heredada de E1 y E2:** el 100 % del código y las pruebas se genera con IA bajo supervisión humana. Hay que dejar evidencia (bitácora + informe de revisión humana).

> Antes de empezar, lean una vez `entregable3.txt` (el enunciado), esta guía y la de la entrega anterior `GUIA-ENTREGABLE-2.md`. Esta guía asume el estado real del repo descrito en la sección 0.

---

## 0. Punto de partida real (lo que hay y lo que falta hoy)

> **Diagnóstico reverificado ejecutando el repo** (rama `entregable-2`, `version = 0.2.0` en `pyproject.toml`, árbol limpio salvo `uv.lock` y los `.md`/`.txt` nuevos sin trackear). Se corre `pytest --cov` de verdad para esta revisión. El estado está bien avanzado: ya hay Docker, CI con servicio Postgres, suite de pruebas y cobertura **al 80 % exacto**.

El enunciado del E3 pide "consolidar el prototipo funcional de la Entrega 2" y exige **≥80 % de cobertura sobre la lógica de negocio**. Este es el estado verificado hoy:

| Área | Estado actual (verificado) | Implicación para el E3 |
|---|---|---|
| Rama y tag | ⚠️ `main` (= `origin/HEAD`) ya tiene **todo el E2 fusionado**: está 2 merges por delante de `entregable-2`, que no tiene commits propios sin fusionar. El único tag es `v0.1.0`; no existe `entregable-3` ni `v1.0.0` | **Falta** crear la rama `entregable-3` **a partir de `main`** (base canónica, mismo contenido que `entregable-2`) y, al cierre, el tag `v1.0.0` (Fase 0 / Fase 5) |
| Contratos de API (FastAPI + Pydantic) | ✅ Implementados (`adapters/api/`), con middleware de `X-Request-ID` y composition root; routers al 100 % de cobertura | Base de pruebas de contrato (ya existen) |
| Modelo de datos (SQLAlchemy + migración Alembic) | ✅ Implementado (`adapters/db/models.py`) pero **0 % de cobertura** (163 líneas sin tocar; requiere Postgres real) | Subir con pruebas de integración **o** excluirlo del `--cov` justificándolo |
| **Dominio Conocimiento Normativo** (RF-02, RF-09) | ✅ **Implementado** en `domain/conocimiento_normativo/` + `application/conocimiento_normativo/` (RAG, citas, privacidad) | Bien cubierto (dominio 98–100 %, aplicación 87–100 %); es lógica de negocio real |
| **Motor determinista** (quórum, mayorías, convocatoria, acta) | ⚠️ **Existe solo como *fake*** (`adapters/fakes/motor.py`, 92 % cubierto). No hay dominio real de este contexto | **Decisión clave del E3**: ¿se promueve el fake a `domain/` real o se mantiene como fake documentado? |
| Adaptador LLM / RAG | ✅ `adapters/llm/` (Gemini + `FakeLLM` + resiliencia/circuito) y `adapters/rag/` (pgvector + memoria + embeddings). `rag/repositorios_pgvector.py` al **0 %** (101 líneas), `llm/gemini.py` al 76 % | Gemini **nunca ejecutado contra el servicio real** (P-05); documentar. El adaptador pgvector arrastra la cobertura |
| Pruebas | ✅ **117 pasan, 7 se omiten** (integración Postgres real + NFR k6). Unit, BDD (`pytest-bdd` sobre los `.feature`), contrato, integración, carga k6 | Falta la carpeta `/evals` y las pruebas de **seguridad negativa** formalizadas |
| Cobertura | ⚠️ **80 % global exacto** (2481 stmts, 492 sin cubrir; medido hoy con `--cov=src/asambleasegura`) | Está **justo en el umbral**: cualquier archivo nuevo sin prueba lo baja de 80 %. Hay que fijar qué entra en el `--cov` y cerrar o excluir los 0 % |
| `docker-compose.yml`, `Dockerfile`, `.env.example` | ✅ Existen; levanta con `docker compose up --build` | Cumple el "un solo comando" |
| Dependencias de dev | ⚠️ `pyproject.toml` solo trae `httpx`, `pytest`, `pytest-bdd`. **Faltan** `pytest-cov`, `ruff`, `mypy`, `bandit`, `pip-audit` (el `--cov` de esta revisión corrió porque el `.venv` ya tenía `pytest-cov`, pero no está declarado) | Declararlos con versiones fijas (riesgo de dependencias alucinadas) |
| CI | ✅ `.github/workflows/ci.yml` con **dos jobs**: `test` (pytest + skills E1 y E2) y `postgres` (servicio `pgvector/pgvector:pg16` que corre `pytest -m postgres`). Dispara en ramas `entregable-2` y `main` | **Falta**: añadir rama `entregable-3`, `--cov-fail-under=80`, `ruff`/`mypy`/`bandit`/`pip-audit`, y correr las skills nuevas y los graders |
| Skills | ✅ **4 skills**: 2 de E1 (`ddd-impacto-bdd`, `rtm-auditoria`) + 2 de E2 (`auditoria-hexagonal`, `validacion-rag`) | El E3 pide **2 nuevas más**, de calidad/seguridad, **distintas a las de E1 y E2** (aún no existen) |
| Revisión humana | ✅ `skills/revision-humana.md` con R-01..R-18 y RH-01..RH-05 ya documentados | Continuar en el E3 con los defectos de esta etapa |
| Corpus de prueba | ✅ `corpus/` con extracto de Ley 675 y reglamento ficticio | Útil como datos para pruebas de seguridad (inyección de prompt) |
| `docs/ESTADO-DEL-PROYECTO.md` | ⚠️ **Desactualizado**: describe el estado en el commit `b0fc062` / tag `v0.1.0`, antes de los 18 commits del Rol C y el Rol D | Refrescarlo (o no citarlo en el PDF) para que no contradiga el estado real |

**Qué ya se adelantó del E3 sin querer (aprovechar, no rehacer):**
- Pruebas que *ya* son de seguridad negativa: path traversal fuera del corpus (`test_no_permite_leer_archivos_fuera_del_corpus`), inyección de prompt al RAG (R-02), privacidad/anonimización. Formalizarlas y moverlas a `tests/security/` y contarlas hacia las ≥15.
- Mutaciones de prueba ya hechas (7 mutaciones, `rol-c-mutaciones-pruebas.txt`): es evidencia directa contra "pruebas engañosas" para el LLM-judge.
- CI ya tiene el servicio Postgres+pgvector (job `postgres`): el E3 solo debe extenderlo, no crearlo desde cero.

### 0.1. Qué falta por hacer (resumen de la revisión de hoy)

Checklist del estado frente a lo que exige el E3. Lo ✅ ya está; lo ❌ es trabajo pendiente.

| # | Requisito del E3 | Estado | Qué falta |
|---|---|---|---|
| 1 | Rama `entregable-3` + tag `v1.0.0` | ❌ | Crear la rama desde `entregable-2` (Fase 0) y el tag al cierre (Fase 5) |
| 2 | Cobertura **≥80 %** sobre lógica de negocio | ⚠️ 80 % exacto | Fijar en `pyproject.toml` qué paquetes cuentan; cerrar o excluir los 0 % (`db/models.py`, `rag/repositorios_pgvector.py`, `cli_conocimiento.py`) para que el 80 % sea estable |
| 3 | Suite unitaria / integración / contrato (ya existe, ampliar) | ✅/⚠️ | 117 pasan, 7 omitidas. Habilitar en CI las 7 omitidas (Postgres/k6) y ampliar casos borde del motor |
| 4 | Carpeta `/tests/security` con **≥15 pruebas negativas** | ❌ | No existe. Mover las de seguridad ya escritas y completar hasta ≥15, generadas con agente de IA |
| 5 | Carpeta `/evals` (Golden Dataset ≥20 tareas) | ❌ | No existe. Crear el dataset con criterios de aceptación verificables |
| 6 | **Grader determinista** (lint, tipos, capas, pytest, contratos) | ❌ | No existe. Requiere además declarar `ruff`/`mypy` como deps |
| 7 | **Grader LLM-as-a-Judge** (rúbrica + reportes) | ❌ | No existe. Script con rúbrica 1–5/Pass-Fail y salida en `/evals/reports/` |
| 8 | Calibración humano vs. juez (tabla) | ❌ | Depende del grader LLM; revisar a mano una muestra y comparar |
| 9 | Modelado de amenazas **≥4 vectores** (STRIDE/OWASP) | ❌ | No existe `docs/specs/sdd/05-modelado-amenazas.md`. Partir de R-08 y R-02 ya documentados |
| 10 | SAST + auditoría de deps (`bandit`, `pip-audit`) | ❌ | No configurados ni declarados como deps |
| 11 | **≥2 skills nuevas** de calidad/seguridad | ❌ | Solo hay las 4 de E1/E2. Faltan p. ej. `edge-case-gen` y `sec-audit` |
| 12 | Tabla de rendimiento P95/P99 (scripts k6 ya existen) | ⚠️ | Los `.js` están en `tests/load/`, pero **no hay reporte de cifras** guardado |
| 13 | Dependencias de dev completas en `pyproject.toml` | ❌ | Faltan `pytest-cov`, `ruff`, `mypy`, `bandit`, `pip-audit` con versiones fijas |
| 14 | CI ampliado (cobertura + seguridad + graders + rama E3) | ⚠️ | Hay 2 jobs; falta cobertura con umbral, SAST, graders y la rama `entregable-3` |
| 15 | `README.md` para E3 + PDF `grupo-5-e3.pdf` (6 secciones, ≤25 p.) | ❌ | README aún apunta a E2; el PDF no existe |
| 16 | Decisión del motor determinista (fake → dominio real, o limitación) | ❌ | Pendiente de acordar en la reunión inicial (decisión 1) |

**Resumen en una frase:** la base de código y las pruebas del sistema están casi listas (cobertura justo en 80 %), pero **todo lo propio del E3 está sin empezar**: rama/tag, `/evals` (Golden Dataset + 2 graders), `/tests/security` (≥15 negativas), modelado de amenazas, SAST, las 2 skills nuevas, el reporte P95/P99, las deps de dev y el PDF.

### Decisiones de alcance a tomar en la reunión inicial

1. **Motor determinista:** el núcleo (quórum, mayorías, acta) sigue siendo un *fake*. Para el E3 hay dos caminos: (a) **promoverlo a `domain/` real** (más trabajo, pero es "el prototipo funcional" que el enunciado espera consolidar), o (b) **mantenerlo como fake** y declararlo como limitación, concentrando la cobertura en Conocimiento Normativo. Recomendado (a) si hay tiempo, porque es la lógica más fácil de testear a fondo.
2. **Rama y tag:** el trabajo está en `entregable-2`. El E3 exige rama exacta **`entregable-3`** y tag **`v1.0.0`**. Hay que crear la rama a partir de `entregable-2` (Fase 0).
3. **Cobertura:** está en 81 % contando todo `src/`. Si el docente mide solo "lógica de negocio" (dominio + aplicación), conviene definir en `pyproject.toml` qué paquetes entran en el `--cov` para que la cifra sea estable y defendible.

Insumos que NO hay que reinventar:

| Insumo | Archivo | Uso en E3 |
|---|---|---|
| Escenarios Gherkin (35) | `docs/specs/features/*.feature` | Ya cableados con `pytest-bdd` en `tests/bdd/`; ampliar |
| Suite de pruebas actual (116 pasan) | `tests/` (unit, bdd, integración, conocimiento_normativo, load) | Punto de partida de la cobertura 81 % |
| Pruebas de seguridad ya existentes | path traversal, inyección de prompt, privacidad | Mover/contar hacia `tests/security/` |
| Mutaciones de prueba (7) | `docs/specs/evidencia/rol-c-mutaciones-pruebas.txt` | Evidencia anti "pruebas engañosas" para el LLM-judge |
| RF y NFR cuantitativos | `docs/specs/sdd/requisitos.md` | Metas P95/P99 (scripts k6 ya en `tests/load/`) |
| RTM | `docs/specs/rtm.csv` | Trazabilidad requisito ↔ prueba |
| Dominio DDD (invariantes) | `docs/specs/02-dominio-ddd.md` | Reglas que el motor debe cumplir |
| Informe de revisión humana | `skills/revision-humana.md` | Continuar con los defectos del E3 |
| Corpus de prueba | `corpus/` (Ley 675 + reglamento ficticio) | Datos para pruebas de seguridad/evals |
| Bitácora de IA | `docs/specs/prompt-logbook.md` | Continuar registrando prompts |

---

## 1. Qué pide exactamente el Entregable 3

### 1.1. El PDF `grupo-5-e3.pdf` (máx. **25 páginas**, 6 secciones exactas)

1. **Equipo y Roles** — Grupo 05, nombres completos, correos institucionales y **qué componente de pruebas, evals o seguridad lideró cada integrante**.
2. **Resumen de Evolución y Estado Final del Sistema** — nombre del proyecto, ajustes hechos sobre el prototipo de E2 y **enlace directo al repo en la rama `entregable-3` y tag `v1.0.0`**.
3. **Estrategia de Pruebas y Pipeline de Evals** — reporte de **cobertura de código**, diseño del **Golden Dataset de tareas**, funcionamiento de los **dos Graders** (determinista y LLM-as-a-Judge) y **tabla con resultados cuantitativos** (tasa de aprobación de artefactos, cumplimiento P95/P99, calibración humano vs. juez).
4. **Modelado de Amenazas y Seguridad del Código Generado** — análisis de **≥4 vectores de riesgo**, hallazgos de seguridad en el código generado por IA, remediaciones y **tabla de resultados de las ≥15 pruebas negativas (antes vs. después)**.
5. **Construcción Asistida por IA y Revisión Humana** — explicación de las **≥2 skills nuevas** de calidad/seguridad y reporte de las **pruebas engañosas o vulnerabilidades generadas por la IA** detectadas y corregidas por el equipo.
6. **Balance Final, Limitaciones de la IA y Lecciones Aprendidas** — evaluación crítica del ciclo completo (E1, E2, E3): dónde la IA dio velocidad, dónde introdujo deuda técnica/riesgos ocultos y qué prácticas recomienda el equipo.

### 1.2. El repositorio (rama `entregable-3`, tag `v1.0.0`)

- Todo el código fuente actualizado y ejecutable con **un solo comando** (`docker-compose up` o script equivalente documentado).
- Carpeta **`/tests`** con la suite completa: unitarias, integración, contrato/API y **seguridad negativa**.
- Carpeta **`/evals`** con el Golden Dataset de tareas, scripts/rúbricas de los Graders y los reportes de ejecución generados.
- Carpeta **`/skills`** actualizada con las **≥2 skills nuevas** de calidad/seguridad y el registro de revisión humana.
- `README.md` actualizado con pasos para levantar el sistema, correr las pruebas de software/seguridad y ejecutar el pipeline de evals.

---

## 2. Decisiones técnicas recomendadas (acuérdenlas en la reunión inicial)

Coherentes con el stack de E2. Decidirlas ANTES de generar código.

| Tema | Propuesta | Por qué |
|---|---|---|
| Lenguaje/runtime | **Python 3.12 + FastAPI** (igual que E2) | Continuidad; FastAPI da OpenAPI para pruebas de contrato |
| Pruebas | **pytest** + **pytest-bdd** (reusa los `.feature`) + **pytest-cov** para cobertura | Reutiliza los 35 escenarios y mide el 80 % |
| Rendimiento | **k6** o **Locust** para P95/P99 (NFR-01..NFR-04) | El PDF exige cumplimiento de P95/P99 |
| Grader determinista | **ruff** (lint) + **mypy** (tipos) + la skill `arch-guard` (capas) + `pytest` + validación de OpenAPI | Reglas objetivas, sin modelo |
| Grader LLM-as-a-Judge | Script Python que llama a un LLM con **rúbrica 1–5 o Pass/Fail** y persiste el veredicto en `/evals/reports/` | Requisito explícito del E3 |
| Seguridad (SAST/deps) | **bandit** (SAST Python) + **pip-audit** (dependencias vulnerables/alucinadas) | Cubre 2 de los vectores STRIDE/OWASP |
| Pruebas de seguridad negativas | **pytest** contra la API (clientes maliciosos) + agente de IA que genera los casos | El E3 pide ≥15 y "usando agentes de IA" |
| Contenedores | **Docker Compose** (app + postgres+pgvector) | Requisito: un solo comando |
| CI | **GitHub Actions** que corre graders, cobertura y seguridad en cada PR | Hace visible el pipeline de evals |

> **Nota sobre "pruebas con agentes de IA" (sección 3 del enunciado):** las pruebas negativas de seguridad se deben *generar* con un agente de IA (ej. Kiro genera los 15+ casos a partir del modelo de amenazas), pero el resultado debe quedar como **pruebas automatizadas y reproducibles** en `/tests/security/`, no como una ejecución manual de un agente. Dejar en la bitácora el prompt que las generó.

---

## 3. División del trabajo para 4 personas

Integrantes (de `README.md`):

- Sebastián Morales Devia — sebastian.morales@segurosbolivar.com
- Laura Nataly Cetina Siqueira — lcetina@unal.edu.co
- Ricardo Santamaria — ricardosantamaria@outlook.com
- Juan David Gonzalez Munoz — judgonzalezmu@unal.edu.co

El E3 tiene cuatro bloques naturales (pruebas del sistema, evals/graders, seguridad, skills+revisión humana+DevOps). Se asigna uno a cada persona. La sección 1 del PDF pide decir **qué componente lideró cada integrante**, así que estos roles son la respuesta directa a esa sección.

| Rol | Responsable (propuesto) | Componente que **lidera** (para la sección 1 del PDF) | Secciones del PDF |
|---|---|---|---|
| **A · Pruebas del Sistema y Cobertura** | Sebastián | Motor determinista + suite unitaria/integración/BDD + reporte de **cobertura ≥80 %** + pruebas de rendimiento P95/P99 | Sección 3 (parte de pruebas) |
| **B · Evals, Golden Dataset y Graders** | Laura | **Golden Dataset** (≥20 tareas), **Grader determinista** y **Grader LLM-as-a-Judge**, tabla de resultados y calibración humano vs. juez | Sección 3 (parte de evals) |
| **C · Seguridad del Código Generado** | Ricardo | **Modelado de amenazas** (STRIDE/OWASP, ≥4 vectores), **≥15 pruebas negativas** antes/después, SAST + auditoría de dependencias, remediaciones | Sección 4 |
| **D · Skills nuevas, Revisión Humana y DevOps** | Juan David | **≥2 skills nuevas** de calidad/seguridad, **informe de revisión humana**, `docker-compose`, CI, README, tag `v1.0.0` y armado del PDF | Secciones 5, 6 y coordinación |

**Reglas de colaboración:**

- Nadie escribe código a mano. Todo sale de la IA y se registra prompt + corrección en `docs/specs/prompt-logbook.md`.
- Primero se congela el **contrato común**: estructura de `/evals` y `/tests`, formato del Golden Dataset (JSON/YAML) y la rúbrica del juez. Con eso cada rol trabaja en paralelo.
- El **informe de revisión humana** (`skills/revision-humana.md`) lo llenan TODOS durante el desarrollo, no al final: cada vez que la IA genere un defecto, prueba falsa o fallo de seguridad, se anota.
- PRs a `entregable-3` revisados en pares (quien escribe no aprueba su propio PR).

---

## 4. Plan por fases (con pasos explícitos)

### Fase 0 · Preparación (todos, día 1)

**Paso 0.1 — Crear la rama `entregable-3` desde `main`.** `main` ya tiene todo el E2 fusionado (está 2 merges por delante de `entregable-2`, que no tiene nada propio pendiente), así que es la base canónica y de mismo contenido.
```powershell
git checkout main
git pull
git checkout -b entregable-3
git push -u origin entregable-3
```
> Si prefieren partir de `entregable-2` da el mismo árbol de archivos, pero `main` es `origin/HEAD` y evita confusiones.

**Paso 0.2 — Añadir SOLO lo que falta a la estructura.** Lo marcado ✅ ya existe en el repo; crear lo marcado ➕:
```
asambleasegura/
  src/asambleasegura/
    domain/              # ✅ Conocimiento Normativo. ➕ promover motor determinista (decisión 1)
    application/         # ✅ puertos, DTOs, casos de uso de Conocimiento Normativo
    adapters/            # ✅ api, db, llm (Gemini+FakeLLM), rag (pgvector), fakes
  tests/
    unit/                # ✅ test_motor.py. ➕ ampliar casos borde
    bdd/                 # ✅ pytest-bdd sobre features/*.feature
    conocimiento_normativo/ # ✅ RAG, extracción, privacidad, gemini
    load/                # ✅ scripts k6 (NFR-01/02/04/06)
    test_api_contratos.py / test_api_integracion.py  # ✅
    security/            # ➕ ≥15 pruebas negativas (Rol C) — mover las ya existentes aquí
  evals/                 # ➕ TODO nuevo (Rol B)
    golden_dataset/      # ➕ ≥20 tareas de ingeniería con criterios
    graders/
      determinista/      # ➕ lint, tipos, arch, pytest, contratos
      llm_judge/         # ➕ rúbrica + script de juicio
    reports/             # ➕ salidas de ejecución de graders
  skills/
    ddd-impacto-bdd/ rtm-auditoria/        # ✅ E1
    auditoria-hexagonal/ validacion-rag/   # ✅ E2 (NO cuentan para E3)
    <skill-calidad-nueva>/                 # ➕ p. ej. edge-case-gen (Rol D)
    <skill-seguridad-nueva>/               # ➕ p. ej. sec-audit (Rol D)
    revision-humana.md                     # ✅ continuar llenando
  docker-compose.yml / Dockerfile / .env.example   # ✅
  .github/workflows/ci.yml                 # ✅ ➕ ampliar con cobertura, seguridad y graders
  README.md                                # ✅ ➕ actualizar para E3
```

> **Nota de reutilización:** las 2 skills de E2 (`auditoria-hexagonal`, `validacion-rag`) NO cuentan como las "≥2 nuevas" del E3. Pero `auditoria-hexagonal` sirve tal cual como parte del **grader determinista** (verificación de capas), y `validacion-rag` como insumo del grader de seguridad. Reusarlas ahí, sin contarlas como skills nuevas.

**Paso 0.3 — Congelar contratos comunes (reunión 1 h):**
- Formato del Golden Dataset: un archivo por tarea en `/evals/golden_dataset/` (JSON o YAML) con `id`, `tipo`, `descripcion`, `criterios_aceptacion`, `archivos_afectados`.
- Rúbrica del LLM-as-a-Judge: dimensiones y escala (ver Paso 3.3).
- Convención de `/tests` (carpetas de arriba) y umbral de cobertura (80 %) en `pyproject.toml`.

**Paso 0.4 — Completar dependencias de dev en `pyproject.toml`.** Ya están `pytest`, `pytest-bdd`, `httpx`. **Falta añadir** (generado con IA): `pytest-cov`, `ruff`, `mypy`, `bandit`, `pip-audit`. Fijar versiones para no caer en el riesgo de dependencias alucinadas. Correr `uv pip install -e ".[dev,db]"` deja el `.venv` al día (es un paso real que hubo que hacer para que la suite corriera).

---

### Fase 1 · Afinar la lógica de negocio y subir/consolidar la cobertura (Rol A)

> Ya hay 116 pruebas pasando y 81 % de cobertura. El E3 no parte de cero: el trabajo es **decidir qué hacer con el motor determinista** y **asegurar que el 80 % sea estable y defendible**.

**Paso 1.1 — Decidir el motor determinista (decisión 1 de la sección 0).** Hoy vive en `adapters/fakes/motor.py` (92 % cubierto). Dos opciones:
- **(a) Promoverlo a `domain/`** (recomendado si hay tiempo): mover la lógica de quórum, mayorías, convocatoria y acta a un módulo de dominio real, dejando el fake solo para pruebas. Respetar los invariantes de `02-dominio-ddd.md` y RF-01, RF-03..RF-08. La skill `auditoria-hexagonal` debe seguir pasando (dominio no importa adapters).
- **(b) Mantenerlo como fake** y declararlo limitación en la sección 6 del PDF. Menos trabajo, pero más débil frente al enunciado ("consolidar el prototipo funcional").

**Paso 1.2 — Ampliar pruebas unitarias del motor** (`tests/unit/test_motor.py` ya existe): añadir casos borde que hoy faltan (coeficientes exactos en el límite, empates, umbral 70 %, segunda convocatoria). Objetivo NFR-07 (coincidencia con casos de oro).

**Paso 1.3 — Cerrar los huecos de cobertura en 0 %** que amenazan el 80 %: `cli_conocimiento.py` (0 %), `db/models.py` (0 %, requiere Postgres), `rag/repositorios_pgvector.py` (0 %). Opciones: cubrir con pruebas de integración reales (Postgres en contenedor), o excluirlos del `--cov` justificándolo (son adaptadores de borde). Decidirlo y dejarlo fijo en `pyproject.toml`.

**Paso 1.4 — Habilitar las 7 pruebas que hoy se omiten:** integración con Postgres real (`test_api_integracion.py`, `test_postgres_pgvector.py`) y las de carga. En CI, levantar un servicio Postgres+pgvector para que estas corran de verdad.

**Paso 1.5 — Pruebas de contrato:** ya existen (`test_api_contratos.py`). Validar contra el OpenAPI de `docs/entrega2/openapi.json` y ampliar los endpoints de Conocimiento Normativo.

**Paso 1.6 — Rendimiento P95/P99 (NFR-01..NFR-04):** los scripts k6 ya están en `tests/load/` (`nfr01_motor.js`, `nfr02_auditoria.js`, `nfr04_throughput.js`, `nfr06_chaos_llm.js`). Ejecutarlos con la API arriba y **capturar las cifras P95/P99** para la tabla de la sección 3. Hoy no hay reporte guardado; hay que generarlo.

**Paso 1.7 — Reporte de cobertura formal:** `pytest --cov=src/asambleasegura --cov-report=term-missing --cov-report=html`. Hoy da **81 %**. Documentar el número, qué quedó sin cubrir y por qué, y fijar el umbral con `--cov-fail-under=80` en CI.

---

### Fase 2 · Golden Dataset y Graders (Rol B, para la Sección 3)

**Paso 2.1 — Golden Dataset de ≥20 tareas de ingeniería** en `/evals/golden_dataset/`. Deben ser tareas representativas sobre *este* sistema, con criterios de aceptación exactos. Mezcla sugerida:
- Agregar una regla de negocio (ej. mayoría calificada para una decisión nueva).
- Corregir un defecto sembrado (ej. hallazgo sin cita).
- Generar pruebas para un caso borde (ej. coeficientes 33,33 ×3).
- Refactorizar un módulo sin romper contratos.
- Añadir un endpoint y su prueba de contrato.

Cada tarea: `id`, `tipo`, `descripcion`, `criterios_aceptacion` (verificables), `archivos_afectados`, `comando_de_verificacion`.

**Paso 2.2 — Grader determinista** (`/evals/graders/determinista/`): un script que, para un artefacto generado por IA, ejecute en orden y reporte Pass/Fail de cada uno:
1. Compilación / import sin errores.
2. **Linter** (`ruff`) y **tipos** (`mypy`).
3. **Verificación de arquitectura por capas** (reusar/crear `arch-guard`: `domain/` no importa `adapters/`, el motor no llama al LLM).
4. **Pruebas unitarias** (`pytest`) y umbral de cobertura.
5. **Cumplimiento de contratos** (validación del OpenAPI / esquemas Pydantic).

El grader produce un JSON en `/evals/reports/` con el resultado por regla.

**Paso 2.3 — Grader LLM-as-a-Judge** (`/evals/graders/llm_judge/`): script que envía el código/pruebas generados a un LLM con una **rúbrica explícita** y persiste la nota. Rúbrica sugerida (escala 1–5 por dimensión, y un Pass/Fail global):

| Dimensión | Qué evalúa |
|---|---|
| Calidad del código | Claridad, nombres, estructura, ausencia de duplicación |
| Legibilidad | ¿Un humano lo entiende sin el prompt? |
| Cobertura real de casos borde | ¿Las pruebas prueban los límites o solo el camino feliz? |
| Detección de "pruebas engañosas" | Mocks triviales, aserciones vacías (`assert True`), tests que no fallan nunca |
| Seguridad básica | ¿Introduce patrones inseguros evidentes? |

**Paso 2.4 — Calibración humano vs. juez:** el equipo revisa a mano una muestra (ej. 10 artefactos), compara su nota con la del LLM-judge y reporta la concordancia (ej. % de acuerdo o diferencia media). Esto va en la tabla cuantitativa del PDF.

**Paso 2.5 — Tabla de resultados cuantitativos** (sección 3): tasa de aprobación de artefactos por el grader determinista, resultado del LLM-judge, cumplimiento P95/P99 (de la Fase 1) y calibración humano vs. juez.

---

### Fase 3 · Seguridad del código generado (Rol C, para la Sección 4)

**Paso 3.1 — Modelado de amenazas (STRIDE / OWASP Top 10):** documentar en `docs/specs/sdd/05-modelado-amenazas.md` **≥4 vectores críticos** aplicables a la arquitectura y al dominio colombiano. Candidatos fuertes:
1. **Inyección SQL** en los endpoints que reciben IDs/filtros (verificar que SQLAlchemy use parámetros, no concatenación).
2. **Control de acceso roto / IDOR**: ¿un usuario puede leer la auditoría de otra copropiedad cambiando el UUID?
3. **Exposición de datos sensibles / secretos**: claves del LLM o de la BD en código, logs o en `.env` versionado.
4. **Dependencias vulnerables o alucinadas por la IA**: paquetes inexistentes o con CVE introducidos en `pyproject.toml`.

Por cada vector: descripción, cómo aplica aquí, severidad, control propuesto.

> **Ya hay hallazgos reales que documentar.** El informe de revisión humana (`skills/revision-humana.md`) ya registra defectos de seguridad que la IA introdujo y que el equipo corrigió: **R-08** (path traversal: el endpoint de reglamento aceptaba cualquier ruta del sistema) y **R-02** (inyección de prompt al RAG: la cita se verificaba contra el texto original, no el saneado). Ambos encajan directo en vectores de amenaza y en la sección 5. No inventar ejemplos: partir de estos.

**Paso 3.2 — SAST y auditoría de dependencias:** correr `bandit` sobre `src/` y `pip-audit` sobre las dependencias (ninguno está configurado aún). Documentar hallazgos (p. ej. si la IA inventó un paquete, es un ejemplo perfecto para la sección 5).

**Paso 3.3 — ≥15 pruebas negativas / de penetración automatizadas** en `tests/security/`, **generadas con un agente de IA** a partir del modelo de amenazas. Cada prueba demuestra el comportamiento **antes y después** del control. **Empezar por formalizar las que ya existen** (path traversal fuera del corpus, inyección de prompt al RAG, anonimización/privacidad) y moverlas a `tests/security/`; luego completar hasta ≥15:
- Inyección SQL en parámetros de API (≥3 variantes).
- IDOR: acceder a la auditoría/reglas de otra copropiedad cambiando el UUID (≥3).
- Manipulación de parámetros: coeficientes negativos, umbrales >100 % (hay regla de ≤70 %), UUID malformados (≥3).
- Payloads maliciosos en texto libre del reglamento: inyección de prompt al RAG (ya cubierto, R-02), XSS almacenado (≥3).
- Path traversal / lectura fuera del corpus (ya cubierto, R-08) y endpoints sin autorización (≥3).

**Paso 3.4 — Remediaciones:** aplicar los controles (validación en el borde, autorización por copropiedad, parámetros ligados, secretos fuera del repo, fijar versiones de dependencias) y volver a correr las pruebas. Llenar la **tabla antes vs. después** de la sección 4.

---

### Fase 4 · Skills nuevas, revisión humana y DevOps (Rol D, para Secciones 5 y 6)

> **Ya hay 4 skills** (`ddd-impacto-bdd`, `rtm-auditoria`, `auditoria-hexagonal`, `validacion-rag`). El E3 pide **2 más**, nuevas, de calidad o seguridad. `auditoria-hexagonal` y `validacion-rag` se reusan dentro de los graders (Fase 2) pero NO cuentan como las nuevas.

**Paso 4.1 — Crear ≥2 skills NUEVAS** de calidad/seguridad (distintas a las de E1 y E2), cada una con `SKILL.md` + script determinista y evidencia de una ejecución real:
- **`edge-case-gen`** (calidad): dado un módulo del dominio, genera/propone pruebas de casos borde y marca las "pruebas engañosas" (aserciones vacías, mocks triviales, tests que nunca fallan).
- **`sec-audit`** (seguridad): escanea el código generado buscando secretos embebidos, concatenación SQL, path traversal (como R-08) y dependencias no fijadas o inexistentes; falla con código 1 si encuentra algo.

**Paso 4.2 — Continuar el informe de revisión humana** (`skills/revision-humana.md`, ya existe con R-01..R-18 y RH-01..RH-05): añadir una sección del E3 con, para cada caso real, qué generó la IA, qué defecto oculto / prueba falsa / vulnerabilidad introdujo, cómo lo detectó el equipo (grader, skill, revisión manual) y cómo se corrigió. Materia prima de las secciones 5 y 6. **Llenar durante todo el desarrollo.**

**Paso 4.3 — Docker (ya existe).** `docker-compose.yml`, `Dockerfile` y `.env.example` ya levantan `app` + `db` (postgres+pgvector) con `docker compose up --build`. Verificar que siga funcionando tras promover el motor a `domain/` (Fase 1) y que el flujo de ejemplo del README responda.

**Paso 4.4 — Ampliar el CI (`.github/workflows/ci.yml`, ya existe).** Hoy corre `pytest` + skills de E1, y aún apunta a ramas `entregable-2`/`main`. Cambios: (1) añadir la rama `entregable-3`; (2) agregar cobertura con `--cov-fail-under=80`; (3) agregar `bandit`, `pip-audit`, `ruff`, `mypy`; (4) agregar un servicio Postgres+pgvector para habilitar las pruebas de integración hoy omitidas; (5) correr las skills nuevas y los graders.

**Paso 4.5 — Actualizar el README para el E3** (hoy dice "Entregable 2" y apunta a la rama `entregable-2`). Debe reflejar: rama `entregable-3` y tag `v1.0.0`, cómo correr `pytest --cov`, `pytest tests/security`, y el pipeline de evals (`python evals/graders/...`). Quitar los pendientes ya resueltos del bloque "Estado".

---

### Fase 5 · Armado del PDF y entrega (Rol D coordina, todos aportan)

**Paso 5.1 — Redactar las 6 secciones** con el responsable de cada una. Límite **estricto de 25 páginas**.

**Paso 5.2 — Insertar las tablas cuantitativas** (cobertura, resultados de graders, calibración humano vs. juez, P95/P99, seguridad antes/después). Son el corazón de la nota.

**Paso 5.3 — Crear la rama `entregable-3` (desde `main`) y el tag `v1.0.0`** (la rama debió crearse ya en la Fase 0; aquí solo se etiqueta al cierre):
```powershell
git checkout main
git pull
git checkout -b entregable-3     # si aún no existe
git push -u origin entregable-3
# ...tras terminar el E3...
git tag -a v1.0.0 -m "Entregable 3: pruebas, evals y seguridad"
git push origin v1.0.0
```

**Paso 5.4 — Verificación final (checklist):**
- [ ] Rama `entregable-3` pública + tag `v1.0.0` publicado.
- [ ] `docker-compose up` (o script documentado) levanta el sistema desde cero con solo el README.
- [ ] Cobertura **≥80 %** sobre la lógica de negocio, con reporte en el repo y en el PDF.
- [ ] `/tests` con unitarias, integración, contrato y **≥15 de seguridad negativa**.
- [ ] `/evals` con Golden Dataset (**≥20 tareas**), los **2 graders** y sus reportes de ejecución.
- [ ] `/skills` con **≥2 skills nuevas** + `revision-humana.md`.
- [ ] Modelado de amenazas con **≥4 vectores** y tabla de seguridad antes/después.
- [ ] Tabla de calibración humano vs. juez presente.
- [ ] PDF `grupo-5-e3.pdf` con **6 secciones** y **≤25 páginas**, con enlace directo a `entregable-3` y `v1.0.0`.
- [ ] Bitácora demuestra 100 % de código generado por IA.

**Paso 5.5 — Entregar** por Google Classroom antes del **15 de diciembre de 2026, 23:59 COT** (un solo integrante sube el PDF + URL del repo).

---

## 5. Evidencia de "100 % código generado por IA" (crítico para la nota)

Igual que en E1/E2, hay que demostrarlo:
1. **Bitácora por prompt** en `docs/specs/prompt-logbook.md`: cada módulo/prueba/skill generada con su prompt, herramienta y corrección humana.
2. **Commits que citen el prompt o la sesión de IA.**
3. **Informe de revisión humana** (`skills/revision-humana.md`) con defectos y pruebas falsas reales de la IA y su corrección.
4. Las pruebas de seguridad negativas deben indicar en la bitácora el prompt del agente que las generó.

---

## 6. Riesgos y cómo mitigarlos

| Riesgo | Mitigación |
|---|---|
| El 81 % actual es frágil: cae si cambian qué entra en el `--cov` (hay archivos en 0 %) | Fijar en `pyproject.toml` qué paquetes cuentan y habilitar las pruebas de integración hoy omitidas |
| El motor determinista sigue siendo un *fake*, no dominio real | Decidir en Fase 0 si se promueve a `domain/`; si no, declararlo limitación en la sección 6 |
| "Pruebas engañosas" de la IA (asserts vacíos, mocks triviales) inflan la cobertura | El **LLM-judge** y la skill `edge-case-gen` las detectan; documentarlas en la sección 5 |
| Dependencias alucinadas por la IA | `pip-audit` + fijar versiones; es un hallazgo valioso para el PDF |
| Las pruebas de seguridad quedan como ejecución manual de un agente | Convertirlas en **pytest reproducibles** en `/tests/security/` |
| PDF supera 25 páginas (no se califica lo que pase) | Tablas y gráficos en vez de texto; detalle al repo y referenciar |
| Trabajo en paralelo que se pisa | Congelar en Fase 0 el formato del Golden Dataset, la rúbrica y la estructura de carpetas |
| LLM-judge no determinista encarece/inestabiliza el pipeline | Fijar `temperature=0`, cachear veredictos, versionar la rúbrica |
| Secretos del LLM/BD en el repo | `.env.example` sin secretos; `sec-audit` y `bandit` lo detectan en CI |

---

## 7. Resumen de quién hace qué (tabla rápida)

| Fase | Rol A (Pruebas+Cobertura) | Rol B (Evals+Graders) | Rol C (Seguridad) | Rol D (Skills+Revisión+DevOps) |
|---|---|---|---|---|
| 0 Preparación | Decisión del motor (fake vs. dominio) | Formato Golden Dataset + rúbrica | Lista de vectores de amenaza | Rama `entregable-3`, `/evals`, `/tests/security`, deps faltantes |
| 1 Lógica + pruebas | **Lidera** motor + cerrar huecos de cobertura + P95/P99 | — | — | Postgres en CI para integración |
| 2 Evals + graders | Provee pruebas a evaluar | **Lidera** Golden Dataset + 2 graders + calibración | — | Integra graders en CI |
| 3 Seguridad | — | — | **Lidera** amenazas + ≥15 pruebas + SAST + remediación | Integra seguridad en CI |
| 4 Skills+DevOps | — | Apoya grader determinista | Apoya skill `sec-audit` | **Lidera** 2 skills, revisión humana, compose, CI, README |
| 5 PDF + entrega | Sección 3 (pruebas) | Sección 3 (evals) | Sección 4 | **Coordina** 1, 2, 5, 6, tag `v1.0.0` |

---

Dudas o cambios de alcance: anótenlos en `docs/specs/hallazgos.md` y revísenlos en la reunión semanal. Las dos decisiones abiertas del E3 son: (1) promover o no el motor determinista a `domain/` real, y (2) qué paquetes cuentan para la cobertura del 80 %.
