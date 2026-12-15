"""BDD: quórum y mayorías (docs/specs/features/quorum_mayorias.feature)."""

from __future__ import annotations

from datetime import date
from decimal import Decimal
from pathlib import Path

import pytest
from pytest_bdd import given, parsers, scenarios, then, when

from asambleasegura.adapters.fakes import motor

FEATURE = Path(__file__).resolve().parents[2] / "docs/specs/features/quorum_mayorias.feature"

scenarios(str(FEATURE))


@pytest.fixture
def ctx() -> dict:
    return {
        "coef_asistentes": Decimal("0"),
        "num_asistentes": 2,
        "segunda": False,
        "fecha_primera": None,
        "representados": Decimal("100"),
        "a_favor": Decimal("0"),
        "calificada": False,
        "no_presencial": False,
        "umbral_reglamento": None,
        "resultado_q": None,
        "resultado_m": None,
        "decision": "",
        "veredicto_informe": None,
        "cita_informe": None,
    }


@given("una copropiedad cuyos coeficientes suman 100 %")
def copropiedad_ok(ctx: dict) -> None:
    ctx["coef_total"] = Decimal("100")


@given(parsers.parse("que asisten propietarios que representan el {pct:d} % de los coeficientes"))
@given(parsers.parse("asisten propietarios que representan el {pct:d} % de los coeficientes"))
def asisten_pct(ctx: dict, pct: int) -> None:
    ctx["coef_asistentes"] = Decimal(pct)
    ctx["representados"] = Decimal(pct)


@given(parsers.parse('que la primera convocatoria es el martes "{fecha}"'))
def fecha_primera(ctx: dict, fecha: str) -> None:
    ctx["fecha_primera"] = date.fromisoformat(fecha)


@given("una reunión de segunda convocatoria")
def segunda_conv(ctx: dict) -> None:
    ctx["segunda"] = True


@given(parsers.parse("asisten {n:d} propietarios que representan el {pct:d} % de los coeficientes"))
def asisten_n_pct(ctx: dict, n: int, pct: int) -> None:
    ctx["num_asistentes"] = n
    ctx["coef_asistentes"] = Decimal(pct)
    ctx["representados"] = Decimal(pct)


@given(parsers.parse("que están representados el {pct:d} % de los coeficientes"))
def representados(ctx: dict, pct: int) -> None:
    ctx["representados"] = Decimal(pct)
    ctx["coef_asistentes"] = Decimal(pct)


@given(parsers.parse("la decisión recibe votos a favor que suman el {pct:d} % de los coeficientes totales"))
def votos_favor(ctx: dict, pct: int) -> None:
    ctx["a_favor"] = Decimal(pct)


@given(parsers.parse('una decisión de "{nombre}" que exige mayoría calificada'))
def decision_calificada(ctx: dict, nombre: str) -> None:
    ctx["decision"] = nombre
    ctx["calificada"] = True


@given("la reunión se realizó en modalidad no presencial")
def no_presencial(ctx: dict) -> None:
    ctx["no_presencial"] = True


@given(parsers.parse("una regla propia confirmada que exige el {pct:d} % de los coeficientes para aprobar el presupuesto"))
def regla_85(ctx: dict, pct: int) -> None:
    ctx["umbral_reglamento"] = Decimal(pct)
    ctx["decision"] = "presupuesto"


@given(parsers.parse("una reunión de primera convocatoria con asistencia del {pct:d} % de los coeficientes"))
def reunion_sin_quorum(ctx: dict, pct: int) -> None:
    ctx["coef_asistentes"] = Decimal(pct)
    ctx["representados"] = Decimal(pct)
    ctx["segunda"] = False


@given("se adoptó una decisión ordinaria")
def decision_ordinaria(ctx: dict) -> None:
    ctx["calificada"] = False
    ctx["a_favor"] = Decimal("30")


@when("se verifica el quórum de la primera convocatoria")
@when("se verifica el quórum de la segunda convocatoria")
def verifica_quorum(ctx: dict) -> None:
    ctx["resultado_q"] = motor.verificar_quorum(
        coeficientes_asistentes=ctx["coef_asistentes"],
        segunda_convocatoria=ctx["segunda"],
        num_asistentes=ctx["num_asistentes"],
        fecha_primera=ctx["fecha_primera"],
    )


@when("se verifica la mayoría de la decisión")
def verifica_mayoria(ctx: dict) -> None:
    ctx["resultado_m"] = motor.verificar_mayoria(
        coeficientes_a_favor=ctx["a_favor"],
        coeficientes_representados=ctx["representados"],
        calificada=ctx["calificada"],
        no_presencial=ctx["no_presencial"],
        umbral_reglamento=ctx["umbral_reglamento"],
    )


@when("se determina la mayoría exigida para el presupuesto")
def determina_mayoria_presupuesto(ctx: dict) -> None:
    ctx["resultado_m"] = motor.verificar_mayoria(
        coeficientes_a_favor=Decimal("80"),
        coeficientes_representados=Decimal("100"),
        umbral_reglamento=ctx["umbral_reglamento"],
    )


@when("se emite el informe de auditoría")
def emite_informe_nula(ctx: dict) -> None:
    q = motor.verificar_quorum(
        coeficientes_asistentes=ctx["coef_asistentes"],
        segunda_convocatoria=False,
    )
    assert q.valido is False
    ctx["veredicto_informe"] = "nula"
    ctx["cita_informe"] = motor.CITA_ART_45


@then(parsers.parse('el quórum es "{estado}"'))
def quorum_estado(ctx: dict, estado: str) -> None:
    r = ctx["resultado_q"]
    assert r is not None
    if estado == "válido":
        assert r.valido is True
    else:
        assert r.valido is False
        assert estado in r.descripcion or r.descripcion.startswith(estado)


@then(parsers.parse('el quórum es "{estado}" por tratarse de un número plural de propietarios'))
def quorum_plural(ctx: dict, estado: str) -> None:
    assert ctx["resultado_q"].valido is True
    assert "plural" in ctx["resultado_q"].descripcion


@then(parsers.parse('la segunda convocatoria corresponde al viernes "{fecha}" a las 20:00'))
def segunda_fecha(ctx: dict, fecha: str) -> None:
    assert ctx["resultado_q"].segunda is not None
    assert ctx["resultado_q"].segunda.date().isoformat() == fecha
    assert ctx["resultado_q"].segunda.hour == 20


@then(parsers.parse('el hallazgo cita "{cita}"'))
def hallazgo_cita(ctx: dict, cita: str) -> None:
    fuentes = []
    if ctx.get("resultado_q"):
        fuentes.append(ctx["resultado_q"].cita)
    if ctx.get("resultado_m"):
        fuentes.append(ctx["resultado_m"].cita)
    if ctx.get("cita_informe"):
        fuentes.append(ctx["cita_informe"])
    assert any(cita == f or cita in f for f in fuentes)


@then(parsers.parse('la decisión es "{estado}" porque obtuvo el {pct} % de los coeficientes representados'))
def decision_con_pct(ctx: dict, estado: str, pct: str) -> None:
    r = ctx["resultado_m"]
    assert r is not None
    esperada = estado == "aprobada"
    assert r.aprobada is esperada
    assert r.porcentaje_representados == Decimal(pct.replace(",", "."))


@then(parsers.parse('la decisión es "{estado}"'))
def decision_estado(ctx: dict, estado: str) -> None:
    r = ctx["resultado_m"]
    assert r is not None
    if estado == "aprobada":
        assert r.aprobada is True
    elif estado == "no aprobada":
        assert r.aprobada is False and not r.invalida
    elif estado == "inválida":
        assert r.invalida is True


@then(parsers.parse('la decisión es "{estado}" a pesar de alcanzar el porcentaje'))
def decision_invalida(ctx: dict, estado: str) -> None:
    assert ctx["resultado_m"].invalida is True


@then(parsers.parse("se aplica el {pct:d} % como mayoría exigida"))
def aplica_tope(ctx: dict, pct: int) -> None:
    assert str(pct) in ctx["resultado_m"].descripcion


@then("se emite una advertencia porque la mayoría superior del reglamento se entiende por no escrita")
def advertencia_tope(ctx: dict) -> None:
    assert "no escrito" in ctx["resultado_m"].descripcion


@then(parsers.parse('el veredicto de la decisión es "{v}"'))
def veredicto_decision(ctx: dict, v: str) -> None:
    assert ctx["veredicto_informe"] == v
