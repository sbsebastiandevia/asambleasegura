"""Router de consultas sobre ley/reglamento con citas (RF-09)."""

from __future__ import annotations

from fastapi import APIRouter, Depends, status

from ....application.ports import ResponderConsulta
from .. import mappers
from ..dependencies import get_responder_consulta
from ..schemas import ConsultaIn, ErrorOut, RespuestaConsultaOut

router = APIRouter(prefix="/consultas", tags=["consultas"])


@router.post(
    "",
    response_model=RespuestaConsultaOut,
    summary="Consulta sobre ley/reglamento con citas",
    responses={status.HTTP_400_BAD_REQUEST: {"model": ErrorOut}},
)
def responder_consulta(
    body: ConsultaIn,
    caso_uso: ResponderConsulta = Depends(get_responder_consulta),
) -> RespuestaConsultaOut:
    """RF-09. Responde con citas o se abstiene si no hay fundamento; puede venir
    en modo degradado si el LLM falla (NFR-06)."""
    resultado = caso_uso.ejecutar(mappers.a_consulta(body))
    return mappers.de_respuesta_consulta(resultado)
