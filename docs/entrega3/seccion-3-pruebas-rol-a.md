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
| Unitarias del motor determinista | `tests/unit/` (`test_dominio_auditoria.py` 43, `test_motor.py` 7) | 50 |
| Unitarias y de componente del conocimiento normativo (RAG, extracción, privacidad) | `tests/conocimiento_normativo/` | 74 |
| Contrato e integración de la API | `tests/test_api_*.py` | 10 |
| Aceptación BDD (Gherkin de `docs/specs/features/`) | `tests/bdd/` (acta 8, convocatoria 5, copropiedad/reglamento 5, quórum/mayorías 9, NFR 1) | 28 |
| **Total** | | **162** |
| Carga y caos | `tests/load/` (k6) | 5 scripts |

`tests/security/` todavía no tiene pruebas (solo `README.md` y `.gitkeep`); le corresponde a Rol C.

Resultado: **160 passed, 2 skipped, 5 deselected** (`rol-a-pytest-cobertura-total.txt`). Los escenarios BDD de acta, mayorías y convocatoria pasan sin cambios.

## 3.3 Cobertura

| Alcance | Statements | Sin cubrir | Cobertura | Umbral | Evidencia |
|---|---|---|---|---|---|
| Paquete completo `src/asambleasegura` | 2.472 | 429 | **81,50 %** | 80 % | `rol-a-pytest-cobertura-total.txt` |
| Lógica de negocio (`domain` + `application`) | 965 | 29 | **96,46 %** | 80 % | `rol-a-pytest-cobertura-nucleo.txt` |
| Motor determinista (`domain/auditoria/*`) | 168 | 0 | **100 %** (líneas y ramas) | 80 % | `rol-a-pytest-cobertura-nucleo.txt` |

Lo que baja la cifra del paquete completo son los adaptadores que solo se ejercitan con PostgreSQL: `adapters/db/models.py` y `rag/repositorios_pgvector.py` quedan en 0 % en esta corrida porque sus pruebas están marcadas `postgres`.

**Lección: la cobertura no basta.** Antes de mover el motor al dominio, el módulo fake tenía 92 % de cobertura y aun así tenía dos defectos de negocio: ignoraba el umbral propio del reglamento en decisiones ordinarias (RH-S1) y no reportaba un acta sin firmas (RH-S2). Los encontramos ejecutando casos límite, no mirando el porcentaje. Por eso cada corrección lleva una prueba de regresión que falla sin el arreglo.

## 3.4 Rendimiento con k6 (P95/P99 contra los NFR)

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

### Correcciones propuestas (sin aplicar, pendientes de decisión del grupo)

1. nfr01 y nfr02: medir `POST /asambleas/{id}/auditoria` a 50 y 20 RPS, creando una asamblea por iteración para que cada petición ejecute el motor.
2. nfr04: un escenario de 30 min sobre un endpoint de negocio, para correr fuera de CI.
3. nfr06: usar una pregunta con fundamento en el corpus y medir el tiempo de la respuesta degradada contra los 2 s.
4. nfr03: repetir con Gemini real cuando haya clave del equipo.

## 3.5 Calidad estática y auditorías

| Herramienta | Resultado | Evidencia |
|---|---|---|
| `audit_hexagonal.py` | 62 archivos, 0 violaciones, 0 advertencias | `rol-a-auditorias.txt` |
| `audit_rtm.py --check` | 19 requisitos, 35 escenarios, cobertura 19/19, sin inconsistencias | `rol-a-auditorias.txt` |
| `ruff check .` | 326 avisos en todo el repo (219 E501, 34 I001, 32 UP037, otros 41). Los archivos del motor quedan sin avisos | `rol-a-ruff.txt` |
| `mypy src` | 10 errores en 3 archivos de `adapters/` (`composicion_conocimiento.py`, `api/conocimiento_bridge.py`, `api/routers/copropiedades.py`); 0 en `domain` y `application` | `rol-a-mypy.txt` |

Los avisos de ruff y mypy son deuda previa de otras capas; el CI los marca como `continue-on-error`. Se corrigieron solo los del motor (orden de imports en `adapters/fakes/motor.py` y dos líneas largas en `domain/auditoria/convocatoria_acta.py`).

Versiones de calidad fijadas en `pyproject.toml` (`httpx==0.29.0`, `pytest==9.2.0`, `pytest-bdd==9.0.1`; el resto ya estaba fijo). Las dependencias de ejecución siguen con `>=`; se deja anotado para que el grupo decida si las fija.

## 3.6 Pendientes

- **[PENDIENTE]** NFR-01, NFR-02 y NFR-04 medidos con el endpoint, la carga y la duración del NFR (ver 3.4).
- **[PENDIENTE]** NFR-03 con Gemini real.
- **[PENDIENTE]** NFR-05 (disponibilidad ≥ 99,5 %): no hay script ni medición.
- **[PENDIENTE]** NFR-06 con el script corregido.
- **[PENDIENTE]** Corrida con PostgreSQL + pgvector (`docker compose`) para cubrir los adaptadores de base de datos.
- **[PENDIENTE]** NFR-07 (golden cases) y NFR-08: Rol B / Rol C.
