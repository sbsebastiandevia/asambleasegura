"""Puertos (interfaces) del contexto. La aplicación depende solo de estas abstracciones;
los adaptadores concretos viven en adapters/.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Protocol, Sequence

from asambleasegura.domain.conocimiento_normativo.modelos import DocumentoNormativo, EstadoRegla, Fragmento, ReglaPropia


# --------------------------------------------------------------------------- LLM
class ErrorProveedorLLM(Exception):
    """Fallo del proveedor (red, cuota, 5xx). Los adaptadores traducen sus errores a este."""


class TiempoAgotadoLLM(ErrorProveedorLLM):
    """El proveedor no respondió dentro del timeout configurado."""


class CircuitoAbierto(ErrorProveedorLLM):
    """El cortacircuitos está abierto: no se llama al proveedor (degradación inmediata)."""


class PrivacidadBloqueada(Exception):
    """El mensaje contiene datos personales que no se pudieron anonimizar: no sale del sistema."""


@dataclass(frozen=True)
class SolicitudLLM:
    instrucciones_sistema: str
    mensaje: str
    respuesta_json: bool = True
    temperatura: float = 0.0
    max_tokens: int = 1024


@dataclass(frozen=True)
class RespuestaLLM:
    texto: str
    modelo: str
    latencia_ms: float


class LLMProvider(Protocol):
    """Puerto independiente del proveedor (Gemini, Claude, OpenAI, local...)."""

    @property
    def nombre_modelo(self) -> str: ...

    def generar(self, solicitud: SolicitudLLM) -> RespuestaLLM: ...


# --------------------------------------------------------------------- Embeddings
class PuertoEmbeddings(Protocol):
    dimension: int

    def embeber(self, textos: Sequence[str]) -> list[list[float]]: ...


# ----------------------------------------------------------------- Repositorios
@dataclass(frozen=True)
class FragmentoRecuperado:
    fragmento: Fragmento
    puntaje: float  # similitud coseno en [−1, 1]


class RepositorioConocimiento(Protocol):
    """Documentos y fragmentos vectorizados (PostgreSQL + pgvector en producción)."""

    def guardar_documento(self, documento: DocumentoNormativo) -> None: ...

    def huella_registrada(self, documento_id: str, version: str) -> str | None:
        """SHA-256 del texto ya registrado con esa identidad y versión, o None."""
        ...

    def guardar_fragmentos(
        self, fragmentos: Sequence[Fragmento], vectores: Sequence[Sequence[float]]
    ) -> None: ...

    def registrar_version(
        self, documento: DocumentoNormativo, fragmentos: Sequence[Fragmento],
        vectores: Sequence[Sequence[float]],
    ) -> bool:
        """Registra documento y fragmentos de forma ATÓMICA. Devuelve False si esa versión ya
        existía con el mismo texto; lanza VersionDocumentoModificada si existía con otro."""
        ...

    def buscar_similares(
        self, vector: Sequence[float], k: int, copropiedad_id: str | None,
        solo_copropiedad: bool = False,
    ) -> list[FragmentoRecuperado]:
        """Con copropiedad_id=None devuelve solo la ley; con solo_copropiedad=True, solo el
        reglamento de esa copropiedad. El filtro se aplica ANTES del límite k."""
        ...

    def obtener_fragmento(self, fragmento_id: str) -> Fragmento | None: ...


class RepositorioReglas(Protocol):
    def guardar(self, regla: ReglaPropia) -> None: ...

    def obtener(self, regla_id: str) -> ReglaPropia | None: ...

    def listar(
        self,
        copropiedad_id: str,
        version_reglamento: str | None = None,
        estado: EstadoRegla | None = None,
    ) -> list[ReglaPropia]: ...


# ------------------------------------------------------------------- Otros puertos
class FuenteDatosPersonales(Protocol):
    """Nombres conocidos de personas (propietarios, administrador) que deben ocultarse.

    Lo provee el contexto Copropiedad; aquí solo se usa para anonimizar.
    """

    def nombres_conocidos(self, copropiedad_id: str | None) -> list[str]: ...


class Reloj(Protocol):
    def ahora(self) -> datetime: ...


class PublicadorEventos(Protocol):
    """Puerto de eventos de dominio; el contrato definitivo es de Laura (Rol B)."""

    def publicar(self, nombre: str, datos: dict) -> None: ...
