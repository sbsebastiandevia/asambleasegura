# Pendientes por rol — Entregable 3

Estado verificado sobre la rama `laura` (ya tiene el merge de `entregable-3` + el motor de
dominio del Rol A + el trabajo de evals del Rol B). Cruce de `GUIA-ENTREGABLE-3.md` con el
repo real. 🔴 = crítico / bloquea a otro.

## Rol A — Sebastián (Pruebas y Cobertura) → Sección 3 (pruebas)

| Tarea (guía) | Estado | Qué falta |
|---|---|---|
| Promover motor a `domain/` (1.1) | ✅ | — (commit `afbb19b`) |
| Ampliar pruebas de borde del motor (1.2) | ✅ | — (43 pruebas en `test_dominio_auditoria.py`) |
| Cerrar huecos de cobertura 0 % (1.3) | ❌ | `db/models.py` y `rag/repositorios_pgvector.py` en 0 %; solo `cli_conocimiento.py` excluido. Fijar qué entra o cubrirlos |
| Habilitar las 7 pruebas omitidas en CI (1.4) | ⚠️ | Job `postgres` existe, pero el job principal corre `-m "not postgres and not gemini"` |
| **Rendimiento P95/P99 (1.6)** | ❌ 🔴 | Scripts k6 existen, pero **no hay reporte de cifras**. Bloquea la tabla de la Sección 3 (Rol B) |
| Reporte de cobertura formal (1.7) | ⚠️ | Umbral `fail_under=80` fijado; falta documentar el número final y justificar exclusiones |
| Sección 3 del PDF (parte pruebas) | ❌ | Redactar |

## Rol B — Laura (Evals, Golden Dataset y Graders) → Sección 3 (evals)

| Tarea (guía) | Estado | Qué falta |
|---|---|---|
| Golden Dataset ≥20 tareas (2.1) | ✅ | — (20 tareas, reapuntadas al dominio) |
| Grader determinista (2.2) | ✅ | — |
| Grader LLM-as-a-Judge (2.3) | ✅ | — (backend simulado; Gemini real pendiente de decisión de equipo) |
| Calibración humano vs. juez (2.4) | ✅ | — (84.6 %) |
| Tabla cuantitativa (2.5) | ⚠️ | Completa salvo la fila **P95/P99**, que depende de Sebastián |
| Sección 3 del PDF (parte evals) | ❌ | Redactar el borrador para Juan David |

## Rol C — Ricardo (Seguridad del Código Generado) → Sección 4

| Tarea (guía) | Estado | Qué falta |
|---|---|---|
| Modelado de amenazas ≥4 vectores (3.1) | ❌ | No existe `docs/specs/sdd/05-modelado-amenazas.md` |
| SAST + `pip-audit` (3.2) | ❌ | Declarados como deps, pero sin corrida ni hallazgos documentados |
| **≥15 pruebas negativas en `tests/security/` (3.3)** | ❌ 🔴 | La carpeta solo tiene README; **0 pruebas**. Mover las dispersas de `tests/conocimiento_normativo/` y completar hasta 15 |
| Remediaciones + tabla antes/después (3.4) | ❌ | Depende de tener las pruebas primero |
| Sección 4 del PDF | ❌ | Redactar |

## Rol D — Juan David (Skills, Revisión Humana y DevOps) → Secciones 5, 6 y coordinación

| Tarea (guía) | Estado | Qué falta |
|---|---|---|
| Rama `entregable-3` + deps dev + scaffold (Fase 0) | ✅ | — |
| 2 skills nuevas `edge-case-gen` + `sec-audit` (4.1) | ✅ | — |
| Continuar revisión humana (4.2) | ✅ en curso | Se sigue llenando (todos aportan) |
| CI ampliado (4.4) | ✅ | — (rama E3, cobertura, bandit, pip-audit, ruff, mypy, Postgres) |
| README para E3 (4.5) | ✅ | — |
| Tag `v1.0.0` (5.3) | ✅ | — |
| **PDF final `grupo-5-e3.pdf` (Fase 5)** | ❌ 🔴 | Solo existe `grupo-5-e3-borrador` con placeholders `_TBD_`. Falta el PDF definitivo con las 6 secciones y tablas reales |
| Secciones 5 y 6 del PDF | ❌ | Redactar |

## Resumen

- **A (Sebastián):** le falta lo más crítico para desbloquear a Laura → **P95/P99** 🔴, cerrar cobertura y su sección.
- **B (Laura):** casi lista; solo redactar su parte de la Sección 3.
- **C (Ricardo):** el gran pendiente → modelado de amenazas, SAST, ≥15 pruebas de seguridad, remediaciones y Sección 4. Casi nada hecho.
- **D (Juan David):** trabajo técnico completo; falta **armar el PDF final** (depende de A, B y C) y escribir Secciones 5 y 6.
- **Transversal (todos):** las 6 secciones del PDF y limpiar lint/tipos del repo (284 ruff + 10 mypy) para que el grader/CI quede verde.

---

## Mensaje para WhatsApp

> Equipo, les cuento cómo vamos para cerrar el E3. Lo mío (Laura, evals) ya está: Golden
> Dataset de 20 tareas, los 2 graders y la calibración, todo corriendo. Para terminar mi tabla
> de la Sección 3 me falta **una sola cosa de Sebas: las cifras de P95/P99** (correr los k6 de
> `tests/load/` y pasarme los números). Ricardo, de tu lado falta casi todo lo de seguridad
> (modelado de amenazas con 4+ vectores, bandit/pip-audit y las 15 pruebas negativas en
> `tests/security/`), que es la Sección 4. Juan David, cuando Sebas, Ricardo y yo te pasemos
> las tablas armas el PDF final (hoy es solo borrador con huecos) y las Secciones 5 y 6.
> ¿Podemos cuadrar una llamada corta para repartir lo que queda? 🙌
