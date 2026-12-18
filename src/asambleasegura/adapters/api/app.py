"""Ensamblado de la aplicación FastAPI (composition root + middleware)."""

from __future__ import annotations

import hmac
import logging
import os

from fastapi import FastAPI, Header, HTTPException, status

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
    def toggle_llm_caos(
        caido: bool = True,
        x_ops_token: str | None = Header(default=None, alias="X-Ops-Token"),
    ) -> dict[str, bool]:
        """Activa degradación NFR-06 en el LLM de conocimiento (y el fake del motor).

        V8: cerrado por defecto. Exige ``X-Ops-Token`` igual a ``ASAMBLEA_OPS_TOKEN``
        (comparación en tiempo constante, como bytes). Sin token configurado solo se
        abre con el flag explícito de desarrollo/pruebas ``ASAMBLEA_OPS_ABIERTO=1``.
        """
        esperado = os.getenv("ASAMBLEA_OPS_TOKEN", "")
        if esperado:
            recibido = (x_ops_token or "").encode("utf-8", "surrogateescape")
            if not hmac.compare_digest(recibido, esperado.encode("utf-8")):
                raise HTTPException(status.HTTP_403_FORBIDDEN, "Token de operación inválido.")
        elif os.getenv("ASAMBLEA_OPS_ABIERTO") != "1":
            raise HTTPException(status.HTTP_403_FORBIDDEN, "Endpoint operativo deshabilitado.")
        from .conocimiento_bridge import get_conocimiento_bridge
        from .dependencies import get_llm, get_store

        get_llm().caido = caido
        get_store().llm_caido = caido
        get_conocimiento_bridge().set_llm_caos(caido)
        return {"llm_caido": caido}

    return app


app = crear_app()
