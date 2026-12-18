"""Control de acceso por copropiedad (Rol C · E3, vector V2 / IDOR).

La cabecera ``X-Copropiedad-Id`` es **obligatoria** en toda operación sobre
recursos de una copropiedad (401 si falta, 422 si no es UUID). Toda operación
sobre un recurso de otra copropiedad se rechaza con 403, y si no se puede
determinar a qué copropiedad pertenece el recurso se responde 404: el control
falla cerrado.

Limitación documentada (05-modelado-amenazas.md): la cabecera la declara el
cliente; no es una credencial. En producción debe venir como *claim* de un
token firmado (OIDC/JWT) emitido para la copropiedad.
"""

from __future__ import annotations

from typing import Callable
from uuid import UUID

from fastapi import Header, HTTPException, status

HEADER_COPROPIEDAD = "X-Copropiedad-Id"

ResolverCopropiedad = Callable[[UUID], "UUID | str | None"]


def _como_uuid(valor: str) -> UUID:
    try:
        return UUID(valor.strip())
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=f"{HEADER_COPROPIEDAD} debe ser un UUID.") from exc


def copropiedad_solicitante(
    x_copropiedad_id: str | None = Header(default=None, alias=HEADER_COPROPIEDAD),
) -> UUID | None:
    """Copropiedad declarada, si la hay (solo para operaciones que no la exigen)."""
    return None if x_copropiedad_id is None else _como_uuid(x_copropiedad_id)


def copropiedad_requerida(
    x_copropiedad_id: str | None = Header(default=None, alias=HEADER_COPROPIEDAD),
) -> UUID:
    """Copropiedad del solicitante; obligatoria (401 si falta)."""
    if x_copropiedad_id is None or not x_copropiedad_id.strip():
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=f"Falta la cabecera {HEADER_COPROPIEDAD}.",
        )
    return _como_uuid(x_copropiedad_id)


def exigir_misma_copropiedad(solicitante: UUID, recurso: UUID | str | None) -> None:
    """Falla cerrado: 404 si no se sabe de quién es el recurso; 403 si es de otra copropiedad."""
    if recurso is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Recurso no encontrado.")
    if str(solicitante) != str(recurso):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="El recurso pertenece a otra copropiedad.",
        )
