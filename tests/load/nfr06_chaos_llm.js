/**
 * NFR-06 · Tolerancia a fallos del proveedor LLM (prueba de caos).
 * Umbral: con el LLM caído, los endpoints deterministas responden al 100 % y el
 * RAG responde degradado en ≤ 2 s.
 *
 * setup() activa el caos con POST /ops/llm/caos?caido=true y teardown() lo apaga.
 * El endpoint está cerrado por defecto (V8, Rol C): ejecutar con
 * -e OPS_TOKEN=<ASAMBLEA_OPS_TOKEN>. La pregunta tiene fundamento en el corpus
 * (art. 39 de la Ley 675): con una pregunta sin fundamento el sistema se abstiene
 * antes de llamar al LLM y nunca degrada (revision-humana.md RH-S6). La parte
 * determinista crea y audita una asamblea en cada iteración.
 *
 *   k6 run -e OPS_TOKEN=$ASAMBLEA_OPS_TOKEN tests/load/nfr06_chaos_llm.js
 */
import http from "k6/http";
import { check, sleep } from "k6";
import {
  BASE_URL,
  OPS_HEADERS,
  auditar,
  crearAsamblea,
  crearCopropiedad,
} from "./lib/asamblea.js";

const PREGUNTA = "¿Con cuánta antelación se convoca la asamblea ordinaria?";

export const options = {
  vus: 5,
  duration: __ENV.DURATION || "60s",
  thresholds: {
    "checks{tipo:determinista}": ["rate==1"],
    "checks{tipo:rag}": ["rate==1"],
    "http_req_duration{op:consulta}": ["max<2000"],
    http_req_failed: ["rate==0"],
  },
};

export function setup() {
  const caos = http.post(`${BASE_URL}/ops/llm/caos?caido=true`, null, {
    headers: OPS_HEADERS,
    tags: { op: "setup" },
  });
  if (caos.status !== 200 || caos.json("llm_caido") !== true) {
    throw new Error(`No se pudo activar el caos: ${caos.status} ${caos.body}`);
  }
  return { copropiedadId: crearCopropiedad() };
}

export default function (data) {
  const a = crearAsamblea(data.copropiedadId, false);
  const aud = a.status === 201 ? auditar(a.json("id"), data.copropiedadId) : null;
  check(
    { a, aud },
    {
      "determinista responde": (x) => x.a.status === 201 && x.aud !== null && x.aud.status === 201,
    },
    { tipo: "determinista" }
  );

  const rag = http.post(`${BASE_URL}/consultas`, JSON.stringify({ pregunta: PREGUNTA }), {
    headers: { "Content-Type": "application/json" },
    tags: { op: "consulta" },
  });
  check(
    rag,
    {
      "consulta degradada": (r) => r.status === 200 && r.json("degradada") === true,
      "degradada en <= 2 s": (r) => r.timings.duration <= 2000,
    },
    { tipo: "rag" }
  );
  sleep(0.2);
}

export function teardown() {
  http.post(`${BASE_URL}/ops/llm/caos?caido=false`, null, {
    headers: OPS_HEADERS,
    tags: { op: "setup" },
  });
}
