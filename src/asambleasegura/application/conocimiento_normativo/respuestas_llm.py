"""Validación de respuestas del LLM: el texto del modelo se trata como no confiable."""

from __future__ import annotations

import json
import re


class RespuestaInvalida(Exception):
    """La respuesta del modelo no cumple el formato esperado."""


_BLOQUE_JSON = re.compile(r"```(?:json)?\s*(\{.*\})\s*```", re.DOTALL)


def parsear_json(texto: str) -> dict:
    """Acepta JSON puro o un bloque ```json```; cualquier otra cosa es inválida."""
    if not isinstance(texto, str) or not texto.strip():
        raise RespuestaInvalida("respuesta vacía")
    candidato = texto.strip()
    m = _BLOQUE_JSON.search(candidato)
    if m:
        candidato = m.group(1)
    try:
        datos = json.loads(candidato)
    except json.JSONDecodeError as exc:
        raise RespuestaInvalida(f"JSON mal formado: {exc.msg}") from exc
    if not isinstance(datos, dict):
        raise RespuestaInvalida("se esperaba un objeto JSON")
    return datos
