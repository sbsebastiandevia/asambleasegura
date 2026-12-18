# Informe de revisión humana · Conocimiento Normativo, IA y skills

**Responsable:** Ricardo Santamaría · **Asistente de IA:** Claude Code (Anthropic), sesión del 8 de diciembre de 2026 (hora Colombia) · **Rama local:** `rol-c/conocimiento-normativo`

Este informe distingue tres cosas que **no deben mezclarse**:

- **[IA]**: error cometido por la IA y detectado y corregido por la propia IA (autorrevisión, una prueba o una skill). Que la IA se corrija sola no equivale a una revisión humana.
- **[HUMANO]**: revisión o decisión real de Ricardo sobre el código.
- **[PENDIENTE]**: decisiones que la IA tomó de forma provisional y que Ricardo (o el integrante dueño del tema) todavía debe validar. **Hasta que se marquen como revisadas, no hay revisión humana del código de este rol.**

## 1. Errores e inventos de la IA y su corrección

| # | Qué generó la IA | Error | Cómo se detectó | Corrección | Evidencia |
|---|---|---|---|---|---|
| R-01 | Patrón de nombres de `application/privacidad.py` | Con `re.IGNORECASE`, frases legales como "propietario que emite" se tomaban como nombre de persona; eso habría bloqueado las consultas sobre la ley | [IA] autorrevisión antes de ejecutar | El tratamiento ("señora", "propietario"...) ignora mayúsculas, pero el nombre exige mayúscula inicial | `test_no_marca_el_texto_legal_como_dato_personal` |
| R-02 | Verificación de citas del RAG y de la extracción | La cita se comparaba con el texto **original**, así que la oración maliciosa del art. 55 servía como "respaldo" de una respuesta del 10 % | [IA] al escribir la prueba de inyección | La cita se verifica contra el texto **saneado** | `test_respuesta_obediente_a_inyeccion_se_rechaza_aunque_la_instruccion_llegue`; mutación M3 |
| R-03 | Modo degradado de la consulta | Usaba la "primera oración" del artículo, que era el encabezado ("ARTÍCULO 55"): era muy corta para ser una cita válida y podía ser la oración inyectada | [IA] autorrevisión | Se elige la primera oración de 40 caracteres o más que no tenga forma de instrucción | `test_fallo_del_proveedor_degrada_en_menos_de_2_segundos` |
| R-04 | Delimitador aleatorio de fuentes (`token_hex`) | **Defecto real e intermitente:** el delimitador hexadecimal a veces contenía 7 o más dígitos seguidos, la guardia de privacidad lo tomaba por una cédula y bloqueaba la consulta (8 de 100 ejecuciones) | [IA] skill `validacion-rag`, V4 | Delimitador solo con letras y prueba de regresión, que falla con el código anterior | `docs/specs/evidencia/rol-c-skill-validacion-rag.txt` |
| R-05 | Detector independiente de la skill `validacion-rag` | Falso positivo: tomaba la fecha de un identificador interno (`…2026-12-08#art-39`) como dato personal | [IA] primera ejecución de la skill | Patrones de documento y celular con límites de palabra | ídem |
| R-06 | `audit_hexagonal.py` | Reportaba dos veces cada import `from x import y` (8 errores para 5 violaciones) | [IA] ejecución sobre el ejemplo plantado | Deduplicación por archivo, línea y regla | `docs/specs/evidencia/rol-c-skill-auditoria-hexagonal.txt` |
| R-07 | `audit_hexagonal.py`, después del renombre a `adapters/` | **Falso "OK" silencioso:** la carpeta `adapters/` no se reconocía como capa, así que la aplicación podía importar adaptadores sin que se detectara | [IA] al revisar el conteo de archivos tras el renombre | Alias de capas, contador "en capas" y violación de ejemplo dominio → `adapters/llm` | ídem (violación plantada en una copia del código real: detectada) |
| R-08 | Endpoint `POST /reglamentos/extracciones` (hoy `POST /copropiedades/{id}/reglamento`) | Aceptaba cualquier ruta del sistema de archivos (lectura arbitraria, *path traversal*) | [IA] autorrevisión de seguridad | Solo se aceptan archivos dentro de `ASAMBLEA_CORPUS_DIR` | `test_no_permite_leer_archivos_fuera_del_corpus` |
| R-09 | `cli.py` (hoy `adapters/cli_conocimiento.py`) | Expresión sin sentido (`"simulado" in ""`) para rotular la salida como simulada | [IA] autorrevisión | Rótulo derivado del nombre del modelo | `docs/specs/evidencia/rol-c-demo-cli-simulada.txt` |
| R-10 | Pruebas | La primera ejecución falló al recolectarlas (imports relativos sin `__init__.py`) | [IA] primera ejecución de `pytest` | Paquetes de prueba | — |
| R-11 | Estructura de carpetas | La IA usó `infrastructure/` sin conocer la guía del equipo, que pide `adapters/llm` y `adapters/rag` | [IA] al revisar la guía de reparto del equipo | Renombre a `adapters/` y nueva ejecución de todas las pruebas y skills | commit de la rama |
| R-12 | Estructura de carpetas (segunda auditoría contra la guía) | El código estaba organizado por contexto (`conocimiento_normativo/{domain,application,adapters}`), pero la guía pide capas en la raíz (`domain/`, `ports/`, `application/`, `adapters/llm`, `adapters/rag`) y nombra `LLMProvider` y `FakeLLM`; además, la ruta del esquema SQL quedó apuntando a una carpeta inexistente tras mover los archivos, y al renumerar dudas en `hallazgos.md` se cambiaron por error dos ID que ya existían | [IA] auditoría contra la guía, la RTM y los `.feature`; el error de ID se vio al revisar el `git diff` | Reestructuración por capas, renombres, rutas de la API alineadas con la guía (`POST /copropiedades/{id}/reglamento`, `POST /reglas/{id}/confirmar`, `POST /consultas`), ruta SQL corregida (la prueba contra PostgreSQL real lo confirmó) y ID restaurados | `docs/specs/evidencia/rol-c-*.txt` |
| R-13 | Extracción de reglas (RF-02) | **Repetir la extracción borraba la revisión humana:** una regla confirmada volvía a «pendiente» y desaparecía del conjunto que recibe el motor (en memoria y en PostgreSQL) | Revisión del PR #1 | La extracción conserva los estados confirmada y rechazada, y la base de datos rechaza sobrescribirlos | `test_repetir_la_extraccion_no_borra_una_confirmacion`, `test_repetir_la_extraccion_no_revive_una_regla_rechazada`, `test_postgres_conserva_la_revision_al_reextraer_y_no_reescribe_versiones` |
| R-14 | Identidad de documentos (RF-02, RF-10) | Dos copropiedades con un archivo del mismo nombre y versión compartían identidad, y una versión ya publicada podía reescribirse | Revisión del PR #1 | Identidad con la copropiedad y versiones inmutables (otro texto con la misma versión se rechaza) | `test_dos_copropiedades_con_el_mismo_archivo_no_se_mezclan`, `test_una_version_publicada_no_se_puede_reescribir` |
| R-15 | Confirmación de reglas (RF-02, RF-05) | Una regla del 80 % podía confirmarse y llegar al motor, aunque el art. 45 de la Ley 675 la tiene por no escrita | Revisión del PR #1 | No se confirma por encima del 70 % (se confirma con 70 % o se rechaza) y el conjunto aplicable excluye cualquier regla así | `test_umbral_superior_al_70_no_se_puede_confirmar_tal_cual`, `test_regla_confirmada_por_encima_del_70_no_llega_al_motor` |
| R-16 | Consultas RAG (RF-09) | La demo respondía 20 días (reglamento) y omitía los 15 días del art. 39 que pide el escenario; además, una cita literal sin relación con la conclusión se aceptaba | Revisión del PR #1 | La ley y el reglamento se recuperan por separado y se citan ambos; la respuesta debe apoyarse en el contenido de sus citas | `test_demo_heuristica_responde_15_dias_con_el_art_39_y_aparte_el_reglamento`, `test_cita_literal_sin_relacion_con_la_conclusion_se_rechaza` |
| R-17 | Degradación (NFR-06) | La prueba de la primera llamada lenta usaba 1 s de timeout y no la configuración entregada (7 s) | Revisión del PR #1 | Pruebas con la configuración entregada: proveedor caído < 2 s; primera llamada colgada = 7 s (limitación A-06); con el circuito abierto < 2 s | `test_config_entregada_*` |
| R-18 | Carga de versiones y recuperación (RF-02, RF-09) | Dos cargas simultáneas de la misma versión podían mezclar textos; y el filtro por fuente se aplicaba después del top-k, por lo que la ley podía tapar al reglamento | Segunda revisión del PR #1 | Registro atómico de la versión (candado por documento y versión) y filtro de fuente en el repositorio antes del límite | `test_postgres_dos_cargas_simultaneas_de_la_misma_version_no_se_mezclan`, `test_el_filtro_de_fuente_se_aplica_antes_del_limite` |

**Comprobación de que las pruebas no son engañosas:** se desactivó, una por una, cada garantía (siete mutaciones) y la suite falló en todos los casos (`docs/specs/evidencia/rol-c-mutaciones-pruebas.txt`). No se modificó ninguna prueba para que pasara.

## 2. Decisiones pendientes de revisión humana

Cada decisión se marca como revisada cuando el responsable registra su decisión.

- [x] **P-01 · Extracto de la Ley 675** (`corpus/ley_675_2001_extracto.md`): la IA lo copió del sitio oficial de la Secretaría del Senado. El texto legal requiere cotejo humano contra la fuente antes de aceptarse. **Decisión [HUMANO]:** cotejado el art. 39 contra el sitio oficial de la Secretaría del Senado; el texto coincide literalmente, incluida la antelación de quince (15) días calendario. Los demás artículos del extracto siguen pendientes de cotejo.
- [x] **P-02 · Interpretación de NFR-06:** degradar en 2 s o menos se cumple cuando el proveedor falla rápido (error) o cuando el circuito está abierto. Una primera llamada que se cuelga espera hasta el timeout (7 s por defecto, para respetar NFR-03). ¿Se acepta esta lectura o se baja el timeout a 1,5 s a costa de más degradaciones? (registrada como A-06 en `docs/specs/hallazgos.md`) **Decisión [HUMANO]:** se mantiene el timeout de 7 s (opción A). La diferencia con NFR-06 se documenta como limitación en la sección 6 y en A-06.
- [ ] **P-03 · Umbral de similitud 0,18 y k = 4:** la IA los calibró con muy pocas preguntas. Falta un conjunto de evaluación.
- [ ] **P-04 · Embeddings locales por hashing** en lugar de un modelo de embeddings (Gemini u otro): son reproducibles y no envían datos, pero su calidad semántica es baja.
- [ ] **P-05 · Proveedor LLM (ADR-1):** el adaptador de Gemini está escrito, pero **nunca se ejecutó contra el servicio real**. La decisión la toma el equipo con Sebastián.
- [ ] **P-06 · Ubicación de carpetas:** el código ya sigue la estructura por capas de la guía (`domain/`, `ports/`, `application/`, `adapters/llm`, `adapters/rag`), con la subcarpeta `conocimiento_normativo` (R-12). Falta que Sebastián confirme que la subcarpeta le sirve antes del merge.
- [ ] **P-07 · Esquema SQL provisional** (`adapters/rag/sql/001_conocimiento_normativo.sql`): debe integrarlo o reemplazarlo Laura.
- [ ] **P-08 · Contrato `ReglaAplicable` v1** (`application/lenguaje_publicado.py`): debe validarlo Sebastián para el motor determinista.
- [x] **P-09 · Limitación de privacidad:** un nombre sin tratamiento ("Carlos Andrés Mejía pregunta…") y que no esté en la lista de Copropiedad **no se detecta** (prueba `test_limitacion_conocida_…`). ¿Se acepta para el prototipo o se bloquea todo nombre propio? (A-07) **Decisión [HUMANO]:** se acepta para el prototipo y se documenta como limitación conocida (A-07).
- [ ] **P-10 · Respuesta incompleta del RAG:** a la pregunta por la antelación de la convocatoria, la demo respondió con el reglamento (20 días) y no con la ley (15 días). La respuesta está fundamentada, pero es parcial. ¿Debe el RAG mostrar siempre la ley y el reglamento cuando ambos aplican? (A-08)
- [ ] **P-11 · Reglamento ficticio** (`corpus/reglamento_ficticio_…`): validar que sirve como dato de prueba.
- [ ] **P-12 · Revisión del diff completo** de la rama antes de hacer push y abrir el PR (regla del equipo: quien escribe el PR no lo aprueba).

## 3. Revisiones humanas efectivamente realizadas

| Fecha (COT) | Quién | Qué revisó o decidió |
|---|---|---|
| 2026-12-08 21:19 | Ricardo Santamaría | **P-01 · Cotejo de la fuente legal.** Se comparó el art. 39 de `corpus/ley_675_2001_extracto.md` con el texto publicado por la Secretaría del Senado. Resultado: coincide literalmente; se confirma la antelación de 15 días calendario que usan el escenario de RF-09 y sus pruebas. |
| 2026-12-08 21:19 | Ricardo Santamaría | **P-02 · Timeout del adaptador LLM.** Se evaluó el conflicto entre NFR-06 (degradación en ≤ 2 s) y NFR-03 (P95 ≤ 8 s). Decisión: mantener 7 s; con el proveedor caído o el circuito abierto la degradación ya ocurre en menos de 2 s. La primera llamada colgada queda como limitación documentada. |
| 2026-12-08 21:19 | Ricardo Santamaría | **P-09 · Alcance de la anonimización.** Se aceptó para el prototipo que un nombre propio sin tratamiento y fuera de la lista de propietarios no se detecte, frente a la alternativa de bloquear todo nombre propio (que rechazaría consultas válidas). Queda como limitación conocida. |

*Las demás decisiones de la sección 2 siguen pendientes.*

---

## 4. Aportes de Calidad + DevOps + Integración (Juan David Gonzalez Munoz)

Registro de errores de IA detectados al cablear Docker, composition root, BDD y k6.

| # | Módulo / archivo | Qué generó la IA | Error / invento | Cómo se detectó | Corrección humana |
|---|---|---|---|---|---|
| RH-01 | `adapters/fakes/motor.py` | Motor determinista mínimo (quórum, mayorías, acta) | Primera versión de `fecha_limite_impugnacion` truncaba el día a 28 → `2027-06-28` en lugar de `2027-06-30` | Escenario BDD RF-08 (`acta_impugnacion.feature`) | Se reescribió el cálculo para conservar el día del mes destino |
| RH-02 | `adapters/api/dependencies.py` | Composition root con fakes | Borrador inicial dejaba `NotImplementedError` y `docker compose up` no servía endpoints de negocio | Prueba manual `/copropiedades` | Se cablearon fakes por defecto con `USE_FAKE_USE_CASES=true` |
| RH-03 | `tests/bdd/test_nfr_skip.py` | Intento de cargar `nfr.feature` con pytest-bdd | Sin step defs, la suite fallaba al recolectar | `pytest` collection | NFR se documentan/miden con k6; el test solo verifica que el feature exista y se omite |
| RH-04 | `docker-compose.yml` | Servicio app + db pgvector | Sugerencia de secretos hardcodeados en README | Revisión de seguridad | Secretos solo en `.env` (gitignored); repo lleva `.env.example` sin claves reales |
| RH-05 | BDD pasos compartidos | Step `el hallazgo cita "..."` duplicado entre features | Riesgo de colisión de step defs entre módulos BDD | Lectura de pytest-bdd docs + ejecución | Cada feature file tiene su propio módulo de steps; se evitaron `conftest` globales de steps |
| RH-06 | `adapters/api/dependencies.py` + `conocimiento_bridge.py` | Composition root aún devolvía fakes en RF-02/RF-09 tras aterrizar el módulo de conocimiento | Desalineación: `USE_FAKE_USE_CASES` dejaba `NotImplementedError` fuera de fakes y el router de referencia no estaba montado | Diff vs `composicion_conocimiento` + checklist de integración | Bridge Protocol↔Contexto; getters RF-02/09 al conocimiento; fakes solo en motor; `ASAMBLEA_DATABASE_URL` separado de `DATABASE_URL` SQLAlchemy |
| RH-S1 | `adapters/fakes/motor.py` → `domain/auditoria/quorum_mayorias.py` | Verificación de mayoría ordinaria con regla propia del reglamento | Con umbral propio de 60 % y 55 % a favor devolvía `aprobada=True`: la rama ordinaria ignoraba `umbral_reglamento` (RF-05) | Ejecutar el motor con casos límite antes de moverlo; el módulo tenía 92 % de cobertura y no lo detectó | Prueba `test_regresion_umbral_reglamento_se_aplica_en_decision_ordinaria`; la comparación usa el valor exacto, no el porcentaje redondeado |
| RH-S2 | `adapters/fakes/motor.py` → `domain/auditoria/convocatoria_acta.py` | Verificación del acta (art. 47) | Un acta sin firmas, con votos y a tiempo devolvía 0 hallazgos: el parámetro `completa` solo se usaba para marcar "cumple" (RF-06) | Ejecución manual con `completa=False` | Prueba `test_regresion_acta_sin_firmas_genera_hallazgo`; ahora se reporta "acta incompleta" |
| RH-S3 | `domain/auditoria/` | Código muerto en `auditar_convocatoria` (`or (tipo == "ordinaria" and False): pass`) | Condición que nunca hace nada | Lectura del código | Se eliminó al reescribir el módulo |
| RH-S4 | `tests/load/nfr01_motor.js`, `nfr02_auditoria.js`, `nfr04_throughput.js` | Scripts k6 para NFR-01, NFR-02 y NFR-04 | No miden lo que dice el NFR: nfr01 y nfr04 llaman a `GET /health` (no al motor); nfr01 va a 20 RPS (NFR: 50), nfr02 a 10 RPS (NFR: 20) y nfr04 dura 45 s (NFR: 30 min) | Lectura de los scripts al armar la tabla P95/P99 contra los umbrales | **Corregido** (decisión del grupo): nfr01 y nfr02 crean y auditan una asamblea por iteración a 50 y 20 iteraciones/s durante 10 min; nfr04 crea + audita a ≈ 52 RPS durante 30 min y compara el P95 del primer y del último sexto. Los umbrales se aplican solo a la auditoría (tag `op:auditoria`). La primera corrida queda como evidencia (`k6-<script>.txt`); la nueva, en `k6-<script>-corregido.txt` |
| RH-S5 | `tests/load/nfr02_auditoria.js` | Carga sobre la auditoría de una sola asamblea | k6 marcó `http_req_failed` 99,00 % (umbral < 5 %): el script repite la auditoría sobre la misma asamblea; la API devolvió 1 × 201 y 300 × 409. El `check` acepta 409, pero el umbral los cuenta como fallos, y el P95 (2,11 ms) mide sobre todo el rechazo por duplicado, no el motor | Conteo de estados en el log de uvicorn de la corrida | **Corregido**: cada iteración crea una asamblea completa (5 decisiones, 2 calificadas, acta) y la audita una vez; el check exige 201 y 5 veredictos con cita. Se descartó tolerar el 409, porque seguiría sin medir el motor. Utilidades en `tests/load/lib/asamblea.js` |
| RH-S6 | `tests/load/nfr06_chaos_llm.js` | Prueba de caos del LLM (NFR-06) | El check "consulta degradada" falló 480 de 480: la pregunta "prueba degradacion" no recupera fragmentos y `ConsultarNormativa` se abstiene (RF-09) antes de llamar al LLM, así que nunca responde `degradada=true` | Log de la API sin líneas `consulta_rag`/`llm_` durante la corrida + prueba manual con caos activo: la pregunta de nfr03 sí devolvió `degradada=true` con cita al art. 39 | **Corregido**: nfr06 usa la pregunta de nfr03, exige `degradada=true` y ≤ 2 s en el 100 % de las consultas, y como parte determinista crea y audita una asamblea (antes solo llamaba a `/health`). `setup()` falla si no logra activar el caos |
| RH-S7 | `adapters/fakes/use_cases.py` (`FakeEjecutarAuditoria`) + `adapters/fakes/store.py` | Chequeo de auditoría duplicada en el store en memoria | Recorría `store.auditorias` en cada petición, sin candado, mientras otros hilos del pool de FastAPI insertaban. Con nfr01 corregido (50 auditorías/s × 10 min), 15 de 30.000 no devolvieron 201 y el P95 subió de 1,90 ms (humo de 20 s) a 12,23 ms. Además, dos peticiones simultáneas podían emitir dos auditorías "inmutables" de la misma asamblea | Prueba de carga k6 de 10 min; luego `tests/unit/test_fake_auditoria_concurrencia.py` sin la API: 2.043 de 3.000 fallaron con `RuntimeError: dictionary changed size during iteration` y 8 de 8 hilos emitieron auditoría para la misma asamblea (`rol-a-concurrencia-antes.txt`) | Índice asamblea → auditoría con candado: chequeo y reserva atómicos y de costo constante; el motor se calcula fuera del candado y la reserva se libera si falla. Las dos pruebas pasan (`rol-a-concurrencia-despues.txt`); se repitió la carga (sección 3.4.2) |

### Criterios transversales de revisión

1. Todo hallazgo de auditoría lleva `cita` no vacía.
2. `domain/` (cuando exista) no importa `adapters/`.
3. Si el LLM cae, los endpoints deterministas responden (NFR-06).
4. Ningún secreto real en git.

---

## 5. Entregable 3 — Skills, CI y DevOps (Juan David Gonzalez Munoz)

Registro de defectos / falsos positivos de la IA al generar las skills E3 y al ampliar CI.

| # | Módulo / archivo | Qué generó la IA | Error / invento | Cómo se detectó | Corrección humana |
|---|---|---|---|---|---|
| RH-07 | `skills/sec-audit/sec_audit.py` | Primera versión omitía siempre la carpeta `ejemplos/` | Al auditar `ejemplos/violacion` el script devolvía `OK` (exit 0) y no validaba el ejemplo plantado | Ejecución manual del criterio de validación del `SKILL.md` | Omitir `ejemplos/` solo cuando la raíz auditada **no** es el propio ejemplo |
| RH-08 | `skills/sec-audit/sec_audit.py` | Regla S3 marcaba todo `Path(variable)` y S2 todo f-string SQL | 14 falsos positivos en el repo (pgvector parametrizado, `Path(stem)`, Alembic DDL) → CI rojo sin vulnerabilidad real | Corrida `sec_audit.py .` vs revisión de `repositorios_pgvector.py` | S3 solo `open()` no anclado; S2 solo interpolación entre comillas / concatenación; excluir `alembic/versions` |
| RH-09 | `skills/edge-case-gen/edge_case_gen.py` | Misma omisión de `ejemplos/` que RH-07 | Ejemplo plantado no fallaba (exit 0) | Criterio del `SKILL.md` | Misma corrección de alcance de `ejemplos/` |
| RH-10 | `.github/workflows/ci.yml` | Borrador que hacía fallar el job si faltaban graders de Laura | CI del Rol D quedaría roja hasta que Rol B aterrice scripts | Revisión del plan E3 (engancha graders cuando existan) | Paso condicional `if [ -f ... ]` + mensaje; LLM-judge con `\|\| true` si no hay API key |
| RH-11 | `.github/workflows/ci.yml` + `ruff`/`bandit` | Gate estricto de ruff/bandit en CI | `ruff check` reportó ~282 hallazgos preexistentes; bandit `-ll` marcó B608 estructurales y B324 (sha1 de IDs de regla, no de contraseñas) | Corrida local al integrar deps E3 | Quedan como pasos `continue-on-error: true` (visibles en CI) hasta limpieza coordinada con Roles A/C; cov≥80 y skills siguen bloqueando |

## 6. Entregable 3 — Evals y graders (Laura Nataly Cetina Siqueira)

| # | Módulo / archivo | Qué generó la IA | Error / invento | Cómo se detectó | Corrección humana |
|---|---|---|---|---|---|
| RH-12 | `evals/graders/llm_judge/judge.py` | Juez heurístico que detecta "pruebas engañosas" | Marcó FAIL dos tests BDD válidos (`test_quorum_mayorias.py`, `test_convocatoria.py`): no detecta asserts dentro de los *steps* de `pytest-bdd`, que no usan `assert` en el cuerpo del `test_` | Calibración humano vs. juez (`evals/calibracion.py`): concordancia 84.6 %, no 100 % | Se documenta como **falso positivo conocido** del juez (insumo Sección 5); la concordancia se reporta tal cual, sin maquillar |
| RH-13 | `evals/_golden_io.py` | Primer prompt sugería leer el dataset con `pyyaml` | `pyyaml` no está declarado en el proyecto (dependencia alucinada) | Revisión al instalar deps | Lector mínimo de YAML con biblioteca estándar |

## 7. Entrega 3 · Seguridad del código generado (Ricardo Santamaría)

**Asistente de IA:** Claude Code, sesión del 17 de diciembre de 2026 · **Rama:** `rol-c/seguridad-e3` · **Modelo de amenazas:** `docs/specs/sdd/05-modelado-amenazas.md` · **Antes/después:** `docs/specs/evidencia/rol-c-e3-seguridad-antes-despues.md`

| # | Qué generó la IA (y cuándo) | Defecto, vulnerabilidad o prueba engañosa | Cómo se detectó | Corrección | Evidencia |
|---|---|---|---|---|---|
| R-19 | Detector estático de SQL dinámico en `tests/security/test_v1_inyeccion_sql.py` (E3) | **Prueba con falso positivo:** marcaba como inyección el `CheckConstraint` de DDL de `adapters/db/models.py`, que solo interpola una constante | [IA] revisión del fallo antes de dar por buena la «vulnerabilidad» | El detector solo considera sentencias DML/consultas | `rol-c-e3-security-antes.txt` |
| R-20 | Routers de la API (E2) | **IDOR:** ninguna operación comprobaba a qué copropiedad pertenece el recurso; con el UUID de otra copropiedad se leían sus reglas e informes, se cambiaba su reglamento y se confirmaban sus reglas. Las pruebas de E2 nunca usaban dos copropiedades a la vez (prueba engañosa por omisión) | [IA] pruebas negativas S-05 a S-10 (fallaron 6) | `adapters/api/autorizacion.py` + chequeo en los 6 endpoints | S-05…S-11 |
| R-21 | `adapters/rag/repositorios_pgvector.py` (E2) | SQL armado con f-strings y concatenación (bandit B608 ×3); hoy no es explotable, pero es un patrón inseguro | [IA] bandit + prueba S-04 | Consultas constantes con parámetros ligados | `rol-c-e3-bandit-antes/despues.txt` |
| R-22 | Esquemas Pydantic (E2) | Votos que suman más del 100 %, reglamento y pregunta sin tamaño máximo (DoS hacia embeddings y LLM), `nombre_archivo` con `../` y bytes nulos, nombres y decisiones con `<script>` (XSS almacenado) | [IA] pruebas S-13, S-15…S-19 | Validadores de borde y tipo `TextoPlano` | S-13…S-19 |
| R-23 | `POST /ops/llm/caos` en `app.py` (E2, pruebas de caos NFR-06) | Endpoint oculto pero sin control: cualquiera podía forzar el modo degradado | [IA] revisión de `app.py` durante el modelado de amenazas | Token opcional `ASAMBLEA_OPS_TOKEN` comparado con `hmac.compare_digest` | S-31 |
| R-24 | `extraer_reglas.py` y `gemini.py` (E2) | SHA-1 sin `usedforsecurity=False` (B324); `urlopen` sin restringir el esquema (B310) | [IA] bandit | `usedforsecurity=False`; validación contra `URL_BASE` antes de `urlopen` | `rol-c-e3-bandit-*.txt` |
| R-25 | `pyproject.toml` (E1/E2) | 7 dependencias de ejecución sin cota superior; bandit y pip-audit no estaban declarados | [IA] pruebas S-29 y S-30 | Cotas `<N`, herramientas en `[dev]`, `uv.lock` regenerado sin subir versiones | S-28…S-30 |
| R-26 | Remediación de E3 (`autorizacion.py`) | Se usó la constante `HTTP_422_UNPROCESSABLE_ENTITY`, que Starlette marca como obsoleta; y una cabecera obligatoria habría roto las pruebas de contrato de otros roles | [IA] advertencia de pytest y ejecución de la suite completa | Código 422 literal; cabecera opcional con la limitación documentada (P-13) | `rol-c-e3-security-despues.txt` |

| R-27 | Control de IDOR de la ronda 1 (`autorizacion.py`, E3) | **Control que solo protege al cliente que se porta bien:** la cabecera era opcional, así que sin ella se seguían leyendo y modificando los datos de otra copropiedad. Las 50 pruebas de la ronda 1 pasaban porque todas enviaban la cabecera (prueba engañosa por omisión, en el propio código de seguridad) | **Auditoría independiente del diff** (hallazgo A-1) | Cabecera obligatoria (`copropiedad_requerida`, 401) en los 7 endpoints | S-32 (7 casos) |
| R-28 | `dependencies.get_resolver_copropiedad_de_asamblea` (E3) | Cuando no encontraba la asamblea dueña, devolvía `None` y el router **dejaba pasar** la petición; además leía el `_STORE` directamente, no el puerto de los casos de uso | Auditoría independiente (A-2) | Puerto `CopropiedadDeAsamblea` cableado como los demás; `None` → 404 (falla cerrado) | S-34 |
| R-29 | `ConocimientoBridge.copropiedad_de_regla` (E3) | No usaba el respaldo `_buscar_todas` de la confirmación: si el mapa de identidades no tenía la regla, el control se saltaba y la confirmación sí la encontraba | Auditoría independiente (A-3) | Mismo respaldo que `BridgeConfirmarRegla`; si no resuelve, 404 | S-33 |
| R-30 | `/ops/llm/caos` (E3, ronda 1) | Abierto si faltaba `ASAMBLEA_OPS_TOKEN`; un token con tildes producía **500** (`TypeError` de `hmac.compare_digest` con `str` no ASCII) | Auditoría independiente (A-4) | Cerrado por defecto (solo `ASAMBLEA_OPS_ABIERTO=1` lo abre en desarrollo); comparación como bytes | S-36, S-37 |
| R-31 | `TextoPlano` (E3, ronda 1) | Cubría solo nombre, identificador y decisión; reglamento, orden del día, acta, dirección de notificación, referencias, revisor y pregunta seguían aceptando `<script>` | Auditoría independiente (A-5) | `TextoPlano` en todos los textos libres que se guardan o devuelven; el reglamento se rechaza antes de extraer reglas | S-38…S-41 |
| R-32 | `POST /consultas` (E2/E3) | No comparaba la copropiedad del solicitante con `copropiedad_id` del cuerpo: A consultaba por RAG el reglamento de B | Auditoría independiente (A-6) | Si el cuerpo trae copropiedad, se exige la cabecera y debe coincidir | S-35, S-32 |

**Pruebas no engañosas:**
- Ronda 1: los 22 casos que fallaron sobre el código de E2 pasan solo con las remediaciones.
- Ronda 2: los 17 casos de la auditoría fallaron sobre el código de la ronda 1 (`rol-c-e3-ronda2-antes.txt`) y pasan después (`rol-c-e3-ronda2-despues.txt`).
- Para que la cabecera fuera obligatoria se ajustaron 3 archivos de pruebas de otros roles: ahora envían la cabecera o declaran la dueña del recurso. No se debilitó ninguna aserción.

**Pendiente de revisión humana (E3):**

- [x] **P-13 · Control de IDOR por cabecera.** **Decisión [HUMANO]** (Ricardo, 2026-12-17, tras revisar la auditoría independiente): la cabecera `X-Copropiedad-Id` pasa a ser **obligatoria** y el control falla cerrado; se ajustan las pruebas de los otros roles. Queda como riesgo residual que la cabecera no es una credencial (sección 4.5).
- [ ] **P-14 · Topes de tamaño:** 1 000 000 caracteres para el reglamento y 2 000 para la pregunta. Hay que confirmar que cubren los reglamentos reales más largos.
- [ ] **P-15 · Revisión del diff completo** de `rol-c/seguridad-e3` antes del PR a `entregable-3` (quien escribe no aprueba). La auditoría independiente de la ronda 1 la pidió Ricardo, y sus 6 hallazgos (R-27 a R-32) quedaron corregidos. Falta la revisión del diff final.

Pendiente de llenar durante el resto del E3 (Sebastián / Laura / Ricardo): cada defecto nuevo de IA se anota aquí con ID RH-14+ o R-33+.
