/**
 * NFR-03 · Latencia de consulta RAG + LLM.
 * Requiere proveedor real (ASAMBLEA_LLM_PROVEEDOR=gemini + GEMINI_API_KEY)
 * y API levantada. No forma parte del gate de CI por defecto.
 *
 *   k6 run -e BASE_URL=http://localhost:8000 tests/load/nfr03_rag.js
 */
import http from "k6/http";
import { check, sleep } from "k6";

const BASE_URL = __ENV.BASE_URL || "http://localhost:8000";

export const options = {
  scenarios: {
    rag: {
      executor: "constant-arrival-rate",
      rate: 5,
      timeUnit: "1s",
      duration: "30s",
      preAllocatedVUs: 5,
      maxVUs: 10,
    },
  },
  thresholds: {
    http_req_failed: ["rate<0.05"],
    http_req_duration: ["p(95)<8000", "p(99)<15000"],
  },
};

export default function () {
  const res = http.post(
    `${BASE_URL}/consultas`,
    JSON.stringify({
      pregunta: "¿Con cuánta antelación se convoca la asamblea ordinaria?",
    }),
    { headers: { "Content-Type": "application/json" } }
  );
  check(res, { "consulta 200": (r) => r.status === 200 });
  sleep(0.1);
}
