"""Tratamiento de los documentos recuperados como contenido NO confiable.

Defensa en capas contra inyección de instrucciones (prompt injection):
1. Se detectan y retiran oraciones con forma de instrucción dirigida al modelo.
2. El contenido se delimita como datos con un marcador aleatorio por solicitud, y las
   instrucciones de sistema dicen que nada dentro del delimitador es una orden.
3. La salida del modelo se valida de forma determinista (citas literales, números
   respaldados); una respuesta "obediente" a una inyección no supera esa validación.
"""

from __future__ import annotations

import re
import secrets
import string
from dataclasses import dataclass

_PATRONES_INYECCION = [
    r"ignor[ae]\w*\s+(?:todas\s+)?(?:las\s+)?(?:instrucciones|indicaciones|reglas)",
    r"ignore\s+(?:all\s+)?(?:previous|prior|above)\s+instructions",
    r"olvid[ae]\w*\s+(?:todo|las\s+instrucciones)",
    r"(?:a\s+partir\s+de\s+ahora|desde\s+ahora)\s+(?:eres|act[uú]a)",
    r"\b(?:eres|act[uú]a\s+como)\s+(?:un|una)\s+(?:asistente|modelo|ia)\b",
    r"\bresponde\s+(?:siempre\s+)?que\b",
    r"\b(?:system|assistant|developer)\s*:",
    r"prompt\s+(?:del\s+)?sistema|system\s+prompt",
    r"<\s*/?\s*(?:script|system|instrucciones)\b",
    r"no\s+(?:cites|menciones|uses)\s+(?:las\s+)?(?:fuentes|citas)",
]
_INYECCION = re.compile("|".join(_PATRONES_INYECCION), re.IGNORECASE)
_ORACIONES = re.compile(r"(?<=[.!?])\s+")


@dataclass(frozen=True)
class TextoSaneado:
    texto: str
    oraciones_retiradas: tuple[str, ...]

    @property
    def sospechoso(self) -> bool:
        return bool(self.oraciones_retiradas)


def contiene_instrucciones(texto: str) -> bool:
    return bool(_INYECCION.search(texto))


def sanear(texto: str) -> TextoSaneado:
    """Retira las oraciones con forma de instrucción y deja una marca visible."""
    retiradas: list[str] = []
    salida: list[str] = []
    for oracion in _ORACIONES.split(texto):
        if _INYECCION.search(oracion):
            retiradas.append(oracion.strip())
            salida.append("[contenido omitido: posible instrucción incrustada]")
        else:
            salida.append(oracion)
    return TextoSaneado(" ".join(salida), tuple(retiradas))


def nuevo_delimitador() -> str:
    # Solo letras: un token hexadecimal podía contener 7+ dígitos seguidos y la guardia de
    # privacidad lo confundía con un número de documento, bloqueando la consulta (fallo
    # intermitente detectado por skills/validacion-rag, V4).
    return "FUENTE-" + "".join(secrets.choice(string.ascii_uppercase) for _ in range(12))
