"""Lenguaje publicado hacia Auditoría de Validez (context map, docs/specs/02-dominio-ddd.md).

Es la ÚNICA puerta por la que el motor determinista (Rol A) obtiene reglas propias.
Por construcción solo entrega reglas CONFIRMADAS por un humano: una regla pendiente,
ambigua o rechazada no puede convertirse en `ReglaAplicable`.
"""

from __future__ import annotations

import hashlib
import json
from dataclasses import asdict, dataclass

from asambleasegura.domain.conocimiento_normativo.errores import ReglaNoConfirmada
from asambleasegura.domain.conocimiento_normativo.modelos import EstadoRegla, ReglaPropia
from asambleasegura.ports.conocimiento_normativo import RepositorioReglas


@dataclass(frozen=True)
class ReglaAplicable:
    """DTO estable (v1) que consume el motor determinista."""

    regla_id: str
    tipo: str
    asunto: str
    umbral_porcentaje: float | None
    cita_referencia: str
    cita_texto: str
    version_reglamento: str
    huella_reglamento: str
    confirmada_por: str
    confirmada_en: str

    @staticmethod
    def desde(regla: ReglaPropia) -> "ReglaAplicable":
        if regla.estado is not EstadoRegla.CONFIRMADA or regla.revision is None:
            raise ReglaNoConfirmada(
                f"La regla {regla.id} está '{regla.estado.value}' y no puede usarse en una auditoría."
            )
        if regla.supera_tope_legal:
            # Defensa en profundidad: aunque llegue confirmada (p. ej., desde datos antiguos),
            # una mayoría incompatible con el art. 45 no se entrega al motor.
            raise ReglaNoConfirmada(
                f"La regla {regla.id} exige {regla.umbral_porcentaje:g} %, más que el tope del art. 45 de la Ley 675."
            )
        return ReglaAplicable(
            regla_id=regla.id,
            tipo=regla.tipo.value,
            asunto=regla.asunto,
            umbral_porcentaje=regla.umbral_porcentaje,
            cita_referencia=regla.cita.referencia,
            cita_texto=regla.cita.texto,
            version_reglamento=regla.version_reglamento,
            huella_reglamento=regla.cita.huella_documento,
            confirmada_por=regla.revision.revisor,
            confirmada_en=regla.revision.fecha.isoformat(),
        )


@dataclass(frozen=True)
class ConjuntoReglasAplicables:
    copropiedad_id: str
    version_reglamento: str
    reglas: tuple[ReglaAplicable, ...]
    excluidas: tuple[str, ...] = ()  # confirmadas pero incompatibles con la ley (art. 45)

    @property
    def version_conjunto(self) -> str:
        """Huella del conjunto de reglas usado (para RF-10: versiones en el informe)."""
        datos = json.dumps([asdict(r) for r in self.reglas], sort_keys=True, ensure_ascii=False)
        return hashlib.sha256(datos.encode("utf-8")).hexdigest()[:16]


class ConsultarReglasAplicables:
    def __init__(self, reglas: RepositorioReglas) -> None:
        self._reglas = reglas

    def ejecutar(self, copropiedad_id: str, version_reglamento: str) -> ConjuntoReglasAplicables:
        confirmadas = self._reglas.listar(
            copropiedad_id, version_reglamento, estado=EstadoRegla.CONFIRMADA
        )
        validas = [r for r in confirmadas if not r.supera_tope_legal]
        return ConjuntoReglasAplicables(
            copropiedad_id=copropiedad_id,
            version_reglamento=version_reglamento,
            reglas=tuple(ReglaAplicable.desde(r) for r in sorted(validas, key=lambda r: r.id)),
            excluidas=tuple(sorted(r.id for r in confirmadas if r.supera_tope_legal)),
        )
