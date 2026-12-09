"""Ensamblado de la aplicación FastAPI (composition root + middleware)."""

from __future__ import annotations

import logging

from fastapi import FastAPI

from .errors import registrar_manejadores
from .logging_middleware import CorrelationIdMiddleware
from .routers import (
    asambleas_router,
    auditorias_router,
    consultas_router,
    copropiedades_router,
    reglas_router,
)
from .settings import get_settings


def configurar_logging(level: str) -> None:
    logging.basicConfig(
        level=getattr(logging, level.upper(), logging.INFO),
        format="%(asctime)s %(levelname)s %(name)s %(message)s",
    )


def crear_app() -> FastAPI:
    settings = get_settings()
    configurar_logging(settings.log_level)

    app = FastAPI(
        title=settings.app_name,
        version=settings.app_version,
        description=(
            "Pre-auditoría de validez y riesgo de impugnación de asambleas de "
            "copropiedad (Ley 675 de 2001)."
        ),
    )

    app.add_middleware(CorrelationIdMiddleware)
    registrar_manejadores(app)

    app.include_router(copropiedades_router)
    app.include_router(reglas_router)
    app.include_router(asambleas_router)
    app.include_router(auditorias_router)
    app.include_router(consultas_router)

    @app.get("/health", tags=["ops"])
    def health() -> dict[str, str]:
        return {"status": "ok", "version": settings.app_version}

    @app.post("/ops/llm/caos", tags=["ops"], include_in_schema=False)
    def toggle_llm_caos(caido: bool = True) -> dict[str, bool]:
        """Activa degradación NFR-06 en el LLM de conocimiento (y el fake del motor)."""
        from .conocimiento_bridge import get_conocimiento_bridge
        from .dependencies import get_llm, get_store

        get_llm().caido = caido
        get_store().llm_caido = caido
        get_conocimiento_bridge().set_llm_caos(caido)
        return {"llm_caido": caido}

    return app


app = crear_app()
