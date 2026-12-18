"""Pruebas del motor determinista en ``domain.auditoria`` (valores límite y regresiones)."""
from __future__ import annotations

from datetime import date, datetime
from decimal import Decimal

import pytest

from asambleasegura.domain.auditoria import (
    Hallazgo,
    NivelRiesgo,
    Veredicto,
    auditar_convocatoria,
    dias_habiles_entre,
    estimar_riesgo,
    fecha_limite_impugnacion,
    fecha_segunda_convocatoria,
    verificar_acta,
    verificar_mayoria,
    verificar_quorum,
)
from asambleasegura.domain.auditoria.modelos import CITA_ART_47, nuevo_hallazgo

D = Decimal


# --- Quórum --------------------------------------------------------------- #
@pytest.mark.parametrize(
    ("coef", "esperado"),
    [("50.00", False), ("50.01", True), ("49.99", False), ("100", True), ("0", False)],
)
def test_quorum_primera_limites(coef: str, esperado: bool) -> None:
    r = verificar_quorum(coeficientes_asistentes=D(coef), segunda_convocatoria=False)
    assert r.valido is esperado


@pytest.mark.parametrize(("n", "esperado"), [(1, False), (2, True), (30, True)])
def test_quorum_segunda_requiere_pluralidad(n: int, esperado: bool) -> None:
    r = verificar_quorum(
        coeficientes_asistentes=D("5"), segunda_convocatoria=True, num_asistentes=n
    )
    assert r.valido is esperado


def test_quorum_insuficiente_sin_fecha_no_calcula_segunda() -> None:
    r = verificar_quorum(coeficientes_asistentes=D("10"), segunda_convocatoria=False)
    assert r.segunda is None


# --- Mayorías ------------------------------------------------------------- #
@pytest.mark.parametrize(
    ("favor", "esperado"),
    [("50", False), ("50.01", True), ("49.99", False)],
)
def test_mayoria_ordinaria_limite_mitad(favor: str, esperado: bool) -> None:
    r = verificar_mayoria(coeficientes_a_favor=D(favor), coeficientes_representados=D("100"))
    assert r.aprobada is esperado


def test_mayoria_ordinaria_compara_valor_exacto_no_redondeado() -> None:
    # 50,004 % se muestra como 50,00 pero supera la mitad: se compara el valor exacto.
    r = verificar_mayoria(coeficientes_a_favor=D("50.004"), coeficientes_representados=D("100"))
    assert r.aprobada is True
    assert r.porcentaje_representados == D("50.00")


@pytest.mark.parametrize(
    ("favor", "esperado"),
    [("69.99", False), ("70", True), ("70.01", True)],
)
def test_mayoria_calificada_limite(favor: str, esperado: bool) -> None:
    r = verificar_mayoria(
        coeficientes_a_favor=D(favor), coeficientes_representados=D("100"), calificada=True
    )
    assert r.aprobada is esperado


def test_mayoria_sin_representados() -> None:
    r = verificar_mayoria(coeficientes_a_favor=D("0"), coeficientes_representados=D("0"))
    assert r.aprobada is False and r.invalida is False


def test_tres_unidades_iguales_dos_a_favor() -> None:
    # 33,33 x 3: dos a favor son 66,66 de 99,99 representados (> 50 %).
    r = verificar_mayoria(
        coeficientes_a_favor=D("66.66"), coeficientes_representados=D("99.99")
    )
    assert r.aprobada is True
    assert r.porcentaje_representados == D("66.67")


def test_regresion_umbral_reglamento_se_aplica_en_decision_ordinaria() -> None:
    """Defecto hallado al ejecutar el motor fake: con umbral propio de 60 %,
    un 55 % a favor se aprobaba (RF-05). Debe rechazarse."""
    r = verificar_mayoria(
        coeficientes_a_favor=D("55"),
        coeficientes_representados=D("100"),
        umbral_reglamento=D("60"),
    )
    assert r.aprobada is False


@pytest.mark.parametrize(("favor", "esperado"), [("59.99", False), ("60", True), ("65", True)])
def test_umbral_reglamento_limites(favor: str, esperado: bool) -> None:
    r = verificar_mayoria(
        coeficientes_a_favor=D(favor),
        coeficientes_representados=D("100"),
        umbral_reglamento=D("60"),
    )
    assert r.aprobada is esperado


def test_umbral_reglamento_superior_a_70_se_topa() -> None:
    r = verificar_mayoria(
        coeficientes_a_favor=D("72"),
        coeficientes_representados=D("100"),
        umbral_reglamento=D("85"),
    )
    assert r.aprobada is True
    assert "tope 70" in r.descripcion


def test_calificada_no_presencial_es_invalida() -> None:
    r = verificar_mayoria(
        coeficientes_a_favor=D("90"),
        coeficientes_representados=D("100"),
        calificada=True,
        no_presencial=True,
    )
    assert r.invalida is True and r.aprobada is False


# --- Calendario ----------------------------------------------------------- #
def test_segunda_convocatoria_salta_fin_de_semana() -> None:
    assert fecha_segunda_convocatoria(date(2027, 4, 16)) == datetime(2027, 4, 21, 20, 0)


def test_segunda_convocatoria_entre_semana() -> None:
    assert fecha_segunda_convocatoria(date(2027, 4, 13)) == datetime(2027, 4, 16, 20, 0)


def test_dias_habiles_entre() -> None:
    assert dias_habiles_entre(date(2027, 4, 12), date(2027, 4, 12)) == 0
    assert dias_habiles_entre(date(2027, 4, 16), date(2027, 4, 19)) == 1
    assert dias_habiles_entre(date(2027, 4, 19), date(2027, 4, 12)) == -1


@pytest.mark.parametrize(
    ("asamblea", "limite"),
    [
        (date(2027, 3, 10), date(2027, 5, 10)),
        (date(2027, 12, 15), date(2028, 2, 15)),
        (date(2027, 12, 31), date(2028, 2, 29)),  # 2028 es bisiesto
        (date(2027, 8, 31), date(2027, 10, 31)),
        (date(2027, 10, 31), date(2027, 12, 31)),
    ],
)
def test_fecha_limite_impugnacion(asamblea: date, limite: date) -> None:
    assert fecha_limite_impugnacion(asamblea) == limite


# --- Convocatoria --------------------------------------------------------- #
def _conv(dias: int, **kw):
    reunion = date(2027, 4, 30)
    base = dict(
        tipo="ordinaria",
        fecha_reunion=reunion,
        fecha_envio=date.fromordinal(reunion.toordinal() - dias),
        orden_del_dia="x",
        incluye_morosos=True,
        constancia_segunda=True,
    )
    base.update(kw)
    return auditar_convocatoria(**base)


def test_antelacion_14_incumple_15_cumple() -> None:
    assert [h.veredicto for h in _conv(14)] == [Veredicto.impugnable]
    assert [h.veredicto for h in _conv(15)] == [Veredicto.valida]


def test_extraordinaria_sin_orden_del_dia() -> None:
    hs = _conv(0, tipo="extraordinaria", orden_del_dia="   ")
    assert any("orden del día" in h.descripcion for h in hs)


def test_extraordinaria_no_exige_antelacion_de_15_dias() -> None:
    assert _conv(2, tipo="extraordinaria") == []


def test_convocatoria_sin_morosos_ni_constancia() -> None:
    hs = _conv(20, incluye_morosos=False, constancia_segunda=False)
    descripciones = " ".join(h.descripcion for h in hs)
    assert "morosos" in descripciones and "segunda convocatoria" in descripciones


# --- Acta ----------------------------------------------------------------- #
def test_regresion_acta_sin_firmas_genera_hallazgo() -> None:
    """Defecto hallado: acta incompleta, con votos y a tiempo devolvía 0 hallazgos (RF-06)."""
    hs = verificar_acta(completa=False, con_votos=True, dias_habiles_publicacion=5)
    assert len(hs) == 1
    assert hs[0].veredicto is Veredicto.impugnable and hs[0].cita == CITA_ART_47


@pytest.mark.parametrize(("dias", "valida"), [(20, True), (21, False), (None, True)])
def test_acta_plazo_20_dias_habiles(dias: int | None, valida: bool) -> None:
    hs = verificar_acta(completa=True, con_votos=True, dias_habiles_publicacion=dias)
    assert [h.veredicto for h in hs] == [Veredicto.valida if valida else Veredicto.impugnable]


def test_acta_sin_votos() -> None:
    hs = verificar_acta(completa=True, con_votos=False, dias_habiles_publicacion=1)
    assert [h.veredicto for h in hs] == [Veredicto.impugnable]


def test_acta_todo_mal_acumula_hallazgos() -> None:
    hs = verificar_acta(completa=False, con_votos=False, dias_habiles_publicacion=30)
    assert len(hs) == 3


# --- Riesgo --------------------------------------------------------------- #
def _h(v: Veredicto) -> Hallazgo:
    return nuevo_hallazgo(v, "d", "c")


def test_riesgo_niveles() -> None:
    assert estimar_riesgo([]) is NivelRiesgo.bajo
    assert estimar_riesgo([_h(Veredicto.valida)]) is NivelRiesgo.bajo
    assert estimar_riesgo([_h(Veredicto.impugnable)]) is NivelRiesgo.medio
    assert estimar_riesgo([_h(Veredicto.impugnable)] * 2) is NivelRiesgo.alto
    assert estimar_riesgo([_h(Veredicto.nula)]) is NivelRiesgo.alto
