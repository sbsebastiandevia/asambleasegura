"""Adaptador primario FastAPI del contexto Conocimiento Normativo (router montable).

PROVISIONAL / REFERENCIA PARA LAURA (Rol B): según la guía del equipo, los endpoints
(POST /copropiedades/{id}/reglamento, POST /reglas/{id}/confirmar, POST /consultas) los
implementa Laura. Este router solo demuestra cómo llamar a los casos de uso del Rol C y
puede eliminarse cuando existan sus endpoints. Los contratos definitivos son de ella. Este router expone
los casos de uso para poder integrarlos y probarlos; las rutas y esquemas deben alinearse
con el OpenAPI del equipo. Montaje en la app principal:

    from asambleasegura.adapters.api.conocimiento_normativo_referencia import crear_router
    app.include_router(crear_router(contexto), prefix="/api/v1")
"""

from __future__ import annotations

import os
from pathlib import Path

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from asambleasegura.application.conocimiento_normativo.revisar_reglas import ReglaNoEncontrada
from asambleasegura.domain.conocimiento_normativo.errores import TransicionInvalida
from asambleasegura.domain.conocimiento_normativo.modelos import ReglaPropia
from asambleasegura.adapters.composicion_conocimiento import Contexto, cargar_documento


class ConsultaIn(BaseModel):
    pregunta: str = Field(min_length=3, max_length=1000)
    copropiedad_id: str | None = None


class CitaOut(BaseModel):
    referencia: str
    version_documento: str
    huella_documento: str
    texto: str


class ConsultaOut(BaseModel):
    respuesta: str
    abstencion: bool
    degradada: bool
    motivo: str
    citas: list[CitaOut]
    advertencias: list[str]


class ReglaOut(BaseModel):
    id: str
    estado: str
    tipo: str
    asunto: str
    umbral_porcentaje: float | None
    cita: CitaOut
    observaciones: list[str]
    revisor: str | None = None


class ExtraccionIn(BaseModel):
    ruta_documento: str  # provisional: en la API final será una carga de archivo


class ConfirmacionIn(BaseModel):
    revisor: str = Field(min_length=1)
    comentario: str = ""
    umbral_porcentaje: float | None = Field(default=None, gt=0, le=100)


class RechazoIn(BaseModel):
    revisor: str = Field(min_length=1)
    comentario: str = Field(min_length=1)


def _cita(c) -> CitaOut:
    return CitaOut(referencia=c.referencia, version_documento=c.version_documento,
                   huella_documento=c.huella_documento, texto=c.texto)


def _regla(r: ReglaPropia) -> ReglaOut:
    return ReglaOut(id=r.id, estado=r.estado.value, tipo=r.tipo.value, asunto=r.asunto,
                    umbral_porcentaje=r.umbral_porcentaje, cita=_cita(r.cita),
                    observaciones=list(r.observaciones),
                    revisor=r.revision.revisor if r.revision else None)


def crear_router(ctx: Contexto) -> APIRouter:
    router = APIRouter(tags=["conocimiento-normativo"])

    @router.post("/consultas", response_model=ConsultaOut)
    def consultar(body: ConsultaIn) -> ConsultaOut:
        r = ctx.consultar.ejecutar(body.pregunta, body.copropiedad_id)
        return ConsultaOut(respuesta=r.texto, abstencion=r.abstencion, degradada=r.degradada,
                           motivo=r.motivo, citas=[_cita(c) for c in r.citas],
                           advertencias=list(r.advertencias))

    @router.post("/copropiedades/{copropiedad_id}/reglamento", response_model=list[ReglaOut], status_code=201)
    def extraer(copropiedad_id: str, body: ExtraccionIn) -> list[ReglaOut]:
        base = Path(os.getenv("ASAMBLEA_CORPUS_DIR", Path(__file__).resolve().parents[4] / "corpus")).resolve()
        ruta = Path(body.ruta_documento).resolve()
        if not ruta.is_relative_to(base) or not ruta.is_file():
            # Evita lecturas arbitrarias del sistema de archivos (path traversal).
            raise HTTPException(400, "Documento fuera del directorio de corpus permitido")
        doc = cargar_documento(ruta, copropiedad_id)
        ctx.indexar.ejecutar(doc)
        return [_regla(r) for r in ctx.extraer.ejecutar(doc).reglas]

    @router.get("/copropiedades/{copropiedad_id}/reglas/pendientes", response_model=list[ReglaOut])
    def pendientes(copropiedad_id: str) -> list[ReglaOut]:
        return [_regla(r) for r in ctx.revisar.pendientes(copropiedad_id)]

    @router.post("/reglas/{regla_id}/confirmar", response_model=ReglaOut)
    def confirmar(regla_id: str, body: ConfirmacionIn) -> ReglaOut:
        try:
            return _regla(ctx.revisar.confirmar(regla_id, body.revisor, body.comentario, body.umbral_porcentaje))
        except ReglaNoEncontrada:
            raise HTTPException(404, "Regla no encontrada")
        except TransicionInvalida as exc:
            raise HTTPException(409, str(exc))

    @router.post("/reglas/{regla_id}/rechazar", response_model=ReglaOut)
    def rechazar(regla_id: str, body: RechazoIn) -> ReglaOut:
        try:
            return _regla(ctx.revisar.rechazar(regla_id, body.revisor, body.comentario))
        except ReglaNoEncontrada:
            raise HTTPException(404, "Regla no encontrada")
        except TransicionInvalida as exc:
            raise HTTPException(409, str(exc))

    @router.get("/copropiedades/{copropiedad_id}/reglas-aplicables/{version}")
    def aplicables(copropiedad_id: str, version: str) -> dict:
        conjunto = ctx.reglas_aplicables.ejecutar(copropiedad_id, version)
        return {"version_conjunto": conjunto.version_conjunto,
                "reglas": [r.__dict__ for r in conjunto.reglas]}

    return router
