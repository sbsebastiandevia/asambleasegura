"""Quórum (arts. 41 y 45) y mayorías (arts. 45 y 46)."""
from __future__ import annotations

from datetime import date
from decimal import ROUND_HALF_UP, Decimal

from .calendario import fecha_segunda_convocatoria
from .modelos import (
    CITA_ART_41,
    CITA_ART_45,
    CITA_ART_46,
    CITA_ART_46_N5,
    CITA_ART_46_PAR,
    UMBRAL_CALIFICADA,
    UMBRAL_QUORUM_PRIMERA,
    ResultadoMayoria,
    ResultadoQuorum,
)

_CIEN = Decimal("100")
_MITAD = Decimal("50")


def verificar_quorum(
    *,
    coeficientes_asistentes: Decimal,
    segunda_convocatoria: bool,
    num_asistentes: int = 2,
    fecha_primera: date | None = None,
) -> ResultadoQuorum:
    if segunda_convocatoria:
        valido = num_asistentes >= 2
        descripcion = (
            "válido por número plural de propietarios"
            if valido
            else "insuficiente: se requiere número plural de propietarios"
        )
        return ResultadoQuorum(valido, descripcion, CITA_ART_41)
    if coeficientes_asistentes > UMBRAL_QUORUM_PRIMERA:
        return ResultadoQuorum(True, "válido", CITA_ART_45)
    segunda = fecha_segunda_convocatoria(fecha_primera) if fecha_primera else None
    return ResultadoQuorum(False, "insuficiente", CITA_ART_41, segunda)


def verificar_mayoria(
    *,
    coeficientes_a_favor: Decimal,
    coeficientes_representados: Decimal,
    calificada: bool = False,
    no_presencial: bool = False,
    umbral_reglamento: Decimal | None = None,
) -> ResultadoMayoria:
    if calificada and no_presencial:
        return ResultadoMayoria(
            False, True,
            "inválida: decisión art. 46 en reunión no presencial",
            CITA_ART_46_PAR,
        )
    tope_aplicado = False
    umbral = UMBRAL_CALIFICADA if calificada else _MITAD
    if umbral_reglamento is not None:
        if umbral_reglamento > UMBRAL_CALIFICADA:
            umbral, tope_aplicado, calificada = UMBRAL_CALIFICADA, True, True
        else:
            umbral = umbral_reglamento
    if coeficientes_representados <= 0:
        return ResultadoMayoria(
            False, False, "no aprobada: sin coeficientes representados", CITA_ART_45
        )
    pct = (coeficientes_a_favor / coeficientes_representados * _CIEN).quantize(
        Decimal("0.01"), rounding=ROUND_HALF_UP
    )
    if calificada:
        # La mayoría calificada se mide sobre el 100 % de los coeficientes.
        aprobada = coeficientes_a_favor >= umbral
        if tope_aplicado:
            texto = "aprobada" if aprobada else "no aprobada"
            return ResultadoMayoria(
                aprobada, False,
                f"{texto}; se aplica tope 70 % (reglamento superior se entiende por no escrito)",
                CITA_ART_45, pct,
            )
        return ResultadoMayoria(
            aprobada, False,
            "aprobada" if aprobada else "no aprobada",
            CITA_ART_46 if aprobada else CITA_ART_46_N5, pct,
        )
    # Ordinaria: se compara con el valor exacto (no con el porcentaje redondeado).
    # Sin regla propia: "más de la mitad". Con regla propia (<= 70 %): al menos ese umbral.
    a_favor_x100 = coeficientes_a_favor * _CIEN
    exigido = coeficientes_representados * umbral
    aprobada = a_favor_x100 > exigido if umbral <= _MITAD else a_favor_x100 >= exigido
    texto = "aprobada" if aprobada else "no aprobada"
    return ResultadoMayoria(
        aprobada, False,
        f"{texto} ({pct} % de los coeficientes representados, umbral {umbral} %)",
        CITA_ART_45, pct,
    )
