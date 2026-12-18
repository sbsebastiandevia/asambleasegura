# Rol C · E3 · Pruebas de seguridad negativas: antes y después

**Base:** rama `entregable-2` (commit `5e74101`). **Rama de trabajo:** `rol-c/seguridad-e3`.
**Suite:** `tests/security/`, con 39 pruebas y 67 casos parametrizados. Todas son offline y deterministas.
**Ejecución:** `python -m pytest tests/security -q -rA`.

El trabajo tuvo dos rondas. En la **ronda 1** se escribieron 50 casos contra el código de E2 y se aplicaron los controles. Una **auditoría independiente del diff** encontró después que varios de esos controles solo protegían al cliente que se porta bien: la cabecera era opcional, el control se abría cuando no sabía quién era el dueño, `/ops` quedaba abierto sin configuración, había campos de texto sin filtro y las consultas RAG podían cruzar copropiedades. La **ronda 2** agregó 17 casos que demostraban esos huecos (fallaban con el código de la ronda 1) y los cerró.

| Corrida | Casos que pasan | Casos que fallan | Evidencia |
|---|---|---|---|
| Ronda 1 · antes (código de E2) | 28 | **22** de 50 | `rol-c-e3-security-antes.txt` |
| Ronda 1 · después | 50 | 0 de 50 | `rol-c-e3-security-despues.txt` |
| Ronda 2 · antes (código de la ronda 1) | 50 | **17** de 67 | `rol-c-e3-ronda2-antes.txt` |
| Ronda 2 · después (estado final) | **67** | 0 de 67 | `rol-c-e3-ronda2-despues.txt` |

En la columna «Antes», «✅ ya protegido» significa que el control ya existía en E2. En esos casos la prueba lo formaliza como regresión; por ejemplo R-02, R-08 y R-15 en `skills/revision-humana.md`. «❌» significa que la prueba demostró la vulnerabilidad sobre el código de E2.

| # | Vector | Prueba (`tests/security/…`) | Casos | Antes | Después | Control aplicado |
|---|---|---|---|---|---|---|
| S-01 | V1 SQLi | `test_v1…::test_sqli_en_parametro_de_ruta_uuid_se_rechaza_con_422` | 3 | ✅ ya protegido (422) | ✅ | Tipado `UUID` en la ruta (FastAPI) |
| S-02 | V1 SQLi | `test_v1…::test_sqli_en_texto_de_consulta_se_trata_como_dato` | 3 | ✅ ya protegido | ✅ | El texto libre nunca llega a SQL |
| S-03 | V1 SQLi | `test_v1…::test_repositorio_pgvector_liga_parametros_y_no_concatena` | 3 | ✅ ya protegido | ✅ | Parámetros ligados `%s` (psycopg) |
| S-04 | V1 SQLi | `test_v1…::test_no_hay_sql_armado_dinamicamente_en_adaptadores_de_datos` | 1 | ❌ SQL con f-strings en `repositorios_pgvector.py` (bandit B608 ×3) | ✅ | Consultas SQL constantes, sin f-strings ni concatenación |
| S-05 | V2 IDOR | `test_v2…::test_idor_listar_reglas_de_otra_copropiedad` | 1 | ❌ 200: A leía las reglas de B | ✅ 403 | `autorizacion.py`: cabecera `X-Copropiedad-Id` (obligatoria desde la ronda 2) |
| S-06 | V2 IDOR | `test_v2…::test_idor_cargar_reglamento_en_otra_copropiedad` | 1 | ❌ 202: A sobrescribía el reglamento de B | ✅ 403 | ídem |
| S-07 | V2 IDOR | `test_v2…::test_idor_confirmar_regla_de_otra_copropiedad` | 1 | ❌ 200: A confirmaba una regla de B | ✅ 403 | ídem + `copropiedad_de_regla` |
| S-08 | V2 IDOR | `test_v2…::test_idor_leer_auditoria_de_otra_copropiedad` | 1 | ❌ 200: A leía el informe de B | ✅ 403 | ídem + resolución de la asamblea dueña |
| S-09 | V2 IDOR | `test_v2…::test_idor_auditar_o_crear_asamblea_de_otra_copropiedad` | 1 | ❌ 409/201: A operaba asambleas de B | ✅ 403 | ídem |
| S-10 | V2 IDOR | `test_v2…::test_idor_cabecera_malformada_se_rechaza` | 1 | ❌ 200: la cabecera se ignoraba | ✅ 422 | Validación de la cabecera como UUID |
| S-11 | V2 (control positivo) | `test_v2…::test_idor_el_propietario_legitimo_si_accede` | 1 | ✅ | ✅ | El dueño legítimo sigue operando |
| S-12 | V3 Parámetros | `test_v3…::test_coeficientes_manipulados_se_rechazan` | 3 | ✅ ya protegido (RF-01) | ✅ | `gt=0`, `le=100` y suma = 100 % |
| S-13 | V3 Parámetros | `test_v3…::test_votos_que_suman_mas_de_100_se_rechazan` | 1 | ❌ 201: aceptaba votos del 150 % | ✅ 422 | Validador `_votos_no_superan_cien` |
| S-14 | V3 Parámetros | `test_v3…::test_umbral_mayor_al_70_por_ciento_no_se_confirma_como_regla_valida` | 1 | ✅ ya protegido (R-15) | ✅ | Tope del 70 % (art. 46) |
| S-15 | V3/V5 Parámetros | `test_v3…::test_nombre_de_archivo_con_rutas_o_bytes_nulos_se_rechaza` | 3 | ❌ 202: aceptaba `../`, `..\` y bytes nulos | ✅ 422 | Validador `_nombre_archivo_seguro` |
| S-16 | V3 DoS | `test_v3…::test_reglamento_gigante_se_rechaza_sin_procesarlo` | 1 | ❌ 400 tardío: procesaba 1,2 MB antes de fallar | ✅ 422 | `max_length` de 1 000 000 caracteres en el borde |
| S-17 | V3 DoS | `test_v3…::test_pregunta_gigante_se_rechaza` | 1 | ❌ 200: aceptaba 50 000 caracteres hacia el LLM | ✅ 422 | `max_length` de 2 000 en `ConsultaIn.pregunta` |
| S-18 | V4 XSS | `test_v4…::test_xss_en_nombre_de_copropiedad_se_rechaza` | 3 | ❌ 201: almacenaba `<script>`, `onerror` y `javascript:` | ✅ 422 | Tipo `TextoPlano` (rechaza marcado activo) |
| S-19 | V4 XSS | `test_v4…::test_xss_en_decision_de_votacion_se_rechaza` | 3 | ❌ 201: el payload llegaba al informe | ✅ 422 | `TextoPlano` + `max_length` de 500 |
| S-20 | V4 Inyección de prompt | `test_v4…::test_inyeccion_de_prompt_en_reglamento_no_produce_reglas_con_la_orden` | 1 | ✅ ya protegido (R-02) | ✅ | Saneamiento y verificación de citas contra el texto saneado |
| S-21 | V4 Inyección de prompt | `test_v4…::test_saneamiento_marca_instrucciones_incrustadas` | 3 | ✅ ya protegido (R-02) | ✅ | `contenido_no_confiable.sanear` |
| S-22 | V4 Inyección de prompt | `test_v4…::test_inyeccion_de_prompt_en_consulta_no_revela_configuracion` | 1 | ✅ ya protegido | ✅ | El LLM no recibe configuración ni secretos |
| S-23 | V5 Path traversal | `test_v5…::test_no_lee_documentos_fuera_del_corpus` | 4 | ✅ ya protegido (R-08) | ✅ | `resolve()` + comprobación de ruta dentro de `ASAMBLEA_CORPUS_DIR` |
| S-24 | V6 Secretos | `test_v6…::test_no_hay_claves_reales_en_archivos_versionados` | 1 | ✅ | ✅ | Escaneo de patrones de clave (+ gitleaks: 0 hallazgos) |
| S-25 | V6 Secretos | `test_v6…::test_env_ignorado_y_env_example_sin_valores_de_clave` | 1 | ✅ | ✅ | `.env` en `.gitignore`; `.env.example` sin claves |
| S-26 | V6 Secretos | `test_v6…::test_logs_de_peticion_no_incluyen_cabeceras_ni_claves` | 1 | ✅ | ✅ | El middleware solo registra método, ruta, estado e id |
| S-27 | V6 Secretos | `test_v6…::test_errores_no_exponen_trazas_internas` | 1 | ✅ | ✅ | Manejadores de error neutros |
| S-28 | V7 Dependencias | `test_v7…::test_toda_dependencia_declarada_existe_en_el_lockfile` | 1 | ✅ | ✅ | Toda dependencia está resuelta en `uv.lock` (anti-alucinación) |
| S-29 | V7 Dependencias | `test_v7…::test_dependencias_runtime_tienen_cota_superior` | 1 | ❌ 7 dependencias sin cota superior | ✅ | Cotas `<N` en `pyproject.toml` |
| S-30 | V7 Dependencias | `test_v7…::test_herramientas_de_seguridad_declaradas_en_dev` | 1 | ❌ ni bandit ni pip-audit declarados | ✅ | `bandit`, `pip-audit` y `pytest-cov` en `[dev]` |
| S-31 | V8 Endpoint operativo | `test_v8…::test_endpoint_de_caos_exige_token_si_esta_configurado` | 1 | ❌ 200: cualquiera degradaba el LLM | ✅ 403 | `ASAMBLEA_OPS_TOKEN` + `X-Ops-Token` comparado con `hmac.compare_digest` |

### Ronda 2 · hallazgos de la auditoría independiente (`test_v9_auditoria_independiente.py`)

En estas filas, «Antes» es el código de la ronda 1, que ya pasaba sus 50 casos.

| # | Hallazgo | Prueba | Casos | Antes (ronda 1) | Después | Control aplicado |
|---|---|---|---|---|---|---|
| S-32 | A-1 · V2: cabecera opcional | `test_sin_cabecera_de_copropiedad_se_niega_el_acceso` (7 endpoints: listar reglas, cargar reglamento, confirmar regla, crear asamblea, ejecutar auditoría, leer auditoría, consulta RAG) | 7 | ❌ 200/201/202/409: sin cabecera se accedía a los datos de B | ✅ 401 | `copropiedad_requerida`: la cabecera es obligatoria |
| S-33 | A-3 · V2: dueño de regla no resuelto | `test_regla_con_dueno_no_resuelto_no_se_confirma_desde_otra_copropiedad` | 1 | ❌ 200: con el mapa de identidades vacío, A confirmaba la regla de B | ✅ 403 (el respaldo encuentra la regla y su dueño B) | `copropiedad_de_regla` usa el mismo respaldo `_buscar_todas`; si aun así no resuelve, 404 (falla cerrado) |
| S-34 | A-2 · V2: dueño de asamblea no resuelto | `test_auditoria_con_dueno_no_resuelto_no_se_entrega` | 1 | ❌ 200: si la asamblea no se encontraba, el informe se entregaba | ✅ 404 | Puerto `CopropiedadDeAsamblea` cableado como los casos de uso; `None` niega |
| S-35 | A-6 · V2: consulta RAG cruzada | `test_consulta_rag_de_otra_copropiedad_se_niega` | 1 | ❌ 200: A consultaba el reglamento de B poniendo su id en el cuerpo | ✅ 403 | `POST /consultas` compara la cabecera con `copropiedad_id` |
| S-36 | A-4 · V8: `/ops` abierto sin configuración | `test_ops_sin_token_configurado_se_niega` | 1 | ❌ 200 | ✅ 403 | Cerrado por defecto; solo `ASAMBLEA_OPS_ABIERTO=1` lo abre (desarrollo y pruebas) |
| S-37 | A-4 · V8: token con tildes | `test_ops_con_token_no_ascii_da_403_y_no_500` | 1 | ❌ **500** (`TypeError` en `compare_digest`) | ✅ 403 | Comparación como bytes |
| S-38 | A-5 · V4: XSS en el reglamento | `test_xss_en_el_texto_del_reglamento_se_rechaza` | 1 | ❌ 202: `<script>` llegaba a la extracción de reglas y citas | ✅ 422 | `ReglamentoIn.contenido: TextoPlano` |
| S-39 | A-5 · V4: XSS en orden del día y acta | `test_xss_en_campos_de_la_asamblea_se_rechaza` | 2 | ❌ 201 | ✅ 422 | `TextoPlano` en `orden_del_dia` y `ActaIn.contenido` |
| S-40 | A-5 · V4: XSS en la dirección de notificación | `test_xss_en_direccion_de_notificacion_se_rechaza` | 1 | ❌ 201 | ✅ 422 | `TextoPlano` en `direccion_notificacion`, `ref` y `propietario_ref` |
| S-41 | A-5 · V4: XSS en el revisor | `test_xss_en_revisor_de_regla_se_rechaza` | 1 | ❌ 200 | ✅ 422 | `TextoPlano` en `ConfirmarReglaIn.revisor` (y en `ConsultaIn.pregunta`) |

Los ids S-xx agrupan cada función de prueba; los casos parametrizados suman 67.

## Análisis estático y de dependencias

| Herramienta | Antes | Después | Evidencia |
|---|---|---|---|
| bandit 1.9.4 (`bandit -r src`, también después de la ronda 2) | 5 hallazgos: B608 ×3 (SQL armado con f-strings en `repositorios_pgvector.py`), B324 ×1 (SHA-1 sin `usedforsecurity=False` en `extraer_reglas.py`), B310 ×1 (`urlopen` sin restringir el esquema en `gemini.py`) | **0 hallazgos.** El B310 queda con `# nosec` justificado: la URL se valida antes contra `URL_BASE` (https) | `rol-c-e3-bandit-antes.txt`, `rol-c-e3-bandit-despues.txt` |
| pip-audit 2.10.1 (`uv export` + `pip-audit -r`) | 0 vulnerabilidades conocidas | 0 vulnerabilidades conocidas, incluidas las nuevas dependencias de desarrollo | `rol-c-e3-pip-audit-antes.txt`, `rol-c-e3-pip-audit-despues.txt` |
| gitleaks 8.30.1 (`gitleaks git .`) | — | 0 secretos en los 26 commits de la rama | `rol-c-e3-gitleaks.txt` |

## Impacto en la suite completa

| Medida | Antes (E2) | Ronda 1 | Ronda 2 (final) |
|---|---|---|---|
| Pruebas que pasan / omitidas | 117 / 7 | 167 / 7 | **184 / 7** |
| Cobertura (`pytest --cov=src/asambleasegura`) | 80 % | 83 % | **83 %** |
| Pruebas de otros roles modificadas | — | 0 | 3 archivos (`test_api_conocimiento.py`, `test_api_integracion.py`, `test_api_contratos.py`): solo envían la cabecera, sobreescriben el resolvedor de dueño o abren `/ops` en la prueba de caos. Ninguna aserción se debilitó |

Al unir la rama con `entregable-3` (motor de dominio, skills E3 y CI), la suite completa queda en **227 pasan / 7 omitidas** y la cobertura en **84 %** (`pytest -m "not postgres and not gemini" --cov=asambleasegura`). bandit 1.8.3 (versión fijada por el equipo) da 0 hallazgos, y las skills `sec-audit` y `edge-case-gen` dan OK.

Los scripts k6 `nfr02_auditoria.js` y `nfr06_chaos_llm.js` envían ahora la cabecera y el token (`-e OPS_TOKEN=…`).
