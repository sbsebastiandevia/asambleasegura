import http from "k6/http";
import { check } from "k6";

const BASE_URL = __ENV.BASE_URL || "http://localhost:8000";

export const options = {
  scenarios: {
    nfr04: {
      executor: "constant-arrival-rate",
      rate: 50,
      timeUnit: "1s",
      duration: "45s",
      preAllocatedVUs: 50,
      maxVUs: 100,
    },
  },
  thresholds: {
    http_reqs: ["rate>=45"],
    http_req_duration: ["p(95)<800"],
    http_req_failed: ["rate<0.01"],
  },
};

export default function () {
  const res = http.get(`${BASE_URL}/health`);
  check(res, { "ok": (r) => r.status === 200 });
}
