"""Traducción de errores de aplicación a respuestas HTTP.

Se registra como manejadores de excepción en la app. Mantiene la regla
hexagonal: los casos de uso lanzan excepciones de dominio neutras y solo este
adaptador conoce los códigos HTTP.
"""

from __future__ import annotations

from fastapi import FastAPI, Request, status
from fastapi.responses import JSONResponse

from ...application.exceptions import (
    Conflicto,
    ErrorDeAplicacion,
    NoEncontrado,
    ReglaDeDominioViolada,
)

_MAPA_ESTADO: tuple[tuple[type[ErrorDeAplicacion], int], ...] = (
    (NoEncontrado, status.HTTP_404_NOT_FOUND),
    (ReglaDeDominioViolada, status.HTTP_400_BAD_REQUEST),
    (Conflicto, status.HTTP_409_CONFLICT),
)


def _estado_para(exc: ErrorDeAplicacion) -> int:
    for tipo, codigo in _MAPA_ESTADO:
        if isinstance(exc, tipo):
            return codigo
    return status.HTTP_422_UNPROCESSABLE_ENTITY


def registrar_manejadores(app: FastAPI) -> None:
    @app.exception_handler(ErrorDeAplicacion)
    async def _manejar(request: Request, exc: ErrorDeAplicacion) -> JSONResponse:
        return JSONResponse(
            status_code=_estado_para(exc),
            content={"detail": str(exc) or exc.__class__.__name__},
        )
