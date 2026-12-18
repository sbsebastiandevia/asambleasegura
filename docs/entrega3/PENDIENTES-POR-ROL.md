# Pendientes por rol — Entregable 3

Estado verificado sobre la rama `laura` (ya tiene el merge de `entregable-3` + el motor de
dominio del Rol A + el trabajo de evals del Rol B). Cruce de `GUIA-ENTREGABLE-3.md` con el
repo real. 🔴 = crítico / bloquea a otro.

## Rol A — Sebastián (Pruebas y Cobertura) → Sección 3 (pruebas)

> Actualizado tras el merge de `entregable-3` `5b479e8`: Sebastián subió evidencia k6 propia
> (`docs/specs/evidencia/k6-*`, incluye NFR-03) y un borrador de la Sección 3.

| Tarea (guía) | Estado | Qué falta |
|---|---|---|
| Promover motor a `domain/` (1.1) | ✅ | — (commit `afbb19b`) |
| Ampliar pruebas de borde del motor (1.2) | ✅ | — (43 pruebas en `test_dominio_auditoria.py`) |
| Cerrar huecos de cobertura 0 % (1.3) | ❌ | `db/models.py` y `rag/repositorios_pgvector.py` en 0 %; solo `cli_conocimiento.py` excluido. Fijar qué entra o cubrirlos |
| Habilitar las 7 pruebas omitidas en CI (1.4) | ⚠️ | Job `postgres` existe, pero el job principal corre `-m "not postgres and not gemini"` |
| **Rendimiento P95/P99 (1.6)** | ✅ | Hecho. Evidencia k6 de los 5 scripts (incluye NFR-03) en `docs/specs/evidencia/k6-*`. **Pendiente menor**: los hallazgos RH-S4/S5/S6 (scripts miden `/health` y con menos carga que el NFR; nfr02 y nfr06 por corregir o declarar limitación) |
| Reporte de cobertura formal (1.7) | ⚠️ | Hay evidencia de cobertura; falta documentar el número final y justificar exclusiones en el PDF |
| Sección 3 del PDF (parte pruebas) | ⚠️ | Borrador en `docs/entrega3/seccion-3-pruebas-rol-a.md`; falta pulir y fundir con la parte de evals |

## Rol B — Laura (Evals, Golden Dataset y Graders) → Sección 3 (evals)

| Tarea (guía) | Estado | Qué falta |
|---|---|---|
| Golden Dataset ≥20 tareas (2.1) | ✅ | — (20 tareas, reapuntadas al dominio) |
| Grader determinista (2.2) | ✅ | — |
| Grader LLM-as-a-Judge (2.3) | ✅ | — (backend simulado; Gemini real pendiente de decisión de equipo) |
| Calibración humano vs. juez (2.4) | ✅ | — (84.6 %) |
| Tabla cuantitativa (2.5) | ✅ | Completa. La fila P95/P99 ya trae cifras (fuente oficial: evidencia k6 de Sebastián; respaldo propio en `evals/reports/rendimiento-p95-p99.json`) |
| Sección 3 del PDF (parte evals) | ❌ | Redactar el borrador para Juan David (único pendiente mío) |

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

- **A (Sebastián):** ya corrió el P95/P99 (5 scripts, incluido NFR-03) y tiene borrador de Sección 3.
  Le queda cerrar cobertura (huecos en 0 %), resolver/declarar los hallazgos de script (RH-S4/S5/S6)
  y pulir su sección.
- **B (Laura):** lista salvo redactar su parte de la Sección 3 (evals). La tabla cuantitativa ya está
  completa, P95/P99 incluido.
- **C (Ricardo):** el gran pendiente → modelado de amenazas, SAST, ≥15 pruebas de seguridad,
  remediaciones y Sección 4. Casi nada hecho. **Ahora es el que bloquea el cierre.**
- **D (Juan David):** trabajo técnico completo; falta **armar el PDF final** (depende sobre todo de C
  ya) y escribir Secciones 5 y 6.
- **Transversal (todos):** las 6 secciones del PDF y limpiar lint/tipos del repo (~284 ruff + 10 mypy)
  para que el grader/CI quede verde.

---

## Mensaje para WhatsApp

> Equipo, update del E3. Lo mío (Laura, evals) ya quedó: Golden Dataset de 20 tareas, los 2
> graders y la calibración, todo corriendo, y la tabla de la Sección 3 ya está completa (el
> P95/P99 lo corrí yo de respaldo y Sebas ya subió la evidencia oficial de k6, incluido NFR-03 👏).
> Lo que más urge ahora es **lo de seguridad de Ricardo**: el modelado de amenazas con 4+ vectores,
> bandit/pip-audit y las 15 pruebas negativas en `tests/security/` (Sección 4), que todavía está sin
> empezar y es lo que bloquea cerrar el PDF. Sebas, te queda pulir tu Sección 3 y cerrar los huecos de
> cobertura. Juan David, con eso ya puedes armar el PDF final y las Secciones 5 y 6. ¿Cuadramos una
> llamada corta para empujar lo de seguridad? 🙌
