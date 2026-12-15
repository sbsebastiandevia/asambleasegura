"""Decoradores del puerto LLM: timeout, cortacircuitos y guardia de privacidad.

Se componen sin que la aplicación lo sepa:
    LLMConGuardiaPrivacidad(LLMResiliente(GeminiLLM(...)))
"""

from __future__ import annotations

import logging
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from concurrent.futures import TimeoutError as FuturoTimeout
from dataclasses import dataclass, field
from typing import Callable

from asambleasegura.application.conocimiento_normativo.privacidad import GuardiaPrivacidad
from asambleasegura.ports.conocimiento_normativo import (
    CircuitoAbierto,
    ErrorProveedorLLM,
    LLMProvider,
    RespuestaLLM,
    SolicitudLLM,
    TiempoAgotadoLLM,
)

log = logging.getLogger(__name__)


@dataclass
class EstadoCircuito:
    fallos_consecutivos: int = 0
    abierto_hasta: float = 0.0


class LLMResiliente:
    """Aplica un timeout duro y abre el circuito tras N fallos consecutivos.

    Con el circuito abierto no se llama al proveedor durante `enfriamiento_s`: el caso de
    uso recibe CircuitoAbierto de inmediato y degrada en milisegundos (NFR-06).
    """

    def __init__(
        self,
        interno: LLMProvider,
        timeout_s: float = 7.0,
        umbral_fallos: int = 2,
        enfriamiento_s: float = 30.0,
        reloj: Callable[[], float] = time.monotonic,
    ) -> None:
        self._interno = interno
        self._timeout = timeout_s
        self._umbral = umbral_fallos
        self._enfriamiento = enfriamiento_s
        self._reloj = reloj
        self._estado = EstadoCircuito()
        self._lock = threading.Lock()
        self._pool = ThreadPoolExecutor(max_workers=8, thread_name_prefix="llm")

    @property
    def nombre_modelo(self) -> str:
        return self._interno.nombre_modelo

    @property
    def circuito_abierto(self) -> bool:
        return self._reloj() < self._estado.abierto_hasta

    def generar(self, solicitud: SolicitudLLM) -> RespuestaLLM:
        if self.circuito_abierto:
            raise CircuitoAbierto("circuito abierto: proveedor LLM marcado como no disponible")
        futuro = self._pool.submit(self._interno.generar, solicitud)
        try:
            respuesta = futuro.result(timeout=self._timeout)
        except FuturoTimeout as exc:
            self._registrar_fallo()
            raise TiempoAgotadoLLM(f"sin respuesta en {self._timeout:.1f} s") from exc
        except ErrorProveedorLLM:
            self._registrar_fallo()
            raise
        except Exception as exc:  # cualquier error inesperado del adaptador
            self._registrar_fallo()
            raise ErrorProveedorLLM(str(exc)) from exc
        with self._lock:
            self._estado.fallos_consecutivos = 0
        log.info("llm_ok modelo=%s ms=%.1f", respuesta.modelo, respuesta.latencia_ms)
        return respuesta

    def _registrar_fallo(self) -> None:
        with self._lock:
            self._estado.fallos_consecutivos += 1
            if self._estado.fallos_consecutivos >= self._umbral:
                self._estado.abierto_hasta = self._reloj() + self._enfriamiento
                log.warning("llm_circuito_abierto fallos=%d enfriamiento_s=%.0f",
                            self._estado.fallos_consecutivos, self._enfriamiento)
            else:
                log.warning("llm_fallo fallos_consecutivos=%d", self._estado.fallos_consecutivos)


@dataclass
class RegistroPrompts:
    """Auditoría de lo que sale hacia el proveedor (evidencia de NFR-08)."""

    enviados: list[str] = field(default_factory=list)
    bloqueados: int = 0


class LLMConGuardiaPrivacidad:
    """Última barrera: ningún mensaje con datos personales detectables sale del sistema."""

    def __init__(
        self, interno: LLMProvider, guardia: GuardiaPrivacidad, registro: RegistroPrompts | None = None
    ) -> None:
        self._interno = interno
        self._guardia = guardia
        self.registro = registro or RegistroPrompts()

    @property
    def nombre_modelo(self) -> str:
        return self._interno.nombre_modelo

    def generar(self, solicitud: SolicitudLLM) -> RespuestaLLM:
        try:
            self._guardia.verificar_sin_datos_personales(solicitud.mensaje)
        except Exception:
            self.registro.bloqueados += 1
            raise
        self.registro.enviados.append(solicitud.mensaje)
        return self._interno.generar(solicitud)
