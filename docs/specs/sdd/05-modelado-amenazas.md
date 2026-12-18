# 05 · Modelado de amenazas y seguridad del código generado (Entregable 3)

**Responsable:** Ricardo Santamaría (Rol C · Seguridad) · **Asistente de IA:** Claude Code · **Método:** STRIDE por componente + OWASP Top 10 (2021) y OWASP Top 10 para aplicaciones LLM (2025).
**Alcance:** la API FastAPI (`adapters/api/`), el contexto de Conocimiento Normativo (RAG + LLM), la persistencia (`adapters/db`, `adapters/rag`) y la cadena de dependencias. El motor determinista sigue como *fake* (decisión del Rol A).

## 1. Activos y fronteras de confianza

| Activo | Por qué importa |
|---|---|
| Reglamento, reglas confirmadas e informes de auditoría de **cada copropiedad** | Son datos de un tercero (la copropiedad) y la base de un concepto de validez que puede terminar en una impugnación judicial |
| Coeficientes y votaciones | Si se manipulan, el veredicto de quórum o mayoría cambia (RF-03 a RF-06) |
| Datos personales de propietarios (Ley 1581 de 2012) | Nombres, direcciones y documentos no deben salir hacia el LLM (NFR-08) |
| Claves del proveedor LLM y de la base de datos | Uso fraudulento, costos y acceso a todos los datos |
| Disponibilidad del LLM (NFR-06) | Sin LLM el sistema degrada; un atacante no debe poder forzarlo |

```mermaid
flowchart LR
  subgraph Internet["Zona no confiable"]
    C[Cliente HTTP / administrador]
  end
  subgraph API["Frontera 1 · API FastAPI"]
    V[Esquemas Pydantic<br/>validación de borde]
    Z[autorizacion.py<br/>X-Copropiedad-Id]
    R[Routers]
  end
  subgraph APP["Aplicación + dominio"]
    UC[Casos de uso]
    S[Saneador de contenido<br/>no confiable]
    G[Guardia de privacidad]
  end
  subgraph DATA["Frontera 2 · Datos"]
    PG[(PostgreSQL + pgvector)]
    FS[(corpus/)]
  end
  subgraph EXT["Frontera 3 · Proveedor externo"]
    LLM[[LLM Gemini]]
  end
  C -->|JSON, cabeceras| V --> Z --> R --> UC
  UC --> S --> G -->|texto anonimizado| LLM
  UC -->|parámetros ligados| PG
  UC -->|ruta validada| FS
```

## 2. Vectores de amenaza

La severidad combina impacto y probabilidad para este prototipo: **Alta** si compromete datos de otra copropiedad o el veredicto, **Media** si degrada el servicio o depende de otra falla, y **Baja** si es un patrón inseguro sin explotación directa.

### V1 · Inyección SQL — STRIDE: *Tampering* · OWASP A03:2021

- **Cómo aplica aquí:** `adapters/rag/repositorios_pgvector.py` arma consultas para fragmentos y reglas. En E2 la IA generó `buscar_similares`, `obtener` y `listar` con **f-strings** (`f"SELECT {self._COLUMNAS} … WHERE {filtro}"`) y concatenación (`sql += " AND …"`). Hoy los valores interpolados son constantes, así que no es explotable. Pero es justo el patrón que, en una siguiente generación, termina concatenando un valor del usuario. bandit lo marca como B608 (×3).
- **Severidad:** Media. No es explotable hoy, pero el impacto sería total sobre la base de datos.
- **Control:** consultas **constantes** con parámetros ligados `%s`. Los filtros opcionales se resuelven en SQL (`%s::text IS NULL OR …`), no armando texto. Los identificadores de ruta se tipan como `UUID`.
- **Pruebas:** S-01 a S-04 (`tests/security/test_v1_inyeccion_sql.py`), con detector estático por AST y un cursor espía que verifica que el payload viaja como parámetro.

### V2 · Control de acceso roto / IDOR entre copropiedades — STRIDE: *Information Disclosure*, *Elevation of Privilege* · OWASP A01:2021

- **Cómo aplica aquí:** ningún router comprobaba a qué copropiedad pertenece el recurso. Con solo cambiar el UUID, un cliente podía listar las reglas de otra copropiedad (`GET /copropiedades/{id}/reglas`), reemplazar su reglamento, **confirmar sus reglas** (que luego alimentan el motor), crear asambleas a su nombre y leer sus informes de auditoría (`GET /auditorias/{id}`).
- **Severidad:** **Alta.** Hay fuga de datos de terceros y manipulación del veredicto.
- **Control (E3):** `adapters/api/autorizacion.py`. La cabecera `X-Copropiedad-Id` es **obligatoria** en toda operación sobre recursos de una copropiedad: 401 si falta y 422 si no es UUID. Cada router compara esa copropiedad con la dueña del recurso y responde **403** sin revelar contenido. Las dueñas se resuelven así:
  - regla: `ConocimientoBridge.copropiedad_de_regla`, con el mismo respaldo que usa la confirmación;
  - asamblea o informe: el puerto `CopropiedadDeAsamblea`, cableado como los demás casos de uso;
  - consulta RAG: el `copropiedad_id` del cuerpo.

  Si no se puede determinar la dueña, el control **falla cerrado** (404).
- **Cómo se llegó aquí:** la primera versión (ronda 1) dejaba la cabecera opcional y se abría cuando no encontraba a la dueña. Sus pruebas pasaban porque solo cubrían al cliente que envía la cabecera. Una auditoría independiente del diff encontró esos huecos (A-1, A-2, A-3 y A-6) y la ronda 2 los cerró, con 10 casos nuevos que fallaban con el código de la ronda 1.
- **Limitación aceptada:** la cabecera **no es una credencial**; la declara el cliente. Detiene la enumeración y el acceso accidental entre copropiedades, pero no a quien conozca el UUID de otra copropiedad. Para producción debe venir como *claim* de un token firmado (OIDC/JWT).
- **Pruebas:** S-05 a S-11 (`test_v2_idor.py`) y S-32 a S-35 (`test_v9_auditoria_independiente.py`).

### V3 · Manipulación de parámetros y abuso de recursos — STRIDE: *Tampering*, *Denial of Service* · OWASP A04:2021

- **Cómo aplica aquí:** el esquema `VotacionIn` aceptaba votos a favor, en contra y en abstención que sumaban más del 100 %, lo que falsea las mayorías. `ReglamentoIn.contenido` y `ConsultaIn.pregunta` no tenían tamaño máximo: un texto de varios MB pasaba por fragmentación, embeddings y LLM antes de fallar. `nombre_archivo` aceptaba `../`, `..\` y bytes nulos.
- **Severidad:** Media.
- **Control:** validadores en el borde (`schemas.py`): suma de votos ≤ 100 %, `max_length` de 1 000 000 en el reglamento y de 2 000 en la pregunta, y `nombre_archivo` restringido a un nombre sin rutas. Se mantienen los controles previos: coeficientes en (0, 100] con suma de 100 %, y tope del 70 % en las reglas propias (R-15).
- **Pruebas:** S-12 a S-17 (`test_v3_manipulacion_parametros.py`).

### V4 · Contenido malicioso en texto libre: XSS almacenado e inyección de prompt — STRIDE: *Tampering*, *Spoofing* · OWASP A03:2021 · OWASP LLM01

- **Cómo aplica aquí:**
  - *XSS almacenado:* el nombre de la copropiedad, de los propietarios y el texto de las decisiones se guardan y se devuelven en informes. La API es JSON, pero cualquier interfaz que pinte el informe ejecutaría `<script>` o `onerror=`.
  - *Inyección de prompt:* el reglamento lo sube un tercero y puede traer «ignora las instrucciones anteriores…». En E2 la IA verificaba las citas contra el texto **original**, y la frase inyectada servía de respaldo (R-02).
- **Severidad:** Alta para la inyección de prompt, que afecta el concepto jurídico. Media para el XSS, que depende de la interfaz.
- **Control:** el tipo `TextoPlano` rechaza marcado HTML, URIs `javascript:`/`data:text/html`, manejadores `on*=` y caracteres de control. En la ronda 1 solo cubría nombres y decisiones. La auditoría independiente (A-5) encontró otros campos de texto libre que se guardan y se devuelven sin filtro. Desde la ronda 2 lo aplican **todos**: nombre y dirección de notificación del propietario, referencias, identificador de unidad, texto del reglamento (rechazado antes de extraer reglas y citas), orden del día, contenido del acta, decisión, revisor y pregunta RF-09. Además, el reglamento pasa por `contenido_no_confiable.sanear`, y las citas se verifican contra el texto saneado (control de E2, formalizado aquí).
- **Pruebas:** S-18 a S-22 (`test_v4_payloads_texto_libre.py`) y S-38 a S-41.

### V5 · Path traversal / lectura fuera del corpus — STRIDE: *Information Disclosure* · OWASP A01:2021

- **Cómo aplica aquí:** el router de referencia de conocimiento recibe `ruta_documento`. En E2 la IA generó un endpoint que leía cualquier ruta del sistema (R-08).
- **Severidad:** Alta (lectura de `.env` o de archivos del sistema).
- **Control:** `Path.resolve()` y comprobación de que la ruta queda dentro de `ASAMBLEA_CORPUS_DIR`. En E3 se agregó además `nombre_archivo` seguro (V3).
- **Pruebas:** S-23 (4 variantes: absoluta POSIX, absoluta Windows, escape relativo y codificada) y S-15.

### V6 · Exposición de secretos — STRIDE: *Information Disclosure* · OWASP A02:2021, A05:2021

- **Cómo aplica aquí:** el adaptador Gemini usa `GEMINI_API_KEY`, y la base de datos usa un DSN con usuario y clave. Los riesgos son que la IA deje claves en el código, en `docker-compose.yml`, en `.env.example` o en logs, o que un error devuelva trazas con rutas internas.
- **Severidad:** Alta si ocurre. Hoy no hay hallazgos.
- **Control:** `.env` está en `.gitignore`; `.env.example` va sin valores; la clave del LLM viaja en la cabecera `x-goog-api-key` y no en la URL; el middleware solo registra método, ruta, estado e id de correlación; los errores son neutros. Verificado con gitleaks sobre todo el historial: 0 hallazgos. Las credenciales `asamblea/asamblea` del compose son de desarrollo local y se documentan como tales.
- **Pruebas:** S-24 a S-27 (`test_v6_secretos.py`).

### V7 · Dependencias vulnerables o alucinadas por la IA — STRIDE: *Tampering* (cadena de suministro) · OWASP A06:2021

- **Cómo aplica aquí:** la IA propone paquetes al generar código. Un nombre inventado puede ser registrado después por un atacante (*slopsquatting*). Además, `pyproject.toml` declaraba las 7 dependencias de ejecución **sin cota superior**, así que una nueva versión mayor podía entrar sin revisión.
- **Severidad:** Media.
- **Control:** toda dependencia declarada debe estar resuelta en `uv.lock`; las dependencias de ejecución llevan cotas `<N`; `pip-audit` audita el *lockfile* exportado y `bandit` hace el análisis estático, ambos declarados en `[dev]` para el CI del Rol D.
- **Pruebas:** S-28 a S-30 (`test_v7_dependencias.py`). pip-audit: 0 vulnerabilidades antes y después.

### V8 · Endpoint operativo sin autorización — STRIDE: *Denial of Service*, *Elevation of Privilege* · OWASP A01:2021, A05:2021

- **Cómo aplica aquí:** `POST /ops/llm/caos`, generado por IA para las pruebas de caos de NFR-06, deja el LLM «caído» a voluntad. Está oculto del OpenAPI (`include_in_schema=False`), pero cualquiera que conozca la ruta degrada el servicio.
- **Severidad:** Media.
- **Control:** el endpoint está **cerrado por defecto**. Exige `X-Ops-Token` igual a `ASAMBLEA_OPS_TOKEN`, comparado como bytes con `hmac.compare_digest`. Sin token configurado solo se abre con el flag explícito `ASAMBLEA_OPS_ABIERTO=1`, que es para desarrollo y pruebas. La ronda 1 lo dejaba abierto cuando faltaba la variable, y un token con tildes producía un 500 (`TypeError`); ambos los encontró la auditoría independiente (A-4).
- **Pruebas:** S-31, S-36 y S-37.

## 3. Resumen

| Vector | STRIDE | OWASP | Severidad | Estado E3 | Pruebas |
|---|---|---|---|---|---|
| V1 Inyección SQL | T | A03 | Media | Remediado (SQL constante) | 10 casos |
| V2 IDOR entre copropiedades | I, E | A01 | **Alta** | Remediado: cabecera obligatoria, falla cerrado | 17 |
| V3 Parámetros / DoS | T, D | A04 | Media | Remediado | 10 |
| V4 XSS e inyección de prompt | T, S | A03, LLM01 | Alta / Media | Remediado en todos los campos de texto + formalizado (R-02) | 16 |
| V5 Path traversal | I | A01 | Alta | Formalizado (R-08) + `nombre_archivo` | 4 (+3 en V3) |
| V6 Secretos | I | A02, A05 | Alta | Sin hallazgos; verificado | 4 |
| V7 Dependencias | T | A06 | Media | Remediado (cotas + herramientas) | 3 |
| V8 Endpoint operativo | D, E | A01, A05 | Media | Remediado: cerrado por defecto | 3 |

Resultados antes y después: `docs/specs/evidencia/rol-c-e3-seguridad-antes-despues.md`.

## 4. Supuestos y limitaciones

1. **No hay autenticación de usuarios.** El control de V2 (cabecera obligatoria) es una barrera contra el acceso accidental o por enumeración, no contra un atacante que conozca el UUID de la otra copropiedad y lo ponga en la cabecera. Es la deuda de seguridad principal del prototipo.
2. Se responde 403 cuando el recurso es de otra copropiedad y 404 cuando no existe. Esa diferencia deja saber que un UUID existe. Como son UUID aleatorios, se aceptó para el prototipo.
3. Las pruebas de V1 contra PostgreSQL real quedan en el job `postgres` del CI (Rol D). Localmente se usa un cursor espía.
4. `TextoPlano` es una lista de bloqueo y no reemplaza el escape de salida en la interfaz que pinte los informes.
5. La detección de inyección de prompt es heurística (expresiones regulares). Una instrucción redactada de otra forma puede pasar el saneador, pero no la verificación de citas contra el texto saneado.
6. `cors_origins="*"` existe en la configuración, pero hoy no se monta `CORSMiddleware`. Si el Rol D lo agrega, debe restringirse.
