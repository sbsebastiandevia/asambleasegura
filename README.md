# AsambleaSegura

Pre-auditoría de validez y riesgo de impugnación de asambleas de copropiedad en Colombia (Ley 675 de 2001 y reglamento propio).

**Entregable 3** · rama [`entregable-3`](https://github.com/sbsebastiandevia/asambleasegura/tree/entregable-3) · tag [`v1.0.0`](https://github.com/sbsebastiandevia/asambleasegura/releases/tag/v1.0.0) · versión 1.0.0

## Grupo 05

| Integrante | Correo | Responsabilidad técnica (E3) |
|---|---|---|
| Sebastián Morales Devia | sebastian.morales@segurosbolivar.com | Rol A — Pruebas del sistema y cobertura |
| Laura Nataly Cetina Siqueira | lcetina@unal.edu.co | Rol B — Evals, Golden Dataset y Graders |
| Ricardo Santamaria | ricardosantamaria@outlook.com | Rol C — Seguridad del código generado |
| Juan David Gonzalez Munoz | judgonzalezmu@unal.edu.co | Rol D — Skills nuevas, revisión humana y DevOps |

## Qué hay en el prototipo

- API REST FastAPI con composition root **híbrido**:
  - RF-02 / RF-09 → módulo de conocimiento normativo (LLM simulado + repos en memoria por defecto).
  - Copropiedad / asamblea / auditoría → fakes hasta el motor de dominio.
- Adaptadores LLM (`adapters/llm`) y RAG (`adapters/rag`) con degradación NFR-06.
- PostgreSQL 16 + pgvector en Docker (API/Alembic + pruebas `-m postgres`).
- Pruebas: contratos, integración, `tests/conocimiento_normativo`, `pytest-bdd`, scripts k6, scaffold `tests/security/`.
- Skills E1–E3: `ddd-impacto-bdd`, `rtm-auditoria`, `auditoria-hexagonal`, `validacion-rag`, **`edge-case-gen`**, **`sec-audit`**.
- Scaffold de evals: `evals/golden_dataset`, `evals/graders`, `evals/reports`.
- Logging con `X-Request-ID`.

Frontera de diseño: lo determinista (coeficientes, quórum, mayorías) **nunca** lo decide el LLM.

## Variables de entorno (resumen)

| Variable | Uso |
|---|---|
| `DATABASE_URL` | SQLAlchemy / Alembic (`postgresql+psycopg://…`) |
| `ASAMBLEA_DATABASE_URL` | Opcional. DSN psycopg del conocimiento (sin `+psycopg`). Si falta → memoria |
| `TEST_DATABASE_URL` | Pruebas `pytest -m postgres` |
| `ASAMBLEA_LLM_PROVEEDOR` | `simulado` \| `gemini` |
| `GEMINI_API_KEY` / `GEMINI_MODEL` | Solo con proveedor Gemini |
| `USE_FAKE_USE_CASES` | Fakes de copropiedad/asamblea/auditoría |

Ver `.env.example`.

## Arranque desde cero

### Requisitos

- Docker / Docker Compose
- Python 3.12+ (para pruebas locales)
- k6 (opcional, pruebas de carga)

### 1. Clonar y entrar a la rama

```bash
git clone https://github.com/sbsebastiandevia/asambleasegura.git
cd asambleasegura
git checkout entregable-3
cp .env.example .env
```

### 2. Levantar con Docker (un solo comando)

```bash
docker compose up --build
```

- API: http://localhost:8000
- OpenAPI: http://localhost:8000/docs
- Health: http://localhost:8000/health
- Postgres: `localhost:5432` (user/pass/db: `asamblea` / `asamblea` / `asambleasegura`)

### 3. Probar el flujo (ejemplo)

```bash
curl -s http://localhost:8000/health

curl -s -X POST http://localhost:8000/copropiedades \
  -H "Content-Type: application/json" \
  -d '{"nombre":"Torre Demo","unidades":[{"identificador":"101","coeficiente":"60"},{"identificador":"102","coeficiente":"40"}]}'
```

### 4. Pruebas locales (software + cobertura)

```bash
python -m pip install -e ".[dev,db]"
pytest -m "not postgres and not gemini" --cov=asambleasegura --cov-report=term-missing --cov-fail-under=80
pytest tests/conocimiento_normativo -m simulado
# Seguridad negativa (Rol C completa tests/security/):
pytest tests/security -q
# Con Postgres del compose:
# TEST_DATABASE_URL=postgresql://asamblea:asamblea@localhost:5432/asambleasegura pytest -m postgres
```

Demo CLI del conocimiento:

```bash
PYTHONPATH=src python -m asambleasegura.adapters.cli_conocimiento demo
# o: asamblea-normativa demo
```

### 5. Carga (k6)

```bash
k6 run tests/load/nfr01_motor.js
k6 run tests/load/nfr06_chaos_llm.js
# NFR-03 requiere LLM real; no es gate de CI:
# k6 run tests/load/nfr03_rag.js
```

Ver `tests/load/README.md`.

### 6. Skills

```bash
python skills/rtm-auditoria/audit_rtm.py --check
python skills/ddd-impacto-bdd/impact_scan.py "segunda convocatoria"
python skills/auditoria-hexagonal/audit_hexagonal.py src/asambleasegura
PYTHONPATH=src python skills/validacion-rag/validar_rag.py
# E3 — calidad / seguridad:
python skills/edge-case-gen/edge_case_gen.py tests
python skills/sec-audit/sec_audit.py .
```

### 7. Pipeline de evals

```bash
# Cuando Rol B aterrice los graders:
python evals/graders/determinista/grade.py
python evals/graders/llm_judge/judge.py
# Reportes en evals/reports/
```

Ver `evals/README.md`.

## Estructura relevante

```
src/asambleasegura/
  domain/conocimiento_normativo/
  ports/
  application/            # puertos API + casos de conocimiento
  adapters/
    api/                  # FastAPI, bridge RF-02/09, composition root
    llm/                  # Gemini, FakeLLM, resiliencia
    rag/                  # embeddings, repos memoria/pgvector
    fakes/                # motor + store (hasta dominio real)
    composicion_conocimiento.py
    cli_conocimiento.py
corpus/
tests/
  bdd/
  conocimiento_normativo/
  load/
  security/               # ≥15 negativas (Rol C)
evals/
  golden_dataset/
  graders/{determinista,llm_judge}/
  reports/
skills/
  auditoria-hexagonal/
  validacion-rag/
  edge-case-gen/          # E3 calidad
  sec-audit/              # E3 seguridad
docker-compose.yml
.env.example
```

## Documentación de entrega

- Specs: `docs/specs/`
- Diseño detallado: `docs/specs/sdd/04-diseno-detallado.md`
- Bitácora IA: `docs/specs/prompt-logbook.md`
- Revisión humana: `skills/revision-humana.md`
- Borrador informe E3: `docs/entrega3/grupo-5-e3-borrador.md` (+ `.docx`)

## Estado Entregable 3

- [x] Rama `entregable-3` + scaffold `evals/` y `tests/security/`
- [x] Skills E3 `edge-case-gen` y `sec-audit` + evidencia
- [x] CI con cobertura ≥80 %, ruff/bandit, skills E1–E3 y enganche de graders
- [x] README actualizado (este archivo)
- [x] Docker Compose + `.env.example` (heredado de E2)
- [ ] Motor de dominio real (Rol A)
- [ ] Golden Dataset + graders (Rol B)
- [ ] ≥15 pruebas de seguridad + modelado de amenazas (Rol C)
- [ ] Informe DOCX cerrado → export PDF `grupo-5-e3.pdf` (≤ 25 págs.)
