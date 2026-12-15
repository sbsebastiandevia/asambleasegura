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

- API REST FastAPI (contratos de datos/API) con composition root cableado.
- Motor determinista **fake** en memoria (quórum, mayorías, convocatoria, acta) para demo hasta fusionar el dominio real.
- `FakeLLM` con degradación (NFR-06) hasta el adaptador real de LLM/RAG.
- PostgreSQL 16 + pgvector en Docker (listo para RAG).
- Pruebas: contratos API, integración, `pytest-bdd` sobre los `.feature` de E1, scripts k6.
- Logging con `X-Request-ID` por petición.

Frontera de diseño: lo determinista (coeficientes, quórum, mayorías) **nunca** lo decide el LLM.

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

### 4. Pruebas locales (sin Docker de app)

```bash
python -m pip install -e ".[dev,db]"
pytest
```

### 5. Carga (k6)

Con la API arriba:

```bash
k6 run tests/load/nfr01_motor.js
k6 run tests/load/nfr06_chaos_llm.js
```

Ver `tests/load/README.md`.

### 6. Skills de consistencia (E1)

```bash
python skills/rtm-auditoria/audit_rtm.py --check
python skills/ddd-impacto-bdd/impact_scan.py "segunda convocatoria"
```

Las ≥2 skills nuevas de arquitectura/programación van en `/skills`.

## Estructura relevante

```
src/asambleasegura/
  application/            # puertos y DTOs
  adapters/
    api/                  # FastAPI, middleware, composition root
    db/                   # modelos y migraciones
    fakes/                # fakes temporales (motor + FakeLLM)
tests/
  bdd/                    # pytest-bdd ← docs/specs/features/*.feature
  unit/                   # motor fake
  load/                   # k6 NFR
  test_api_contratos.py
  test_api_integracion.py
docs/specs/               # especificaciones E1 y diseño
skills/                   # skills + revision-humana.md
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
- [x] Composition root + logs de correlación
- [x] Pruebas (contratos, integración, BDD, k6)
- [x] README de arranque
- [ ] Motor de dominio real
- [ ] RAG/LLM real + 2 skills nuevas
- [ ] PDF final `grupo-5-e2.pdf` (≤ 20 págs.)
