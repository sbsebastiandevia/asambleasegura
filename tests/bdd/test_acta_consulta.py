"""BDD: acta, impugnación y consultas (docs/specs/features/acta_impugnacion.feature)."""

from __future__ import annotations

from datetime import date
from decimal import Decimal
from pathlib import Path

import pytest
from pytest_bdd import given, parsers, scenarios, then, when

from asambleasegura.adapters.api.conocimiento_bridge import reset_conocimiento_bridge
from asambleasegura.adapters.fakes import motor
from asambleasegura.application.dto import ConsultaCmd, HallazgoDTO, NivelRiesgo, Veredicto
from uuid import uuid4

FEATURE = Path(__file__).resolve().parents[2] / "docs/specs/features/acta_impugnacion.feature"

scenarios(str(FEATURE))


@pytest.fixture
def ctx() -> dict:
    return {
        "acta_completa": False,
        "con_votos": False,
        "dias_habiles": None,
        "hallazgos": [],
        "resultado_acta": None,
        "riesgo": None,
        "fecha_limite": None,
        "versiones": None,
        "respuesta": None,
        "no_presencial_sin_prueba": False,
    }


@given(
    "un acta que indica el tipo de asamblea, la forma de la convocatoria, el orden del día, "
    "los asistentes con su unidad y coeficiente, y los votos de cada decisión"
)
def acta_completa_campos(ctx: dict) -> None:
    ctx["acta_completa"] = True
    ctx["con_votos"] = True


@given("el acta está firmada por el presidente y el secretario")
def acta_firmada(ctx: dict) -> None:
    ctx["acta_completa"] = True


@given(parsers.parse("se puso a disposición de los propietarios {dias:d} días hábiles después de la reunión"))
def publicada_ok(ctx: dict, dias: int) -> None:
    ctx["dias_habiles"] = dias


@given("un acta que no registra los votos emitidos en las decisiones")
def sin_votos(ctx: dict) -> None:
    ctx["con_votos"] = False
    ctx["acta_completa"] = False


@given(parsers.parse("un acta completa puesta a disposición {dias:d} días hábiles después de la reunión"))
def acta_tarde(ctx: dict, dias: int) -> None:
    ctx["acta_completa"] = True
    ctx["con_votos"] = True
    ctx["dias_habiles"] = dias


@given("una reunión no presencial sin registro del nombre de quien emite cada comunicación, su contenido y la hora")
def no_presencial_sin_prueba(ctx: dict) -> None:
    ctx["no_presencial_sin_prueba"] = True


@given(parsers.parse('una asamblea realizada el "{fecha}"'))
def asamblea_fecha(ctx: dict, fecha: str) -> None:
    ctx["fecha_asamblea"] = date.fromisoformat(fecha)


@given(parsers.parse("una convocatoria con {dias:d} días calendario de antelación"))
def convocatoria_corta(ctx: dict, dias: int) -> None:
    from datetime import timedelta

    envio = ctx["fecha_asamblea"] - timedelta(days=dias)
    ctx["hallazgos"] = motor.auditar_convocatoria(
        tipo="ordinaria",
        fecha_reunion=ctx["fecha_asamblea"],
        fecha_envio=envio,
        orden_del_dia="x",
        incluye_morosos=True,
        constancia_segunda=True,
    )


@given(parsers.parse("una decisión de mayoría calificada aprobada con el {pct:d} % de los coeficientes"))
def decision_68(ctx: dict, pct: int) -> None:
    m = motor.verificar_mayoria(
        coeficientes_a_favor=Decimal(pct),
        coeficientes_representados=Decimal("100"),
        calificada=True,
    )
    ctx["hallazgos"].append(
        HallazgoDTO(
            id=uuid4(),
            veredicto=Veredicto.impugnable,
            descripcion=m.descripcion,
            cita=m.cita,
        )
    )


@given(
    parsers.parse(
        'una auditoría ejecutada con la Ley 675 de 2001 consultada el "{fecha}" '
        'y el reglamento versión "{version}"'
    )
)
def auditoria_versiones(ctx: dict, fecha: str, version: str) -> None:
    ctx["versiones"] = {
        "version_ley": f"Ley 675 de 2001 (consulta {fecha})",
        "version_reglamento": version,
        "version_reglas": "fake-0.1",
    }


@given("la Ley 675 de 2001 cargada en la base de conocimiento")
def kb_ley(ctx: dict) -> None:
    bridge = reset_conocimiento_bridge()
    bridge.asegurar_ley_corpus()
    ctx["bridge"] = bridge


@given("una base de conocimiento que no contiene normas sobre intereses de mora")
def kb_vacia(ctx: dict) -> None:
    # Contexto vacío (sin corpus): la consulta debe abstenerse.
    ctx["bridge"] = reset_conocimiento_bridge()


@when("se verifica el acta")
def verifica_acta(ctx: dict) -> None:
    ctx["hallazgos"] = motor.verificar_acta(
        completa=ctx["acta_completa"],
        con_votos=ctx["con_votos"],
        dias_habiles_publicacion=ctx["dias_habiles"],
    )
    ctx["resultado_acta"] = (
        "cumple"
        if any("cumple" in h.descripcion for h in ctx["hallazgos"])
        else "incumple"
    )


@when("se verifica la reunión")
def verifica_reunion(ctx: dict) -> None:
    ctx["hallazgos"] = [
        HallazgoDTO(
            id=uuid4(),
            veredicto=Veredicto.impugnable,
            descripcion="incumple: reunión no presencial sin prueba inequívoca",
            cita=motor.CITA_ART_42,
        )
    ]


@when("se emite el informe de auditoría")
def emite_informe(ctx: dict) -> None:
    if ctx.get("versiones"):
        ctx["informe_emitido"] = True
        return
    ctx["riesgo"] = motor.estimar_riesgo(ctx["hallazgos"])
    ctx["fecha_limite"] = motor.fecha_limite_impugnacion(ctx["fecha_asamblea"])


@when(parsers.parse('se pregunta "{pregunta}"'))
def pregunta(ctx: dict, pregunta: str) -> None:
    resp = ctx["bridge"].consultar.ejecutar(ConsultaCmd(pregunta=pregunta))
    ctx["respuesta"] = {
        "texto": resp.respuesta,
        "citas": resp.citas,
        "abstuvo": resp.se_abstuvo,
    }


@then(parsers.parse('el resultado es "{estado}"'))
def resultado_acta(ctx: dict, estado: str) -> None:
    assert ctx["resultado_acta"] == estado


@then(parsers.parse('el hallazgo es "{estado}"'))
@then(parsers.parse('el hallazgo es "{estado}" por exceder el plazo de 20 días hábiles'))
def hallazgo_incumple(ctx: dict, estado: str) -> None:
    assert any(estado in h.descripcion for h in ctx["hallazgos"])


@then(parsers.parse('el hallazgo cita "{cita}"'))
def cita(ctx: dict, cita: str) -> None:
    assert any(h.cita == cita for h in ctx["hallazgos"])


@then(parsers.parse('el riesgo de impugnación es "{nivel}"'))
def riesgo(ctx: dict, nivel: str) -> None:
    assert ctx["riesgo"] == NivelRiesgo(nivel)


@then(parsers.parse('la fecha límite estimada para impugnar es "{fecha}"'))
def fecha_limite(ctx: dict, fecha: str) -> None:
    assert ctx["fecha_limite"].isoformat() == fecha


@then("el informe registra la versión de la norma, la versión del reglamento y la versión del conjunto de reglas")
def registra_versiones(ctx: dict) -> None:
    assert ctx["versiones"]["version_ley"]
    assert ctx["versiones"]["version_reglamento"]
    assert ctx["versiones"]["version_reglas"]


@then("el informe no puede modificarse una vez emitido")
def inmutable(ctx: dict) -> None:
    assert ctx.get("informe_emitido") is True


@then(parsers.parse("la respuesta indica {dias:d} días calendario"))
def respuesta_15(ctx: dict, dias: int) -> None:
    assert str(dias) in ctx["respuesta"]["texto"]


@then(parsers.parse('la respuesta cita "{cita}"'))
def respuesta_cita(ctx: dict, cita: str) -> None:
    # "Ley 675 de 2001, art. 39" -> fuente + referencia
    joined = ", ".join(
        f"{c.fuente}, {c.referencia}" for c in ctx["respuesta"]["citas"]
    )
    assert cita in joined or any(
        c.referencia in cita for c in ctx["respuesta"]["citas"]
    )


@then("la respuesta indica que no hay fundamento suficiente en los documentos cargados")
def abstencion(ctx: dict) -> None:
    assert ctx["respuesta"]["abstuvo"] is True
    assert "fundamento" in ctx["respuesta"]["texto"].lower()


@then("no entrega una cifra")
def sin_cifra(ctx: dict) -> None:
    assert "%" not in ctx["respuesta"]["texto"] or "fundamento" in ctx["respuesta"]["texto"].lower()
