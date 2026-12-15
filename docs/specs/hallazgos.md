# Hallazgos y lecciones aprendidas (Findings)

## 1. Defectos encontrados (esperado frente a observado)

| ID | Esperado | Observado | Cómo se detectó | Resolución |
|---|---|---|---|---|
| D-01 | Que no existiera un verificador de quórum y mayorías | Al menos siete productos cubren quórum, votación y acta; uno usa IA para actas | Búsqueda ampliada y lectura de páginas oficiales | Se redefinió el alcance hacia la auditoría de validez contra ley y reglamento propio |
| D-02 | Todo NFR con umbral numérico en su escenario | El escenario de NFR-08 no lo declaraba | `audit_rtm.py --check` | Se corrigió el escenario |
| D-03 | RTM sincronizada con los escenarios | 19 requisitos desactualizados en la RTM inicial | `audit_rtm.py --check` | `--regen` |
| D-04 | Acceso al texto oficial de la ley | La página de la Secretaría del Senado agotó el tiempo de espera | Error de la consulta | Se usó un espejo no oficial y se declaró el riesgo |
| D-05 | Fecha límite de impugnación = asamblea + 2 meses | El fake truncaba el día a 28 | BDD RF-08 | Corregido en `adapters/fakes/motor.py` |
| D-06 | Prototipo usable sin dominio ni RAG reales | Los seams lanzaban `NotImplementedError` | Arranque Docker / integración | Composition root con fakes; reemplazables al merge del dominio y del RAG |

## 2. Ambigüedades en prompts y especificaciones

| ID | Ambigüedad | Impacto | Estado |
|---|---|---|---|
| P-01 | "La mejor opción fácil y chévere" es un criterio subjetivo | El asistente propuso una idea con competidores | Resuelto al contrastar con la rúbrica |
| P-02 | "No hay problema si ya existe algo" contradice la rúbrica ("inexistencia de solución equivalente") | Riesgo de rechazo | Se resolvió acotando el alcance al nicho que no encontramos cubierto |
| A-01 | ¿La reunión mixta cuenta como no presencial para el art. 46? | Veredicto de decisiones de mayoría calificada | Abierta |
| A-02 | Días hábiles: sábados y festivos | Fecha de segunda convocatoria y plazo del acta | Abierta (supuesto: lunes a viernes) |
| A-03 | Base del umbral cuando el reglamento exige un porcentaje (totales o representados) | Motor de mayorías | Abierta |
| A-04 | Plazo de dos meses para impugnar | Cálculo del riesgo | Pendiente de verificar con fuente primaria |
| A-05 | Regla "una unidad, un voto" (C-522 de 2002) | Votación en vivienda | Fuera del alcance de v0.1.0 |
| A-06 | NFR-06 pide degradar en ≤ 2 s, pero NFR-03 admite hasta 8 s (P95) en una consulta normal: con un timeout de 7 s, la primera llamada que se cuelga degrada a los 7 s | Configuración del timeout del adaptador LLM (Rol C) | Resuelta para el prototipo: se mantienen 7 s y se documenta como limitación |
| A-07 | ¿Basta con anonimizar nombres con tratamiento ("señora…") y los de la lista de propietarios, o hay que bloquear todo nombre propio? (NFR-08) | Un nombre suelto que no esté en la lista no se detecta | Aceptada para el prototipo como limitación conocida |
| A-08 | Cuando la ley y el reglamento responden la misma pregunta (p. ej., 15 frente a 20 días de antelación), ¿la consulta RAG debe citar ambos? (RF-09) | Respuestas fundamentadas pero parciales | Abierta |
| A-09 | El diagrama de arquitectura de la Entrega 1 conecta el motor directo con la base de datos y la aplicación directo con el LLM, sin puertos | Contradice la arquitectura hexagonal de la Entrega 2 y la skill `auditoria-hexagonal` | Abierta (a revisar por el Rol A) |
| A-10 | Excepción del art. 45 para la extinción de la propiedad horizontal (mayoría superior al 70 %) | Hoy ninguna regla del reglamento puede confirmarse por encima del 70 % | Abierta (Rol A: tipo de decisión y base de cálculo en el motor) |
| A-11 | El extracto de la Ley 675 omite incisos del art. 47 (valor probatorio y copias del acta) y el plazo para impugnar del art. 49 debe remitir al art. 382 del Código General del Proceso | Corpus del RAG y RF-08 | Pendiente de cotejo con la fuente oficial antes de agregar texto legal |
| A-12 | El ADR-1 del informe del equipo propone embeddings de Gemini de 768 dimensiones; el prototipo del Rol C usa embeddings locales de 256 | Migración, ADR y evidencia deben coincidir | Abierta (decisión del equipo) |

## 3. Componentes difíciles de definir

| Componente | Por qué es difícil | Decisión |
|---|---|---|
| Extracción de reglas del reglamento | La redacción varía mucho entre copropiedades y puede ser ambigua | RAG con cita y **confirmación humana obligatoria**; las reglas ambiguas no se aplican |
| Cómputo de días hábiles | Depende del calendario de festivos y de si el sábado cuenta | Calendario configurable; supuesto documentado (A-02) |
| Límite entre veredicto y asesoría legal | Una decisión "impugnable" es una apreciación jurídica | El sistema da un **apoyo con fundamento**, nunca reemplaza al abogado |
| Frontera determinista / generativo | Un LLM podría errar la aritmética de coeficientes | El motor determinista decide; el LLM solo extrae, explica y consulta |

## 4. Lecciones aprendidas

Lo primero que aprendimos es que una búsqueda no demuestra que algo no exista. Nuestra primera impresión fue que nadie cubría las asambleas de copropiedad, y al leer las páginas de cada producto resultó que sí había mucho. Por eso hay que revisar producto por producto y decir con claridad qué límites tiene la evidencia.

También vimos lo útil que es auditar las especificaciones con un script. Con la lectura humana se nos habían pasado dos cosas: un requisito no funcional sin umbral numérico y una matriz de trazabilidad desactualizada.

Otra enseñanza fue leer la ley en su texto y no en resúmenes. Varios requisitos (la antelación de 15 días, la lista de morosos y la segunda convocatoria) solo aparecieron al revisar el articulado.

Por último, decidimos poner a una persona en el circuito desde la especificación. Lo que sale del reglamento no se aplica hasta que alguien lo confirma, y nos pareció mejor diseñarlo así desde el principio que corregirlo después.
