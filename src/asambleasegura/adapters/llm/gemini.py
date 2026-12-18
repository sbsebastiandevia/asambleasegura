"""Adaptador del proveedor Gemini (API REST generateContent) usando solo la biblioteca estándar.

Se eligió Gemini porque es el proveedor usado en el material del curso. Cambiar de proveedor = escribir otro adaptador que cumpla LLMProvider; la
aplicación y el dominio no cambian.

ESTADO: no se ha ejecutado contra el servicio real en esta entrega (no había API key en
el entorno de desarrollo). Sus pruebas usan un transporte simulado.
"""

from __future__ import annotations

import json
import time
import urllib.error
import urllib.request
from typing import Callable

from asambleasegura.ports.conocimiento_normativo import ErrorProveedorLLM, RespuestaLLM, SolicitudLLM, TiempoAgotadoLLM

URL_BASE = "https://generativelanguage.googleapis.com/v1beta/models"

Transporte = Callable[[str, dict, dict, float], dict]


def _transporte_http(url: str, cabeceras: dict, cuerpo: dict, timeout: float) -> dict:
    # Bandit B310: solo se permite HTTPS hacia el proveedor configurado (nada de file:// u otros esquemas).
    if not url.startswith(URL_BASE + "/"):
        raise ErrorProveedorLLM("URL del proveedor LLM no permitida")
    req = urllib.request.Request(
        url, data=json.dumps(cuerpo).encode("utf-8"), headers=cabeceras, method="POST"
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:  # nosec B310
            return json.loads(resp.read().decode("utf-8"))
    except TimeoutError as exc:
        raise TiempoAgotadoLLM("timeout de red con Gemini") from exc
    except urllib.error.HTTPError as exc:
        # No se incluye el cuerpo del error: podría reflejar el prompt.
        raise ErrorProveedorLLM(f"Gemini respondió HTTP {exc.code}") from exc
    except (urllib.error.URLError, OSError) as exc:
        raise ErrorProveedorLLM(f"error de red con Gemini: {exc.__class__.__name__}") from exc


class GeminiLLM:
    def __init__(
        self,
        api_key: str,
        modelo: str = "gemini-2.5-flash",
        timeout_s: float = 7.0,
        transporte: Transporte = _transporte_http,
    ) -> None:
        if not api_key:
            raise ValueError("Falta GEMINI_API_KEY")
        self._api_key = api_key
        self._modelo = modelo
        self._timeout = timeout_s
        self._transporte = transporte

    @property
    def nombre_modelo(self) -> str:
        return f"gemini:{self._modelo}"

    def generar(self, solicitud: SolicitudLLM) -> RespuestaLLM:
        cuerpo = {
            "systemInstruction": {"parts": [{"text": solicitud.instrucciones_sistema}]},
            "contents": [{"role": "user", "parts": [{"text": solicitud.mensaje}]}],
            "generationConfig": {
                "temperature": solicitud.temperatura,
                "maxOutputTokens": solicitud.max_tokens,
                **({"responseMimeType": "application/json"} if solicitud.respuesta_json else {}),
            },
        }
        cabeceras = {"Content-Type": "application/json", "x-goog-api-key": self._api_key}
        inicio = time.perf_counter()
        datos = self._transporte(
            f"{URL_BASE}/{self._modelo}:generateContent", cabeceras, cuerpo, self._timeout
        )
        try:
            texto = "".join(
                p.get("text", "") for p in datos["candidates"][0]["content"]["parts"]
            )
        except (KeyError, IndexError, TypeError) as exc:
            motivo = (datos or {}).get("promptFeedback", {}).get("blockReason", "sin candidatos")
            raise ErrorProveedorLLM(f"respuesta de Gemini sin texto ({motivo})") from exc
        return RespuestaLLM(texto, self.nombre_modelo, (time.perf_counter() - inicio) * 1000)
