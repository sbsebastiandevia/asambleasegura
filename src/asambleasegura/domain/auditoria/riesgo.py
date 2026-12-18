"""Estimación del nivel de riesgo a partir de los hallazgos."""
from __future__ import annotations

from collections.abc import Iterable
from typing import Protocol

from .modelos import NivelRiesgo, Veredicto


class _ConVeredicto(Protocol):
    @property
    def veredicto(self) -> Veredicto: ...


def estimar_riesgo(hallazgos: Iterable[_ConVeredicto]) -> NivelRiesgo:
    lista = list(hallazgos)
    graves = sum(1 for h in lista if h.veredicto in {Veredicto.nula, Veredicto.impugnable})
    if graves >= 2 or any(h.veredicto == Veredicto.nula for h in lista):
        return NivelRiesgo.alto
    return NivelRiesgo.medio if graves == 1 else NivelRiesgo.bajo
