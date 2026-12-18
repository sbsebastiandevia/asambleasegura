"""Router del informe de auditoría (RF-07, RF-08, RF-10)."""

from __future__ import annotations

from uuid import UUID

from fastapi import APIRouter, Depends, status

from ....application.ports import ObtenerInformeAuditoria
from .. import mappers
from ..autorizacion import ResolverCopropiedad, copropiedad_requerida, exigir_misma_copropiedad
from ..dependencies import get_obtener_informe_auditoria, get_copropiedad_de_asamblea
from ..schemas import ErrorOut, InformeAuditoriaOut

router = APIRouter(prefix="/auditorias", tags=["auditorias"])


@router.get(
    "/{auditoria_id}",
    response_model=InformeAuditoriaOut,
    summary="Informe con veredicto por decisión, riesgo y versiones",
    responses={
        status.HTTP_403_FORBIDDEN: {"model": ErrorOut},
        status.HTTP_404_NOT_FOUND: {"model": ErrorOut},
    },
)
def obtener_informe(
    auditoria_id: UUID,
    caso_uso: ObtenerInformeAuditoria = Depends(get_obtener_informe_auditoria),
    solicitante: UUID = Depends(copropiedad_requerida),
    copropiedad_de: ResolverCopropiedad = Depends(get_copropiedad_de_asamblea),
) -> InformeAuditoriaOut:
    """RF-07/08/10. El contrato ``HallazgoOut.cita`` obliga a que cada hallazgo
    lleve su cita; e incluye riesgo y versiones de norma/reglamento/reglas."""
    informe = caso_uso.ejecutar(auditoria_id)
    # V2/IDOR: el informe solo se entrega a la copropiedad dueña de la asamblea.
    exigir_misma_copropiedad(solicitante, copropiedad_de(informe.asamblea_id))
    return mappers.de_informe(informe)
