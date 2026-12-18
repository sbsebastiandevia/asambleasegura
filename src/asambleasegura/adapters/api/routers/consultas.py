"""Router de consultas sobre ley/reglamento con citas (RF-09)."""

from __future__ import annotations

from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status

from ....application.ports import ResponderConsulta
from .. import mappers
from ..autorizacion import HEADER_COPROPIEDAD, copropiedad_solicitante, exigir_misma_copropiedad
from ..dependencies import get_responder_consulta
from ..schemas import ConsultaIn, ErrorOut, RespuestaConsultaOut

router = APIRouter(prefix="/consultas", tags=["consultas"])


@router.post(
    "",
    response_model=RespuestaConsultaOut,
    summary="Consulta sobre ley/reglamento con citas",
    responses={
        status.HTTP_400_BAD_REQUEST: {"model": ErrorOut},
        status.HTTP_401_UNAUTHORIZED: {"model": ErrorOut},
        status.HTTP_403_FORBIDDEN: {"model": ErrorOut},
    },
)
def responder_consulta(
    body: ConsultaIn,
    caso_uso: ResponderConsulta = Depends(get_responder_consulta),
    solicitante: UUID | None = Depends(copropiedad_solicitante),
) -> RespuestaConsultaOut:
    """RF-09. Responde con citas o se abstiene si no hay fundamento; puede venir
    en modo degradado si el LLM falla (NFR-06)."""
    if body.copropiedad_id is not None:
        # V2/IDOR: consultar el reglamento de una copropiedad exige ser esa copropiedad.
        if solicitante is None:
            raise HTTPException(status.HTTP_401_UNAUTHORIZED, f"Falta la cabecera {HEADER_COPROPIEDAD}.")
        exigir_misma_copropiedad(solicitante, body.copropiedad_id)
    resultado = caso_uso.ejecutar(mappers.a_consulta(body))
    return mappers.de_respuesta_consulta(resultado)
