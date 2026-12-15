## 5. Construcción con IA y Revisión Humana

Responsable: Ricardo (Rol C) · Apoyo: todos (cada uno aporta su evidencia)

### 5.1. Evidencia de que el 100 % del código lo generó la IA

- **Herramienta (Rol C):** Claude Code (Anthropic), con acceso de lectura y escritura al repositorio y ejecución de pruebas. Ningún archivo de `src/`, `tests/` ni `skills/` del Rol C se editó a mano.
- **Registro de prompts:** `docs/specs/prompt-logbook.md`, entradas E-12 a E-17, con el formato de la Entrega 1 (técnica, prompt, respuesta, qué falló y cómo se refinó). Técnicas: Role Prompting, Spec-Driven Prompting a partir de los Gherkin de RF-02 y RF-09, Tool Use / Grounding y pruebas adversariales.
- **Evidencia ejecutada:** `docs/specs/evidencia/rol-c-*.txt`.

| Verificación | Resultado | Tipo |
|---|---|---|
| `pytest` (todo el repositorio) | 80 pasan; 5 omitidas (4 de PostgreSQL sin URL y 1 de Gemini real) | Simulado (FakeLLM) |
| `pytest -m postgres` | 4 de 4 pasan contra PostgreSQL 16 + pgvector | Real (instancia local) |
| Mutaciones (7 garantías desactivadas una a una) | 7 de 7 detectadas | Real |
| Gemini contra el servicio | No ejecutado | Pendiente |

### 5.2. Las ≥2 skills nuevas de arquitectura/programación

- **Skill 1: `auditoria-hexagonal`.** Revisa los imports con `ast` y verifica las fronteras: el dominio no importa aplicación, adaptadores ni librerías externas; la aplicación no importa adaptadores ni librerías de E/S; un contexto no usa el interior de otro. Termina con código 1 si hay violaciones. Ejemplo: sobre `src/asambleasegura` (48 archivos, incluido el código del Rol B) da 0 violaciones; sobre el ejemplo plantado detecta 6 de 6.
- **Skill 2: `validacion-rag`.** Enfrenta el caso de uso real a modelos simulados (correcto, mentiroso, caído, lento, malformado u obediente a inyecciones) y verifica siete propiedades: trazabilidad de citas, rechazo de citas y cifras inventadas, abstención, cero datos personales hacia el proveedor (con un detector independiente), degradación, resistencia a inyección y robustez. Ejemplo: su primera ejecución falló y destapó un defecto real del producto (R-04); hoy da 7 de 7 OK con dobles.

### 5.3. Reporte de errores de la IA corregidos por el equipo

| # | Error de la IA | Cómo se detectó | Corrección |
|---|---|---|---|
| R-02 | Aceptaba como cita una frase maliciosa inyectada en el reglamento | Prueba adversarial | Las citas se verifican contra el texto limpio |
| R-04 | Bloqueaba 8 de cada 100 consultas válidas (un código interno parecía una cédula) | Skill `validacion-rag` | Código solo con letras y prueba de regresión |
| R-07 | La skill de arquitectura decía «OK» sin revisar `adapters/` | Conteo de archivos auditados | Reconoce los nombres de las capas |
| R-12 | Carpetas y nombres distintos a la guía del equipo; ruta SQL rota | Comparación con la guía y prueba con PostgreSQL | Reorganización por capas |
| R-13 | Repetir la extracción borraba la confirmación humana de una regla | Revisión del PR | Se conservan los estados confirmada y rechazada |
| R-15 | Una mayoría del 80 % podía confirmarse y llegar al motor | Revisión del PR | Bloqueo según el art. 45 de la Ley 675 |
| R-16 | La consulta de antelación daba 20 días (reglamento) y omitía los 15 de la ley | Revisión del PR | Ley y reglamento se recuperan y citan por separado |

Revisión humana registrada: cotejo del art. 39 con la fuente oficial y dos decisiones de diseño (timeout de 7 s y alcance de la anonimización). La tabla completa (R-01 a R-18) y las decisiones pendientes están en `skills/revision-humana.md`.
