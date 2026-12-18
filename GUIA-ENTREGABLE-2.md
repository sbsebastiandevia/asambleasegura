# Guía paso a paso · Entregable 2 · AsambleaSegura (Grupo 05)

Guía operativa para convertir la especificación de la Entrega 1 en **arquitectura + diseño detallado + prototipo funcional** con código 100 % generado por IA.

- **Fecha límite:** lunes 7 de diciembre de 2026, 23:59 (COT).
- **Entregables:** (1) PDF `grupo-5-e2.pdf` de máximo 20 páginas con 7 secciones; (2) repositorio público con rama `entregable-2`.
- **Regla dura:** el 100 % del código y las configuraciones se genera con IA bajo supervisión humana. Prohibido escribir código a mano. Hay que dejar evidencia de esto.

> Antes de empezar, lee una vez `Entregable 2 proyecto.txt` (el enunciado) y los documentos de la Entrega 1 en `docs/specs/`. Esta guía se apoya en ellos.

---

## 0. Qué ya tenemos (punto de partida de la Entrega 1)

Esto NO hay que reinventarlo; el Entregable 2 lo convierte en código y diseño.

| Insumo | Archivo | Para qué sirve en E2 |
|---|---|---|
| Problema y alcance | `docs/specs/00-contexto-y-alcance.md` | Sección 2 del PDF (resumen del sistema) |
| Bounded contexts y agregados (DDD) | `docs/specs/02-dominio-ddd.md` | Base de la organización de módulos y del esquema de BD |
| Requisitos funcionales (RF-01..RF-11) | `docs/specs/sdd/requisitos.md` | Qué debe hacer el prototipo |
| NFRs cuantitativos (NFR-01..NFR-08) | `docs/specs/sdd/requisitos.md` | Metas de rendimiento para justificar la arquitectura |
| Escenarios Gherkin (35) | `docs/specs/features/*.feature` | Base de las pruebas automáticas |
| Diagrama de arquitectura (hexagonal) | `docs/specs/diagrams/arquitectura.mmd` | Punto de partida del diagrama de arquitectura |
| Flujo de auditoría | `docs/specs/diagrams/flujo-auditoria.mmd` | Base de uno de los diagramas de secuencia |
| 2 skills de la Entrega 1 | `skills/ddd-impacto-bdd/`, `skills/rtm-auditoria/` | NO cuentan para E2; hay que crear 2 nuevas de arquitectura/programación |

**Decisión de diseño ya tomada y que hay que respetar en el código:** separar lo determinista (quórum, mayorías, convocatoria, acta → motor de reglas, nunca el LLM) de lo generativo (leer reglamento, explicar, consultar → IA con humano en el circuito).

---

## 1. Qué pide exactamente el Entregable 2

### 1.1. El PDF `grupo-5-e2.pdf` (máx. 20 páginas, 7 secciones exactas)

> El enunciado numera 7 secciones pero lista 6 títulos. Mantener los 6 títulos tal cual y añadir como primera sección "Equipo y Roles". Confirmar la numeración con el docente si hay duda.

1. **Equipo y Roles** — Grupo 05, nombres completos, correos institucionales y qué parte técnica lideró cada uno de los 4 integrantes.
2. **Resumen del Sistema y Prototipo** — nombre del proyecto, funcionalidades operativas ya implementadas y enlace al repo en la rama `entregable-2`.
3. **Arquitectura del Sistema** — organización de los dominios de la Entrega 1 en módulos/servicios, diagramas, **5 decisiones clave** de arquitectura y **tabla comparativa** contra las metas de rendimiento (NFRs).
4. **Diseño Detallado** — esquema de base de datos, contratos de APIs y eventos, y **diagramas de secuencia de al menos 3 flujos**.
5. **Construcción con IA y Revisión Humana** — evidencia de que el 100 % del código lo generó la IA, explicación de las **≥2 skills nuevas** de arquitectura/programación y reporte de errores de la IA corregidos por el equipo.
6. **Limitaciones de la IA, Hallazgos y Lecciones Aprendidas** — análisis crítico con evidencia (pérdida de contexto, ruptura de reglas de diseño, errores de integración, pruebas engañosas), diferencias entre lo diseñado y lo generado, y las partes más difíciles.

### 1.2. El repositorio (rama `entregable-2`)

- Todo el código fuente del prototipo funcional (100 % IA).
- Archivos para levantarlo fácil: `docker-compose.yml` y `.env.example`.
- Carpeta `/skills` con las ≥2 skills nuevas y el registro de revisión humana.
- Todas las pruebas automáticas.
- `README.md` con instrucciones para instalar, ejecutar y probar desde cero.

---

## 2. Decisiones técnicas recomendadas (acuérdenlas en la reunión inicial)

Para no bloquearse, esta es una propuesta de stack coherente con lo ya diseñado. El equipo la puede cambiar, pero decídanla ANTES de generar código.

| Tema | Propuesta | Por qué |
|---|---|---|
| Lenguaje/runtime | **Python 3.12 + FastAPI** | Las 2 skills de E1 ya son Python; FastAPI da OpenAPI automático (sirve para los contratos de API) |
| Arquitectura | **Hexagonal / puertos y adaptadores** (un solo servicio modular, no microservicios) | Ya está en `arquitectura.mmd`; evita complejidad de red innecesaria para un prototipo |
| Base de datos | **PostgreSQL 16 + pgvector** | Ya decidido en E1 para el RAG |
| LLM | **Adaptador intercambiable** (puerto `LLMProvider`) con una implementación real y una `FakeLLM` para pruebas | Cumple NFR-06 (si el LLM falla, lo determinista sigue) |
| Comunicación | **REST** (síncrono) + eventos de dominio internos | El MCP puede quedar como adaptador adicional o fuera de alcance del prototipo |
| Contenedores | **Docker Compose** (app + postgres) | Requisito del entregable |
| Pruebas | **pytest** + **pytest-bdd** (reusa los `.feature`) + **k6** para carga (NFRs) | Reutiliza los 35 escenarios Gherkin |

> Si el equipo prefiere no implementar el RAG/LLM real por tiempo, se puede dejar el motor determinista 100 % funcional + el adaptador LLM con una implementación simulada y documentar el RAG como "parcialmente implementado". Lo determinista es el núcleo y es lo que no puede faltar.

---

## 3. División del trabajo para 4 personas

Integrantes (de `README.md`):

- Sebastián Morales Devia — sebastian.morales@segurosbolivar.com
- Laura Nataly Cetina Siqueira — lcetina@unal.edu.co
- Ricardo Santamaria — ricardosantamaria@outlook.com
- Juan David Gonzalez Munoz — judgonzalezmu@unal.edu.co

La división es por **capas de la arquitectura hexagonal**, para que cada quien tenga una frontera clara y los acoples sean por contratos. Asignen los nombres a los roles en la reunión inicial; abajo hay una propuesta.

| Rol | Responsable técnico (propuesto) | Alcance principal | Contribución al PDF |
|---|---|---|---|
| **A · Arquitectura + Dominio** | Sebastián (ya lideró E1) | Diseño hexagonal, módulos/fronteras, motor de reglas determinista (quórum, mayorías, convocatoria, acta), diagramas de arquitectura, 5 decisiones + tabla comparativa | Secciones 3 y parte de 4 |
| **B · Datos + API** | Laura | Esquema PostgreSQL + pgvector, migraciones, contratos de API REST (OpenAPI), contratos de eventos, diagramas de secuencia | Sección 4 (diseño detallado) |
| **C · IA + Skills + RAG** | Ricardo | Adaptador LLM intercambiable, flujo RAG (extraer reglas con cita + humano en el circuito), las **2 skills nuevas** de arquitectura/programación, informe de revisión humana | Secciones 5 y 6 |
| **D · Calidad + DevOps + Integración** | Juan David | Docker Compose, `.env.example`, pruebas (pytest-bdd desde los `.feature`, k6 para NFRs), logs y manejo de errores transversal, README, integración final y armado del PDF | Secciones 1, 2 y coordinación del PDF |

**Reglas de colaboración:**

- Nadie escribe código a mano. Todo sale de la IA (Kiro u otra) y se registra el prompt y la corrección en la bitácora.
- Primero se acuerdan los **contratos** (interfaces de los puertos, esquema de BD, forma de los endpoints). Con eso cada rol trabaja en paralelo sin bloquear al otro.
- Cada rol mantiene su parte de la **bitácora** (`docs/specs/prompt-logbook.md`) y del **informe de revisión humana** (`skills/revision-humana.md`).
- Integración y PR a `entregable-2` en pares (quien escribe no aprueba su propio PR).

---

## 4. Plan por fases (con pasos explícitos)

### Fase 0 · Preparación del repositorio (todos, día 1)

**Paso 0.1 — Crear la rama `entregable-2`.**
```powershell
git checkout -b entregable-2
git push -u origin entregable-2
```
Verificar que el repo sea **público** (requisito del entregable).

**Paso 0.2 — Crear la estructura de carpetas del prototipo.** Propuesta:
```
asambleasegura/
  src/asambleasegura/
    domain/           # motor determinista: quórum, mayorías, convocatoria, acta (Rol A)
    application/      # casos de uso / orquestación del agente (Rol A + C)
    ports/            # interfaces: LLMProvider, Repositorio, etc. (Rol A)
    adapters/
      api/            # FastAPI, routers, esquemas Pydantic (Rol B)
      db/             # repositorios PostgreSQL, modelos, migraciones (Rol B)
      llm/            # adaptador real + FakeLLM (Rol C)
      rag/            # extracción de reglas con cita (Rol C)
  tests/
    bdd/              # pytest-bdd que consume docs/specs/features/*.feature (Rol D)
    unit/             # pruebas del motor determinista (Rol A)
    load/             # scripts k6 para NFRs (Rol D)
  skills/
    <skill-nueva-1>/  # Rol C
    <skill-nueva-2>/  # Rol C
    revision-humana.md
  docs/specs/         # ya existe (Entrega 1)
  docker-compose.yml  # Rol D
  .env.example        # Rol D
  pyproject.toml      # Rol D
  README.md           # actualizar (Rol D)
```

**Paso 0.3 — Acordar los contratos (reunión de 1 h).** Definir y escribir, aunque sea vacíos:
- Interfaces de los puertos (`LLMProvider`, `CopropiedadRepository`, `AuditoriaRepository`).
- Lista de endpoints REST (ver sección 4, Fase 3).
- Esquema de BD de alto nivel (tablas por agregado).

Con los contratos congelados, las fases siguientes van en paralelo.

---

### Fase 1 · Arquitectura (Rol A, para la Sección 3 del PDF)

**Paso 1.1 — Organización de módulos y fronteras.** Partir de los 4 bounded contexts de `02-dominio-ddd.md` (Auditoría de Validez = núcleo, Gobernanza, Copropiedad, Conocimiento Normativo) y explicar, en un documento `docs/specs/sdd/03-arquitectura.md`:
- Cómo cada contexto se vuelve un módulo dentro del servicio.
- Cómo se comunican (llamadas de aplicación, eventos de dominio, ACL de Gobernanza → Auditoría).
- Qué parte es **determinista** (motor de reglas) y qué parte usa **agentes de IA** (extracción de reglas, explicación, consulta). Esta frontera es el diferencial del proyecto.

**Paso 1.2 — Diagramas de arquitectura.** Actualizar `docs/specs/diagrams/arquitectura.mmd` y añadir un diagrama de contexto (C4 nivel 1 o similar). Render a PNG/SVG para el PDF.

**Paso 1.3 — Las 5 decisiones clave de arquitectura.** Documentar al menos 5 como ADRs cortos en `docs/specs/sdd/03-arquitectura.md`. Mínimo exigido: elección del modelo de IA, base de datos, forma de comunicación entre servicios, manejo de fallos, y una quinta (ej. frontera determinista/generativa o arquitectura hexagonal). Cada ADR: contexto, decisión, alternativas, consecuencias.

**Paso 1.4 — Tabla comparativa contra las metas de rendimiento.** Una tabla que cruce cada decisión con los NFRs que ayuda a cumplir. Ejemplo de estructura:

| Decisión | Alternativas evaluadas | Elegida | NFR que satisface | Justificación |
|---|---|---|---|---|
| Motor determinista fuera del LLM | Todo con LLM / todo determinista | Híbrido | NFR-01, NFR-07, NFR-06 | Latencia baja y exactitud 100 %; el LLM no decide aritmética de coeficientes |
| PostgreSQL + pgvector | Mongo / Pinecone / Postgres+pgvector | Postgres+pgvector | NFR-02, NFR-06 | Una sola BD para datos y vectores; RTO/RPO manejables |
| ... | ... | ... | ... | ... |

---

### Fase 2 · Dominio y motor determinista (Rol A, con IA)

**Paso 2.1 — Generar el motor de reglas con IA**, respetando los invariantes de `02-dominio-ddd.md` y los requisitos RF-01, RF-03..RF-08. Como mínimo:
- Validación de copropiedad (coeficientes suman 100 %, tolerancia 0,01) — RF-01.
- Validación de convocatoria (15 días calendario, orden del día, morosos, segunda convocatoria) — RF-03.
- Quórum por coeficientes (primera y segunda convocatoria) — RF-04.
- Mayorías por decisión (ordinaria, calificada 70 %, tope del reglamento, prohibición art. 46 en no presenciales) — RF-05.
- Verificación de acta (campos art. 47, plazo 20 días hábiles) — RF-06.
- Informe con veredicto por decisión y cita — RF-07; riesgo de impugnación — RF-08.

**Paso 2.2 — Pruebas unitarias del motor** (coordinar con Rol D). El motor debe pasar los escenarios deterministas de los `.feature`. Objetivo NFR-07: coincidencia con casos de oro.

> Clave: **todo hallazgo lleva cita**. Si el código genera un hallazgo sin cita, es un defecto y hay que corregirlo (buen ejemplo para la Sección 6 del PDF).

---

### Fase 3 · Datos y API (Rol B, con IA, para la Sección 4 del PDF)

**Paso 3.1 — Esquema de base de datos.** Generar el DDL/migraciones a partir de los agregados (Copropiedad, Reglamento versionado, Asamblea, Auditoría de validez). Diagrama entidad-relación en Mermaid para el PDF. Incluir tabla con columna `vector` (pgvector) para el RAG.

**Paso 3.2 — Contratos de API REST.** Definir endpoints y dejar el OpenAPI (FastAPI lo genera). Mínimo sugerido:
- `POST /copropiedades` — registrar copropiedad y unidades (RF-01).
- `POST /copropiedades/{id}/reglamento` — cargar reglamento y extraer reglas (RF-02).
- `POST /reglas/{id}/confirmar` — humano confirma una regla extraída (RF-02).
- `POST /asambleas/{id}/auditoria` — ejecutar auditoría completa (RF-03..RF-08).
- `GET /auditorias/{id}` — informe con veredictos y citas (RF-07, RF-10).
- `POST /consultas` — consulta RAG con citas (RF-09).

**Paso 3.3 — Contratos de eventos.** Documentar los eventos de dominio internos (ej. `ReglaConfirmada`, `AuditoriaEmitida`) con su payload.

**Paso 3.4 — Diagramas de secuencia (mínimo 3 flujos).** Sugeridos:
1. Cargar reglamento → extraer reglas con cita → confirmación humana (RF-02).
2. Ejecutar auditoría completa → convocatoria → quórum → mayorías → acta → informe (reusar `flujo-auditoria.mmd`).
3. Consulta RAG con cita y abstención / fallo del LLM con degradación (RF-09, NFR-06).

---

### Fase 4 · IA, RAG y skills nuevas (Rol C, para las Secciones 5 y 6)

**Paso 4.1 — Adaptador LLM intercambiable.** Implementar el puerto `LLMProvider` con: (a) una implementación real (el proveedor que elijan) y (b) `FakeLLM` determinista para pruebas. Si el proveedor falla, los endpoints deterministas siguen al 100 % (NFR-06).

**Paso 4.2 — Flujo RAG de extracción de reglas con cita + humano en el circuito** (RF-02, RF-09). Toda regla extraída queda "pendiente de confirmación" hasta que un humano la aprueba. Las consultas se abstienen cuando no hay fundamento y siempre citan.

**Paso 4.3 — Crear las 2 skills NUEVAS de arquitectura/programación** (distintas a las de E1). Cada una con `SKILL.md` + script determinista. Ideas alineadas con el proyecto:
- **`arch-guard`**: verifica que no se violen las fronteras de la arquitectura hexagonal (ej. que `domain/` no importe nada de `adapters/`, que el motor no llame al LLM). Falla con código 1 si hay violación.
- **`cita-obligatoria`**: escanea el código/respuestas y verifica que todo hallazgo o respuesta del dominio incluya una cita; o **`contract-test-gen`**: genera pruebas de contrato a partir del OpenAPI.

Para cada skill, dejar evidencia de una ejecución real (como se hizo en E1 con los `.txt` de `docs/specs/evidencia/`).

**Paso 4.4 — Informe de revisión humana** (`skills/revision-humana.md`). Tabla con: qué generó la IA, qué error/invento cometió (alucinación, ruptura de regla de diseño, prueba engañosa, error de integración), cómo lo detectó el equipo y cómo lo corrigió. Esto alimenta directamente las Secciones 5 y 6. **Ir llenándolo durante todo el desarrollo, no al final.**

---

### Fase 5 · Calidad, DevOps e integración (Rol D)

**Paso 5.1 — `docker-compose.yml`** con servicios `app` (FastAPI) y `db` (postgres+pgvector), más `.env.example` con todas las variables (sin secretos reales).

**Paso 5.2 — Logs y manejo de errores transversal.** Logging estructurado por petición (id de correlación), para "rastrear qué ocurre en cada petición" (requisito de código limpio del enunciado). Manejo de errores claro por capa.

**Paso 5.3 — Pruebas automáticas.**
- `pytest-bdd` que consume los `docs/specs/features/*.feature` (reusa los 35 escenarios de E1).
- Pruebas de contrato de la API.
- Scripts `k6` para los NFRs de latencia y throughput (NFR-01..NFR-04) y prueba de caos para NFR-06.

**Paso 5.4 — README desde cero.** Instalar, levantar con `docker compose up`, cargar datos de ejemplo, ejecutar pruebas. Incluir el enlace a la rama `entregable-2`.

**Paso 5.5 — Integración continua (opcional pero recomendado).** Un workflow que corra las pruebas y las skills (`arch-guard`, etc.) en cada PR.

---

### Fase 6 · Armado del PDF y entrega (Rol D coordina, todos aportan)

**Paso 6.1 — Redactar cada sección** con el responsable indicado en la tabla de roles. Respetar el límite de 20 páginas.

**Paso 6.2 — Insertar diagramas** renderizados (arquitectura, ER, secuencia). Verificar que se lean bien en PDF.

**Paso 6.3 — Verificación final** antes de entregar:
- [ ] Rama `entregable-2` existe, es pública y tiene todo el código.
- [ ] `docker compose up` levanta el sistema desde cero siguiendo solo el README.
- [ ] Las pruebas pasan (`pytest`) y las skills nuevas corren y fallan/pasan como deben.
- [ ] `/skills` tiene las 2 skills nuevas + `revision-humana.md`.
- [ ] El PDF `grupo-5-e2.pdf` tiene las 7 secciones y ≤ 20 páginas.
- [ ] El PDF enlaza directo al repo en la rama `entregable-2`.
- [ ] La bitácora demuestra que el 100 % del código salió de IA.

**Paso 6.4 — Entregar** `grupo-5-e2.pdf` por el medio indicado por el curso, antes del 7 de diciembre de 2026, 23:59 COT.

---

## 5. Evidencia de "100 % código generado por IA" (crítico para la nota)

El enunciado exige demostrarlo. Cómo dejar rastro desde el primer día:

1. **Bitácora por prompt** en `docs/specs/prompt-logbook.md`: cada módulo/archivo generado con su prompt, el modelo/herramienta, y la corrección humana. Reusar el formato de E1 (E-01..E-05).
2. **Commits que citen el prompt o la sesión de IA** en el mensaje.
3. **Informe de revisión humana** (`skills/revision-humana.md`) con errores concretos de la IA y su corrección.
4. Evitar commits grandes "a mano": que cada cambio tenga su entrada en la bitácora.

---

## 6. Riesgos y cómo mitigarlos

| Riesgo | Mitigación |
|---|---|
| Querer implementar todo (RAG real, MCP, frontend) y no terminar | Priorizar el **motor determinista** (núcleo) + API + pruebas. RAG con `FakeLLM` si falta tiempo |
| Microservicios reales = complejidad de red | Un solo servicio modular hexagonal; "módulos" en vez de "servicios" |
| La IA rompe las fronteras de la arquitectura | La skill `arch-guard` lo detecta automáticamente |
| Fuente legal no oficial (pendiente de E1) | Contrastar con la Secretaría del Senado antes del PDF; dejarlo citado |
| PDF supera 20 páginas | Diagramas en vez de texto; mover detalle al repo y referenciarlo |
| Trabajo en paralelo que se pisa | Congelar contratos en la Fase 0 antes de generar código |

---

## 7. Resumen de quién hace qué (tabla rápida)

| Fase | Rol A (Arq+Dominio) | Rol B (Datos+API) | Rol C (IA+Skills) | Rol D (QA+DevOps) |
|---|---|---|---|---|
| 0 Preparación | Contratos de puertos | Esquema BD alto nivel | Interfaz LLM | Repo, estructura, rama |
| 1 Arquitectura | **Lidera** (5 ADRs, tabla, diagramas) | Apoya BD en ADRs | Apoya ADR del LLM | — |
| 2 Dominio | **Lidera** motor de reglas | — | — | Pruebas unitarias |
| 3 Datos+API | Revisa fronteras | **Lidera** BD, API, secuencia | — | Pruebas de contrato |
| 4 IA+Skills | Revisa frontera det./gen. | Endpoint de consulta | **Lidera** LLM, RAG, 2 skills, revisión humana | — |
| 5 QA+DevOps | — | — | Evidencia de skills | **Lidera** Docker, logs, pruebas, README |
| 6 PDF | Secciones 3 y 4 | Sección 4 | Secciones 5 y 6 | **Coordina** 1, 2 y armado |

---

Dudas o cambios de alcance: anótenlos en `docs/specs/hallazgos.md` y revísenlos en la reunión semanal.
