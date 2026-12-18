# 4. Modelado de amenazas y seguridad del código generado

*Responsable: Ricardo Santamaría (Rol C). Borrador para `grupo-5-e3.pdf`. Detalle completo en `docs/specs/sdd/05-modelado-amenazas.md` y `docs/specs/evidencia/rol-c-e3-*`.*

## 4.1 Método

Aplicamos STRIDE a las tres fronteras de confianza de AsambleaSegura:

1. Cliente → API FastAPI.
2. Aplicación → datos (PostgreSQL + pgvector y el directorio `corpus/`).
3. Aplicación → proveedor LLM.

Cada amenaza se clasificó según OWASP Top 10 (2021) y, para la parte generativa, según OWASP Top 10 para LLM. Las pruebas negativas se escribieron **antes** de tocar el código y se ejecutaron sobre la rama `entregable-2` para demostrar cada vulnerabilidad. Después se aplicaron los controles y se repitió la ejecución (ronda 1). A continuación, una **auditoría independiente del diff** revisó los controles con ojos de atacante, y sus hallazgos se trataron igual: primero una prueba que falla y luego la corrección (ronda 2). Todo el código y las pruebas los generó un asistente de IA (Claude Code) bajo revisión del responsable.

## 4.2 Vectores analizados

| Vector | STRIDE / OWASP | Cómo aplica a AsambleaSegura | Severidad | Control |
|---|---|---|---|---|
| V1 Inyección SQL | T · A03 | SQL armado con f-strings en el repositorio pgvector (generado por IA en E2) | Media | Consultas constantes con parámetros ligados y rutas tipadas como UUID |
| V2 IDOR entre copropiedades | I, E · A01 | Con el UUID de otra copropiedad se leían sus reglas e informes, se cambiaba su reglamento, se confirmaban sus reglas y se consultaba su reglamento por RAG | **Alta** | Cabecera `X-Copropiedad-Id` obligatoria (401), comparación con la dueña (403) y falla cerrado si la dueña no se resuelve (404) |
| V3 Parámetros y DoS | T, D · A04 | Votos que suman más del 100 %, textos de varios MB hacia los embeddings y el LLM, `nombre_archivo` con `../` | Media | Validación en el borde (Pydantic) |
| V4 XSS e inyección de prompt | T, S · A03, LLM01 | `<script>` almacenado en cualquier texto libre que el sistema guarda y devuelve (nombres, direcciones, reglamento, orden del día, acta, decisiones, revisor); instrucciones incrustadas en el reglamento | Alta / Media | Tipo `TextoPlano` en todos esos campos; saneamiento y verificación de citas contra el texto saneado |
| V5 Path traversal | I · A01 | Lectura de archivos fuera del corpus (R-08, E2) | Alta | Ruta resuelta y confinada a `ASAMBLEA_CORPUS_DIR` |
| V6 Secretos | I · A02, A05 | Claves del LLM o de la base de datos en el repositorio, los logs o los errores | Alta | `.env` ignorado, cabecera `x-goog-api-key`, logs mínimos; gitleaks sin hallazgos |
| V7 Dependencias alucinadas o vulnerables | T · A06 | Paquetes propuestos por la IA; 7 dependencias sin cota superior | Media | Todo resuelto en `uv.lock`, cotas `<N`, pip-audit |
| V8 Endpoint operativo abierto | D, E · A01 | `POST /ops/llm/caos` permitía a cualquiera degradar el LLM | Media | Cerrado por defecto; token `ASAMBLEA_OPS_TOKEN` comparado como bytes en tiempo constante |

## 4.3 Hallazgos de seguridad en el código generado por la IA

1. **El IDOR (V2) es el hallazgo más grave.** La IA generó en E2 routers correctos frente al contrato OpenAPI, pero sin ninguna noción de a quién pertenece cada recurso. Las 117 pruebas de E2 pasaban porque nunca usaron dos copropiedades a la vez. Es una *prueba engañosa por omisión*: la cobertura era alta, pero el escenario adversarial no existía.
2. **SQL dinámico «seguro por casualidad» (V1).** Los valores interpolados eran constantes, así que no había inyección explotable. Aun así, la IA eligió el patrón f-string, que bandit marca (B608 ×3) y que basta un cambio para volver explotable.
3. **Endpoints y validaciones pensados solo para el camino feliz (V3, V8).** Los votos podían sumar el 150 %, los textos no tenían tope de tamaño y el endpoint de caos quedó abierto.
4. **Hallazgos de bandit de menor impacto:** SHA-1 usado como identificador sin `usedforsecurity=False` (B324) y `urlopen` sin restringir el esquema (B310).
5. **La IA también se equivocó al corregir: controles que solo protegen al cliente que se porta bien.** La auditoría independiente del diff de la ronda 1 encontró que:
   - la cabecera era opcional, así que un cliente que la omitía seguía leyendo los datos de otra copropiedad;
   - el control se abría cuando no encontraba a la dueña de la regla o de la asamblea;
   - `/ops` quedaba abierto si faltaba la variable de entorno, y un token con tildes producía un error 500;
   - el filtro de XSS cubría solo 3 de los campos de texto libre;
   - `POST /consultas` no comparaba la copropiedad.

   Las 50 pruebas de la ronda 1 pasaban, porque todas enviaban la cabecera. Es el mismo patrón de *prueba engañosa por omisión* del punto 1, pero esta vez en el código de seguridad. La lección: un control generado por IA necesita una revisión adversarial aparte de sus propias pruebas.
6. **Lo que la IA hizo bien:** pip-audit no encontró vulnerabilidades, gitleaks no encontró secretos y no hubo paquetes inventados (toda dependencia está resuelta en `uv.lock`).

## 4.4 Resultados de las pruebas negativas (antes vs. después)

39 pruebas con 67 casos en `tests/security/`. Son offline y reproducibles con `pytest tests/security`.

| Vector | Casos | Fallaban con E2 (ronda 1) | Fallaban con el código de la ronda 1 (ronda 2, auditoría) | Pasan al final |
|---|---|---|---|---|
| V1 Inyección SQL | 10 | 1 | — | 10 |
| V2 IDOR | 17 | 6 | 10 | 17 |
| V3 Parámetros / DoS | 10 | 6 | — | 10 |
| V4 XSS / inyección de prompt | 16 | 6 | 5 | 16 |
| V5 Path traversal | 4 | 0 (ya corregido en E2, R-08) | — | 4 |
| V6 Secretos | 4 | 0 | — | 4 |
| V7 Dependencias | 3 | 2 | — | 3 |
| V8 Endpoint operativo | 3 | 1 | 2 | 3 |
| **Total** | **67** | **22** de 50 | **17** de 67 | **67** |

| Herramienta | Antes | Después |
|---|---|---|
| bandit (SAST) | 5 hallazgos (1 alto, 4 medios) | 0 |
| pip-audit (SCA) | 0 vulnerabilidades | 0 vulnerabilidades |
| gitleaks (secretos) | — | 0 en 26 commits |
| Suite completa | 117 pasan · cobertura 80 % | 184 pasan · cobertura 83 % (unida con `entregable-3` y el motor de dominio: **227 pasan · 84 %**) |

Los 28 casos que ya pasaban con el código de E2 formalizan controles existentes (R-02, R-08, R-15) como pruebas de regresión de seguridad. Para que la cabecera fuera obligatoria se ajustaron 3 archivos de pruebas de otros roles: ahora envían la cabecera o declaran la dueña del recurso. No se debilitó ninguna aserción.

## 4.5 Riesgo residual

El control de V2 ya es obligatorio y falla cerrado, pero se basa en una cabecera que declara el cliente, no en una credencial. Detiene la enumeración y el acceso accidental entre copropiedades, pero no a quien conozca el UUID de otra copropiedad. Para pasar a producción hace falta autenticación con un token firmado que traiga la copropiedad. Además, 403 frente a 404 deja saber si un UUID existe; se aceptó porque los UUID son aleatorios. Además, la detección de inyección de prompt es heurística, y `TextoPlano` no reemplaza el escape de salida en la interfaz.
