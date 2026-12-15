"""Errores de la capa de aplicación.

Son independientes del transporte. El adaptador de API (``errors.py``) los
traduce a códigos HTTP: ``NoEncontrado`` → 404, ``ReglaDeDominioViolada`` → 400,
``Conflicto`` → 409. Los casos de uso del dominio lanzan estas excepciones; los
routers no las construyen, solo las dejan propagar.
"""

from __future__ import annotations


class ErrorDeAplicacion(Exception):
    """Base de los errores de la capa de aplicación."""


class NoEncontrado(ErrorDeAplicacion):
    """El recurso solicitado no existe (se traduce a 404)."""


class ReglaDeDominioViolada(ErrorDeAplicacion):
    """Una invariante del dominio no se cumple (se traduce a 400).

    Ejemplo: los coeficientes de una copropiedad no suman 100 % (± 0,01).
    """


class Conflicto(ErrorDeAplicacion):
    """El estado actual del recurso impide la operación (se traduce a 409).

    Ejemplo: confirmar una regla ya confirmada, o re-emitir una auditoría
    inmutable.
    """
