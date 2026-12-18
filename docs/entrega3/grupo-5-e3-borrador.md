# AsambleaSegura — Entregable 3 (borrador en construcción)

Grupo 05 · Documento de trabajo editable. **No exportar a PDF todavía.**
Fuente para `grupo-5-e3-borrador.docx`. Límite del enunciado: ≤ 25 páginas al cerrar.

Repositorio: https://github.com/sbsebastiandevia/asambleasegura/tree/entregable-3  
Tag previsto: `v1.0.0`

Coordinación del informe: Juan David Gonzalez Munoz (Rol D).

---

## 1. Equipo y Roles

| Integrante | Correo | Componente que lideró (E3) |
|---|---|---|
| Sebastián Morales Devia | sebastian.morales@segurosbolivar.com | Rol A — Pruebas del sistema, cobertura ≥80 %, P95/P99 |
| Laura Nataly Cetina Siqueira | lcetina@unal.edu.co | Rol B — Golden Dataset, grader determinista, LLM-as-a-Judge |
| Ricardo Santamaria | ricardosantamaria@outlook.com | Rol C — Modelado de amenazas, ≥15 pruebas de seguridad, SAST |
| Juan David Gonzalez Munoz | judgonzalezmu@unal.edu.co | Rol D — Skills E3 (`edge-case-gen`, `sec-audit`), revisión humana, Docker/CI/README, coordinación del informe |

Regla del curso: 100 % del código generado con IA bajo supervisión humana (`docs/specs/prompt-logbook.md`, `skills/revision-humana.md`).

---

## 2. Resumen de Evolución y Estado Final del Sistema

### 2.1 Nombre y propósito

AsambleaSegura pre-audita la validez y el riesgo de impugnación de asambleas de copropiedad en Colombia (Ley 675 de 2001 y reglamento propio). No conduce votación en vivo ni reemplaza al abogado.

### 2.2 Ajustes sobre el prototipo de E2

- Rama `entregable-3` y versión `1.0.0`.
- Scaffold `evals/` (Golden Dataset + graders + reports) y `tests/security/`.
- Skills nuevas E3: `edge-case-gen` (pruebas engañosas) y `sec-audit` (secretos, SQL, path traversal, deps).
- CI ampliado: cobertura `--cov-fail-under=80`, ruff, bandit, pip-audit, skills E1–E3, enganche condicional de graders.
- Dependencias de calidad fijadas en `pyproject.toml` (`pytest-cov`, `ruff`, `mypy`, `bandit`, `pip-audit`).
- Composition root híbrido heredado de E2 (RF-02/09 reales; motor aún fake hasta Rol A).

### 2.3 Enlace

https://github.com/sbsebastiandevia/asambleasegura/tree/entregable-3

### 2.4 Verificación rápida

1. `git checkout entregable-3 && cp .env.example .env && docker compose up --build`
2. http://localhost:8000/docs
3. `pytest -m "not postgres and not gemini" --cov=asambleasegura --cov-fail-under=80`
4. `python skills/edge-case-gen/edge_case_gen.py tests && python skills/sec-audit/sec_audit.py .`

---

## 3. Estrategia de Pruebas y Pipeline de Evals

**[Pendiente — Sebastián (cobertura, P95/P99) + Laura (Golden Dataset, graders, calibración humano vs. juez)]**

Placeholders de tablas cuantitativas:

| Métrica | Valor | Evidencia |
|---|---|---|
| Cobertura lógica de negocio | _TBD_ | `pytest --cov` |
| P95 / P99 (NFR-01..04) | _TBD_ | `tests/load/` k6 |
| Tasa aprobación grader determinista | _TBD_ | `evals/reports/` |
| Concordancia humano vs. LLM-judge | _TBD_ | calibración Rol B |

---

## 4. Modelado de Amenazas y Seguridad del Código Generado

**[Pendiente — Ricardo]** ≥4 vectores STRIDE/OWASP, ≥15 pruebas en `tests/security/`, tabla antes/después, bandit/pip-audit.

Insumos ya existentes: R-02 (inyección de prompt), R-08 (path traversal), skill `sec-audit`.

---

## 5. Construcción Asistida por IA y Revisión Humana

### 5.1 Skills nuevas (E3)

| Skill | Propósito | Evidencia |
|---|---|---|
| `edge-case-gen` | Detecta pruebas engañosas (assert True, tests sin assert, solo `pass`) | `docs/specs/evidencia/rol-d-skill-edge-case-gen.txt` |
| `sec-audit` | Secretos embebidos, SQL inseguro, path traversal, deps sin pin | `docs/specs/evidencia/rol-d-skill-sec-audit.txt` |

Las skills E2 (`auditoria-hexagonal`, `validacion-rag`) se reutilizan en graders pero **no** cuentan como las ≥2 nuevas.

### 5.2 Defectos de IA detectados y corregidos (muestra Rol D)

Ver `skills/revision-humana.md` §5 (RH-07 … RH-10): omisión de ejemplos plantados, falsos positivos S2/S3, CI que no debe fallar por graders ausentes.

Bitácora: entradas E-21 a E-23 en `docs/specs/prompt-logbook.md`.

**[Completar con hallazgos de Roles A–C durante el E3]**

---

## 6. Balance Final, Limitaciones de la IA y Lecciones Aprendidas

**[Borrador — Juan David; completar con el equipo]**

### 6.1 Dónde la IA dio velocidad

- Scaffold de `evals/` y `tests/security/`, ampliación de CI y README E3 en una sesión.
- Skills deterministas con el mismo patrón E2 (`SKILL.md` + script + ejemplo que falla).

### 6.2 Dónde introdujo deuda / riesgos ocultos

- Heurísticas SAST demasiado amplias (RH-08): un gate de CI rojo no implica vulnerabilidad real.
- Skills que “se pasan la prueba a sí mismas” al omitir `ejemplos/` (RH-07 / RH-09).

### 6.3 Limitaciones abiertas (herencia E2 + E3)

- Motor determinista aún como fake (`adapters/fakes/motor.py`) hasta decisión/promoción de Rol A.
- Graders y ≥15 pruebas de seguridad pendientes de Roles B y C.
- NFR-03 con proveedor LLM real no medido en CI.

### 6.4 Prácticas recomendadas

1. Toda skill nueva debe tener un ejemplo plantado que **falle** y se ejecute en la evidencia.
2. Gates de CI compartidos: enganchar artefactos ajenos solo cuando existan (evitar bloqueo cruzado).
3. Registrar cada falso positivo de SAST/skills en `revision-humana.md` antes de relajar la regla.
