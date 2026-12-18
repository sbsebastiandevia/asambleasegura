# Pruebas de carga (k6)

Scripts alineados a NFR-01..NFR-04 y NFR-06 (`docs/specs/sdd/requisitos.md`). Requieren [k6](https://k6.io/) y la API levantada (`docker compose up` o `uvicorn`).

| Script | NFR | Qué hace | Carga y duración por defecto |
|---|---|---|---|
| `nfr01_motor.js` | NFR-01 | Crea una asamblea mínima y la audita (el motor solo se ejecuta por `POST /asambleas/{id}/auditoria`) | 50 iteraciones/s × 10 min |
| `nfr02_auditoria.js` | NFR-02 | Crea una asamblea completa (5 decisiones, 2 de mayoría calificada, acta) y la audita | 20 iteraciones/s × 10 min |
| `nfr03_rag.js` | NFR-03 | `POST /consultas` con una pregunta con fundamento | 5 RPS × 30 s |
| `nfr04_throughput.js` | NFR-04 | Crear + auditar (≈ 52 RPS deterministas); compara el P95 del primer y del último sexto de la prueba | 26 iteraciones/s × 30 min |
| `nfr06_chaos_llm.js` | NFR-06 | Activa el caos del LLM; comprueba que crear/auditar responde al 100 % y que el RAG degrada en ≤ 2 s | 5 VU × 60 s |

Cada iteración crea su propia asamblea: auditar dos veces la misma devuelve 409 y no mide el motor. Los umbrales de latencia se aplican solo a la auditoría (tag `op:auditoria`). Las utilidades comunes están en `lib/asamblea.js`.

```bash
# API en http://localhost:8000
k6 run tests/load/nfr01_motor.js
k6 run tests/load/nfr02_auditoria.js
k6 run tests/load/nfr04_throughput.js
k6 run -e OPS_TOKEN=$ASAMBLEA_OPS_TOKEN tests/load/nfr06_chaos_llm.js  # /ops/llm/caos exige X-Ops-Token

# Humo rápido (cualquier script)
k6 run -e DURATION=30s tests/load/nfr01_motor.js

# NFR-03 (RAG + LLM real): no corre en CI por defecto
# Requiere ASAMBLEA_LLM_PROVEEDOR=gemini y GEMINI_API_KEY en la API
k6 run tests/load/nfr03_rag.js
```

Variables:

- `BASE_URL` (default `http://localhost:8000`)
- `DURATION` (default: la duración del NFR)
- `OPS_TOKEN` (solo nfr06): valor de `ASAMBLEA_OPS_TOKEN` en la API, para `/ops/llm/caos`

Crear y auditar asambleas exige la cabecera `X-Copropiedad-Id` (V2/IDOR); la envían las utilidades de `lib/asamblea.js`.

Conviene reiniciar la API entre scripts: el modo con fakes guarda asambleas y auditorías en memoria.

NFR-03 sigue con 5 RPS × 30 s y solo es válido con el proveedor LLM real; con `simulado` mide la latencia del sistema sin el modelo.
