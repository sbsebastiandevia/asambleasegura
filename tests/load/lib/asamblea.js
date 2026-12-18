// Utilidades compartidas por los scripts k6 que ejercitan el motor determinista.
// Cada iteración crea su propia asamblea para que la auditoría ejecute el motor
// (repetir la auditoría sobre la misma asamblea devuelve 409 y no mide el motor).
import http from "k6/http";

export const BASE_URL = __ENV.BASE_URL || "http://localhost:8000";
const JSON_HEADERS = { "Content-Type": "application/json" };
// V2/IDOR (Rol C): crear y auditar asambleas exige la cabecera de la copropiedad.
const HEADER_COPROPIEDAD = "X-Copropiedad-Id";
// V8 (Rol C): /ops/llm/caos está cerrado por defecto. Ejecutar con -e OPS_TOKEN=<ASAMBLEA_OPS_TOKEN>.
export const OPS_HEADERS = { "X-Ops-Token": __ENV.OPS_TOKEN || "" };

export function crearCopropiedad() {
  const res = http.post(
    `${BASE_URL}/copropiedades`,
    JSON.stringify({
      nombre: "K6 Copropiedad",
      unidades: [
        { identificador: "101", coeficiente: "60" },
        { identificador: "102", coeficiente: "40" },
      ],
    }),
    { headers: JSON_HEADERS, tags: { op: "setup" } }
  );
  if (res.status !== 201) {
    throw new Error(`POST /copropiedades devolvió ${res.status}: ${res.body}`);
  }
  return res.json("id");
}

// Asamblea mínima: una votación ordinaria (quórum + mayoría simple).
function cuerpoMinimo(copropiedadId) {
  return {
    copropiedad_id: copropiedadId,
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
      { decision: "Presupuesto", coeficientes_a_favor: "55", requiere_mayoria_calificada: false },
    ],
  };
}

// Asamblea completa: varias decisiones (incluida una de mayoría calificada) y acta.
function cuerpoCompleto(copropiedadId) {
  const cuerpo = cuerpoMinimo(copropiedadId);
  cuerpo.convocatoria.orden_del_dia =
    "Presupuesto; Estados financieros; Elección de administrador; Reforma del reglamento; Obras";
  cuerpo.votaciones = [
    { decision: "Presupuesto", coeficientes_a_favor: "55", coeficientes_en_contra: "30" },
    { decision: "Estados financieros", coeficientes_a_favor: "62", coeficientes_abstencion: "8" },
    { decision: "Elección de administrador", coeficientes_a_favor: "48", coeficientes_en_contra: "40" },
    {
      decision: "Reforma del reglamento",
      coeficientes_a_favor: "72",
      requiere_mayoria_calificada: true,
    },
    { decision: "Obras", coeficientes_a_favor: "66", requiere_mayoria_calificada: true },
  ];
  cuerpo.acta = {
    fecha_publicacion: "2027-05-15",
    contenido: "Acta de la asamblea ordinaria con las cinco decisiones del orden del día.",
    firmas: { presidente: "firmada", secretario: "firmada" },
  };
  return cuerpo;
}

export function crearAsamblea(copropiedadId, completa = false) {
  const cuerpo = completa ? cuerpoCompleto(copropiedadId) : cuerpoMinimo(copropiedadId);
  return http.post(`${BASE_URL}/asambleas`, JSON.stringify(cuerpo), {
    headers: Object.assign({ [HEADER_COPROPIEDAD]: copropiedadId }, JSON_HEADERS),
    tags: { op: "crear_asamblea" },
  });
}

export function auditar(asambleaId, copropiedadId, tagsExtra = {}) {
  return http.post(`${BASE_URL}/asambleas/${asambleaId}/auditoria`, null, {
    headers: { [HEADER_COPROPIEDAD]: copropiedadId },
    tags: Object.assign({ op: "auditoria" }, tagsExtra),
  });
}
