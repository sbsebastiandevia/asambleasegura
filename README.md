# AsambleaSegura

Pre-auditoría de validez y riesgo de impugnación de asambleas de copropiedad en Colombia (Ley 675 de 2001 y reglamento propio).

**Entregable 2** · rama [`entregable-2`](https://github.com/sbsebastiandevia/asambleasegura/tree/entregable-2) · versión 0.2.0

## Grupo 05

| Integrante | Correo | Responsabilidad técnica |
|---|---|---|
| Sebastián Morales Devia | sebastian.morales@segurosbolivar.com | Arquitectura + Dominio |
| Laura Nataly Cetina Siqueira | lcetina@unal.edu.co | Datos + API |
| Ricardo Santamaria | ricardosantamaria@outlook.com | IA + Skills + RAG |
| Juan David Gonzalez Munoz | judgonzalezmu@unal.edu.co | Calidad + DevOps + Integración |

## Qué hay en el prototipo

- API REST FastAPI con composition root **híbrido**:
  - RF-02 / RF-09 → módulo de conocimiento normativo (LLM simulado + repos en memoria por defecto).
  - Copropiedad / asamblea / auditoría → fakes hasta el motor de dominio.
- Adaptadores LLM (`adapters/llm`) y RAG (`adapters/rag`) con degradación NFR-06.
- PostgreSQL 16 + pgvector en Docker (API/Alembic + pruebas `-m postgres`).
- Pruebas: contratos, integración, `tests/conocimiento_normativo`, `pytest-bdd`, scripts k6.
- Skills E2: `auditoria-hexagonal`, `validacion-rag`.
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
git checkout entregable-2
cp .env.example .env
```

### 2. Levantar con Docker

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

### 4. Pruebas locales

```bash
python -m pip install -e ".[dev,db]"
pytest -m "not postgres and not gemini"
pytest tests/conocimiento_normativo -m simulado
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
```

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
skills/
  auditoria-hexagonal/
  validacion-rag/
docker-compose.yml
.env.example
```

## Documentación de entrega

- Specs E1: `docs/specs/`
- Diseño detallado: `docs/specs/sdd/04-diseno-detallado.md`
- Bitácora IA: `docs/specs/prompt-logbook.md`
- Revisión humana: `skills/revision-humana.md`

## Estado Entregable 2

- [x] Docker Compose + `.env.example`
- [x] Composition root híbrido + logs de correlación
- [x] Conocimiento normativo cableado a RF-02/RF-09
- [x] Skills E2 en CI (`auditoria-hexagonal`, `validacion-rag`)
- [x] Pruebas (contratos, integración, conocimiento, BDD, k6)
- [ ] Motor de dominio real
- [ ] Medición NFR-03 con proveedor LLM real
- [ ] PDF final `grupo-5-e2.pdf` (≤ 20 págs.)
