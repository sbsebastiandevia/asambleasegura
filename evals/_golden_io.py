"""Lector mínimo del subconjunto YAML de las tareas del Golden Dataset.

Solo biblioteca estándar (el proyecto no declara PyYAML y la guía prohíbe dependencias
alucinadas). Soporta el formato exacto definido en evals/CONTRATO.md:

    clave: valor
    clave: >          # bloque plegado (varias líneas indentadas, se unen con espacio)
      texto...
    clave:            # lista de strings
      - "item"
      - "item"

No pretende ser un parser YAML general; valida su propio formato.
"""

from __future__ import annotations

from pathlib import Path

CAMPOS = ("id", "tipo", "descripcion", "criterios_aceptacion", "archivos_afectados",
          "comando_de_verificacion")
LISTAS = ("criterios_aceptacion", "archivos_afectados")


def _desescapar(valor: str) -> str:
    valor = valor.strip()
    if len(valor) >= 2 and valor[0] == valor[-1] and valor[0] in "\"'":
        return valor[1:-1]
    return valor


def cargar_tarea(ruta: Path) -> dict:
    """Devuelve un dict con los campos de una tarea. Lanza ValueError si el formato es inválido."""
    lineas = ruta.read_text(encoding="utf-8").splitlines()
    datos: dict = {}
    i = 0
    n = len(lineas)
    while i < n:
        linea = lineas[i]
        if not linea.strip() or linea.lstrip().startswith("#"):
            i += 1
            continue
        if ":" not in linea or linea.startswith(" "):
            raise ValueError(f"{ruta.name}:{i + 1}: se esperaba 'clave: ...', se halló {linea!r}")
        clave, _, resto = linea.partition(":")
        clave = clave.strip()
        resto = resto.strip()
        if resto == ">":  # bloque plegado
            i += 1
            trozos = []
            while i < n and (lineas[i].startswith("  ") or not lineas[i].strip()):
                if lineas[i].strip():
                    trozos.append(lineas[i].strip())
                i += 1
            datos[clave] = " ".join(trozos)
            continue
        if resto == "":  # lista
            i += 1
            items = []
            while i < n and lineas[i].lstrip().startswith("- "):
                items.append(_desescapar(lineas[i].lstrip()[2:]))
                i += 1
            datos[clave] = items
            continue
        datos[clave] = _desescapar(resto)
        i += 1
    return datos


def cargar_dataset(carpeta: Path) -> list[dict]:
    return [cargar_tarea(p) for p in sorted(carpeta.glob("T-*.yaml"))]
