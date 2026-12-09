"""Adaptador Gemini con transporte SIMULADO (no se llama a la API real).

La prueba real está al final y solo corre con ASAMBLEA_PRUEBAS_REALES=1 y GEMINI_API_KEY.
"""

from __future__ import annotations

import os

import pytest

from asambleasegura.ports.conocimiento_normativo import ErrorProveedorLLM, SolicitudLLM, TiempoAgotadoLLM
from asambleasegura.adapters.llm.gemini import GeminiLLM


@pytest.mark.simulado
def test_construye_la_solicitud_y_lee_el_texto():
    capturado = {}

    def transporte(url, cabeceras, cuerpo, timeout):
        capturado.update(url=url, cabeceras=cabeceras, cuerpo=cuerpo, timeout=timeout)
        return {"candidates": [{"content": {"parts": [{"text": '{"ok": true}'}]}}]}

    llm = GeminiLLM("clave-de-prueba", modelo="gemini-x", timeout_s=3, transporte=transporte)
    r = llm.generar(SolicitudLLM("sistema", "hola"))
    assert r.texto == '{"ok": true}' and r.modelo == "gemini:gemini-x"
    assert capturado["url"].endswith("/gemini-x:generateContent")
    assert capturado["cabeceras"]["x-goog-api-key"] == "clave-de-prueba"
    assert "clave-de-prueba" not in capturado["url"]  # la clave no viaja en la URL
    assert capturado["cuerpo"]["generationConfig"]["responseMimeType"] == "application/json"
    assert capturado["timeout"] == 3


@pytest.mark.simulado
@pytest.mark.parametrize("datos", [{}, {"candidates": []}, {"promptFeedback": {"blockReason": "SAFETY"}}])
def test_respuesta_sin_texto_es_error_del_proveedor(datos):
    llm = GeminiLLM("k", transporte=lambda *a: datos)
    with pytest.raises(ErrorProveedorLLM):
        llm.generar(SolicitudLLM("s", "m"))


@pytest.mark.simulado
def test_errores_de_transporte_se_propagan_tipados():
    def lento(*a):
        raise TiempoAgotadoLLM("x")
    with pytest.raises(TiempoAgotadoLLM):
        GeminiLLM("k", transporte=lento).generar(SolicitudLLM("s", "m"))


@pytest.mark.simulado
def test_exige_api_key():
    with pytest.raises(ValueError):
        GeminiLLM("")


@pytest.mark.gemini
@pytest.mark.skipif(
    not (os.getenv("ASAMBLEA_PRUEBAS_REALES") == "1" and os.getenv("GEMINI_API_KEY")),
    reason="Prueba REAL contra Gemini: requiere ASAMBLEA_PRUEBAS_REALES=1 y GEMINI_API_KEY",
)
def test_real_gemini_responde_json():
    llm = GeminiLLM(os.environ["GEMINI_API_KEY"], modelo=os.getenv("GEMINI_MODEL", "gemini-2.5-flash"))
    r = llm.generar(SolicitudLLM('Responde solo {"ok": true}', "prueba"))
    assert "ok" in r.texto
