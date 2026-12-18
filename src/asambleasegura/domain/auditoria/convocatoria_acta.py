"""Auditoría de convocatoria (art. 39 y 41) y de acta (art. 47)."""
from __future__ import annotations

from datetime import date

from .calendario import dias_calendario
from .modelos import (
    ANTELACION_MINIMA,
    CITA_ART_39,
    CITA_ART_39_P1,
    CITA_ART_39_P2,
    CITA_ART_41,
    CITA_ART_47,
    PLAZO_ACTA_HABILES,
    Hallazgo,
    Veredicto,
    nuevo_hallazgo,
)


def auditar_convocatoria(
    *,
    tipo: str,
    fecha_reunion: date,
    fecha_envio: date,
    orden_del_dia: str | None,
    incluye_morosos: bool,
    constancia_segunda: bool,
) -> list[Hallazgo]:
    hallazgos: list[Hallazgo] = []
    if tipo == "ordinaria":
        dias = dias_calendario(fecha_envio, fecha_reunion)
        if dias >= ANTELACION_MINIMA:
            hallazgos.append(nuevo_hallazgo(
                Veredicto.valida, f"cumple antelación con {dias} días calendario", CITA_ART_39))
        else:
            hallazgos.append(nuevo_hallazgo(
                Veredicto.impugnable,
                f"incumple antelación con {dias} días calendario",
                CITA_ART_39))
    if tipo == "extraordinaria" and not (orden_del_dia and orden_del_dia.strip()):
        hallazgos.append(nuevo_hallazgo(
            Veredicto.impugnable, "incumple: convocatoria sin orden del día", CITA_ART_39_P1))
    if not incluye_morosos:
        hallazgos.append(nuevo_hallazgo(
            Veredicto.impugnable,
            "incumple: falta relación de propietarios morosos",
            CITA_ART_39_P2))
    if not constancia_segunda:
        hallazgos.append(nuevo_hallazgo(
            Veredicto.impugnable, "incumple: sin constancia de segunda convocatoria", CITA_ART_41))
    return hallazgos


def verificar_acta(
    *,
    completa: bool,
    con_votos: bool,
    dias_habiles_publicacion: int | None,
) -> list[Hallazgo]:
    hallazgos: list[Hallazgo] = []
    if not completa:
        hallazgos.append(nuevo_hallazgo(
            Veredicto.impugnable, "incumple: acta incompleta (sin firmas requeridas)", CITA_ART_47))
    if not con_votos:
        hallazgos.append(nuevo_hallazgo(
            Veredicto.impugnable, "incumple: acta sin votos por decisión", CITA_ART_47))
    a_tiempo = (
        dias_habiles_publicacion is None
        or dias_habiles_publicacion <= PLAZO_ACTA_HABILES
    )
    if not a_tiempo:
        hallazgos.append(nuevo_hallazgo(
            Veredicto.impugnable,
            f"incumple: acta publicada a {dias_habiles_publicacion} días hábiles",
            CITA_ART_47))
    if completa and con_votos and a_tiempo:
        hallazgos.append(nuevo_hallazgo(
            Veredicto.valida, "cumple requisitos del acta", CITA_ART_47))
    return hallazgos
