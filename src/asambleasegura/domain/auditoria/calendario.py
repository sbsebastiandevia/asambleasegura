"""Cálculos de fechas: antelación, días hábiles, segunda convocatoria, impugnación."""
from __future__ import annotations

import calendar
from datetime import date, datetime, timedelta


def dias_calendario(envio: date, reunion: date) -> int:
    return (reunion - envio).days


def fecha_segunda_convocatoria(primera: date) -> datetime:
    """Art. 41: tercer día hábil a las 20:00 (lunes a viernes; sin festivos)."""
    d = primera
    habiles = 0
    while habiles < 3:
        d += timedelta(days=1)
        if d.weekday() < 5:
            habiles += 1
    return datetime(d.year, d.month, d.day, 20, 0, 0)


def dias_habiles_entre(inicio: date, fin: date) -> int:
    """Días hábiles (lun-vie) tras ``inicio`` hasta ``fin`` inclusive. -1 si fin < inicio."""
    if fin < inicio:
        return -1
    d = inicio
    count = 0
    while d < fin:
        d += timedelta(days=1)
        if d.weekday() < 5:
            count += 1
    return count


def fecha_limite_impugnacion(fecha_asamblea: date) -> date:
    """Dos meses calendario (supuesto A-04); si el día no existe, el último del mes."""
    mes = fecha_asamblea.month + 2
    anio = fecha_asamblea.year
    if mes > 12:
        mes -= 12
        anio += 1
    ultimo = calendar.monthrange(anio, mes)[1]
    return date(anio, mes, min(fecha_asamblea.day, ultimo))
