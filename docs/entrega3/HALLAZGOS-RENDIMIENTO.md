# Hallazgos de rendimiento P95/P99 (pruebas de carga k6)

Corrida local del 2026-12-17. Herramienta: **k6 v0.54.0**. Entorno: API en `uvicorn`,
`ASAMBLEA_LLM_PROVEEDOR=simulado`, `USE_FAKE_USE_CASES=true` (sin Postgres ni Gemini).
Reporte legible por máquina: `evals/reports/rendimiento-p95-p99.json`.

> Smoke/carga corta reproducible (no la carga de 50 RPS × 10–30 min del enunciado). Mide la
> latencia del endpoint determinista. **NFR-03** (RAG + Gemini real) no se corrió por requerir
> API key.

## Cifras

| Script | NFR | Escenario | P95 | P99 | Fallos HTTP | Veredicto |
|---|---|---|---|---|---|---|
| `nfr01_motor.js` | NFR-01 | 20 req/s × 30 s sobre `/health` | 1.98 ms | 2.42 ms | 0 % | ✅ CUMPLE |
| `nfr02_auditoria.js` | NFR-02 | 10 req/s × 30 s, POST auditoría | 2.74 ms | 3.36 ms | 99 % * | ⚠️ latencia OK, ver H-PERF-1 |
| `nfr04_throughput.js` | NFR-04 | 50 req/s × 45 s | 2.2 ms | 2.42 ms | 0 % | ✅ CUMPLE |
| `nfr06_chaos_llm.js` | NFR-06 | 5 VUs × 20 s, degradación LLM | 5.31 ms | 5.71 ms | 0 % | ⚠️ latencia OK, ver H-PERF-2 |

La latencia es muy baja en los 4 y queda muy por debajo de los umbrales del enunciado.

## Hallazgos

### H-PERF-1 — NFR-02: `http_req_failed` 99 % es un defecto del script, no de la API

- **Síntoma:** `http_req_failed = 99 %` aunque el check `auditoria 201 o 409` pasa.
- **Causa raíz:** todas las VUs auditan la **misma** asamblea creada en `setup()`. La primera
  petición da `201`, el resto da `409` (ya auditada, estado esperado). k6 cuenta el `409` como
  fallo HTTP, pero el check lo acepta. Verificado a mano: `201` la primera vez, `409` después.
- **Naturaleza:** hallazgo del **script de prueba**. El umbral `http_req_failed < 5 %` no excluye
  el `409`, que aquí es esperado.
- **Remediación (Rol A):** que cada VU cree su propia asamblea, o medir el fallo sobre un check
  propio en vez de `http_req_failed`.

### H-PERF-2 — NFR-06: el check de degradación del LLM no se observa en modo simulado

- **Síntoma:** el check `consulta degradada` falla al 100 % (0/480).
- **Causa raíz:** con `FakeLLM` la consulta no entra en el camino de degradación que el script
  espera; la latencia es baja (p95 5.3 ms) pero el cuerpo no marca la degradación.
- **Naturaleza:** limitación del **entorno simulado** (coherente con P-05, Gemini nunca ejecutado
  contra el servicio real).
- **Remediación (Rol A):** correr contra el adaptador resiliente con `LLMLento`/`LLMCaido`
  inyectado, o declarar la limitación en la Sección 6 del PDF.

## Pendiente (Rol A)

- Validar estas cifras y, si se quiere, correr la carga real del enunciado (50 RPS × 10–30 min).
- Correr **NFR-03** (RAG + Gemini real) con `GEMINI_API_KEY`.
- Ajustar los 2 scripts con hallazgos o documentarlos como limitación.

> Cómo se reprodujo: `brew` falló por permisos, así que se bajó el binario oficial de k6 a
> `.tools/` (no versionado). API: `uvicorn asambleasegura.adapters.api.app:app --port 8000`.
> Scripts: `.tools/.../k6 run tests/load/<script>.js --summary-trend-stats "avg,min,med,max,p(95),p(99)"`.
