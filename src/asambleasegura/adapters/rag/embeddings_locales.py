"""Embeddings locales deterministas (hashing de términos y bigramas, sin red).

Decisión provisional (ver docs/specs/rol-c/decisiones-provisionales.md, DP-03): sirven
para el prototipo y las pruebas porque son reproducibles, gratuitos y no envían datos
fuera del sistema. Su calidad semántica es inferior a la de un modelo de embeddings; se
pueden sustituir por GeminiEmbeddings sin tocar la aplicación (mismo puerto).
"""

from __future__ import annotations

import hashlib
import math
import re
import unicodedata
from typing import Sequence

_STOP = set(
    "a al ante bajo con contra de del desde durante el en entre hacia hasta la las lo los "
    "para por que se según sin sobre su sus un una uno unos unas y o u e ni es son ser "
    "cual cuál cuales cuáles como cómo cuando cuánto cuánta cuántos cuántas qué quien "
    "esta este esto estos estas ese esa eso le les ya no si más mas muy puede pueden".split()
)


def _tokens(texto: str) -> list[str]:
    t = unicodedata.normalize("NFD", texto.lower())
    t = "".join(c for c in t if unicodedata.category(c) != "Mn")
    palabras = [p for p in re.findall(r"[a-z0-9]+", t) if p not in _STOP and len(p) > 1]
    # Raíz ingenua: recorta a 6 caracteres para agrupar variantes (convoca/convocatoria).
    return [p[:6] for p in palabras]


class EmbeddingsHash:
    def __init__(self, dimension: int = 256) -> None:
        self.dimension = dimension

    def _vector(self, texto: str) -> list[float]:
        v = [0.0] * self.dimension
        toks = _tokens(texto)
        rasgos = toks + [f"{a}_{b}" for a, b in zip(toks, toks[1:])]
        for r in rasgos:
            h = int.from_bytes(hashlib.blake2b(r.encode(), digest_size=8).digest(), "big")
            v[h % self.dimension] += 1.0 if (h >> 63) == 0 else -1.0
        norma = math.sqrt(sum(x * x for x in v)) or 1.0
        return [x / norma for x in v]

    def embeber(self, textos: Sequence[str]) -> list[list[float]]:
        return [self._vector(t) for t in textos]
