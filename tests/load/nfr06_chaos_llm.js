import http from "k6/http";
import { check, sleep } from "k6";

const BASE_URL = __ENV.BASE_URL || "http://localhost:8000";
// V8: /ops/llm/caos está cerrado por defecto. Ejecutar con -e OPS_TOKEN=<ASAMBLEA_OPS_TOKEN>.
const OPS = { headers: { "X-Ops-Token": __ENV.OPS_TOKEN || "" } };

export const options = {
  vus: 5,
  duration: "20s",
  thresholds: {
    http_req_failed: ["rate<0.05"],
    checks: ["rate>0.95"],
  },
};

export function setup() {
  http.post(`${BASE_URL}/ops/llm/caos?caido=true`, null, OPS);
}

export default function () {
  const det = http.get(`${BASE_URL}/health`);
  check(det, { "determinista ok": (r) => r.status === 200 });

  const rag = http.post(
    `${BASE_URL}/consultas`,
    JSON.stringify({ pregunta: "prueba degradacion" }),
    { headers: { "Content-Type": "application/json" } }
  );
  check(rag, {
    "consulta degradada": (r) => r.status === 200 && r.json("degradada") === true,
  });
  sleep(0.2);
}

export function teardown() {
  http.post(`${BASE_URL}/ops/llm/caos?caido=false`, null, OPS);
}
