# Propuesta de ADR-1 · Proveedor de LLM y frontera con la IA (borrador del Rol C)

> Borrador para que el Rol A lo integre en `docs/specs/sdd/03-arquitectura.md`. No es una decisión aprobada por el equipo.

**Contexto.** RF-02 y RF-09 necesitan un modelo de lenguaje; NFR-06 exige que su falla no afecte al motor determinista y NFR-08 que ningún dato personal llegue al proveedor. El curso trabaja con Gemini.

**Decisión propuesta.**
1. La aplicación habla con la IA solo a través del puerto `LLMProvider` (`src/asambleasegura/ports/conocimiento_normativo.py`). Ningún módulo de `domain/` ni el motor importan `adapters/llm`.
2. Adaptador real inicial: Gemini por REST (`adapters/llm/gemini.py`); dobles `FakeLLM` para pruebas y para trabajar sin clave.
3. Todo adaptador real se envuelve en `LLMConGuardiaPrivacidad` (anonimiza y bloquea datos personales) y `LLMResiliente` (timeout, cortacircuitos, degradación).
4. Embeddings locales por hashing (256 dimensiones) en pgvector, para no enviar documentos al proveedor.
5. El LLM nunca decide quórum ni mayorías: solo extrae reglas con cita (que un humano confirma), explica y responde consultas con cita o se abstiene.

**Alternativas consideradas.** Llamar al SDK del proveedor desde los casos de uso (más simple, pero acopla y rompe NFR-06/NFR-08); embeddings de Gemini (mejor recuperación, pero envían el texto del reglamento al proveedor y dependen de la red).

**Consecuencias.** Cambiar de proveedor es escribir un adaptador nuevo. La calidad de recuperación con embeddings por hashing es menor que con embeddings semánticos (limitación documentada en la sección 6). Quedan abiertas A-06, A-07 y A-08 de `docs/specs/hallazgos.md`.
