"""Router de copropiedades y su reglamento (RF-01, RF-02)."""

from __future__ import annotations

from uuid import UUID

from fastapi import APIRouter, Depends, status

from ....application.ports import (
    CargarReglamento,
    ListarReglas,
    RegistrarCopropiedad,
)
from .. import mappers
from ..autorizacion import copropiedad_requerida, exigir_misma_copropiedad
from ..dependencies import (
    get_cargar_reglamento,
    get_listar_reglas,
    get_registrar_copropiedad,
)
from ..schemas import (
    CopropiedadIn,
    CopropiedadOut,
    ErrorOut,
    ReglaOut,
    ReglamentoIn,
    ReglamentoOut,
)

router = APIRouter(prefix="/copropiedades", tags=["copropiedades"])

_RESP_400_404 = {
    status.HTTP_400_BAD_REQUEST: {"model": ErrorOut},
    status.HTTP_403_FORBIDDEN: {"model": ErrorOut},
    status.HTTP_404_NOT_FOUND: {"model": ErrorOut},
}


@router.post(
    "",
    response_model=CopropiedadOut,
    status_code=status.HTTP_201_CREATED,
    summary="Registrar copropiedad con unidades y coeficientes",
    responses={status.HTTP_400_BAD_REQUEST: {"model": ErrorOut}},
)
def registrar_copropiedad(
    body: CopropiedadIn,
    caso_uso: RegistrarCopropiedad = Depends(get_registrar_copropiedad),
) -> CopropiedadOut:
    """RF-01. La suma de coeficientes (100 % ± 0,01) se valida en el esquema de
    borde y, de forma autoritativa, en el caso de uso."""
    resultado = caso_uso.ejecutar(mappers.a_crear_copropiedad(body))
    return mappers.de_copropiedad(resultado)


@router.post(
    "/{copropiedad_id}/reglamento",
    response_model=ReglamentoOut,
    status_code=status.HTTP_202_ACCEPTED,
    summary="Cargar reglamento y disparar extracción de reglas",
    responses=_RESP_400_404,
)
def cargar_reglamento(
    copropiedad_id: UUID,
    body: ReglamentoIn,
    caso_uso: CargarReglamento = Depends(get_cargar_reglamento),
    solicitante: UUID = Depends(copropiedad_requerida),
) -> ReglamentoOut:
    """RF-02. 202: la extracción de reglas (RAG) es asíncrona. 403 si es de otra copropiedad."""
    exigir_misma_copropiedad(solicitante, copropiedad_id)
    resultado = caso_uso.ejecutar(mappers.a_cargar_reglamento(copropiedad_id, body))
    return mappers.de_reglamento(resultado)


@router.get(
    "/{copropiedad_id}/reglas",
    response_model=list[ReglaOut],
    summary="Listar reglas extraídas (con su estado y cita)",
    responses={status.HTTP_404_NOT_FOUND: {"model": ErrorOut}},
)
def listar_reglas(
    copropiedad_id: UUID,
    caso_uso: ListarReglas = Depends(get_listar_reglas),
    solicitante: UUID = Depends(copropiedad_requerida),
) -> list[ReglaOut]:
    """RF-02. 403 si la copropiedad no es la del solicitante."""
    exigir_misma_copropiedad(solicitante, copropiedad_id)
    reglas = caso_uso.ejecutar(copropiedad_id)
    return [mappers.de_regla(r) for r in reglas]
