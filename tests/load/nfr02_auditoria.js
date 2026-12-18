/**
 * NFR-02 · Latencia de la auditoría completa determinista.
 * Umbral: P95 ≤ 1.500 ms y P99 ≤ 3.000 ms a 20 RPS durante 10 min.
 *
 * Cada iteración crea una asamblea completa (cinco decisiones, dos de mayoría
 * calificada, y acta) y la audita una sola vez. Antes el script repetía la
 * auditoría sobre la misma asamblea: la API respondía 409 y no se medía el motor
 * (revision-humana.md RH-S5). Los umbrales se aplican solo a la auditoría.
 * La cabecera X-Copropiedad-Id (V2/IDOR, Rol C) la envían las utilidades de lib/.
 *
 *   k6 run tests/load/nfr02_auditoria.js                    # 10 min (NFR)
 *   k6 run -e DURATION=30s tests/load/nfr02_auditoria.js    # humo
 */
import { check } from "k6";
import { auditar, crearAsamblea, crearCopropiedad } from "./lib/asamblea.js";

export const options = {
  scenarios: {
    nfr02: {
      executor: "constant-arrival-rate",
      rate: 20,
      timeUnit: "1s",
      duration: __ENV.DURATION || "10m",
      preAllocatedVUs: 20,
      maxVUs: 100,
    },
  },
  thresholds: {
    "http_req_duration{op:auditoria}": ["p(95)<1500", "p(99)<3000"],
    "http_req_failed{op:auditoria}": ["rate<0.01"],
    "http_req_failed{op:crear_asamblea}": ["rate<0.01"],
    dropped_iterations: ["count<1"],
  },
};

export function setup() {
  return { copropiedadId: crearCopropiedad() };
}

export default function (data) {
  const a = crearAsamblea(data.copropiedadId, true);
  if (!check(a, { "asamblea 201": (r) => r.status === 201 })) return;
  const res = auditar(a.json("id"), data.copropiedadId);
  check(res, {
    "auditoria 201": (r) => r.status === 201,
    "informe completo y citado": (r) => {
      if (r.status !== 201) return false;
      const informe = r.json();
      const decisiones = informe.veredictos_por_decision || [];
      const hallazgos = (informe.hallazgos_generales || []).concat(
        ...decisiones.map((d) => d.hallazgos || [])
      );
      return decisiones.length === 5 && hallazgos.every((h) => !!h.cita);
    },
  });
}
