# 04 · Diseño detallado — Contratos de eventos de dominio internos

**AsambleaSegura** · versión 0.1.0 · diseño detallado

> **Alcance de este documento.** Esta es una entrega de *especificación*. Los eventos
> que aquí se describen son **contratos de diseño**, no código en ejecución. Hoy la
> coordinación entre casos de uso la realiza por **orquestación directa** el *Agente del
> servidor* (ver `../diagrams/arquitectura.mmd`): no existe un *event bus*, ni colas, ni
> un mecanismo de publicación/suscripción en `src/asambleasegura/`. Este documento define
> **qué significaría cada evento, cuándo se emitiría, con qué datos y quién lo consumiría**,
> de modo que una entrega futura pueda implementarlo sin reinterpretar el dominio. La
> relación entre esta decisión y el estado actual del código se detalla en la referencia
> **I-1** (§8).

Documentos relacionados: `../02-dominio-ddd.md` (bounded contexts, agregados, lenguaje
ubicuo), `requisitos.md` (RF/NFR), `../00-contexto-y-alcance.md` (arquitectura),
`../diagrams/context-map.mmd`, `../diagrams/arquitectura.mmd`, `../diagrams/flujo-auditoria.mmd`.

---

## 1. Propósito de los eventos de dominio

Un **evento de dominio** es un hecho ya ocurrido y relevante para el negocio, nombrado en
el lenguaje ubicuo y en participio pasado (*algo que ya pasó*): una regla **fue confirmada**,
una auditoría **fue emitida**, un reglamento **fue cargado**. Documentar estos eventos sirve a
cuatro objetivos propios de AsambleaSegura:

- **Desacoplar los bounded contexts.** El emisor describe lo que ocurrió sin conocer quién
  reacciona. Esto preserva las relaciones ya acordadas en `../diagrams/context-map.mmd`
  (p. ej. Conocimiento Normativo como *lenguaje publicado* hacia Auditoría) sin que un
  contexto dependa de la implementación interna del otro.
- **Hacer explícita la trazabilidad.** Cada evento transporta identificadores (UUID) y,
  donde aplica, versiones de la norma, el reglamento y las reglas. Esto apoya **RF-10**
  (toda auditoría registra las versiones usadas) y el principio *todo hallazgo lleva cita*
  (`requisitos.md §3`).
- **Sostener el "humano en el circuito".** La frontera entre una regla *pendiente* y una
  *confirmada* (RF-02) se vuelve un hecho observable: `ReglaConfirmada` solo existe cuando
  una persona confirmó la regla, nunca antes.
- **Respetar la frontera determinista / generativa.** Los eventos marcan los puntos de
  entrega entre la parte generativa (extracción RAG) y la determinista (motor de reglas y
  auditoría), sin que un LLM decida veredictos.

---

## 2. Evento de dominio frente a llamada directa entre módulos

Hoy el flujo de `../diagrams/flujo-auditoria.mmd` se ejecuta como una secuencia orquestada:
el Agente llama a un caso de uso y luego a otro. Un evento de dominio invierte la dirección
del conocimiento: el emisor solo anuncia el hecho.

| Dimensión | Llamada directa (orquestación, estado actual) | Evento de dominio (contrato propuesto) |
|---|---|---|
| **Quién conoce a quién** | El emisor conoce y llama al consumidor | El emisor no conoce al consumidor; solo publica el hecho |
| **Dirección de la dependencia** | Del que llama hacia el llamado | El consumidor depende del contrato del evento, no del emisor |
| **Acoplamiento** | Fuerte (firma del método, orden de llamada) | Débil (solo el nombre y el payload del evento) |
| **Sincronía** | Normalmente síncrona y en la misma transacción | Puede ser diferida (p. ej. la extracción RAG, que ya se describe como asíncrona) |
| **Trazabilidad** | Implícita en la pila de llamadas | Explícita: el hecho queda nombrado y con payload versionado |
| **Fallo del consumidor** | Propaga el error al que llama | Puede aislarse del emisor (reintentos, cola futura) |

**Cómo aterriza esto en los tres eventos:**

- `ReglamentoCargado` → extracción RAG: encaja con un evento porque la extracción es
  **diferida** (`ReglamentoCargado.extraccion_en_curso` en `dto.py` ya lo anticipa).
- `ReglaConfirmada` → Auditoría: desacopla el momento humano (confirmación) del consumo
  por el núcleo de auditoría.
- `AuditoriaEmitida` → persistencia inmutable: marca un hecho irreversible (una auditoría
  emitida no se modifica).

> En v0.1.0 estas tres relaciones son, en la práctica, llamadas directas orquestadas por el
> Agente. El valor de documentarlas como eventos es fijar el contrato antes de implementarlo
> (ver **I-1**, §8).

---

## 3. Catálogo de eventos

| Evento | Bounded context emisor | Consumidor | Disparador | RF relacionado |
|---|---|---|---|---|
| **ReglamentoCargado** | Conocimiento Normativo | Proceso de extracción RAG (**mismo** contexto; intra-contexto) | Se carga un reglamento de una copropiedad | RF-02 |
| **ReglaConfirmada** | Conocimiento Normativo | Auditoría de Validez | Un humano confirma una regla extraída (`estado = confirmada`) | RF-02 |
| **AuditoriaEmitida** | Auditoría de Validez | Persistencia inmutable del informe (**mismo** contexto) | Termina la auditoría y el informe pasa a `emitida` | RF-07, RF-08, RF-10 |

Los tres nombres siguen la convención del dominio: **participio pasado en español**,
coherente con `../02-dominio-ddd.md`.

---

## 4. Fichas de evento

Para cada campo del payload se indica **tipo**, **significado** y **origen en el modelo**
(`application/dto.py` y `adapters/db/models.py`), de modo que el contrato no inventa datos
que el dominio no tenga.

### 4.1 ReglamentoCargado

- **Momento de emisión:** cuando el caso de uso `CargarReglamento` (puerto en
  `application/ports.py`) persiste con éxito un reglamento de una copropiedad. En
  `flujo-auditoria.mmd` corresponde al paso *"Cargar copropiedad y reglamento"*, justo
  antes de *"Extraer reglas propias con cita (RAG)"*.
- **Módulo emisor:** **Conocimiento Normativo** (caso de uso `CargarReglamento`).
- **Módulo consumidor:** el **proceso de extracción de reglas (RAG)**, que vive **dentro del
  mismo bounded context** Conocimiento Normativo. Es un evento **intra-contexto**, no entre
  contextos (ver **I-7**).

| Campo | Tipo | Significado | Origen en el modelo |
|---|---|---|---|
| `reglamento_id` | `UUID` | Identidad del reglamento versionado recién cargado; permite al RAG saber **qué versión** procesar | `ReglamentoCargado.reglamento_id` (DTO); `ReglamentoVersionado.id` |
| `copropiedad_id` | `UUID` | Copropiedad dueña del reglamento | `ReglamentoVersionado.copropiedad_id` |
| `version` | `int` | Número de versión del reglamento (entero, no cadena) | `ReglamentoVersionado.version` (`UniqueConstraint(copropiedad_id, version)`) |

> **Colisión de nombres (I-6).** Ya existe en `application/dto.py` una *dataclass* llamada
> `ReglamentoCargado` que es el **resultado del caso de uso** `CargarReglamento` (campos
> `reglamento_id`, `copropiedad_id`, `version`, `extraccion_en_curso`). Conservamos el nombre
> `ReglamentoCargado` también para el evento, por pedido explícito de la guía, pero son **dos
> conceptos distintos**:
> - El **DTO** `ReglamentoCargado` es la respuesta síncrona que el caso de uso devuelve al
>   router (capa de aplicación ↔ web). Incluye `extraccion_en_curso` como señal de que la
>   extracción se disparó.
> - El **evento de dominio** `ReglamentoCargado` es el contrato del hecho de negocio que
>   habilita el consumo diferido por el RAG. No incluye `extraccion_en_curso`, porque el
>   propio evento *es* la señal de que hay que extraer.
> Este documento **no renombra la clase ni crea código**; solo deja registrada la distinción
> para evitar confusión en entregas futuras.

### 4.2 ReglaConfirmada

- **Momento de emisión:** cuando un humano confirma una regla extraída mediante el caso de
  uso `ConfirmarRegla` y la regla queda en `EstadoRegla.confirmada`. **No se emite** cuando
  la regla se rechaza (`rechazada`) ni mientras está `pendiente`. En `flujo-auditoria.mmd`
  corresponde a la rama *"Confirmación humana → confirmada → Reglas aplicables"*.
- **Módulo emisor:** **Conocimiento Normativo** (caso de uso `ConfirmarRegla`).
- **Módulo consumidor:** **Auditoría de Validez**, que solo aplica reglas ya confirmadas.
  Esto respeta la relación *Conocimiento Normativo → Auditoría* como **lenguaje publicado**
  de `context-map.mmd` y el principio "humano en el circuito" (RF-02, `requisitos.md §3`).

| Campo | Tipo | Significado | Origen en el modelo |
|---|---|---|---|
| `regla_id` | `UUID` | Identidad de la regla propia confirmada | `ReglaExtraida.id` (DTO); `ReglaPropia.id` |
| `reglamento_id` | `UUID` | Reglamento versionado del que proviene la regla | `ReglaPropia.reglamento_id` |
| `copropiedad_id` | `UUID` | Copropiedad a la que aplica la regla. **Derivado**: `ReglaPropia` no lo almacena directo, se obtiene vía `reglamento_versionado.copropiedad_id` | Derivado de `ReglamentoVersionado.copropiedad_id` (ver **I-4**) |
| `umbral` | `Decimal \| None` | Umbral porcentual de la regla. **Opcional**: hay reglas sin umbral numérico; si existe, no supera 70 % (`ck_regla_umbral_maximo`) | `ReglaExtraida.umbral`; `ReglaPropia.umbral` (`Numeric(6,3)`, nullable) |
| `cita` | `str` | Cita normativa obligatoria de la regla (no vacía) | `ReglaExtraida.cita`; `ReglaPropia.cita` (`ck_regla_cita_no_vacia`) |
| `estado` | `EstadoRegla` | Estado de la regla; en este evento siempre `confirmada` | `ReglaExtraida.estado`; `ReglaPropia.estado` |
| `revisor` | `str \| None` | Identificación de quien confirmó (humano en el circuito). Opcional | `ConfirmarReglaCmd.revisor` |

> **Reconciliación con la guía (I-4).** La guía proponía el payload
> `regla_id, copropiedad_id, umbral, cita`. Se mantiene, con tres precisiones fieles al
> modelo: `copropiedad_id` es **derivado** (y se añade `reglamento_id` para no depender de una
> consulta implícita), `umbral` es **opcional**, y se añaden `estado` y `revisor` para dejar
> trazable el hecho de la confirmación humana.

### 4.3 AuditoriaEmitida

- **Momento de emisión:** cuando el caso de uso `EjecutarAuditoria` termina y la auditoría
  pasa de `borrador` a `EstadoAuditoria.emitida` (sello `emitida_en`). En
  `flujo-auditoria.mmd` corresponde a *"Emitir informe: veredicto por decisión y riesgo de
  impugnación"* → *"Registrar versiones de norma, reglamento y reglas"*.
- **Módulo emisor:** **Auditoría de Validez**.
- **Módulo consumidor:** la **persistencia inmutable del informe**, **dentro del mismo
  bounded context** Auditoría de Validez. Una auditoría emitida es inmutable: no puede
  modificarse ni borrarse, ni pueden alterarse sus hallazgos (invariante impuesta por
  *triggers* en la migración de Alembic, según `models.py`).
- **Notificación:** enviar avisos a partir de este evento es una **capacidad futura,
  explícitamente fuera del alcance de v0.1.0**. **No existe** hoy un módulo de Registro ni de
  Notificación en el proyecto; no debe tratarse como un módulo existente (ver **I-2**).

| Campo | Tipo | Significado | Origen en el modelo |
|---|---|---|---|
| `auditoria_id` | `UUID` | Identidad de la auditoría emitida | `InformeAuditoria.id`; `AuditoriaDeValidez.id` |
| `asamblea_id` | `UUID` | Asamblea auditada | `InformeAuditoria.asamblea_id`; `AuditoriaDeValidez.asamblea_id` |
| `riesgo` | `NivelRiesgo` | Riesgo de impugnación estimado: `bajo` / `medio` / `alto` (RF-08) | `InformeAuditoria.riesgo`; `AuditoriaDeValidez.riesgo` |
| `versiones` | `VersionesNorma` | Versiones usadas: `version_ley`, `version_reglamento`, `version_reglas` (RF-10) | `InformeAuditoria.versiones` (VO `VersionesNorma`); se relaciona con `AuditoriaDeValidez.version_norma` |
| `emitida_en` | `datetime` | Sello temporal de emisión; marca el punto de inmutabilidad | `AuditoriaDeValidez.emitida_en` |

> **Reconciliación con la guía (I-2, I-3).** La guía proponía
> `auditoria_id, asamblea_id, riesgo, versiones` con consumidor "módulo de Registro /
> notificación". El payload coincide con el modelo (se documenta `versiones` como el objeto
> de valor `VersionesNorma` y se añade `emitida_en` por trazabilidad). El consumidor se
> corrige a la **persistencia inmutable dentro de Auditoría**; la notificación queda como
> capacidad futura fuera de alcance, sin inventar un módulo.

---

## 5. Reglas de consistencia y trazabilidad

1. **Orden causal.** Un evento solo puede emitirse después del hecho que lo origina:
   - `ReglaConfirmada` presupone un `ReglamentoCargado` previo de la misma copropiedad y una
     regla ya extraída.
   - La auditoría solo aplica reglas propias cuyo estado sea `confirmada`; por tanto consume
     `ReglaConfirmada`, nunca reglas `pendiente`.
   - `AuditoriaEmitida` solo ocurre con `EstadoAuditoria.emitida`.
2. **Emisión condicionada al estado.** `ReglaConfirmada` se emite únicamente con
   `EstadoRegla.confirmada` (no en `rechazada` ni `pendiente`). `AuditoriaEmitida` se emite
   únicamente al sellar `emitida_en` con estado `emitida`.
3. **Inmutabilidad posterior.** Tras `AuditoriaEmitida`, la auditoría y sus hallazgos son
   inmutables (triggers en la migración). Un segundo `AuditoriaEmitida` para la misma
   `auditoria_id` no debe ocurrir.
4. **Correlación por UUID.** Todos los eventos transportan identificadores UUID
   (`reglamento_id`, `copropiedad_id`, `regla_id`, `auditoria_id`, `asamblea_id`) para
   correlacionar el hecho con sus agregados sin ambigüedad.
5. **Trazabilidad de versiones (RF-10).** `AuditoriaEmitida` transporta `versiones`
   (`VersionesNorma`) para que el veredicto sea reproducible y defendible ante una
   impugnación. `ReglamentoCargado` transporta `version` (entero) para fijar qué versión
   procesa el RAG.
6. **Cita obligatoria.** `ReglaConfirmada.cita` nunca es vacía
   (`ck_regla_cita_no_vacia`), coherente con "todo hallazgo / toda regla lleva cita"
   (`requisitos.md §3`).
7. **Idempotencia del consumo.** Dado que el payload identifica unívocamente el hecho
   (UUID + versión/estado), un consumidor que reciba el mismo evento dos veces debe poder
   tratarlo sin duplicar efectos. (Mecanismo concreto: pendiente, ver §8.)

---

## 6. Relación entre los eventos y los módulos de AsambleaSegura

Los tres eventos se ubican sobre los **cuatro bounded contexts** de `../02-dominio-ddd.md`
(Copropiedad, Gobernanza de Asamblea, Conocimiento Normativo, Auditoría de Validez) y sobre
el flujo de `../diagrams/flujo-auditoria.mmd`:

- **ReglamentoCargado** vive **dentro** de Conocimiento Normativo: del caso de uso de carga
  hacia su propio proceso de extracción RAG (intra-contexto).
- **ReglaConfirmada** cruza de **Conocimiento Normativo → Auditoría de Validez**, respetando
  la relación de *lenguaje publicado* de `context-map.mmd`.
- **AuditoriaEmitida** vive **dentro** de Auditoría de Validez: hacia la persistencia
  inmutable del informe (intra-contexto). La notificación sería un consumidor futuro, fuera
  de alcance.

Copropiedad y Gobernanza de Asamblea **no emiten ni consumen** ninguno de estos tres eventos
en v0.1.0.

El siguiente diagrama es una **vista de diseño** de este documento; no sustituye ni modifica
`../diagrams/context-map.mmd`. Reflejar estos eventos en ese diagrama queda propuesto para una
entrega futura.

```mermaid
flowchart LR
    subgraph NOR["Conocimiento Normativo"]
        CR["Cargar reglamento"]
        RAG["Extracción de reglas (RAG)"]
        CF["Confirmar regla (humano)"]
    end
    subgraph AUD["Auditoría de Validez"]
        AUDIT["Ejecutar auditoría"]
        PERS["Persistencia inmutable del informe"]
    end
    NOTIF["Notificación<br/>(futuro · fuera de alcance v0.1.0)"]

    CR -. "ReglamentoCargado (intra-contexto)" .-> RAG
    CF -. "ReglaConfirmada (lenguaje publicado)" .-> AUDIT
    AUDIT -. "AuditoriaEmitida (intra-contexto)" .-> PERS
    AUDIT -. "AuditoriaEmitida (futuro)" .-> NOTIF
```

---

## 7. Correspondencia con los requisitos funcionales

| Evento | RF | Vínculo |
|---|---|---|
| ReglamentoCargado | RF-02 | Carga del reglamento que dispara la extracción de reglas con cita |
| ReglaConfirmada | RF-02 | Humano confirma la regla antes de que se aplique |
| AuditoriaEmitida | RF-07 | Informe con veredicto por decisión |
| AuditoriaEmitida | RF-08 | Riesgo de impugnación (`riesgo`) y fecha límite |
| AuditoriaEmitida | RF-10 | Registro de versiones (`versiones` / `VersionesNorma`) |

---

## 8. Inconsistencias detectadas, supuestos y decisiones pendientes

Las referencias **I-1 … I-7** se conservan tal como se identificaron en el análisis previo.

| Ref | Inconsistencia / observación | Resolución adoptada en este documento |
|---|---|---|
| **I-1** | No existe infraestructura de eventos (ni *event bus*, ni colas, ni pub/sub) en `src/asambleasegura/`; la coordinación real es orquestación directa del Agente | Los eventos se documentan como **contratos de diseño**, no como mecanismo implementado. No se crea código ni *event bus* |
| **I-2** | La guía nombraba un "módulo de Registro / notificación" que **no existe** | Consumidor de `AuditoriaEmitida` = persistencia inmutable **dentro de Auditoría**; notificación = capacidad futura fuera de alcance v0.1.0; no se presenta como módulo existente |
| **I-3** | Payload de `AuditoriaEmitida` vs. modelo | Alineado: `versiones` documentado como VO `VersionesNorma`; se añade `emitida_en` |
| **I-4** | `ReglaPropia` no tiene `copropiedad_id` directo; `umbral` es opcional | `copropiedad_id` documentado como **derivado** vía reglamento; se añade `reglamento_id`; `umbral` marcado opcional; se añaden `estado` y `revisor` |
| **I-5** | `version` del reglamento es entero; faltaba `reglamento_id` | `version: int`; se añade `reglamento_id` al payload de `ReglamentoCargado` |
| **I-6** | Colisión de nombre: el evento `ReglamentoCargado` coincide con un DTO homónimo en `dto.py` | Se conserva el nombre (por la guía) y se documenta la distinción conceptual **evento de dominio** vs. **DTO de aplicación** (§4.1). No se renombra ninguna clase |
| **I-7** | `ReglamentoCargado` → RAG es **intra-contexto**, no entre bounded contexts | Documentado como evento intra-contexto dentro de Conocimiento Normativo |

### Supuestos

- La extracción de reglas tras `ReglamentoCargado` es diferida/asíncrona, como ya anticipa
  `ReglamentoCargado.extraccion_en_curso` en `dto.py`.
- `copropiedad_id` en `ReglaConfirmada` se obtiene de `reglamento_versionado.copropiedad_id`;
  no implica añadir una columna al modelo.

### Decisiones pendientes

1. **Mecanismo de entrega** (síncrono orquestado vs. diferido con cola) y **cómo garantizar la
   idempotencia** del consumo (§5.7): pendiente para la entrega de implementación.
2. **Nombre definitivo del evento** frente al DTO homónimo `ReglamentoCargado` (I-6): se
   conserva por ahora; el equipo puede decidir un sufijo distintivo en una entrega futura.
3. **Reflejar los eventos en `../diagrams/context-map.mmd`**: propuesto para una entrega
   futura; este documento no modifica ese diagrama.
4. Las ambigüedades legales abiertas (A-01 … A-05 de `../hallazgos.md` y `requisitos.md §4`)
   no son resueltas por estos eventos y siguen vigentes.
