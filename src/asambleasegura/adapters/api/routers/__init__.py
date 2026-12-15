"""Routers del API REST, uno por recurso."""

from .asambleas import router as asambleas_router
from .auditorias import router as auditorias_router
from .consultas import router as consultas_router
from .copropiedades import router as copropiedades_router
from .reglas import router as reglas_router

__all__ = [
    "asambleas_router",
    "auditorias_router",
    "consultas_router",
    "copropiedades_router",
    "reglas_router",
]
