## 6. Limitaciones de la IA, Hallazgos y Lecciones Aprendidas

Responsable: Ricardo (Rol C) · Apoyo: todos

### 6.1. Limitaciones encontradas, con evidencia

- **Pérdida de contexto.** La IA generó código antes de conocer la guía del equipo: usó otras carpetas y otros nombres (R-11, R-12). Solo trabaja con el contexto que se le da de forma explícita.
- **Ruptura de reglas de diseño.** El dominio quedó limpio, pero la primera versión del endpoint de extracción permitía leer cualquier archivo del servidor (R-08), y tras renombrar carpetas la skill de control daba un falso «OK» (R-07).
- **Errores de integración.** Mientras no existía el código de los demás roles se usaron contratos provisionales. Al integrar la parte del Rol B quedaron diferencias: la dimensión del vector (1536 en la migración común, 256 en el RAG y 768 en el ADR-1) y la API oficial todavía sin conectar a los casos de uso.
- **Pruebas engañosas.** Con todas las pruebas en verde, una revisión del PR encontró defectos que ninguna cubría: repetir la extracción borraba revisiones humanas, una mayoría del 80 % podía llegar al motor y la demo omitía los 15 días del art. 39 (R-13 a R-16). Cada uno se reprodujo primero con una prueba que fallaba.
- **Defectos intermitentes.** El bloqueo de consultas (R-04) aparecía solo 8 veces de cada 100; lo detectó una skill y se confirmó repitiendo la prueba 100 veces.

### 6.2. Diferencias entre lo diseñado y lo generado

| Diseño | Implementado | Motivo |
|---|---|---|
| Embeddings de Gemini (768) | Embeddings locales por hashing (256) | Reproducibles, sin costo y sin enviar datos; menor calidad semántica |
| Degradación en ≤ 2 s (NFR-06) | ≤ 2 s si el proveedor falla o el circuito está abierto; una primera llamada colgada espera 7 s | Conciliar con NFR-03 (P95 ≤ 8 s); limitación aceptada |
| Gemini como modelo | Adaptador escrito, probado solo con FakeLLM | Sin clave de API en el entorno de pruebas |

### 6.3. Las partes más difíciles de construir

- **Citas verificables, no solo plausibles:** exigir texto literal y decidir contra qué texto verificarlo.
- **Privacidad sin dañar el texto legal:** los patrones que detectan nombres y cédulas también atrapaban frases de la ley (R-01, R-04).
- **Conciliar NFR-03 y NFR-06:** un timeout corto degrada consultas legítimas; uno largo incumple los 2 s.

### 6.4. Lecciones aprendidas

- Las garantías no deben depender de que el modelo obedezca: las impone el código (cita literal, cifra respaldada, solo reglas confirmadas).
- Una skill que nunca falla no aporta evidencia; las dos skills nuevas encontraron defectos reales en su primera ejecución.
- Hay que separar siempre lo simulado de lo real y declarar lo no medido (NFR-03 y Gemini real).
- Que la IA se corrija sola no reemplaza la revisión humana ni una revisión externa del PR.
