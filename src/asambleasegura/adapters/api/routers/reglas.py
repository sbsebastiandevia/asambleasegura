"""Router de reglas extraídas (RF-02: confirmación por humano)."""

from __future__ import annotations

from uuid import UUID

from fastapi import APIRouter, Depends, status

from ....application.ports import ConfirmarRegla
from .. import mappers
from ..autorizacion import ResolverCopropiedad, copropiedad_requerida, exigir_misma_copropiedad
from ..dependencies import get_confirmar_regla, get_resolver_copropiedad_de_regla
from ..schemas import ConfirmarReglaIn, ErrorOut, ReglaOut

router = APIRouter(prefix="/reglas", tags=["reglas"])


@router.post(
    "/{regla_id}/confirmar",
    response_model=ReglaOut,
    summary="Humano confirma o rechaza una regla extraída",
    responses={
        status.HTTP_403_FORBIDDEN: {"model": ErrorOut},
        status.HTTP_404_NOT_FOUND: {"model": ErrorOut},
        status.HTTP_409_CONFLICT: {"model": ErrorOut},
    },
)
def confirmar_regla(
    regla_id: UUID,
    body: ConfirmarReglaIn,
    caso_uso: ConfirmarRegla = Depends(get_confirmar_regla),
    solicitante: UUID = Depends(copropiedad_requerida),
    copropiedad_de: ResolverCopropiedad = Depends(get_resolver_copropiedad_de_regla),
) -> ReglaOut:
    """RF-02. Humano en el circuito: una regla no se aplica hasta confirmarse.
    409 si ya estaba resuelta. 403 si la regla es de otra copropiedad."""
    exigir_misma_copropiedad(solicitante, copropiedad_de(regla_id))
    resultado = caso_uso.ejecutar(mappers.a_confirmar_regla(regla_id, body))
    return mappers.de_regla(resultado)
