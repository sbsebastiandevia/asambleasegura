"""V7 · Dependencias vulnerables o alucinadas por la IA (STRIDE: Tampering /
OWASP A06:2021 Vulnerable and Outdated Components)."""

from __future__ import annotations

import re
import tomllib
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]


def _pyproject() -> dict:
    return tomllib.loads((RAIZ / "pyproject.toml").read_text(encoding="utf-8"))


def _nombre(requisito: str) -> str:
    return re.split(r"[\[<>=!~; ]", requisito, maxsplit=1)[0].strip().lower().replace("_", "-")


def _todas_las_dependencias() -> list[str]:
    proyecto = _pyproject()["project"]
    deps = list(proyecto["dependencies"])
    for grupo in proyecto.get("optional-dependencies", {}).values():
        deps += grupo
    return deps


def test_toda_dependencia_declarada_existe_en_el_lockfile() -> None:
    """V7: un paquete inventado por la IA no aparecería resuelto en uv.lock."""
    lock = (RAIZ / "uv.lock").read_text(encoding="utf-8")
    resueltos = {m.lower().replace("_", "-") for m in re.findall(r'^name = "([^"]+)"', lock, re.M)}
    faltantes = [d for d in _todas_las_dependencias() if _nombre(d) not in resueltos]
    assert faltantes == []


def test_dependencias_runtime_tienen_cota_superior() -> None:
    """V7: cada dependencia de ejecución tiene cota superior para no saltar de versión mayor sin revisión."""
    sin_cota = [d for d in _pyproject()["project"]["dependencies"] if "<" not in d]
    assert sin_cota == []


def test_herramientas_de_seguridad_declaradas_en_dev() -> None:
    """V7: bandit y pip-audit forman parte de las dependencias de desarrollo (SAST + SCA)."""
    dev = [_nombre(d) for d in _pyproject()["project"]["optional-dependencies"]["dev"]]
    assert "bandit" in dev and "pip-audit" in dev
