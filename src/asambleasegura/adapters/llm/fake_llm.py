"""Adaptadores LLM SIMULADOS para pruebas reproducibles y para la demo sin API key.

Todo resultado obtenido con estos adaptadores es SIMULADO y así debe reportarse.
"""

from __future__ import annotations

import json
import re
import time
from typing import Callable

from asambleasegura.ports.conocimiento_normativo import ErrorProveedorLLM, RespuestaLLM, SolicitudLLM


class FakeLLM:
    """Devuelve respuestas fijas o calculadas por una función; registra lo recibido."""

    def __init__(self, respuestas: list[str] | Callable[[SolicitudLLM], str], nombre: str = "simulado:guion") -> None:
        self._respuestas = respuestas
        self._nombre = nombre
        self.recibidas: list[SolicitudLLM] = []

    @property
    def nombre_modelo(self) -> str:
        return self._nombre

    def generar(self, solicitud: SolicitudLLM) -> RespuestaLLM:
        self.recibidas.append(solicitud)
        if callable(self._respuestas):
            texto = self._respuestas(solicitud)
        else:
            texto = self._respuestas.pop(0) if self._respuestas else ""
        return RespuestaLLM(texto, self._nombre, 1.0)


class LLMCaido:
    """Simula un proveedor que falla de inmediato (p. ej. HTTP 503 o sin red)."""

    nombre_modelo = "simulado:caido"

    def __init__(self) -> None:
        self.llamadas = 0

    def generar(self, solicitud: SolicitudLLM) -> RespuestaLLM:
        self.llamadas += 1
        raise ErrorProveedorLLM("HTTP 503 simulado")


class LLMLento:
    """Simula un proveedor que no responde a tiempo."""

    nombre_modelo = "simulado:lento"

    def __init__(self, segundos: float) -> None:
        self._s = segundos
        self.llamadas = 0

    def generar(self, solicitud: SolicitudLLM) -> RespuestaLLM:
        self.llamadas += 1
        time.sleep(self._s)
        return RespuestaLLM('{"abstencion": true, "respuesta": "", "citas": []}', self.nombre_modelo, self._s * 1000)


_PORCENTAJE = re.compile(r"\((\d{1,3})\s?%\)|(\d{1,3})\s?%")
_ARTICULO = re.compile(r"ART[IÍ]CULO\s+\d+[A-Za-z]?\.\s*[^.]*\.\s*")


class LLMHeuristicoLocal:
    """Modelo SIMULADO determinista para la demo: imita al LLM con reglas simples.

    - Extracción: busca porcentajes y expresiones vagas en el artículo.
    - Consulta: responde con la oración de la primera fuente que más palabras comparte con
      la pregunta. NO es inteligencia artificial; sirve para ejecutar el flujo completo sin
      proveedor externo y sin costo.
    """

    nombre_modelo = "simulado:heuristico-local"

    def generar(self, solicitud: SolicitudLLM) -> RespuestaLLM:
        if '"reglas"' in solicitud.instrucciones_sistema:
            return RespuestaLLM(self._extraer(solicitud.mensaje), self.nombre_modelo, 1.0)
        return RespuestaLLM(self._responder(solicitud.mensaje), self.nombre_modelo, 1.0)

    @staticmethod
    def _cuerpo(mensaje: str) -> str:
        lineas = mensaje.strip().splitlines()
        return "\n".join(lineas[1:-1]) if len(lineas) >= 3 else mensaje

    def _extraer(self, mensaje: str) -> str:
        texto = self._cuerpo(mensaje).strip()
        oraciones = [o for o in re.split(r"(?<=\.)\s+", _ARTICULO.sub("", texto, count=1)) if o.strip()]
        reglas = []
        for o in oraciones:
            m = _PORCENTAJE.search(o)
            if m:
                valor = float(m.group(1) or m.group(2))
                reglas.append({"tipo": "umbral_mayoria", "asunto": o[:60], "descripcion": o,
                               "umbral_porcentaje": valor, "ambigua": False, "cita_textual": o})
            elif re.search(r"mayor[ií]a\s+(suficiente|adecuada|razonable)", o, re.I):
                reglas.append({"tipo": "umbral_mayoria", "asunto": o[:60], "descripcion": o,
                               "umbral_porcentaje": None, "ambigua": True, "cita_textual": o})
            elif re.search(r"no podr[aá]n ser elegidos", o, re.I):
                reglas.append({"tipo": "elegibilidad", "asunto": o[:60], "descripcion": o,
                               "umbral_porcentaje": None, "ambigua": False, "cita_textual": o})
            elif re.search(r"antelaci[oó]n", o, re.I):
                reglas.append({"tipo": "convocatoria", "asunto": o[:60], "descripcion": o,
                               "umbral_porcentaje": None, "ambigua": False, "cita_textual": o})
        return json.dumps({"reglas": reglas}, ensure_ascii=False)

    def _responder(self, mensaje: str) -> str:
        fuentes = re.findall(r'fuente_id="([^"]+)" referencia="([^"]+)">\n(.*?)\n</', mensaje, re.S)
        pregunta = mensaje.rsplit("PREGUNTA:", 1)[-1]
        raices = {p[:6] for p in re.findall(r"\w{5,}", pregunta.lower())}
        # La mejor oración de la ley y la mejor del reglamento, por separado.
        mejores: dict[str, tuple[float, str, str]] = {}
        for fid, referencia, texto in fuentes:
            grupo = "ley" if referencia.startswith("Ley") else "reglamento"
            for o in re.split(r"(?<=[.;])\s+", texto):
                if "[contenido omitido" in o or len(o) < 30:
                    continue
                terminos = re.findall(r"\w{5,}", o.lower())
                coincidencias = len(raices & {t[:6] for t in terminos})
                # Densidad: entre oraciones con las mismas coincidencias gana la más específica.
                puntaje = coincidencias / (len(terminos) ** 0.5) if coincidencias else 0
                if puntaje and (grupo not in mejores or puntaje > mejores[grupo][0]):
                    mejores[grupo] = (puntaje, fid, o.strip())
        if not mejores:
            return json.dumps({"abstencion": True, "respuesta": "", "citas": []})
        partes, citas = [], []
        for grupo, etiqueta in (("ley", "Según la ley"), ("reglamento", "Según el reglamento de la copropiedad")):
            if grupo in mejores:
                _, fid, oracion = mejores[grupo]
                partes.append(f"{etiqueta}: {oracion}")
                citas.append({"fuente_id": fid, "texto_citado": oracion})
        return json.dumps(
            {"abstencion": False, "respuesta": " ".join(partes), "citas": citas},
            ensure_ascii=False,
        )
