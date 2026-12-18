---
name: sec-audit
description: Escanea código generado por IA buscando secretos embebidos, SQL concatenado, path traversal y dependencias sin pin; falla con código 1 si encuentra hallazgos. Úsala después de generar código con IA, antes de cada commit/PR y en CI del Entregable 3.
---

# Skill: auditoría de seguridad estática (sec-audit)

## Objetivo
Comprobar, sin depender del criterio del modelo, que el código generado no introduce
patrones de seguridad obvios: secretos en fuente, concatenación SQL, path traversal
tipo R-08 y dependencias sin versión fijada en `pyproject.toml`.

## Cuándo usarla (activación)
- Después de que un asistente de IA genere o modifique archivos en `src/` o `pyproject.toml`.
- Antes de cada commit o PR del Entregable 3.
- En CI, junto a `bandit` y `pip-audit`.

No la uses para modelado STRIDE completo ni pruebas de penetración: eso es Rol C (`tests/security/`).

## Reglas que verifica
| Regla | Qué detecta | Severidad |
|---|---|---|
| S1 | Secretos / API keys / passwords hardcodeados en `.py`, `.yml`, `.env` (no `.example`) | error |
| S2 | Concatenación SQL (`execute(f"…{var}…")`, `+` con SQL) | error |
| S3 | Path traversal / apertura de rutas de usuario sin anclar al corpus (`open(request.path)`, `Path(user)`) | error |
| S4 | Dependencias en `pyproject.toml` sin pin (`==` / `~=` / `>=x.y.z` aceptable solo si hay cota; bare name = error) | error |

## Instrucciones de ejecución
1. `python skills/sec-audit/sec_audit.py .`
2. Si el resultado es `FALLA`, corrige el código (no el auditor): mueve secretos a env, usa parámetros ligados, ancla rutas al corpus, fija versiones.
3. Repite hasta `RESULTADO: OK` y registra la corrección en `docs/specs/prompt-logbook.md` y `skills/revision-humana.md`.
4. Para CI: `--json` entrega la lista de hallazgos.

## Criterios de validación
- Código de salida 0 y `Hallazgos: 0` sobre el repositorio (excluyendo `ejemplos/`).
- El ejemplo con violaciones plantadas (`ejemplos/violacion/`) debe dar ≥3 errores (S1, S2, S3) y exit 1.
- No se permite silenciar una regla para que pase: si una excepción es legítima, se documenta en revisión humana.

## Ejemplo reproducible
```bash
python skills/sec-audit/sec_audit.py .                                          # OK esperado, código 0
python skills/sec-audit/sec_audit.py skills/sec-audit/ejemplos/violacion        # ≥3 errores, código 1
```
Salidas reales: `docs/specs/evidencia/rol-d-skill-sec-audit.txt`.

## Limitaciones
- Solo patrones estáticos (regex + AST ligero). No reemplaza `bandit` / `pip-audit`.
- No analiza binarios ni secretos ofuscados.
- S4 inspecciona `pyproject.toml` en la raíz del path auditado cuando existe.
