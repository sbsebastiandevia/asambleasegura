"""BDD: convocatoria (docs/specs/features/convocatoria.feature)."""

from __future__ import annotations

from datetime import date
from pathlib import Path

import pytest
from pytest_bdd import given, parsers, scenarios, then, when

from asambleasegura.adapters.fakes import motor

FEATURE = Path(__file__).resolve().parents[2] / "docs/specs/features/convocatoria.feature"

scenarios(str(FEATURE))


@pytest.fixture
def ctx() -> dict:
    return {
        "tipo": "ordinaria",
        "fecha_reunion": date(2027, 4, 30),
        "fecha_envio": date(2027, 4, 10),
        "orden_del_dia": "Presupuesto",
        "incluye_morosos": True,
        "constancia_segunda": True,
        "hallazgos": [],
    }


@given(parsers.parse('una asamblea ordinaria programada para el "{fecha}"'))
def asamblea_ordinaria(ctx: dict, fecha: str) -> None:
    ctx["tipo"] = "ordinaria"
    ctx["fecha_reunion"] = date.fromisoformat(fecha)


@given("una asamblea extraordinaria")
def asamblea_extra(ctx: dict) -> None:
    ctx["tipo"] = "extraordinaria"
    ctx["orden_del_dia"] = None


@given(parsers.parse('una convocatoria enviada el "{fecha}" a la última dirección registrada de cada propietario'))
@given(parsers.parse('una convocatoria enviada el "{fecha}"'))
def convocatoria_enviada(ctx: dict, fecha: str) -> None:
    ctx["fecha_envio"] = date.fromisoformat(fecha)


@given("la convocatoria incluye la relación de propietarios que adeudan expensas")
def incluye_morosos(ctx: dict) -> None:
    ctx["incluye_morosos"] = True


@given("una convocatoria que no incluye el orden del día")
def sin_orden(ctx: dict) -> None:
    ctx["orden_del_dia"] = None


@given("una copropiedad con dos propietarios que adeudan expensas comunes")
def hay_morosos(ctx: dict) -> None:
    ctx["hay_morosos"] = True


@given("una convocatoria que no incluye la relación de morosos")
def sin_morosos(ctx: dict) -> None:
    ctx["incluye_morosos"] = False


@given("una convocatoria que no deja constancia de la reunión de segunda convocatoria")
def sin_constancia(ctx: dict) -> None:
    ctx["constancia_segunda"] = False


@when("se audita la convocatoria")
def audita(ctx: dict) -> None:
    ctx["hallazgos"] = motor.auditar_convocatoria(
        tipo=ctx["tipo"],
        fecha_reunion=ctx["fecha_reunion"],
        fecha_envio=ctx["fecha_envio"],
        orden_del_dia=ctx["orden_del_dia"],
        incluye_morosos=ctx["incluye_morosos"],
        constancia_segunda=ctx["constancia_segunda"],
    )


@then(parsers.parse('el hallazgo de antelación es "{estado}" con {dias:d} días calendario'))
def antelacion(ctx: dict, estado: str, dias: int) -> None:
    h = next(h for h in ctx["hallazgos"] if "antelación" in h.descripcion or "antelacion" in h.descripcion)
    assert estado in h.descripcion
    assert str(dias) in h.descripcion


@then(parsers.parse('el hallazgo es "{estado}" porque no se pueden tomar decisiones sobre temas no previstos'))
@then(parsers.parse('el hallazgo es "{estado}"'))
def hallazgo_estado(ctx: dict, estado: str) -> None:
    assert any(estado in h.descripcion for h in ctx["hallazgos"])


@then(parsers.parse('el hallazgo cita "{cita}"'))
def cita(ctx: dict, cita: str) -> None:
    assert any(h.cita == cita for h in ctx["hallazgos"])
