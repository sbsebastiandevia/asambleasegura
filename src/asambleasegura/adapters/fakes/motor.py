"""Motor determinista mínimo (fake) para demo y BDD hasta que exista domain/.

Replica umbrales de Ley 675: antelación 15 días, quórum >50 % 1ª convoc.,
pluralidad en 2ª, mayoría ordinaria >50 % de representados, calificada 70 %,
tope reglamento 70 %, acta art. 47, plazo 20 días hábiles.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime, timedelta
from decimal import Decimal, ROUND_HALF_UP
from uuid import UUID, uuid4

from ...application.dto import HallazgoDTO, NivelRiesgo, Veredicto


CITA_ART_39 = "Ley 675 de 2001, art. 39"
CITA_ART_39_P1 = "Ley 675 de 2001, art. 39, parágrafo 1"
CITA_ART_39_P2 = "Ley 675 de 2001, art. 39, parágrafo 2"
CITA_ART_41 = "Ley 675 de 2001, art. 41"
CITA_ART_42 = "Ley 675 de 2001, art. 42, parágrafo"
CITA_ART_45 = "Ley 675 de 2001, art. 45"
CITA_ART_46 = "Ley 675 de 2001, art. 46"
CITA_ART_46_N5 = "Ley 675 de 2001, art. 46, numeral 5"
CITA_ART_46_PAR = "Ley 675 de 2001, art. 46, parágrafo"
CITA_ART_47 = "Ley 675 de 2001, art. 47"
CITA_ART_49 = "Ley 675 de 2001, art. 49"

UMBRAL_QUORUM_PRIMERA = Decimal("50")
UMBRAL_CALIFICADA = Decimal("70")
ANTELACION_MINIMA = 15
PLAZO_ACTA_HABILES = 20


def _hallazgo(
    veredicto: Veredicto,
    descripcion: str,
    cita: str,
    votacion_id: UUID | None = None,
) -> HallazgoDTO:
    return HallazgoDTO(
        id=uuid4(),
        veredicto=veredicto,
        descripcion=descripcion,
        cita=cita,
        votacion_id=votacion_id,
    )


def dias_calendario(envio: date, reunion: date) -> int:
    return (reunion - envio).days


def fecha_segunda_convocatoria(primera: date) -> datetime:
    """Art. 41: tercer día hábil a las 20:00 (aprox. lun-vie; sin festivos)."""
    d = primera
    habiles = 0
    while habiles < 3:
        d += timedelta(days=1)
        if d.weekday() < 5:
            habiles += 1
    return datetime(d.year, d.month, d.day, 20, 0, 0)


def dias_habiles_entre(inicio: date, fin: date) -> int:
    if fin < inicio:
        return -1
    d = inicio
    count = 0
    while d < fin:
        d += timedelta(days=1)
        if d.weekday() < 5:
            count += 1
    return count


@dataclass(frozen=True)
class ResultadoQuorum:
    valido: bool
    descripcion: str
    cita: str
    segunda: datetime | None = None


def verificar_quorum(
    *,
    coeficientes_asistentes: Decimal,
    segunda_convocatoria: bool,
    num_asistentes: int = 2,
    fecha_primera: date | None = None,
) -> ResultadoQuorum:
    if segunda_convocatoria:
        valido = num_asistentes >= 2
        return ResultadoQuorum(
            valido=valido,
            descripcion=(
                "válido por número plural de propietarios"
                if valido
                else "insuficiente: se requiere número plural de propietarios"
            ),
            cita=CITA_ART_41,
        )
    if coeficientes_asistentes > UMBRAL_QUORUM_PRIMERA:
        return ResultadoQuorum(
            valido=True,
            descripcion="válido",
            cita=CITA_ART_45,
        )
    segunda = fecha_segunda_convocatoria(fecha_primera) if fecha_primera else None
    return ResultadoQuorum(
        valido=False,
        descripcion="insuficiente",
        cita=CITA_ART_41,
        segunda=segunda,
    )


@dataclass(frozen=True)
class ResultadoMayoria:
    aprobada: bool
    invalida: bool
    descripcion: str
    cita: str
    porcentaje_representados: Decimal | None = None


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
            aprobada=False,
            invalida=True,
            descripcion="inválida: decisión art. 46 en reunión no presencial",
            cita=CITA_ART_46_PAR,
        )

    umbral = UMBRAL_CALIFICADA if calificada else Decimal("50")
    advertencia_tope = False
    if umbral_reglamento is not None and umbral_reglamento > UMBRAL_CALIFICADA:
        umbral = UMBRAL_CALIFICADA
        advertencia_tope = True
        calificada = True
    elif umbral_reglamento is not None:
        umbral = umbral_reglamento

    if coeficientes_representados <= 0:
        return ResultadoMayoria(
            aprobada=False,
            invalida=False,
            descripcion="no aprobada: sin coeficientes representados",
            cita=CITA_ART_45,
        )

    pct = (coeficientes_a_favor / coeficientes_representados * Decimal("100")).quantize(
        Decimal("0.01"), rounding=ROUND_HALF_UP
    )

    if calificada:
        # Mayoría calificada se mide sobre coeficientes totales (100 %).
        aprobada = coeficientes_a_favor >= umbral
        cita = CITA_ART_46_N5 if not aprobada else CITA_ART_46
        if advertencia_tope:
            return ResultadoMayoria(
                aprobada=aprobada,
                invalida=False,
                descripcion=(
                    f"{'aprobada' if aprobada else 'no aprobada'}; "
                    f"se aplica tope 70 % (reglamento superior se entiende por no escrito)"
                ),
                cita=CITA_ART_45,
                porcentaje_representados=pct,
            )
        return ResultadoMayoria(
            aprobada=aprobada,
            invalida=False,
            descripcion="aprobada" if aprobada else "no aprobada",
            cita=cita,
            porcentaje_representados=pct,
        )

    # Ordinaria: más de la mitad de los representados.
    aprobada = pct > Decimal("50")
    return ResultadoMayoria(
        aprobada=aprobada,
        invalida=False,
        descripcion=(
            f"{'aprobada' if aprobada else 'no aprobada'} "
            f"({pct} % de los coeficientes representados)"
        ),
        cita=CITA_ART_45,
        porcentaje_representados=pct,
    )


def auditar_convocatoria(
    *,
    tipo: str,
    fecha_reunion: date,
    fecha_envio: date,
    orden_del_dia: str | None,
    incluye_morosos: bool,
    constancia_segunda: bool,
) -> list[HallazgoDTO]:
    hallazgos: list[HallazgoDTO] = []
    dias = dias_calendario(fecha_envio, fecha_reunion)
    if tipo == "ordinaria":
        if dias >= ANTELACION_MINIMA:
            hallazgos.append(
                _hallazgo(
                    Veredicto.valida,
                    f"cumple antelación con {dias} días calendario",
                    CITA_ART_39,
                )
            )
        else:
            hallazgos.append(
                _hallazgo(
                    Veredicto.impugnable,
                    f"incumple antelación con {dias} días calendario",
                    CITA_ART_39,
                )
            )
    if tipo in {"extraordinaria", "no_presencial"} or (
        tipo == "ordinaria" and False
    ):
        pass
    if tipo == "extraordinaria" and not (orden_del_dia and orden_del_dia.strip()):
        hallazgos.append(
            _hallazgo(
                Veredicto.impugnable,
                "incumple: convocatoria sin orden del día",
                CITA_ART_39_P1,
            )
        )
    if not incluye_morosos:
        hallazgos.append(
            _hallazgo(
                Veredicto.impugnable,
                "incumple: falta relación de propietarios morosos",
                CITA_ART_39_P2,
            )
        )
    if not constancia_segunda:
        hallazgos.append(
            _hallazgo(
                Veredicto.impugnable,
                "incumple: sin constancia de segunda convocatoria",
                CITA_ART_41,
            )
        )
    return hallazgos


def verificar_acta(
    *,
    completa: bool,
    con_votos: bool,
    dias_habiles_publicacion: int | None,
) -> list[HallazgoDTO]:
    hallazgos: list[HallazgoDTO] = []
    if not con_votos:
        hallazgos.append(
            _hallazgo(
                Veredicto.impugnable,
                "incumple: acta sin votos por decisión",
                CITA_ART_47,
            )
        )
    if dias_habiles_publicacion is not None and dias_habiles_publicacion > PLAZO_ACTA_HABILES:
        hallazgos.append(
            _hallazgo(
                Veredicto.impugnable,
                f"incumple: acta publicada a {dias_habiles_publicacion} días hábiles",
                CITA_ART_47,
            )
        )
    if completa and con_votos and (
        dias_habiles_publicacion is None or dias_habiles_publicacion <= PLAZO_ACTA_HABILES
    ):
        hallazgos.append(
            _hallazgo(Veredicto.valida, "cumple requisitos del acta", CITA_ART_47)
        )
    return hallazgos


def estimar_riesgo(hallazgos: list[HallazgoDTO]) -> NivelRiesgo:
    graves = sum(
        1
        for h in hallazgos
        if h.veredicto in {Veredicto.nula, Veredicto.impugnable}
    )
    if graves >= 2 or any(h.veredicto == Veredicto.nula for h in hallazgos):
        return NivelRiesgo.alto
    if graves == 1:
        return NivelRiesgo.medio
    return NivelRiesgo.bajo


def fecha_limite_impugnacion(fecha_asamblea: date) -> date:
    # Aprox. dos meses calendario (A-04); conserva el día cuando existe en el mes destino.
    mes = fecha_asamblea.month + 2
    anio = fecha_asamblea.year
    if mes > 12:
        mes -= 12
        anio += 1
    for dia in range(fecha_asamblea.day, 0, -1):
        try:
            return date(anio, mes, dia)
        except ValueError:
            continue
    return date(anio, mes, 1)
