# Estado del proyecto — AsambleaSegura

**Grupo 05** · versión 0.1.0 · resumen generado el 2025-02-14

> Pre-auditoría de validez y riesgo de impugnación de asambleas de copropiedad en Colombia,
> contra la Ley 675 de 2001 y el reglamento propio de cada copropiedad.

## 1. Dónde estamos

El proyecto va en su segundo entregable. La rama de trabajo es `entregable-2`, sincronizada
con `origin/entregable-2` y con el árbol de trabajo limpio (sin cambios pendientes). La rama
`main` conserva el Entregable 1 con la etiqueta `v0.1.0`.

- **Entregable 1 (en `main`, tag `v0.1.0`):** especificación completa del dominio y los
  requisitos.
- **Entregable 2 (en `entregable-2`):** capa de datos, contratos de la API REST, contratos
  de eventos de dominio y diagramas adicionales. Aporte de Laura Cetina.

### Verificaciones que pasan hoy

| Verificación | Resultado |
|---|---|
| Pruebas de contrato de la API (`pytest`) | 6/6 pasan |
| Auditoría de la RTM (`audit_rtm.py --check`) | 19 requisitos · 35 escenarios · cobertura 19/19, sin inconsistencias |

## 2. Qué se completó en el Entregable 1 (especificación)

Todo en `docs/specs/`:

- **Contexto y alcance** (`00-contexto-y-alcance.md`): el problema (nulidad e impugnación de
  decisiones por fallas de quórum, mayorías o convocatoria), la solución, lo que queda fuera
  de alcance y la arquitectura hexagonal propuesta.
- **Evidencia de inexistencia** (`01-evidencia-inexistencia.md`): matriz de competidores y
  las brechas que justifican el proyecto (B-01 a B-04).
- **Modelo de dominio DDD** (`02-dominio-ddd.md`): cuatro bounded contexts (Copropiedad,
  Gobernanza de Asamblea, Conocimiento Normativo, Auditoría de Validez), lenguaje ubicuo y
  agregados.
- **Requisitos** (`sdd/requisitos.md`): requisitos funcionales (RF-01..RF-10), NFR
  cuantitativos y ambigüedades legales abiertas (A-01..A-05).
- **Criterios de aceptación** (`features/*.feature`): 35 escenarios Gherkin sobre
  convocatoria, quórum y mayorías, acta e impugnación, reglamento y NFR.
- **Trazabilidad** (`rtm.csv`): matriz que liga requisitos con escenarios.
- **Dos skills validadas** (`skills/`): análisis de impacto DDD/BDD y auditoría de la RTM.
- **Bitácora y hallazgos** (`prompt-logbook.md`, `hallazgos.md`): registro del uso de IA y
  de los defectos y lecciones.

## 3. Qué se agregó en el Entregable 2 (datos y API)

Código en `src/asambleasegura/`, generado con IA y revisado. Sigue siendo una entrega de
diseño e implementación de contratos; no hay despliegue ni mediciones de rendimiento reales.

### Modelo de datos
- `adapters/db/models.py`: modelos SQLAlchemy 2.x de los cuatro agregados (Copropiedad,
  Reglamento versionado, Asamblea, Auditoría de validez) sobre PostgreSQL 16 + pgvector.
  Incluye los invariantes del dominio: los coeficientes suman 100 % (± 0,01), umbral ≤ 70 %,
  cita obligatoria no vacía e inmutabilidad de la auditoría emitida.
- `adapters/db/alembic/versions/0001_inicial.py`: migración inicial con el esquema y los
  triggers de las invariantes que no caben en un `CHECK` de fila.

### Contratos de la API REST
- `adapters/api/schemas.py` y `adapters/api/routers/`: esquemas Pydantic y routers FastAPI
  de los **8 endpoints** que cubren RF-01..RF-10. Los routers no acceden a la base de datos
  directamente; dependen de puertos inyectables (arquitectura hexagonal).
- `adapters/api/dependencies.py`, `errors.py`, `mappers.py`: inyección de dependencias,
  traducción de errores de dominio a códigos HTTP (404, 409, 422) y mapeo DTO ↔ esquema.
- `application/ports.py`, `dto.py`, `exceptions.py`: puertos de casos de uso, DTOs y
  excepciones de la capa de aplicación.
- `docs/entrega2/openapi.json`: especificación OpenAPI exportada.

### Contratos de eventos de dominio
- `sdd/04-diseno-detallado.md`: fichas de los tres eventos (`ReglamentoCargado`,
  `ReglaConfirmada`, `AuditoriaEmitida`) como contratos de diseño. Hoy la coordinación es
  orquestación directa; no existe aún un event bus. El documento registra siete
  inconsistencias detectadas (I-1..I-7) y cómo se resolvió cada una.

### Diagramas nuevos
- `diagrams/er-modelo-datos.mmd` (entidad-relación) y tres de secuencia:
  `seq-carga-reglas`, `seq-auditoria-completa`, `seq-consulta-rag`. Varios con PNG renderizado.

### Pruebas
- `tests/test_api_contratos.py`: pruebas de contrato que sustituyen los casos de uso por
  fakes (vía `app.dependency_overrides`), demostrando que los routers dependen de puertos y
  no de la base de datos. Cubren creación de copropiedad, validación de coeficientes (100 %
  y tolerancia), traducción de errores a 404/409 y la exigencia de cita en cada hallazgo.

## 4. Lo que falta y los riesgos abiertos

Pendientes heredados del Entregable 1 (según el README):
- Verificación de la Ley 675 contra el texto oficial.
- Entregable final en PDF.

Pendientes de diseño registrados en `04-diseno-detallado.md §8`:
- Mecanismo de entrega de los eventos (síncrono orquestado vs. cola diferida) y garantía de
  idempotencia del consumo.
- Nombre definitivo del evento `ReglamentoCargado` frente al DTO homónimo.
- Reflejar los eventos en el `context-map.mmd`.

Ambigüedades legales abiertas sin resolver: A-01..A-05 (p. ej. la sentencia C-522 de 2002,
"una unidad, un voto", hoy fuera de alcance).

## 5. Historial de commits

```
b0fc062 feat(datos-api): modelo de datos, contratos de API y diagramas (Entregable 2)
1b6cae4 (tag v0.1.0, main) Completa aporte del equipo y etiqueta tecnicas en la bitacora; ignora PDFs
be6eca3 Revise group name and list team members
0def8b3 Actualiza el README
d2684d8 Ajusta titulo y textos de contexto
d7131a8 Agrega diagramas, RTM, evidencias y las dos skills
0f4a999 Agrega requisitos, escenarios Gherkin, hallazgos y bitacora
6df2836 Agrega documentacion de la Entrega 1
5601ea9 Inicializa el repositorio
```
