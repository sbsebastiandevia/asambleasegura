"""Adaptadores delgados: puertos de la API (RF-02/RF-09) → contexto de conocimiento.

No monta el router de referencia; traduce UUID/DTO de la API a los tipos del
módulo de conocimiento normativo y viceversa.
"""

from __future__ import annotations

import re
from decimal import Decimal
from pathlib import Path
from uuid import UUID, uuid5, NAMESPACE_URL

from ...application.dto import (
    CargarReglamentoCmd,
    CitaDTO,
    ConfirmarReglaCmd,
    ConsultaCmd,
    EstadoRegla,
    ReglaExtraida,
    ReglamentoCargado,
    RespuestaConsulta,
)
from ...application.exceptions import Conflicto, NoEncontrado, ReglaDeDominioViolada
from ...domain.conocimiento_normativo.errores import (
    ReglaInvalida,
    TransicionInvalida,
    VersionDocumentoModificada,
)
from ...domain.conocimiento_normativo.modelos import (
    DocumentoNormativo,
    EstadoRegla as EstadoReglaDom,
    TipoDocumento,
)
from ...application.conocimiento_normativo.revisar_reglas import ReglaNoEncontrada
from ..composicion_conocimiento import Contexto, construir_contexto, cargar_documento

_NS = NAMESPACE_URL
_VERSION_COUNTER: dict[str, int] = {}


def _uuid_de(clave: str) -> UUID:
    return uuid5(_NS, f"asambleasegura:{clave}")


def _estado_api(estado: EstadoReglaDom) -> EstadoRegla:
    if estado is EstadoReglaDom.CONFIRMADA:
        return EstadoRegla.confirmada
    if estado is EstadoReglaDom.RECHAZADA:
        return EstadoRegla.rechazada
    return EstadoRegla.pendiente


def _cita_texto(regla) -> str:
    return regla.cita.referencia


def _a_regla_extraida(regla, reglamento_id: UUID) -> ReglaExtraida:
    umbral = None if regla.umbral_porcentaje is None else Decimal(str(regla.umbral_porcentaje))
    return ReglaExtraida(
        id=_uuid_de(f"regla:{regla.id}"),
        reglamento_id=reglamento_id,
        descripcion=regla.descripcion,
        cita=_cita_texto(regla),
        estado=_estado_api(regla.estado),
        umbral=umbral,
    )


class IdentityMap:
    """Mantiene UUID API ↔ ids string del conocimiento."""

    def __init__(self) -> None:
        self.regla_uuid_a_str: dict[UUID, str] = {}
        self.reglamento_por_copropiedad: dict[str, UUID] = {}

    def registrar_regla(self, regla_id: str) -> UUID:
        uid = _uuid_de(f"regla:{regla_id}")
        self.regla_uuid_a_str[uid] = regla_id
        return uid

    def resolver_regla(self, uid: UUID) -> str | None:
        return self.regla_uuid_a_str.get(uid)


class BridgeCargarReglamento:
    def __init__(self, ctx: Contexto, identities: IdentityMap) -> None:
        self._ctx = ctx
        self._ids = identities

    def ejecutar(self, cmd: CargarReglamentoCmd) -> ReglamentoCargado:
        cop_id = str(cmd.copropiedad_id)
        stem = Path(cmd.nombre_archivo).stem if cmd.nombre_archivo else "reglamento"
        stem = re.sub(r"[^\w\-]+", "-", stem).strip("-") or "reglamento"
        version_n = _VERSION_COUNTER.get(cop_id, 0) + 1
        _VERSION_COUNTER[cop_id] = version_n
        version = str(version_n)
        doc = DocumentoNormativo(
            id=stem,
            tipo=TipoDocumento.REGLAMENTO,
            titulo="Reglamento",
            version=version,
            texto=cmd.contenido,
            fuente=cmd.nombre_archivo or "api",
            fecha_consulta="",
            copropiedad_id=cop_id,
        )
        try:
            self._ctx.indexar.ejecutar(doc)
        except VersionDocumentoModificada as exc:
            raise Conflicto(str(exc)) from exc
        except ValueError as exc:
            raise ReglaDeDominioViolada(str(exc)) from exc
        resultado = self._ctx.extraer.ejecutar(doc)
        rid = _uuid_de(f"reglamento:{doc.clave}:{doc.version}")
        self._ids.reglamento_por_copropiedad[cop_id] = rid
        for regla in resultado.reglas:
            self._ids.registrar_regla(regla.id)
        return ReglamentoCargado(
            reglamento_id=rid,
            copropiedad_id=cmd.copropiedad_id,
            version=version_n,
            extraccion_en_curso=bool(resultado.degradada),
        )


class BridgeListarReglas:
    def __init__(self, ctx: Contexto, identities: IdentityMap) -> None:
        self._ctx = ctx
        self._ids = identities

    def ejecutar(self, copropiedad_id: UUID) -> list[ReglaExtraida]:
        cop = str(copropiedad_id)
        reglas = self._ctx.reglas.listar(cop)
        rid = self._ids.reglamento_por_copropiedad.get(cop, _uuid_de(f"reglamento:{cop}"))
        out: list[ReglaExtraida] = []
        for regla in reglas:
            self._ids.registrar_regla(regla.id)
            out.append(_a_regla_extraida(regla, rid))
        return out


class BridgeConfirmarRegla:
    def __init__(self, ctx: Contexto, identities: IdentityMap) -> None:
        self._ctx = ctx
        self._ids = identities

    def ejecutar(self, cmd: ConfirmarReglaCmd) -> ReglaExtraida:
        regla_id = self._ids.resolver_regla(cmd.regla_id)
        if regla_id is None:
            # Reintento: buscar por UUID5 de todas las reglas conocidas en memoria
            for candidata in self._buscar_todas():
                if _uuid_de(f"regla:{candidata.id}") == cmd.regla_id:
                    regla_id = candidata.id
                    self._ids.registrar_regla(regla_id)
                    break
        if regla_id is None:
            raise NoEncontrado(f"regla {cmd.regla_id} no existe")
        revisor = (cmd.revisor or "api").strip() or "api"
        try:
            if cmd.confirmada:
                regla = self._ctx.revisar.confirmar(regla_id, revisor=revisor)
            else:
                regla = self._ctx.revisar.rechazar(
                    regla_id, revisor=revisor, comentario="rechazada vía API"
                )
        except ReglaNoEncontrada as exc:
            raise NoEncontrado(f"regla {cmd.regla_id} no existe") from exc
        except TransicionInvalida as exc:
            raise Conflicto(str(exc)) from exc
        except ReglaInvalida as exc:
            raise ReglaDeDominioViolada(str(exc)) from exc
        rid = self._ids.reglamento_por_copropiedad.get(
            regla.copropiedad_id, _uuid_de(f"reglamento:{regla.copropiedad_id}")
        )
        self._ids.registrar_regla(regla.id)
        return _a_regla_extraida(regla, rid)

    def _buscar_todas(self):
        # Sin índice global: listar por copropiedades ya vistas
        vistas: list = []
        for cop in self._ids.reglamento_por_copropiedad:
            vistas.extend(self._ctx.reglas.listar(cop))
        return vistas


class BridgeResponderConsulta:
    def __init__(self, ctx: Contexto) -> None:
        self._ctx = ctx

    def ejecutar(self, cmd: ConsultaCmd) -> RespuestaConsulta:
        cop = str(cmd.copropiedad_id) if cmd.copropiedad_id else None
        resp = self._ctx.consultar.ejecutar(cmd.pregunta, cop)
        citas = tuple(
            CitaDTO(
                fuente=c.referencia.split(",")[0].strip() if "," in c.referencia else c.referencia,
                referencia=(
                    c.referencia.split(",", 1)[1].strip() if "," in c.referencia else c.articulo
                ),
                fragmento=c.texto,
            )
            for c in resp.citas
        )
        texto = resp.texto
        if resp.abstencion and not texto:
            texto = "No hay fundamento suficiente en los documentos cargados."
        return RespuestaConsulta(
            respuesta=texto,
            citas=citas,
            se_abstuvo=resp.abstencion,
            degradada=resp.degradada,
        )


class ConocimientoBridge:
    """Composition root parcial para RF-02/RF-09."""

    def __init__(self, ctx: Contexto | None = None) -> None:
        self.ctx = ctx or construir_contexto()
        self.identities = IdentityMap()
        self._rebind()
        self._ley_indexada = False
        self._llm_caido = False

    def _rebind(self) -> None:
        self.cargar = BridgeCargarReglamento(self.ctx, self.identities)
        self.listar = BridgeListarReglas(self.ctx, self.identities)
        self.confirmar = BridgeConfirmarRegla(self.ctx, self.identities)
        self.consultar = BridgeResponderConsulta(self.ctx)

    def copropiedad_de_regla(self, regla_uuid: UUID) -> str | None:
        """V2/IDOR: copropiedad dueña de la regla, o None si no se conoce."""
        regla_id = self.identities.resolver_regla(regla_uuid)
        if regla_id is None:
            # Mismo respaldo que BridgeConfirmarRegla: buscar entre las reglas conocidas.
            for candidata in self.confirmar._buscar_todas():
                if _uuid_de(f"regla:{candidata.id}") == regla_uuid:
                    regla_id = candidata.id
                    self.identities.registrar_regla(regla_id)
                    break
        if regla_id is None:
            return None
        regla = self.ctx.reglas.obtener(regla_id)
        return regla.copropiedad_id if regla else None

    def asegurar_ley_corpus(self, ruta: Path | None = None) -> None:
        """Indexa el extracto de la Ley 675 una sola vez (consultas RF-09)."""
        if self._ley_indexada:
            return
        root = Path(__file__).resolve().parents[4]
        path = ruta or root / "corpus" / "ley_675_2001_extracto.md"
        if not path.is_file():
            return
        self.ctx.indexar.ejecutar(cargar_documento(path))
        self._ley_indexada = True

    def set_llm_caos(self, caido: bool) -> None:
        """Fuerza degradación NFR-06 reconstruyendo el LLM y reusando repos."""
        import os

        from asambleasegura.adapters.composicion_conocimiento import RelojSistema
        from asambleasegura.adapters.llm.fake_llm import LLMCaido, LLMHeuristicoLocal
        from asambleasegura.adapters.llm.resiliencia import LLMConGuardiaPrivacidad, LLMResiliente
        from asambleasegura.application.conocimiento_normativo.consultar_normativa import (
            ConsultarNormativa,
        )
        from asambleasegura.application.conocimiento_normativo.extraer_reglas import (
            ExtraerReglasDelReglamento,
        )
        from asambleasegura.application.conocimiento_normativo.indexar_documento import (
            IndexarDocumentoNormativo,
        )
        from asambleasegura.application.conocimiento_normativo.lenguaje_publicado import (
            ConsultarReglasAplicables,
        )
        from asambleasegura.application.conocimiento_normativo.privacidad import GuardiaPrivacidad
        from asambleasegura.application.conocimiento_normativo.revisar_reglas import RevisarReglaPropia

        self._llm_caido = caido
        base = LLMCaido() if caido else LLMHeuristicoLocal()
        guardia = GuardiaPrivacidad([])
        llm = LLMConGuardiaPrivacidad(
            LLMResiliente(
                base,
                timeout_s=float(os.getenv("ASAMBLEA_LLM_TIMEOUT_S", "7")),
                umbral_fallos=int(os.getenv("ASAMBLEA_LLM_FALLOS_CIRCUITO", "2")),
                enfriamiento_s=float(os.getenv("ASAMBLEA_LLM_ENFRIAMIENTO_S", "30")),
            ),
            guardia,
        )
        repo = self.ctx.indexar._repo  # type: ignore[attr-defined]
        emb = self.ctx.indexar._emb  # type: ignore[attr-defined]
        reglas = self.ctx.reglas
        eventos = self.ctx.eventos
        self.ctx = Contexto(
            indexar=IndexarDocumentoNormativo(repo, emb, guardia),
            extraer=ExtraerReglasDelReglamento(llm, reglas, guardia, eventos),
            revisar=RevisarReglaPropia(reglas, RelojSistema(), eventos),
            consultar=ConsultarNormativa(repo, emb, llm, guardia),
            reglas_aplicables=ConsultarReglasAplicables(reglas),
            llm=llm,
            eventos=eventos,
            reglas=reglas,
        )
        self._rebind()


_BRIDGE: ConocimientoBridge | None = None


def get_conocimiento_bridge() -> ConocimientoBridge:
    global _BRIDGE
    if _BRIDGE is None:
        _BRIDGE = ConocimientoBridge()
    return _BRIDGE


def reset_conocimiento_bridge(bridge: ConocimientoBridge | None = None) -> ConocimientoBridge:
    """Sustituye el singleton (pruebas)."""
    global _BRIDGE, _VERSION_COUNTER
    _VERSION_COUNTER = {}
    _BRIDGE = bridge if bridge is not None else ConocimientoBridge()
    return _BRIDGE
