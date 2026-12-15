---
name: auditoria-hexagonal
description: Audita las dependencias entre dominio, aplicación e infraestructura (y entre bounded contexts) de un paquete Python con arquitectura hexagonal, y falla con código 1 ante violaciones. Úsala después de generar o modificar código con IA, antes de cada commit o PR, y cuando un módulo nuevo agregue imports.
---

# Skill: auditoría de arquitectura hexagonal

## Objetivo
Comprobar, sin depender del criterio del modelo, que el código generado respeta la regla de dependencias de la arquitectura hexagonal de AsambleaSegura (`docs/specs/diagrams/arquitectura.mmd`): el dominio no conoce a nadie, la aplicación solo conoce el dominio y sus puertos, y la infraestructura implementa los puertos. También vigila que un bounded context no use el interior de otro (solo su lenguaje publicado).

## Cuándo usarla (activación)
- Después de que un asistente de IA genere o modifique archivos en `src/`.
- Antes de cada commit o PR de la Entrega 2 en adelante.
- Al agregar un bounded context nuevo o mover módulos entre capas.
No la uses para revisar estilo ni lógica de negocio: solo audita dependencias.

## Reglas que verifica
| Regla | Qué detecta | Severidad |
|---|---|---|
| H1 | `domain` importa `application` o `infrastructure`/`adapters` (incluye que el motor llame a la IA) | error |
| H2 | `application` importa `infrastructure`/`adapters` | error |
| H3 | `domain` importa una librería externa (fuera de la biblioteca estándar) | error |
| H4 | `application` importa una librería de E/S (psycopg, httpx, SDKs de LLM...) en lugar de un puerto | error |
| H5 | un contexto importa el interior de otro contexto (permitido: `application/lenguaje_publicado`) | error |
| H6 | import dinámico (`importlib`, `__import__`) en dominio o aplicación | advertencia |

La capa se deduce de la carpeta (`domain/`, `application/`, `adapters/`) y el contexto, de la carpeta que las contiene.

## Instrucciones de ejecución
1. `python3 skills/auditoria-hexagonal/audit_hexagonal.py src/asambleasegura`
2. Si el resultado es `FALLA`, corrige el código, no el auditor: mueve el import detrás de un puerto (`ports/`) e inyecta el adaptador desde `adapters/config.py`.
3. Repite hasta `RESULTADO: OK` y registra la corrección en `docs/specs/prompt-logbook.md`.
4. Para CI o para otra herramienta: `--json` entrega la lista de hallazgos.

## Criterios de validación
- Código de salida 0 y `Violaciones: 0` sobre `src/asambleasegura`.
- El ejemplo con violaciones plantadas (`ejemplos/violacion/`) debe dar exactamente 6 errores (H1 dos veces, H2, H3, H4 y H5). Si da menos, el auditor tiene un defecto.
- No se permite "silenciar" una regla para que pase: si una excepción es legítima, se documenta como decisión de arquitectura.

## Ejemplo reproducible
```bash
python3 skills/auditoria-hexagonal/audit_hexagonal.py src/asambleasegura          # OK, código 0
python3 skills/auditoria-hexagonal/audit_hexagonal.py skills/auditoria-hexagonal/ejemplos/violacion   # 6 errores, código 1
```
Salidas reales: `docs/specs/evidencia/rol-c-skill-auditoria-hexagonal.txt`.

## Limitaciones
- Solo Python. Analiza imports estáticos; un import dinámico se reporta como advertencia, sin resolverlo.
- La lista de librerías de E/S (H4) es fija en el script: amplíala si el equipo adopta otra.
