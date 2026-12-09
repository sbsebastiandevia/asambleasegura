"""Caso de uso: revisión humana de reglas extraídas (confirmar o rechazar)."""

from __future__ import annotations

from asambleasegura.domain.conocimiento_normativo.modelos import EstadoRegla, ReglaPropia
from asambleasegura.ports.conocimiento_normativo import PublicadorEventos, Reloj, RepositorioReglas


class ReglaNoEncontrada(Exception):
    pass


class RevisarReglaPropia:
    def __init__(
        self, reglas: RepositorioReglas, reloj: Reloj, eventos: PublicadorEventos | None = None
    ) -> None:
        self._reglas = reglas
        self._reloj = reloj
        self._eventos = eventos

    def pendientes(self, copropiedad_id: str) -> list[ReglaPropia]:
        return [
            r
            for r in self._reglas.listar(copropiedad_id)
            if r.estado in (EstadoRegla.PENDIENTE, EstadoRegla.AMBIGUA)
        ]

    def confirmar(
        self,
        regla_id: str,
        revisor: str,
        comentario: str = "",
        umbral_porcentaje: float | None = None,
    ) -> ReglaPropia:
        regla = self._obtener(regla_id).confirmar(
            revisor, self._reloj.ahora(), comentario, umbral_porcentaje
        )
        self._reglas.guardar(regla)
        self._publicar("ReglaConfirmada", regla)
        return regla

    def rechazar(self, regla_id: str, revisor: str, comentario: str) -> ReglaPropia:
        regla = self._obtener(regla_id).rechazar(revisor, self._reloj.ahora(), comentario)
        self._reglas.guardar(regla)
        self._publicar("ReglaRechazada", regla)
        return regla

    def _obtener(self, regla_id: str) -> ReglaPropia:
        regla = self._reglas.obtener(regla_id)
        if regla is None:
            raise ReglaNoEncontrada(regla_id)
        return regla

    def _publicar(self, evento: str, regla: ReglaPropia) -> None:
        if self._eventos:
            self._eventos.publicar(
                evento,
                {
                    "regla_id": regla.id,
                    "copropiedad_id": regla.copropiedad_id,
                    "version_reglamento": regla.version_reglamento,
                    "revisor": regla.revision.revisor if regla.revision else None,
                },
            )
