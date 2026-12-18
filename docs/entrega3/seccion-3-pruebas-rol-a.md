# Sección 3 · Estrategia de Pruebas y Pipeline de Evals del Desarrollo (parte de pruebas, Rol A)

Grupo 5 · Borrador para integrar en `grupo-5-e3-borrador.md`. Todas las cifras salen de corridas reales guardadas en `docs/specs/evidencia/`. Lo que no se pudo medir aparece como **[PENDIENTE]**. La parte de Golden Dataset, graders y calibración humano vs. juez corresponde a Rol B y no está en este archivo.

## 3.1 Entorno de las corridas

| Elemento | Valor |
|---|---|
| Rama | `entregable-3` |
| Python | 3.12.16 en `.venv` (uv) |
| Proveedor LLM | `ASAMBLEA_LLM_PROVEEDOR=simulado` (sin Gemini real) |
| Base de datos | Sin PostgreSQL: se excluyen las pruebas `postgres` y `gemini` (5 deseleccionadas) |
| API para k6 | `uvicorn` local en `127.0.0.1:8000`. Docker no estaba disponible en el equipo (virtualización apagada en BIOS) |
| Carga | k6 v2.4.0 |

## 3.2 Pirámide de pruebas

Conteo con `pytest --collect-only -m "not postgres and not gemini"`:

| Nivel | Carpeta / archivos | Pruebas |
|---|---|---|
| Unitarias del motor determinista y del store | `tests/unit/` (`test_dominio_auditoria.py` 43, `test_motor.py` 7, `test_fake_auditoria_concurrencia.py` 2) | 52 |
| Unitarias y de componente del conocimiento normativo (RAG, extracción, privacidad) | `tests/conocimiento_normativo/` | 74 |
| Contrato e integración de la API | `tests/test_api_*.py` | 10 |
| Seguridad (Rol C, vectores V1–V9) | `tests/security/` | 67 |
| Aceptación BDD (Gherkin de `docs/specs/features/`) | `tests/bdd/` (acta 8, convocatoria 5, copropiedad/reglamento 5, quórum/mayorías 9, NFR 1) | 28 |
| **Total** | | **231** |
| Carga y caos | `tests/load/` (k6) | 5 scripts |

Resultado sobre la rama integrada con la seguridad de Rol C: **229 passed, 2 skipped, 5 deselected** (`rol-a-pytest-cobertura-total.txt`). Los escenarios BDD de acta, mayorías y convocatoria pasan sin cambios.

## 3.3 Cobertura

| Alcance | Statements | Sin cubrir | Cobertura | Umbral | Evidencia |
|---|---|---|---|---|---|
| Paquete completo `src/asambleasegura` | 2.579 | 382 | **84,10 %** | 80 % | `rol-a-pytest-cobertura-total.txt` |
| Lógica de negocio (`domain` + `application`) | 967 | 29 | **96,46 %** | 80 % | `rol-a-pytest-cobertura-nucleo.txt` |
| Motor determinista (`domain/auditoria/*`) | 168 | 0 | **100 %** (líneas y ramas) | 80 % | `rol-a-pytest-cobertura-nucleo.txt` |

Lo que baja la cifra del paquete completo son los adaptadores que solo se ejercitan con PostgreSQL: `adapters/db/models.py` queda en 0 % y `rag/repositorios_pgvector.py` en 38 % en esta corrida, porque sus pruebas están marcadas `postgres`.

**Lección: la cobertura no basta.** Antes de mover el motor al dominio, el módulo fake tenía 92 % de cobertura y aun así tenía dos defectos de negocio: ignoraba el umbral propio del reglamento en decisiones ordinarias (RH-S1) y no reportaba un acta sin firmas (RH-S2). Los encontramos ejecutando casos límite, no mirando el porcentaje. Por eso cada corrección lleva una prueba de regresión que falla sin el arreglo.

## 3.4 Rendimiento con k6 (P95/P99 contra los NFR)

La medición se hizo en dos rondas. La primera usó los scripts tal como estaban y mostró que no medían los NFR (3.4.1). Con esos hallazgos se reescribieron los scripts y se volvió a medir con la carga y la duración de `requisitos.md` (3.4.2). Esa segunda ronda destapó un defecto de concurrencia en el store en memoria (3.4.3).

### 3.4.1 Primera corrida (scripts originales)

| Script | Endpoint medido | Carga del script | P95 | P99 | Fallos HTTP | Umbral del script | Resultado del script | NFR que debería medir | ¿Sirve como evidencia del NFR? |
|---|---|---|---|---|---|---|---|---|---|
| `nfr01_motor.js` | `GET /health` | 20 RPS × 30 s (600 req) | 1,85 ms | 2,07 ms | 0,00 % | P95 < 300, P99 < 800, fallos < 1 % | ✓ Pasa | NFR-01: P95 ≤ 300 ms, P99 ≤ 800 ms a 50 RPS | **No**: mide `/health`, no el motor, y a 20 RPS |
| `nfr02_auditoria.js` | `POST /asambleas/{id}/auditoria` | 10 RPS × 30 s (303 req) | 2,11 ms | 2,38 ms | **99,00 %** (300 de 303) | P95 < 1500, P99 < 3000, fallos < 5 % | ✗ **Falla** (fallos) | NFR-02: P95 ≤ 1.500 ms, P99 ≤ 3.000 ms a 20 RPS | **No**: solo 1 auditoría real (201); las otras 300 son 409 por repetir la misma asamblea. Además va a 10 RPS |
| `nfr03_rag.js` | `POST /consultas` | 5 RPS × 30 s (151 req) | 6,99 ms | 7,87 ms | 0,00 % | P95 < 8000, P99 < 15000, fallos < 5 % | ✓ Pasa | NFR-03: P95 ≤ 8 s, P99 ≤ 15 s a 5 RPS | **No**: LLM simulado; el tiempo real depende de Gemini |
| `nfr04_throughput.js` | `GET /health` | 50 RPS × 45 s (2.251 req, 50,02 req/s) | 1,91 ms | 2,12 ms | 0,00 % | ≥ 45 req/s, P95 < 800, fallos < 1 % | ✓ Pasa | NFR-04: ≥ 50 RPS sostenidos 30 min | **No**: 45 s en vez de 30 min y sobre `/health` |
| `nfr06_chaos_llm.js` | `GET /health` + `POST /consultas` con LLM caído | 5 VU × 20 s (962 req) | 6,29 ms | 7,94 ms | 0,00 % | checks > 95 % | ✗ **Falla**: checks 50,00 % ("consulta degradada" 0 de 480) | NFR-06: degradación ≤ 2 s | **No**: la pregunta del script no tiene fundamento y el sistema se abstiene sin llamar al LLM |

Evidencia: `docs/specs/evidencia/k6-<script>.txt` (salida de consola) y `.json` (resumen exportado).

### Diagnóstico de los dos fallos

- **nfr02.** En el log de la API la auditoría respondió 1 vez 201 y 300 veces 409. El `check` del script acepta 201 o 409 (pasó al 100 %), pero `http_req_failed` cuenta todo 4xx como fallo. El P95 de 2,11 ms mide sobre todo el rechazo por duplicado, no el motor. El defecto está en el diseño del script, no en la API (RH-S5).
- **nfr06.** Durante la corrida no hubo ninguna línea `consulta_rag` ni llamada al LLM en el log: la pregunta "prueba degradacion" no recupera fragmentos y `ConsultarNormativa` se abstiene antes de generar (comportamiento correcto según RF-09). En una prueba manual con el caos activo, la pregunta de nfr03 devolvió `degradada: true` con cita al art. 39 de la Ley 675. El sistema degrada; el script no lo provoca (RH-S6).

### 3.4.2 Corrida con los scripts corregidos

Cambios en `tests/load/` (RH-S4 a RH-S6):

- El motor solo se ejecuta por HTTP en `POST /asambleas/{id}/auditoria`, así que nfr01, nfr02 y nfr04 crean una asamblea en cada iteración y la auditan una sola vez. Los umbrales se aplican solo a la auditoría (tag `op:auditoria`); crear la asamblea es carga adicional.
- nfr01 usa una asamblea mínima (una votación) a 50 iteraciones/s × 10 min. nfr02 usa una asamblea completa (5 decisiones, 2 de mayoría calificada, acta) a 20 iteraciones/s × 10 min, y exige 5 veredictos con cita.
- nfr04 hace crear + auditar a 26 iteraciones/s (≈ 52 RPS deterministas) durante 30 min, y compara el P95 de la auditoría en los primeros y los últimos 5 min.
- nfr06 activa el caos del LLM, usa una pregunta con fundamento, exige `degradada=true` y ≤ 2 s en el 100 % de las consultas, y como parte determinista crea y audita una asamblea.
- La API se reinicia antes de cada script, porque el modo con fakes guarda todo en memoria.
- La corrida se hace sobre la rama integrada con la seguridad de Rol C. Los scripts envían `X-Copropiedad-Id` al crear y auditar (V2/IDOR) y `X-Ops-Token` al activar el caos (V8); el orquestador genera un token efímero para cada corrida.

<!-- K6-RESULTADOS:INICIO -->
_Pendiente: la corrida final está en curso._
<!-- K6-RESULTADOS:FIN -->

### 3.4.3 Defecto encontrado por la prueba de carga (RH-S7)

En la primera corrida de nfr01 corregido (antes del arreglo), 15 de 30.000 auditorías no devolvieron 201 y el P95 subió de 1,90 ms en una prueba de humo de 20 s a 12,23 ms en 10 min (`k6-nfr01_motor-corregido-antes-fix-store.txt`). La causa estaba en `FakeEjecutarAuditoria`, el que usa la API en este entregable: en cada petición recorría todas las auditorías guardadas para detectar duplicados, sin candado, mientras otros hilos del pool de FastAPI insertaban auditorías nuevas.

La prueba de regresión `tests/unit/test_fake_auditoria_concurrencia.py` lo reproduce sin la API (`rol-a-concurrencia-antes.txt`):

- 2.043 de 3.000 auditorías concurrentes fallaron con `RuntimeError: dictionary changed size during iteration`.
- 8 hilos que auditaron la misma asamblea a la vez emitieron **8** auditorías; debía emitirse una sola y las demás recibir 409.

El arreglo agrega al store un índice asamblea → auditoría y un candado, de modo que el chequeo y la reserva son atómicos y de costo constante, y deja el cálculo del motor fuera del candado. Con el arreglo las dos pruebas pasan (`rol-a-concurrencia-despues.txt`). La tabla de 3.4.2 compara nfr01 antes y después.

### Pendiente de medición

- nfr03 con Gemini real, cuando haya clave del equipo.

## 3.5 Calidad estática y auditorías

| Herramienta | Resultado | Evidencia |
|---|---|---|
| `audit_hexagonal.py` | 63 archivos, 0 violaciones, 0 advertencias | `rol-a-auditorias.txt` |
| `audit_rtm.py --check` | 19 requisitos, 35 escenarios, cobertura 19/19, sin inconsistencias | `rol-a-auditorias.txt` |
| `ruff check .` | 380 avisos en todo el repo integrado (255 E501, 37 I001, 33 UP037, 18 B008, otros 37). Los archivos del motor y del store quedan sin avisos | `rol-a-ruff.txt` |
| `mypy src` | 11 errores en 3 archivos de `adapters/` (`composicion_conocimiento.py`, `api/conocimiento_bridge.py`, `api/routers/copropiedades.py`); 0 en `domain` y `application` | `rol-a-mypy.txt` |

Los avisos de ruff y mypy son deuda previa de otras capas; el CI los marca como `continue-on-error`. Se corrigieron solo los del motor (orden de imports en `adapters/fakes/motor.py` y dos líneas largas en `domain/auditoria/convocatoria_acta.py`). Los archivos nuevos o tocados en este rol (`adapters/fakes/store.py`, `tests/unit/test_fake_auditoria_concurrencia.py`, `tests/conftest.py`) quedan sin avisos; `adapters/fakes/use_cases.py` conserva sus 2 avisos previos (F401 y UP017), que ya estaban en el commit anterior.

Versiones de calidad fijadas en `pyproject.toml` (`httpx==0.29.0`, `pytest==9.2.0`, `pytest-bdd==9.0.1`; el resto ya estaba fijo). Las dependencias de ejecución siguen con `>=`; se deja anotado para que el grupo decida si las fija.

## 3.6 Pendientes

- **Limitación de 3.4.2:** en este entregable la auditoría de la API usa el store en memoria (`adapters/fakes`), no PostgreSQL. Las latencias de NFR-01, NFR-02 y NFR-04 son del motor y la API sin base de datos; falta repetirlas con `docker compose` cuando el motor persista en PostgreSQL.
- **[PENDIENTE]** NFR-03 con Gemini real.
- **[PENDIENTE]** NFR-05 (disponibilidad ≥ 99,5 %): no hay script ni medición.
- **[PENDIENTE]** RTO ≤ 30 min y RPO ≤ 5 min de NFR-06 (base de datos): no se midieron; 3.4.2 cubre solo la degradación del LLM.
- **[PENDIENTE]** Corrida con PostgreSQL + pgvector (`docker compose`) para cubrir los adaptadores de base de datos.
- **[PENDIENTE]** NFR-07 (golden cases) y NFR-08: Rol B / Rol C.
