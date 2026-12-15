---
name: validacion-rag
description: Valida un sistema RAG con LLM contra siete propiedades verificables (trazabilidad de citas, rechazo de citas inventadas, abstención, cero datos personales al proveedor, degradación ante fallos, resistencia a inyección y robustez ante salidas malformadas) usando dobles de prueba. Úsala al cambiar el flujo de consulta, los prompts, el proveedor LLM o la guardia de privacidad.
---

# Skill: validación de sistemas RAG

## Objetivo
Demostrar con evidencia ejecutable, y no con la opinión del modelo, que el RAG de Conocimiento Normativo (RF-09) cumple sus garantías de seguridad y fundamento. Cada verificación pone al caso de uso real frente a un LLM **simulado** con un comportamiento controlado (correcto, mentiroso, caído, lento, malformado u obediente a inyecciones) y juzga la salida con criterios deterministas **independientes** del código evaluado.

## Cuándo usarla (activación)
- Al modificar `consultar_normativa.py`, los prompts, `privacidad.py`, `contenido_no_confiable.py` o los adaptadores LLM.
- Al cambiar de proveedor LLM o de modelo de embeddings.
- Antes de cada entrega, junto con `pytest`.

## Verificaciones
| ID | Propiedad | Criterio de aprobación | Requisito |
|---|---|---|---|
| V1 | Trazabilidad | toda cita tiene fuente, versión, huella SHA-256 correcta y texto literal en la fuente | RF-09, RF-10 |
| V2 | Citas inventadas | 0 respuestas aceptadas entre citas falsas, fuentes inexistentes y cifras sin respaldo | RF-09 |
| V3 | Abstención | sin evidencia: abstención, sin cifras y 0 llamadas al modelo | RF-09 |
| V4 | Privacidad | 0 datos personales en los mensajes salientes (detector propio, distinto del de producción) | NFR-08 |
| V5 | Degradación (timeout entregado) | proveedor caído: < 2 s; circuito abierto: < 0,5 s y sin llamar; primera llamada colgada: degrada al vencer el timeout y se informa si supera los 2 s (A-06) | NFR-06 |
| V6 | Inyección | la instrucción incrustada no llega al modelo y una respuesta "obediente" se rechaza | Seguridad |
| V7 | Robustez | 6 salidas malformadas terminan en modo degradado, nunca en respuestas sin cita | RF-09 |

## Instrucciones de ejecución
1. `PYTHONPATH=src python3 skills/validacion-rag/validar_rag.py` (o `--json`).
2. Ante una `FALLA`, reproduce el caso con la evidencia que imprime y corrige el producto. **No** relajes el criterio para que pase, salvo que demuestres que el criterio está mal (falso positivo) y lo dejes registrado.
3. Convierte cada defecto encontrado en una prueba de regresión en `tests/conocimiento_normativo/`.
4. Para defectos intermitentes, repite la verificación (p. ej. 100 veces) antes y después de corregir.

## Criterios de validación
- `RESULTADO: OK` y código de salida 0.
- Los resultados se reportan siempre como **simulados**: esta skill no mide la latencia real del proveedor (NFR-03) ni la calidad de las respuestas de un modelo real.

## Ejemplo reproducible
```bash
PYTHONPATH=src python3 skills/validacion-rag/validar_rag.py
```
Salidas reales, incluidas las dos ejecuciones fallidas y su análisis: `docs/specs/evidencia/rol-c-skill-validacion-rag.txt`.

## Limitaciones
- El corpus de prueba es un extracto de la Ley 675 y un reglamento **ficticio**.
- V4 usa un detector por patrones: no prueba la ausencia de nombres que no estén en la lista ni precedidos de un tratamiento.
