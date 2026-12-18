"""Fachada del motor determinista sobre ``domain.auditoria``.

Conserva la API que usan los casos de uso y las pruebas, pero la lógica vive en
el dominio. Aquí solo se traduce ``Hallazgo`` (dominio) a ``HallazgoDTO``.
"""
from __future__ import annotations

from datetime import date

from ...application.dto import HallazgoDTO
from ...domain import auditoria as _dom
from ...domain.auditoria.modelos import (  # noqa: F401  (reexportados)
    ANTELACION_MINIMA,
    CITA_ART_39,
    CITA_ART_39_P1,
    CITA_ART_39_P2,
    CITA_ART_41,
    CITA_ART_42,
    CITA_ART_45,
    CITA_ART_46,
    CITA_ART_46_N5,
    CITA_ART_46_PAR,
    CITA_ART_47,
    CITA_ART_49,
    PLAZO_ACTA_HABILES,
    UMBRAL_CALIFICADA,
    UMBRAL_QUORUM_PRIMERA,
    ResultadoMayoria,
    ResultadoQuorum,
)
from ...domain.auditoria import (  # noqa: F401  (reexportados)
    dias_calendario,
    dias_habiles_entre,
    estimar_riesgo,
    fecha_limite_impugnacion,
    fecha_segunda_convocatoria,
    verificar_mayoria,
    verificar_quorum,
)


def _a_dto(hallazgos: list[_dom.Hallazgo]) -> list[HallazgoDTO]:
    return [
        HallazgoDTO(h.id, h.veredicto, h.descripcion, h.cita, h.votacion_id)
        for h in hallazgos
    ]


def auditar_convocatoria(
    *,
    tipo: str,
    fecha_reunion: date,
    fecha_envio: date,
    orden_del_dia: str | None,
    incluye_morosos: bool,
    constancia_segunda: bool,
) -> list[HallazgoDTO]:
    return _a_dto(_dom.auditar_convocatoria(
        tipo=tipo, fecha_reunion=fecha_reunion, fecha_envio=fecha_envio,
        orden_del_dia=orden_del_dia, incluye_morosos=incluye_morosos,
        constancia_segunda=constancia_segunda,
    ))


def verificar_acta(
    *, completa: bool, con_votos: bool, dias_habiles_publicacion: int | None
) -> list[HallazgoDTO]:
    return _a_dto(_dom.verificar_acta(
        completa=completa, con_votos=con_votos,
        dias_habiles_publicacion=dias_habiles_publicacion,
    ))
