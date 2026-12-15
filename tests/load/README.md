# Pruebas de carga (k6)

Scripts alineados a NFR-01..NFR-04 y NFR-06. Requieren [k6](https://k6.io/) y la API levantada (`docker compose up` o `uvicorn`).

```bash
# API en http://localhost:8000
k6 run tests/load/nfr01_motor.js
k6 run tests/load/nfr02_auditoria.js
k6 run tests/load/nfr04_throughput.js
k6 run tests/load/nfr06_chaos_llm.js
```

Variables:

- `BASE_URL` (default `http://localhost:8000`)

Los umbrales del enunciado (50 RPS × 10–30 min) se reducen en estos scripts a una **smoke/carga corta** reproducible en CI local; los umbrales P95/P99 se mantienen como `thresholds` de k6.
