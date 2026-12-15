"""Router de reglas extraídas (RF-02: confirmación por humano)."""

from __future__ import annotations

from uuid import UUID

from fastapi import APIRouter, Depends, status

from ....application.ports import ConfirmarRegla
from .. import mappers
from ..dependencies import get_confirmar_regla
from ..schemas import ConfirmarReglaIn, ErrorOut, ReglaOut

router = APIRouter(prefix="/reglas", tags=["reglas"])


@router.post(
    "/{regla_id}/confirmar",
    response_model=ReglaOut,
    summary="Humano confirma o rechaza una regla extraída",
    responses={
        status.HTTP_404_NOT_FOUND: {"model": ErrorOut},
        status.HTTP_409_CONFLICT: {"model": ErrorOut},
    },
)
def confirmar_regla(
    regla_id: UUID,
    body: ConfirmarReglaIn,
    caso_uso: ConfirmarRegla = Depends(get_confirmar_regla),
) -> ReglaOut:
    """RF-02. Humano en el circuito: una regla no se aplica hasta confirmarse.
    409 si ya estaba resuelta."""
    resultado = caso_uso.ejecutar(mappers.a_confirmar_regla(regla_id, body))
    return mappers.de_regla(resultado)
