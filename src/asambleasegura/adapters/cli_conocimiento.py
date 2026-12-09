"""Demo de línea de comandos del contexto Conocimiento Normativo.

  python -m asambleasegura.adapters.cli_conocimiento demo
  python -m asambleasegura.adapters.cli_conocimiento consultar "¿Con cuánta antelación se convoca la asamblea ordinaria?"

Con ASAMBLEA_LLM_PROVEEDOR=simulado (por defecto) el "modelo" es LLMHeuristicoLocal:
los resultados son SIMULADOS y así se rotulan en la salida.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from asambleasegura.application.conocimiento_normativo.extraer_reglas import a_json
from asambleasegura.adapters.composicion_conocimiento import cargar_documento, construir_contexto

RAIZ = Path(__file__).resolve().parents[3]
LEY = RAIZ / "corpus" / "ley_675_2001_extracto.md"
REGLAMENTO = RAIZ / "corpus" / "reglamento_ficticio_conjunto_los_almendros.md"
COPROPIEDAD = "conjunto-los-almendros"
# Nombres que el contexto Copropiedad entregaría para anonimizar (aquí, del reglamento ficticio).
NOMBRES = ["Marta Lucía Pérez Gómez"]


def _preparar():
    ctx = construir_contexto(NOMBRES)
    ctx.indexar.ejecutar(cargar_documento(LEY))
    reglamento = cargar_documento(REGLAMENTO, COPROPIEDAD)
    ctx.indexar.ejecutar(reglamento)
    return ctx, reglamento


def _imprimir_respuesta(r, modelo: str) -> None:
    print(json.dumps(
        {
            "modelo": modelo,
            "resultado_simulado": modelo.startswith("simulado"),
            "abstencion": r.abstencion,
            "degradada": r.degradada,
            "motivo": r.motivo,
            "respuesta": r.texto,
            "citas": [{"referencia": c.referencia, "version": c.version_documento, "texto": c.texto} for c in r.citas],
            "advertencias": list(r.advertencias),
        },
        ensure_ascii=False,
        indent=2,
    ))


def main(argv: list[str] | None = None) -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)
    sub.add_parser("demo")
    c = sub.add_parser("consultar")
    c.add_argument("pregunta")
    args = p.parse_args(argv)

    ctx, reglamento = _preparar()
    print(f"# Modelo: {ctx.llm.nombre_modelo}")
    if args.cmd == "consultar":
        _imprimir_respuesta(ctx.consultar.ejecutar(args.pregunta, COPROPIEDAD), ctx.llm.nombre_modelo)
        return

    print("\n## 1. Extracción de reglas (RF-02)")
    res = ctx.extraer.ejecutar(reglamento)
    for regla in res.reglas:
        print(a_json(regla))
    print("descartadas:", res.descartadas)
    print("advertencias:", res.advertencias)

    print("\n## 2. Antes de la confirmación humana: reglas aplicables al motor")
    print(len(ctx.reglas_aplicables.ejecutar(COPROPIEDAD, reglamento.version).reglas), "reglas")

    print("\n## 3. Confirmación (DEMO: revisor ficticio, no es una revisión humana real)")
    umbral = [r for r in res.reglas if r.umbral_porcentaje == 60.0]
    if umbral:
        ctx.revisar.confirmar(umbral[0].id, revisor="revisor-demo", comentario="demo automatizada")
    conjunto = ctx.reglas_aplicables.ejecutar(COPROPIEDAD, reglamento.version)
    print(len(conjunto.reglas), "regla(s) aplicable(s); versión del conjunto:", conjunto.version_conjunto)

    print("\n## 4. Consultas (RF-09)")
    for pregunta in [
        "¿Con cuánta antelación se convoca la asamblea ordinaria?",
        "¿Qué tasa de interés de mora puede cobrar el conjunto?",
    ]:
        print(f"\n> {pregunta}")
        _imprimir_respuesta(ctx.consultar.ejecutar(pregunta, COPROPIEDAD), ctx.llm.nombre_modelo)
    print(f"\nPrompts enviados al proveedor: {len(ctx.llm.registro.enviados)}; bloqueados por privacidad: {ctx.llm.registro.bloqueados}")


if __name__ == "__main__":
    main()
