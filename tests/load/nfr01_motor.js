/**
 * NFR-01 · Latencia del motor determinista de quórum y mayorías.
 * Umbral: P95 ≤ 300 ms y P99 ≤ 800 ms a 50 RPS durante 10 min.
 *
 * El motor solo se ejecuta por HTTP a través de POST /asambleas/{id}/auditoria.
 * Cada iteración crea una asamblea mínima (una votación) y la audita, de modo que
 * cada auditoría ejecuta el motor. Los umbrales se aplican solo a la auditoría
 * (tag op:auditoria); la creación de la asamblea es carga adicional.
 *
 *   k6 run tests/load/nfr01_motor.js                    # 10 min (NFR)
 *   k6 run -e DURATION=30s tests/load/nfr01_motor.js    # humo
 */
import { check } from "k6";
import { auditar, crearAsamblea, crearCopropiedad } from "./lib/asamblea.js";

export const options = {
  scenarios: {
    nfr01: {
      executor: "constant-arrival-rate",
      rate: 50,
      timeUnit: "1s",
      duration: __ENV.DURATION || "10m",
      preAllocatedVUs: 50,
      maxVUs: 200,
    },
  },
  thresholds: {
    "http_req_duration{op:auditoria}": ["p(95)<300", "p(99)<800"],
    "http_req_failed{op:auditoria}": ["rate<0.01"],
    "http_req_failed{op:crear_asamblea}": ["rate<0.01"],
    dropped_iterations: ["count<1"],
  },
};

export function setup() {
  return { copropiedadId: crearCopropiedad() };
}

export default function (data) {
  const a = crearAsamblea(data.copropiedadId, false);
  if (!check(a, { "asamblea 201": (r) => r.status === 201 })) return;
  const res = auditar(a.json("id"), data.copropiedadId);
  check(res, { "auditoria 201": (r) => r.status === 201 });
}
