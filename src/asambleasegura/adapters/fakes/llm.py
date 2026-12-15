"""Adaptador FakeLLM: respuestas deterministas y modo caído (NFR-06)."""

from __future__ import annotations

from dataclasses import dataclass

from ...application.dto import CitaDTO


@dataclass
class FakeLLM:
    """Implementación simulada del puerto LLM hasta el adaptador real."""

    caido: bool = False

    def completar(self, pregunta: str) -> tuple[str, tuple[CitaDTO, ...], bool]:
        """Devuelve (respuesta, citas, se_abstuvo). Si ``caido``, el caller degrada."""
        if self.caido:
            raise RuntimeError("FakeLLM: proveedor no disponible (caos NFR-06)")

        q = pregunta.lower()
        if "antelación" in q or "convoca" in q:
            return (
                "La asamblea ordinaria se convoca con al menos 15 días calendario de antelación.",
                (
                    CitaDTO(
                        fuente="Ley 675 de 2001",
                        referencia="art. 39",
                        fragmento="15 días calendario",
                    ),
                ),
                False,
            )
        if "interés" in q or "mora" in q and "tasa" in q:
            return (
                "No hay fundamento suficiente en los documentos cargados.",
                (),
                True,
            )
        if "quórum" in q or "quorum" in q:
            return (
                "En primera convocatoria se requiere más de la mitad de los coeficientes.",
                (
                    CitaDTO(
                        fuente="Ley 675 de 2001",
                        referencia="art. 45",
                        fragmento="más de la mitad de los coeficientes",
                    ),
                ),
                False,
            )
        return (
            "No hay fundamento suficiente en los documentos cargados.",
            (),
            True,
        )
