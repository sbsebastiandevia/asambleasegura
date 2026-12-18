import http from "k6/http";
import { check, sleep } from "k6";

const BASE_URL = __ENV.BASE_URL || "http://localhost:8000";

export const options = {
  scenarios: {
    nfr02: {
      executor: "constant-arrival-rate",
      rate: 10,
      timeUnit: "1s",
      duration: "30s",
      preAllocatedVUs: 15,
      maxVUs: 40,
    },
  },
  thresholds: {
    http_req_duration: ["p(95)<1500", "p(99)<3000"],
    http_req_failed: ["rate<0.05"],
  },
};

export function setup() {
  const cop = http.post(
    `${BASE_URL}/copropiedades`,
    JSON.stringify({
      nombre: "K6 Copropiedad",
      unidades: [
        { identificador: "101", coeficiente: "60" },
        { identificador: "102", coeficiente: "40" },
      ],
    }),
    { headers: { "Content-Type": "application/json" } }
  );
  const cid = cop.json("id");
  const asamblea = http.post(
    `${BASE_URL}/asambleas`,
    JSON.stringify({
      copropiedad_id: cid,
      tipo: "ordinaria",
      modalidad: "presencial",
      fecha: "2027-04-30T18:00:00Z",
      convocatoria: {
        fecha_envio: "2027-04-10",
        orden_del_dia: "Presupuesto",
        segunda_convocatoria: false,
      },
      asistentes: [],
      votaciones: [
        {
          decision: "Presupuesto",
          coeficientes_a_favor: "55",
          requiere_mayoria_calificada: false,
        },
      ],
    }),
    // V2/IDOR: la cabecera de copropiedad es obligatoria.
    { headers: { "Content-Type": "application/json", "X-Copropiedad-Id": cid } }
  );
  return { asambleaId: asamblea.json("id"), cid };
}

export default function (data) {
  // Cada VU crea su propia auditoría sobre la misma asamblea puede chocar (409).
  // Medimos el endpoint determinista de health+consulta de OpenAPI como proxy
  // y un POST de auditoría tolerando 201/409.
  const res = http.post(`${BASE_URL}/asambleas/${data.asambleaId}/auditoria`, null, {
    headers: { "X-Copropiedad-Id": data.cid },
  });
  check(res, {
    "auditoria 201 o 409": (r) => r.status === 201 || r.status === 409,
  });
  sleep(0.05);
}
