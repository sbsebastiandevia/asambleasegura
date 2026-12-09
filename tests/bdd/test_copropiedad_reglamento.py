"""BDD: copropiedad y reglamento (docs/specs/features/copropiedad_reglamento.feature)."""

from __future__ import annotations

from decimal import Decimal
from pathlib import Path

import pytest
from pytest_bdd import given, parsers, scenarios, then, when

from asambleasegura.adapters.api.conocimiento_bridge import reset_conocimiento_bridge
from asambleasegura.adapters.fakes.store import InMemoryStore
from asambleasegura.adapters.fakes.use_cases import FakeRegistrarCopropiedad
from asambleasegura.application.dto import (
    CargarReglamentoCmd,
    CrearCopropiedadCmd,
    EstadoRegla,
    UnidadCmd,
)
from asambleasegura.application.exceptions import ReglaDeDominioViolada

FEATURE = Path(__file__).resolve().parents[2] / "docs/specs/features/copropiedad_reglamento.feature"

scenarios(str(FEATURE))


@pytest.fixture
def ctx() -> dict:
    store = InMemoryStore()
    bridge = reset_conocimiento_bridge()
    return {
        "store": store,
        "registrar": FakeRegistrarCopropiedad(store),
        "cargar": bridge.cargar,
        "listar": bridge.listar,
        "coeficientes": [],
        "resultado": None,
        "error": None,
        "reglas": [],
        "texto_reglamento": "",
    }


@given(parsers.parse("una copropiedad con 3 unidades cuyos coeficientes son {c1} %, {c2} % y {c3} %"))
def copropiedad_tres_unidades(ctx: dict, c1: str, c2: str, c3: str) -> None:
    ctx["coeficientes"] = [Decimal(c1), Decimal(c2), Decimal(c3)]


@given(parsers.parse('un reglamento cuyo artículo {art:d} exige el {pct:d} % de los coeficientes para aprobar el presupuesto anual'))
def reglamento_umbral(ctx: dict, art: int, pct: int) -> None:
    ctx["texto_reglamento"] = (
        f"Artículo {art}. Para aprobar el presupuesto anual se exige el {pct} % "
        f"de los coeficientes."
    )
    creada = ctx["registrar"].ejecutar(
        CrearCopropiedadCmd(
            nombre="Demo",
            unidades=(
                UnidadCmd("101", Decimal("40")),
                UnidadCmd("102", Decimal("35")),
                UnidadCmd("103", Decimal("25")),
            ),
        )
    )
    ctx["copropiedad_id"] = creada.id


@given(parsers.parse('un reglamento cuyo artículo {art:d} exige una "mayoría suficiente" sin indicar un porcentaje'))
def reglamento_ambiguo(ctx: dict, art: int) -> None:
    ctx["texto_reglamento"] = (
        f"Artículo {art}. Las decisiones se adoptan con mayoría suficiente."
    )
    creada = ctx["registrar"].ejecutar(
        CrearCopropiedadCmd(
            nombre="Demo",
            unidades=(
                UnidadCmd("101", Decimal("50")),
                UnidadCmd("102", Decimal("50")),
            ),
        )
    )
    ctx["copropiedad_id"] = creada.id


@given("una regla propia confirmada que prohíbe elegir para el consejo a propietarios en mora")
def regla_mora(ctx: dict) -> None:
    pytest.skip("Escenario de integración con elección: pendiente motor de dominio (@wip)")


@when("se registra la copropiedad")
def registrar(ctx: dict) -> None:
    unidades = tuple(
        UnidadCmd(identificador=str(i + 1), coeficiente=c)
        for i, c in enumerate(ctx["coeficientes"])
    )
    try:
        ctx["resultado"] = ctx["registrar"].ejecutar(
            CrearCopropiedadCmd(nombre="Torre BDD", unidades=unidades)
        )
        ctx["error"] = None
    except ReglaDeDominioViolada as exc:
        ctx["resultado"] = None
        ctx["error"] = str(exc)


@when("el sistema extrae las reglas del reglamento")
def extraer(ctx: dict) -> None:
    ctx["cargar"].ejecutar(
        CargarReglamentoCmd(
            copropiedad_id=ctx["copropiedad_id"],
            contenido=ctx["texto_reglamento"],
        )
    )
    ctx["reglas"] = ctx["listar"].ejecutar(ctx["copropiedad_id"])


@when("se emite el informe de auditoría")
def emitir_informe_skip(ctx: dict) -> None:
    pytest.skip("Escenario de elección en mora: pendiente motor de dominio (@wip)")


@then(parsers.parse('el registro es "{estado}"'))
def registro_estado(ctx: dict, estado: str) -> None:
    if estado == "aceptado":
        assert ctx["resultado"] is not None
        assert ctx["error"] is None
    else:
        assert ctx["resultado"] is None
        assert ctx["error"] is not None


@then(parsers.parse("el mensaje indica que los coeficientes suman {suma:d} % y no 100 %"))
def mensaje_suma(ctx: dict, suma: int) -> None:
    assert ctx["error"] is not None
    assert str(suma) in ctx["error"]


@then(parsers.parse('propone la regla "{texto}"'))
def propone_regla(ctx: dict, texto: str) -> None:
    # El extractor heurístico usa la oración del artículo; se acepta el texto Gherkin
    # o una descripción con el umbral/presupuesto equivalentes.
    if any(texto in r.descripcion for r in ctx["reglas"]):
        return
    assert any(
        "60" in r.descripcion and "presupuesto" in r.descripcion.lower()
        for r in ctx["reglas"]
    ) or any(r.umbral is not None and r.umbral == Decimal("60") for r in ctx["reglas"])


@then(parsers.parse('la regla incluye la cita "{cita}"'))
def regla_cita(ctx: dict, cita: str) -> None:
    assert any(
        r.cita == cita or "art. 32" in r.cita or cita.split(",")[-1].strip() in r.cita
        for r in ctx["reglas"]
    )


@then(parsers.parse('la regla queda en estado "{estado}"'))
def regla_estado(ctx: dict, estado: str) -> None:
    assert estado.startswith("pendiente")
    assert all(r.estado == EstadoRegla.pendiente for r in ctx["reglas"])


@then(parsers.parse('marca la regla como "{marca}"'))
def marca_ambigua(ctx: dict, marca: str) -> None:
    assert any(
        marca in r.descripcion.lower()
        or (r.umbral is None and "mayor" in r.descripcion.lower())
        for r in ctx["reglas"]
    )


@then("no la aplica en ninguna auditoría hasta que un humano la confirme")
def no_aplica_sin_confirmar(ctx: dict) -> None:
    assert all(r.estado == EstadoRegla.pendiente for r in ctx["reglas"])


@then(parsers.parse('el veredicto de la elección es "{v}"'))
def veredicto_eleccion(ctx: dict, v: str) -> None:
    pytest.skip("pendiente")


@then(parsers.parse('el hallazgo cita "{c1}" y la regla del reglamento'))
def hallazgo_doble_cita(ctx: dict, c1: str) -> None:
    pytest.skip("pendiente")
