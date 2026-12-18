---
name: edge-case-gen
description: Detecta pruebas engañosas (assert True, asserts triviales, tests sin assert, mocks vacíos) en la suite pytest y falla con código 1 si las encuentra. Úsala después de generar tests con IA, antes de merge y en CI del Entregable 3.
---

# Skill: detección de pruebas engañosas (edge-case-gen)

## Objetivo
Comprobar, sin depender del criterio del modelo, que los tests generados por IA no
inflan la cobertura con aserciones vacías, mocks triviales o tests que nunca fallan.

Complementa al LLM-as-a-Judge (Rol B): esta skill es determinista y sirve de gate en CI.

## Cuándo usarla (activación)
- Después de que un asistente de IA genere o modifique archivos en `tests/`.
- Antes de cada commit o PR del Entregable 3.
- En CI, junto a cobertura (`pytest-cov`).

No la uses para inventar casos borde del dominio: reporta engañosas; proponer casos
borde es opcional (`--sugerir`) y no afecta el código de salida.

## Reglas que verifica
| Regla | Qué detecta | Severidad |
|---|---|---|
| E1 | `assert True` / `assert 1` / `assert "ok"` literales triviales | error |
| E2 | Función `test_*` sin ningún `assert` ni `pytest.raises` / `fail` | error |
| E3 | `pass` como único cuerpo de un `test_*` | error |
| E4 | Mock/`MagicMock` creado sin `assert_called` / `assert_*` sobre el mock | advertencia |

## Instrucciones de ejecución
1. `python skills/edge-case-gen/edge_case_gen.py tests`
2. Si el resultado es `FALLA`, corrige las pruebas (no la skill): añade aserciones reales sobre el SUT.
3. Repite hasta `RESULTADO: OK` y registra la corrección en `docs/specs/prompt-logbook.md` y `skills/revision-humana.md`.
4. Para CI: `--json` entrega la lista de hallazgos. Las advertencias E4 no fallan solas.

## Criterios de validación
- Código de salida 0 y `Engañosas: 0` sobre `tests/` del repo (sin contar `ejemplos/`).
- El ejemplo con violaciones plantadas (`ejemplos/violacion/`) debe dar ≥3 errores (E1, E2, E3) y exit 1.
- No se permite silenciar una regla para que pase.

## Ejemplo reproducible
```bash
python skills/edge-case-gen/edge_case_gen.py tests                         # OK esperado, código 0
python skills/edge-case-gen/edge_case_gen.py skills/edge-case-gen/ejemplos/violacion  # ≥3 errores, código 1
```
Salidas reales: `docs/specs/evidencia/rol-d-skill-edge-case-gen.txt`.

## Limitaciones
- Solo AST de Python. No entiende fixtures complejas ni tests parametrizados con asserts en helpers externos.
- E4 es heurística (advertencia): un mock puede validarse indirectamente.
