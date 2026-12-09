# Rol C · Conocimiento Normativo (IA, RAG, adaptador LLM y skills)

**Responsable:** Ricardo Santamaría · **Código generado al 100 % con IA** (Claude Code) bajo supervisión de Ricardo · Estado: prototipo funcional, **pendiente de revisión humana** (ver `skills/revision-humana.md`).

## 1. Qué hay

```
src/asambleasegura/            (estructura por capas de la guía del equipo)
  domain/conocimiento_normativo/       modelos.py (ReglaPropia, Cita, DocumentoNormativo...), citas.py, errores.py -> solo stdlib
  ports/conocimiento_normativo.py      LLMProvider ("Interfaz LLM"), PuertoEmbeddings, repositorios, reloj, eventos
  application/conocimiento_normativo/  indexar_documento, extraer_reglas (RF-02), revisar_reglas, consultar_normativa (RF-09),
                                       lenguaje_publicado (ReglaAplicable para el motor), privacidad (NFR-08),
                                       contenido_no_confiable (inyección), respuestas_llm (validación de JSON)
  adapters/llm/                        gemini.py (real, sin probar contra el servicio), fake_llm.py (FakeLLM y dobles),
                                       resiliencia.py (timeout, cortacircuitos, guardia de privacidad)
  adapters/rag/                        embeddings_locales.py, repositorios_memoria.py, repositorios_pgvector.py,
                                       sql/001_conocimiento_normativo.sql
  adapters/api/conocimiento_normativo_referencia.py   router FastAPI de referencia para el Rol B
  adapters/composicion_conocimiento.py  ensamblaje (config por variables de entorno)
  adapters/cli_conocimiento.py          demo de punta a punta
corpus/          extracto de la Ley 675 (texto oficial, pendiente de cotejo) y reglamento FICTICIO
tests/conocimiento_normativo/   66 pruebas (63 simuladas, 2 PostgreSQL reales, 1 Gemini real omitida)
skills/auditoria-hexagonal/     skill nueva 1 (arquitectura)
skills/validacion-rag/          skill nueva 2 (programación/IA)
skills/revision-humana.md       informe de revisión humana
docs/specs/evidencia/rol-c-*.txt   salidas reales
docs/informe/                   secciones 5 y 6 del informe
```

## 2. Cómo ejecutar (desde cero)

Requisitos: Python ≥ 3.11 (probado con 3.13.18; el equipo usa 3.12). El núcleo no tiene dependencias externas.

```bash
pip install pytest                      # pruebas
pip install "psycopg[binary]>=3.2"      # opcional: PostgreSQL + pgvector
pip install fastapi httpx               # opcional: router HTTP

python3 -m pytest tests/conocimiento_normativo -v                 # 63 pasan, 3 se omiten
PYTHONPATH=src python3 -m asambleasegura.adapters.cli_conocimiento demo
PYTHONPATH=src python3 -m asambleasegura.adapters.cli_conocimiento consultar "¿Qué mayoría exige la reforma del reglamento?"
python3 skills/auditoria-hexagonal/audit_hexagonal.py src/asambleasegura
PYTHONPATH=src python3 skills/validacion-rag/validar_rag.py

# Integración real con PostgreSQL 16 + pgvector (p. ej. el contenedor del equipo):
TEST_DATABASE_URL=postgresql://usuario:clave@localhost:5432/asamblea_test python3 -m pytest -m postgres -v
# Proveedor real (no ejecutado en esta entrega):
ASAMBLEA_LLM_PROVEEDOR=gemini GEMINI_API_KEY=... ASAMBLEA_PRUEBAS_REALES=1 python3 -m pytest -m gemini -v
```

Variables de entorno: `docs/specs/rol-c/variables-entorno.env.example`. Para no pisar al Rol D, **no** se creó `.env.example` ni `pyproject.toml` en la raíz; los fragmentos para integrarlos están en esta carpeta (`variables-entorno.env.example`, `pyproject-fragmento.toml`).

## 3. Integración con los demás roles

| Con | Qué entrego | Qué necesito |
|---|---|---|
| Sebastián (Rol A, motor) | `ConsultarReglasAplicables.ejecutar(copropiedad_id, version)` → `ConjuntoReglasAplicables` con `ReglaAplicable` v1 (solo reglas confirmadas) y `version_conjunto` para RF-10 | Validar el DTO (P-08) y la ubicación de carpetas (P-06); el motor nunca debe importar `adapters/llm` (lo vigila `auditoria-hexagonal`) |
| Laura (Rol B, datos y API) | Esquema provisional `adapters/rag/sql/001_…sql` (esquema `conocimiento`, `vector(256)`, índice HNSW, vista `reglas_aplicables`, `CHECK` de revisor); router FastAPI **de referencia** `crear_router(ctx)` (los endpoints son de ella según la guía; puede descartarlo); eventos `ReglasExtraidas`, `ReglaConfirmada`, `ReglaRechazada` | Integrar el esquema en sus migraciones y alinear rutas y esquemas con el OpenAPI (P-07) |
| Juan David (Rol D, calidad) | Pruebas con marcas `simulado`, `postgres` y `gemini`; scripts de las skills con código de salida 0/1 para CI | Agregar `TEST_DATABASE_URL` al docker-compose/CI, las dependencias opcionales al `pyproject.toml` común y las variables al `.env.example` |

**No hay que esperar a nadie para probar el módulo:** funciona con dobles (FakeLLM, repositorios en memoria). Los contratos de arriba son lo único que debe acordarse antes del merge.

## 3.1 Escenarios Gherkin de la Entrega 1 que dependen del Rol C

Para que el Rol D los conecte con pytest-bdd. Hoy se verifican con pruebas unitarias (resultados **simulados**: FakeLLM).

| Escenario (`docs/specs/features/`) | Prueba que lo cubre | Nota |
|---|---|---|
| RF-02 "Extracción de una regla propia del reglamento con su cita" (art. 32, 60 %, "pendiente de confirmación") | `test_extrae_regla_con_cita_y_queda_pendiente` | |
| RF-02 "Regla ambigua del reglamento no se aplica sin confirmación humana" (art. 40) | `test_regla_ambigua_no_se_aplica_sin_confirmacion`, `test_regla_no_confirmada_no_puede_entregarse_al_motor` | |
| RF-02/RF-07 "Elección de un candidato que el reglamento inhabilita por mora" | `test_confirmacion_humana_habilita_la_regla_para_el_motor` (solo la entrega de la regla confirmada) | El veredicto "impugnable" y la cita del art. 49 los produce el motor (Rol A) |
| RF-09 "Consulta con fundamento normativo responde con citas" (15 días, art. 39) | `test_recupera_el_articulo_39_para_la_pregunta_de_antelacion`, `test_respuesta_fundamentada_con_cita_verificable`, `test_demo_heuristica_responde_15_dias_con_el_art_39_y_aparte_el_reglamento` | La demo cita la ley (15 días) y aparte el reglamento (20 días) |
| RF-09 "Consulta sin fundamento no inventa una respuesta" (mora) | `test_abstencion_sin_evidencia_no_llama_al_modelo` | |
| NFR-06 "Falla del proveedor de modelo de lenguaje" (degradado ≤ 2 s) | `test_fallo_del_proveedor_degrada_en_menos_de_2_segundos`, `test_timeout_del_proveedor_degrada_dentro_del_presupuesto`, `test_circuito_abierto_degrada_de_inmediato_sin_llamar_al_proveedor` | Ver P-02 |
| NFR-08 "Ningún dato personal llega al modelo de lenguaje" | `test_ningun_dato_personal_llega_al_proveedor`, `test_guardia_bloquea_cualquier_mensaje_con_datos_personales` | Ver P-09 |
| NFR-03 "Latencia de la consulta con RAG y modelo de lenguaje" | Ninguna | Se mide con k6 (Rol D) contra un proveedor real |

## 3.2 Dependencias con otros roles (de la revisión del PR #1)

- **Rol A:** excepción de extinción y base de cálculo del art. 45 (A-10); ADR-1 final, incluida la dimensión de los embeddings (A-12); orquestación transaccional por caso de uso.
- **Rol B:** migraciones comunes (el SQL de `adapters/rag/sql/` es de referencia), identidad del revisor desde la sesión autenticada y permisos por copropiedad en la API real, pool de conexiones.
- **Rol D:** `docker-compose`, `.env.example`, `pyproject.toml` común, CI con `ruff`/`mypy`, k6 para NFR-03 y pytest-bdd sobre los escenarios de la tabla 3.1.

**Fuera del alcance del prototipo académico (limitaciones declaradas):** la API oficial del Rol B aún no está conectada a estos casos de uso (sus dependencias lanzan `NotImplementedError`; el cableado es del Rol D); la dimensión del vector no está unificada (1536 en la migración común, 256 aquí, 768 en el informe; A-12); la primera llamada colgada degrada a los 7 s y no a los 2 s de NFR-06 (A-06); `ruff` y `mypy --strict` no se han aplicado al código del Rol C; la verificación de que cada afirmación conserve el sentido de su cita es solo léxica.

## 4. Decisiones provisionales (reversibles)

| ID | Decisión | Por qué | Revisar con |
|---|---|---|---|
| DP-01 | Python sin dependencias en dominio y aplicación | Hexagonal estricta; verificable con la skill 1 | Sebastián |
| DP-02 | Esquema SQL propio `conocimiento.*` | Laura aún no había publicado el esquema | Laura |
| DP-03 | Embeddings locales por hashing (256 dimensiones) | Reproducibles, sin costo y sin enviar datos (NFR-08) | Equipo (ADR-1) |
| DP-04 | Gemini como adaptador real | Es el proveedor usado en el curso; se cambia sin tocar la aplicación | Equipo (ADR-1) |
| DP-05 | Timeout de 7 s, circuito abierto tras 2 fallos y 30 s de enfriamiento | Equilibrio entre NFR-03 y NFR-06 (ver P-02) | Ricardo |
| DP-06 | Estructura por capas de la guía (`domain/`, `ports/`, `application/`, `adapters/llm`, `adapters/rag`) con subcarpeta `conocimiento_normativo` | Respeta la guía del equipo y deja visible el contexto | Sebastián |

## 5. Estado de los requisitos (sin maquillaje)

| Requisito | Estado | Evidencia |
|---|---|---|
| RF-02 extracción con cita, confirmación humana y bloqueo | **Implementado y probado (simulado + PostgreSQL real)**. Calidad de extracción con un LLM real: **no medida** | `test_extraccion_reglas.py`, `rol-c-pytest-integracion-postgres-real.txt` |
| RF-09 consultas con cita y abstención | **Implementado y probado (simulado)**. La ley y el reglamento se recuperan por separado: la demo responde 15 días (art. 39) y aparte 20 días (reglamento). Se rechazan citas literales sin relación con la respuesta | `test_consulta_rag.py`, `rol-c-demo-cli-simulada.txt` |
| Adaptador LLM intercambiable | Implementado; Gemini **no ejecutado contra el servicio real** | `test_adaptador_gemini.py` |
| NFR-03 (P95 ≤ 8 s, P99 ≤ 15 s a 5 RPS) | **No medido.** Requiere proveedor real y k6 (Rol D) | — |
| NFR-06 (degradación ≤ 2 s) | **Parcial, con la configuración entregada:** proveedor caído < 2 s y circuito abierto < 2 s; la primera llamada colgada espera el timeout de 7 s (limitación aceptada, A-06). Continuidad de los endpoints deterministas y RTO/RPO: dependen del prototipo integrado (Roles A, B y D) | `test_config_entregada_*` |
| NFR-08 (0 datos personales al LLM) | **Verificado con casos de prueba**, con una limitación conocida (P-09). No se considera cumplido | V4, `test_ningun_dato_personal_llega_al_proveedor` |
