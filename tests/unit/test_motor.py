"""Pruebas unitarias del motor determinista fake."""

from __future__ import annotations

from datetime import date
from decimal import Decimal

from asambleasegura.adapters.fakes import motor


def test_quorum_primera_valido() -> None:
    r = motor.verificar_quorum(
        coeficientes_asistentes=Decimal("55"),
        segunda_convocatoria=False,
    )
    assert r.valido is True
    assert r.cita == motor.CITA_ART_45


def test_quorum_primera_insuficiente_calcula_segunda() -> None:
    r = motor.verificar_quorum(
        coeficientes_asistentes=Decimal("48"),
        segunda_convocatoria=False,
        fecha_primera=date(2027, 4, 13),
    )
    assert r.valido is False
    assert r.segunda is not None
    assert r.segunda.hour == 20
    assert r.cita == motor.CITA_ART_41


def test_quorum_segunda_plural() -> None:
    r = motor.verificar_quorum(
        coeficientes_asistentes=Decimal("18"),
        segunda_convocatoria=True,
        num_asistentes=12,
    )
    assert r.valido is True


def test_mayoria_ordinaria() -> None:
    r = motor.verificar_mayoria(
        coeficientes_a_favor=Decimal("31"),
        coeficientes_representados=Decimal("60"),
    )
    assert r.aprobada is True
    assert r.porcentaje_representados == Decimal("51.67")


def test_mayoria_calificada_no_alcanza() -> None:
    r = motor.verificar_mayoria(
        coeficientes_a_favor=Decimal("68"),
        coeficientes_representados=Decimal("100"),
        calificada=True,
    )
    assert r.aprobada is False
    assert motor.CITA_ART_46 in r.cita or "46" in r.cita


def test_mayoria_calificada_no_presencial_invalida() -> None:
    r = motor.verificar_mayoria(
        coeficientes_a_favor=Decimal("75"),
        coeficientes_representados=Decimal("100"),
        calificada=True,
        no_presencial=True,
    )
    assert r.invalida is True


def test_tope_reglamento_70() -> None:
    r = motor.verificar_mayoria(
        coeficientes_a_favor=Decimal("80"),
        coeficientes_representados=Decimal("100"),
        umbral_reglamento=Decimal("85"),
    )
    assert "70" in r.descripcion
    assert r.cita == motor.CITA_ART_45
