"""V6 · Exposición de secretos (STRIDE: Information Disclosure / OWASP A02:2021,
A05:2021 Security Misconfiguration)."""

from __future__ import annotations

import logging
import re
import subprocess
from pathlib import Path

from fastapi.testclient import TestClient

RAIZ = Path(__file__).resolve().parents[2]
PATRONES_SECRETO = [
    re.compile(r"AIza[0-9A-Za-z_\-]{35}"),  # clave de Google/Gemini
    re.compile(r"sk-[A-Za-z0-9]{20,}"),  # claves estilo OpenAI/Anthropic
    re.compile(r"ghp_[A-Za-z0-9]{36}"),  # token de GitHub
    re.compile(r"-----BEGIN (RSA |EC )?PRIVATE KEY-----"),
]


def _archivos_versionados() -> list[Path]:
    salida = subprocess.run(
        ["git", "ls-files"], cwd=RAIZ, capture_output=True, text=True, check=True
    ).stdout
    return [RAIZ / linea for linea in salida.splitlines() if linea]


def test_no_hay_claves_reales_en_archivos_versionados() -> None:
    """V6: ningún archivo del repositorio contiene una clave con formato real."""
    hallazgos = []
    for archivo in _archivos_versionados():
        if not archivo.is_file() or archivo.suffix in {".png", ".jpg", ".pdf", ".lock"}:
            continue
        texto = archivo.read_text(encoding="utf-8", errors="ignore")
        hallazgos += [f"{archivo.name}:{p.pattern}" for p in PATRONES_SECRETO if p.search(texto)]
    assert hallazgos == []


def test_env_ignorado_y_env_example_sin_valores_de_clave() -> None:
    """V6: .env no se versiona y .env.example deja vacías las claves del LLM."""
    assert ".env" in (RAIZ / ".gitignore").read_text(encoding="utf-8").splitlines()
    assert ".env" not in [p.name for p in _archivos_versionados()]
    for linea in (RAIZ / ".env.example").read_text(encoding="utf-8").splitlines():
        if re.match(r"^(GEMINI_API_KEY|LLM_API_KEY)=", linea):
            assert linea.split("=", 1)[1].strip() == "", linea


def test_logs_de_peticion_no_incluyen_cabeceras_ni_claves(client: TestClient, caplog) -> None:
    """V6: el middleware de correlación no escribe Authorization ni la clave del LLM en los logs."""
    secreto = "AIza" + "S" * 35
    with caplog.at_level(logging.DEBUG):
        client.get("/health", headers={"Authorization": f"Bearer {secreto}", "x-goog-api-key": secreto})
    assert secreto not in caplog.text


def test_errores_no_exponen_trazas_internas(client: TestClient) -> None:
    """V6: un recurso inexistente devuelve un error neutro, sin rutas de archivos ni trazas."""
    r = client.get(
        "/auditorias/00000000-0000-0000-0000-000000000000",
        headers={"X-Copropiedad-Id": "00000000-0000-0000-0000-000000000001"},
    )
    assert r.status_code == 404
    assert "Traceback" not in r.text and "site-packages" not in r.text
