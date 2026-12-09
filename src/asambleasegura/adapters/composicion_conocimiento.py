"""Configuración por variables de entorno y ensamblaje (composition root) del contexto.

Variables (ninguna credencial se escribe en el repositorio; ver .env.example):
  ASAMBLEA_LLM_PROVEEDOR   gemini | simulado   (por defecto: simulado)
  GEMINI_API_KEY           clave del proveedor (solo si PROVEEDOR=gemini)
  GEMINI_MODEL             modelo (por defecto gemini-2.5-flash)
  ASAMBLEA_LLM_TIMEOUT_S   timeout duro por llamada (por defecto 7)
  ASAMBLEA_LLM_FALLOS_CIRCUITO, ASAMBLEA_LLM_ENFRIAMIENTO_S
  ASAMBLEA_DATABASE_URL    DSN psycopg (sin +psycopg); tiene prioridad sobre DATABASE_URL
  DATABASE_URL             DSN psycopg opcional; se ignora si trae dialecto SQLAlchemy (+psycopg)
"""

from __future__ import annotations

import os
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path

from asambleasegura.application.conocimiento_normativo.consultar_normativa import ConsultarNormativa
from asambleasegura.application.conocimiento_normativo.extraer_reglas import ExtraerReglasDelReglamento
from asambleasegura.application.conocimiento_normativo.indexar_documento import IndexarDocumentoNormativo
from asambleasegura.application.conocimiento_normativo.lenguaje_publicado import ConsultarReglasAplicables
from asambleasegura.application.conocimiento_normativo.privacidad import GuardiaPrivacidad
from asambleasegura.application.conocimiento_normativo.revisar_reglas import RevisarReglaPropia
from asambleasegura.domain.conocimiento_normativo.modelos import DocumentoNormativo, TipoDocumento
from asambleasegura.adapters.rag.embeddings_locales import EmbeddingsHash
from asambleasegura.adapters.llm.resiliencia import LLMConGuardiaPrivacidad, LLMResiliente
from asambleasegura.adapters.rag.repositorios_memoria import ConocimientoEnMemoria, EventosEnMemoria, ReglasEnMemoria


class RelojSistema:
    def ahora(self) -> datetime:
        return datetime.now(timezone.utc)


@dataclass
class Contexto:
    indexar: IndexarDocumentoNormativo
    extraer: ExtraerReglasDelReglamento
    revisar: RevisarReglaPropia
    consultar: ConsultarNormativa
    reglas_aplicables: ConsultarReglasAplicables
    llm: LLMConGuardiaPrivacidad
    eventos: EventosEnMemoria
    reglas: object  # RepositorioReglas (memoria o Postgres)


def _dsn_pgvector() -> str | None:
    """DSN para psycopg. Prefiere ASAMBLEA_DATABASE_URL; ignora dialectos SQLAlchemy."""
    preferido = os.getenv("ASAMBLEA_DATABASE_URL")
    if preferido:
        return preferido
    raw = os.getenv("DATABASE_URL")
    if not raw:
        return None
    if "+psycopg" in raw or "+asyncpg" in raw:
        return None
    return raw


def construir_llm_base():
    proveedor = os.getenv("ASAMBLEA_LLM_PROVEEDOR", "simulado").lower()
    if proveedor == "gemini":
        from asambleasegura.adapters.llm.gemini import GeminiLLM

        return GeminiLLM(
            api_key=os.environ.get("GEMINI_API_KEY", ""),
            modelo=os.getenv("GEMINI_MODEL", "gemini-2.5-flash"),
            timeout_s=float(os.getenv("ASAMBLEA_LLM_TIMEOUT_S", "7")),
        )
    from asambleasegura.adapters.llm.fake_llm import LLMHeuristicoLocal

    return LLMHeuristicoLocal()


def construir_contexto(nombres_personales: list[str] | None = None, llm_base=None) -> Contexto:
    guardia = GuardiaPrivacidad(nombres_personales or [])
    llm = LLMConGuardiaPrivacidad(
        LLMResiliente(
            llm_base or construir_llm_base(),
            timeout_s=float(os.getenv("ASAMBLEA_LLM_TIMEOUT_S", "7")),
            umbral_fallos=int(os.getenv("ASAMBLEA_LLM_FALLOS_CIRCUITO", "2")),
            enfriamiento_s=float(os.getenv("ASAMBLEA_LLM_ENFRIAMIENTO_S", "30")),
        ),
        guardia,
    )
    dsn = _dsn_pgvector()
    if dsn:
        import psycopg

        from asambleasegura.adapters.rag.repositorios_pgvector import PostgresConocimiento, PostgresReglas, aplicar_esquema

        conexion = psycopg.connect(dsn)
        aplicar_esquema(conexion)
        repo, reglas = PostgresConocimiento(conexion), PostgresReglas(conexion)
    else:
        repo, reglas = ConocimientoEnMemoria(), ReglasEnMemoria()
    emb = EmbeddingsHash()
    eventos = EventosEnMemoria()
    return Contexto(
        indexar=IndexarDocumentoNormativo(repo, emb, guardia),
        extraer=ExtraerReglasDelReglamento(llm, reglas, guardia, eventos),
        revisar=RevisarReglaPropia(reglas, RelojSistema(), eventos),
        consultar=ConsultarNormativa(repo, emb, llm, guardia),
        reglas_aplicables=ConsultarReglasAplicables(reglas),
        llm=llm,
        eventos=eventos,
        reglas=reglas,
    )


def cargar_documento(ruta: str | Path, copropiedad_id: str | None = None) -> DocumentoNormativo:
    """Lee un archivo del corpus con cabecera YAML simple (clave: valor)."""
    contenido = Path(ruta).read_text(encoding="utf-8")
    meta: dict[str, str] = {}
    cuerpo = contenido
    if contenido.startswith("---"):
        _, cabecera, cuerpo = contenido.split("---", 2)
        for linea in cabecera.splitlines():
            if ":" in linea and not linea.startswith(" "):
                k, v = linea.split(":", 1)
                meta[k.strip()] = v.strip().strip('"')
    tipo = TipoDocumento(meta.get("tipo", "REGLAMENTO"))
    return DocumentoNormativo(
        id=Path(ruta).stem,
        tipo=tipo,
        titulo=meta.get("documento", Path(ruta).stem).split(" (")[0],
        version=meta.get("version", "sin-version"),
        texto=cuerpo.strip(),
        fuente=meta.get("fuente", str(ruta)),
        fecha_consulta=meta.get("fecha_consulta", ""),
        copropiedad_id=copropiedad_id if tipo is TipoDocumento.REGLAMENTO else None,
    )
