# Pruebas de carga (k6)

Scripts alineados a NFR-01..NFR-04 y NFR-06. Requieren [k6](https://k6.io/) y la API levantada (`docker compose up` o `uvicorn`).

```bash
# API en http://localhost:8000
k6 run tests/load/nfr01_motor.js
k6 run tests/load/nfr02_auditoria.js
k6 run tests/load/nfr04_throughput.js
k6 run -e OPS_TOKEN=$ASAMBLEA_OPS_TOKEN tests/load/nfr06_chaos_llm.js  # /ops/llm/caos exige X-Ops-Token

# NFR-03 (RAG + LLM real): no corre en CI por defecto
# Requiere ASAMBLEA_LLM_PROVEEDOR=gemini y GEMINI_API_KEY en la API
k6 run tests/load/nfr03_rag.js
```

Variables:

- `BASE_URL` (default `http://localhost:8000`)

Los umbrales del enunciado (50 RPS × 10–30 min) se reducen en estos scripts a una **smoke/carga corta** reproducible en CI local; los umbrales P95/P99 se mantienen como `thresholds` de k6. NFR-03 usa 5 RPS × 30 s con P95 ≤ 8 s y P99 ≤ 15 s.
