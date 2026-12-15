"""Router del informe de auditoría (RF-07, RF-08, RF-10)."""

from __future__ import annotations

from uuid import UUID

from fastapi import APIRouter, Depends, status

from ....application.ports import ObtenerInformeAuditoria
from .. import mappers
from ..dependencies import get_obtener_informe_auditoria
from ..schemas import ErrorOut, InformeAuditoriaOut

router = APIRouter(prefix="/auditorias", tags=["auditorias"])


@router.get(
    "/{auditoria_id}",
    response_model=InformeAuditoriaOut,
    summary="Informe con veredicto por decisión, riesgo y versiones",
    responses={status.HTTP_404_NOT_FOUND: {"model": ErrorOut}},
)
def obtener_informe(
    auditoria_id: UUID,
    caso_uso: ObtenerInformeAuditoria = Depends(get_obtener_informe_auditoria),
) -> InformeAuditoriaOut:
    """RF-07/08/10. El contrato ``HallazgoOut.cita`` obliga a que cada hallazgo
    lleve su cita; e incluye riesgo y versiones de norma/reglamento/reglas."""
    informe = caso_uso.ejecutar(auditoria_id)
    return mappers.de_informe(informe)
