/**
 * NFR-04 · Throughput sostenido.
 * Umbral: ≥ 50 RPS en endpoints deterministas durante 30 min, sin que el P95
 * empeore más del 20 %.
 *
 * Cada iteración hace dos peticiones deterministas (crear asamblea + auditarla):
 * 26 iteraciones/s ≈ 52 RPS. Las auditorías del primer y del último sexto de la
 * prueba (5 min de 30) llevan el tag fase:inicio / fase:final para comparar el P95.
 * k6 no calcula esa razón; se compara a mano con los dos P95 del resumen.
 *
 *   k6 run tests/load/nfr04_throughput.js                    # 30 min (NFR)
 *   k6 run -e DURATION=60s tests/load/nfr04_throughput.js    # humo
 */
import { check } from "k6";
import exec from "k6/execution";
import { auditar, crearAsamblea, crearCopropiedad } from "./lib/asamblea.js";

export const options = {
  scenarios: {
    nfr04: {
      executor: "constant-arrival-rate",
      rate: 26,
      timeUnit: "1s",
      duration: __ENV.DURATION || "30m",
      preAllocatedVUs: 30,
      maxVUs: 200,
    },
  },
  thresholds: {
    http_reqs: ["rate>=50"],
    http_req_failed: ["rate<0.01"],
    "http_req_duration{op:auditoria}": ["p(95)<300"],
    "http_req_duration{op:auditoria,fase:inicio}": ["p(95)<300"],
    "http_req_duration{op:auditoria,fase:final}": ["p(95)<300"],
    dropped_iterations: ["count<1"],
  },
};

export function setup() {
  return { copropiedadId: crearCopropiedad() };
}

function fase() {
  const p = exec.scenario.progress;
  if (p < 1 / 6) return "inicio";
  if (p > 5 / 6) return "final";
  return "medio";
}

export default function (data) {
  const a = crearAsamblea(data.copropiedadId, false);
  if (!check(a, { "asamblea 201": (r) => r.status === 201 })) return;
  const res = auditar(a.json("id"), data.copropiedadId, { fase: fase() });
  check(res, { "auditoria 201": (r) => r.status === 201 });
}
