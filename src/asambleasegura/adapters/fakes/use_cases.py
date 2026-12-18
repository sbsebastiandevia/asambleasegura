"""Casos de uso en memoria (composition root temporal)."""

from __future__ import annotations

import re
from datetime import datetime, timezone
from decimal import Decimal
from uuid import UUID, uuid4

from ...application.dto import (
    AsambleaCreada,
    CargarReglamentoCmd,
    CitaDTO,
    ConfirmarReglaCmd,
    ConsultaCmd,
    CopropiedadCreada,
    CrearAsambleaCmd,
    CrearCopropiedadCmd,
    EjecutarAuditoriaCmd,
    EstadoRegla,
    HallazgoDTO,
    InformeAuditoria,
    ModalidadAsamblea,
    NivelRiesgo,
    ReglaExtraida,
    ReglamentoCargado,
    RespuestaConsulta,
    Veredicto,
    VeredictoDecisionDTO,
    VersionesNorma,
)
from ...application.exceptions import Conflicto, NoEncontrado, ReglaDeDominioViolada
from . import motor
from .llm import FakeLLM
from .store import AsambleaStored, CopropiedadStored, InMemoryStore, UnidadStored

_TOL = Decimal("0.01")


class FakeRegistrarCopropiedad:
    def __init__(self, store: InMemoryStore) -> None:
        self._store = store

    def ejecutar(self, cmd: CrearCopropiedadCmd) -> CopropiedadCreada:
        suma = sum((u.coeficiente for u in cmd.unidades), Decimal("0"))
        if abs(suma - Decimal("100")) > _TOL:
            raise ReglaDeDominioViolada(
                f"Los coeficientes deben sumar 100 % (± {_TOL}); suman {suma}."
            )
        cid = uuid4()
        creada = CopropiedadCreada(
            id=cid,
            nombre=cmd.nombre,
            total_unidades=len(cmd.unidades),
            suma_coeficientes=suma,
        )
        unidades = [
            UnidadStored(
                id=uuid4(),
                identificador=u.identificador,
                coeficiente=u.coeficiente,
                en_mora=u.en_mora,
            )
            for u in cmd.unidades
        ]
        self._store.copropiedades[cid] = CopropiedadStored(creada=creada, unidades=unidades)
        return creada


class FakeCargarReglamento:
    def __init__(self, store: InMemoryStore, llm: FakeLLM) -> None:
        self._store = store
        self._llm = llm

    def ejecutar(self, cmd: CargarReglamentoCmd) -> ReglamentoCargado:
        if cmd.copropiedad_id not in self._store.copropiedades:
            raise NoEncontrado(f"copropiedad {cmd.copropiedad_id} no existe")
        rid = uuid4()
        version = 1 + sum(
            1
            for r in self._store.reglamentos.values()
            if r["copropiedad_id"] == cmd.copropiedad_id
        )
        self._store.reglamentos[rid] = {
            "id": rid,
            "copropiedad_id": cmd.copropiedad_id,
            "version": version,
            "contenido": cmd.contenido,
        }
        self._extraer_reglas(cmd.copropiedad_id, rid, cmd.contenido)
        return ReglamentoCargado(
            reglamento_id=rid,
            copropiedad_id=cmd.copropiedad_id,
            version=version,
            extraccion_en_curso=False,
        )

    def _extraer_reglas(self, copropiedad_id: UUID, reglamento_id: UUID, texto: str) -> None:
        reglas: list[ReglaExtraida] = []
        m = re.search(
            r"art[ií]culo\s+(\d+).*?(\d{2,3})\s*%",
            texto,
            flags=re.IGNORECASE | re.DOTALL,
        )
        if m:
            art, pct = m.group(1), Decimal(m.group(2))
            reglas.append(
                ReglaExtraida(
                    id=uuid4(),
                    reglamento_id=reglamento_id,
                    descripcion=f"umbral del presupuesto = {pct} %",
                    cita=f"Reglamento, art. {art}",
                    estado=EstadoRegla.pendiente,
                    umbral=pct,
                )
            )
        if re.search(r"mayor[ií]a suficiente", texto, flags=re.IGNORECASE):
            reglas.append(
                ReglaExtraida(
                    id=uuid4(),
                    reglamento_id=reglamento_id,
                    descripcion="ambigua: mayoría suficiente sin porcentaje",
                    cita="Reglamento (ambigua)",
                    estado=EstadoRegla.pendiente,
                    umbral=None,
                )
            )
        if not reglas:
            reglas.append(
                ReglaExtraida(
                    id=uuid4(),
                    reglamento_id=reglamento_id,
                    descripcion="regla genérica extraída (fake)",
                    cita="Reglamento, art. 1",
                    estado=EstadoRegla.pendiente,
                    umbral=None,
                )
            )
        ids: list[UUID] = []
        for r in reglas:
            self._store.reglas[r.id] = r
            ids.append(r.id)
        self._store.reglas_por_copropiedad.setdefault(copropiedad_id, []).extend(ids)


class FakeListarReglas:
    def __init__(self, store: InMemoryStore) -> None:
        self._store = store

    def ejecutar(self, copropiedad_id: UUID) -> list[ReglaExtraida]:
        if copropiedad_id not in self._store.copropiedades:
            raise NoEncontrado(f"copropiedad {copropiedad_id} no existe")
        return self._store.reglas_de(copropiedad_id)


class FakeConfirmarRegla:
    def __init__(self, store: InMemoryStore) -> None:
        self._store = store

    def ejecutar(self, cmd: ConfirmarReglaCmd) -> ReglaExtraida:
        regla = self._store.reglas.get(cmd.regla_id)
        if regla is None:
            raise NoEncontrado(f"regla {cmd.regla_id} no existe")
        if regla.estado != EstadoRegla.pendiente:
            raise Conflicto("regla ya resuelta")
        nueva = ReglaExtraida(
            id=regla.id,
            reglamento_id=regla.reglamento_id,
            descripcion=regla.descripcion,
            cita=regla.cita,
            estado=EstadoRegla.confirmada if cmd.confirmada else EstadoRegla.rechazada,
            umbral=regla.umbral,
        )
        self._store.reglas[regla.id] = nueva
        return nueva


class FakeCrearAsamblea:
    def __init__(self, store: InMemoryStore) -> None:
        self._store = store

    def ejecutar(self, cmd: CrearAsambleaCmd) -> AsambleaCreada:
        if cmd.copropiedad_id not in self._store.copropiedades:
            raise NoEncontrado(f"copropiedad {cmd.copropiedad_id} no existe")
        aid = uuid4()
        creada = AsambleaCreada(
            id=aid,
            copropiedad_id=cmd.copropiedad_id,
            tipo=cmd.tipo,
            modalidad=cmd.modalidad,
            total_votaciones=len(cmd.votaciones),
        )
        # Coeficientes asistentes: suma de unidades referenciadas si existen; si no, 0.
        cop = self._store.copropiedades[cmd.copropiedad_id]
        mapa = {u.id: u.coeficiente for u in cop.unidades}
        coef = sum((mapa.get(a.unidad_id, Decimal("0")) for a in cmd.asistentes), Decimal("0"))
        votaciones = [
            {
                "id": uuid4(),
                "decision": v.decision,
                "coeficientes_a_favor": v.coeficientes_a_favor,
                "coeficientes_en_contra": v.coeficientes_en_contra,
                "requiere_mayoria_calificada": v.requiere_mayoria_calificada,
            }
            for v in cmd.votaciones
        ]
        self._store.asambleas[aid] = AsambleaStored(
            creada=creada,
            tipo=cmd.tipo,
            modalidad=cmd.modalidad,
            fecha=cmd.fecha,
            fecha_envio_convocatoria=cmd.convocatoria.fecha_envio,
            orden_del_dia=cmd.convocatoria.orden_del_dia,
            segunda_convocatoria=cmd.convocatoria.segunda_convocatoria,
            coeficientes_asistentes=coef,
            num_asistentes=len(cmd.asistentes) or 2,
            votaciones=votaciones,
            acta={
                "fecha_publicacion": cmd.acta.fecha_publicacion if cmd.acta else None,
                "contenido": cmd.acta.contenido if cmd.acta else None,
                "firmas": cmd.acta.firmas if cmd.acta else None,
            }
            if cmd.acta
            else None,
        )
        return creada


class FakeEjecutarAuditoria:
    def __init__(self, store: InMemoryStore) -> None:
        self._store = store

    def ejecutar(self, cmd: EjecutarAuditoriaCmd) -> InformeAuditoria:
        asamblea = self._store.asambleas.get(cmd.asamblea_id)
        if asamblea is None:
            raise NoEncontrado(f"asamblea {cmd.asamblea_id} no existe")

        # Chequeo y reserva atómicos (RH-S7): antes se recorría store.auditorias sin
        # candado mientras otros hilos insertaban (RuntimeError) y dos peticiones
        # simultáneas podían emitir dos auditorías de la misma asamblea.
        with self._store.lock:
            if cmd.asamblea_id in self._store.auditoria_por_asamblea:
                raise Conflicto("auditoría ya emitida para esta asamblea")
            self._store.auditoria_por_asamblea[cmd.asamblea_id] = None
        try:
            informe = self._construir_informe(asamblea, cmd)
        except BaseException:
            with self._store.lock:
                self._store.auditoria_por_asamblea.pop(cmd.asamblea_id, None)
            raise
        with self._store.lock:
            self._store.auditorias[informe.id] = informe
            self._store.auditoria_por_asamblea[cmd.asamblea_id] = informe.id
        return informe

    def _construir_informe(
        self, asamblea: AsambleaStored, cmd: EjecutarAuditoriaCmd
    ) -> InformeAuditoria:
        hallazgos: list[HallazgoDTO] = []
        hallazgos.extend(
            motor.auditar_convocatoria(
                tipo=asamblea.tipo.value,
                fecha_reunion=asamblea.fecha.date(),
                fecha_envio=asamblea.fecha_envio_convocatoria,
                orden_del_dia=asamblea.orden_del_dia,
                incluye_morosos=asamblea.incluye_relacion_morosos,
                constancia_segunda=asamblea.constancia_segunda,
            )
        )

        q = motor.verificar_quorum(
            coeficientes_asistentes=asamblea.coeficientes_asistentes,
            segunda_convocatoria=asamblea.segunda_convocatoria,
            num_asistentes=asamblea.num_asistentes,
            fecha_primera=asamblea.fecha.date(),
        )
        hallazgos.append(
            HallazgoDTO(
                id=uuid4(),
                veredicto=Veredicto.valida if q.valido else Veredicto.nula,
                descripcion=f"quórum {q.descripcion}",
                cita=q.cita,
            )
        )

        veredictos: list[VeredictoDecisionDTO] = []
        no_presencial = asamblea.modalidad == ModalidadAsamblea.no_presencial
        for v in asamblea.votaciones:
            m = motor.verificar_mayoria(
                coeficientes_a_favor=v["coeficientes_a_favor"],
                coeficientes_representados=asamblea.coeficientes_asistentes
                or Decimal("100"),
                calificada=v["requiere_mayoria_calificada"],
                no_presencial=no_presencial,
            )
            if not q.valido:
                verd = Veredicto.nula
                cita = motor.CITA_ART_45
                desc = "nula por falta de quórum"
            elif m.invalida:
                verd = Veredicto.nula
                cita = m.cita
                desc = m.descripcion
            elif m.aprobada:
                verd = Veredicto.valida
                cita = m.cita
                desc = m.descripcion
            else:
                verd = Veredicto.impugnable
                cita = m.cita
                desc = m.descripcion
            h = HallazgoDTO(
                id=uuid4(),
                veredicto=verd,
                descripcion=desc,
                cita=cita,
                votacion_id=v["id"],
            )
            hallazgos.append(h)
            veredictos.append(
                VeredictoDecisionDTO(
                    votacion_id=v["id"],
                    decision=v["decision"],
                    veredicto=verd,
                    hallazgos=(h,),
                )
            )

        if asamblea.acta:
            contenido = (asamblea.acta.get("contenido") or "").lower()
            con_votos = "voto" in contenido or "votación" in contenido or "votacion" in contenido
            dias = None
            if asamblea.acta.get("fecha_publicacion"):
                dias = motor.dias_habiles_entre(
                    asamblea.fecha.date(), asamblea.acta["fecha_publicacion"]
                )
            hallazgos.extend(
                motor.verificar_acta(
                    completa=bool(asamblea.acta.get("firmas")),
                    con_votos=con_votos or bool(asamblea.acta.get("firmas")),
                    dias_habiles_publicacion=dias,
                )
            )

        if no_presencial and not (asamblea.acta and asamblea.acta.get("contenido")):
            hallazgos.append(
                HallazgoDTO(
                    id=uuid4(),
                    veredicto=Veredicto.impugnable,
                    descripcion="incumple: reunión no presencial sin prueba inequívoca",
                    cita=motor.CITA_ART_42,
                )
            )

        riesgo = motor.estimar_riesgo(hallazgos)
        informe = InformeAuditoria(
            id=uuid4(),
            asamblea_id=cmd.asamblea_id,
            fecha=datetime.now(timezone.utc),
            riesgo=riesgo,
            emitida=True,
            versiones=VersionesNorma(
                version_ley="Ley 675 de 2001 (consulta 2026-11-30)",
                version_reglamento="2025-01",
                version_reglas="fake-0.1",
            ),
            veredictos_por_decision=tuple(veredictos),
            hallazgos_generales=tuple(
                h for h in hallazgos if h.votacion_id is None
            ),
            fecha_limite_impugnacion=motor.fecha_limite_impugnacion(
                asamblea.fecha.date()
            ),
        )
        return informe


class FakeObtenerInforme:
    def __init__(self, store: InMemoryStore) -> None:
        self._store = store

    def ejecutar(self, auditoria_id: UUID) -> InformeAuditoria:
        informe = self._store.auditorias.get(auditoria_id)
        if informe is None:
            raise NoEncontrado(f"auditoría {auditoria_id} no existe")
        return informe


class FakeResponderConsulta:
    def __init__(self, store: InMemoryStore, llm: FakeLLM) -> None:
        self._store = store
        self._llm = llm

    def ejecutar(self, cmd: ConsultaCmd) -> RespuestaConsulta:
        try:
            texto, citas, abstuvo = self._llm.completar(cmd.pregunta)
            return RespuestaConsulta(
                respuesta=texto,
                citas=citas,
                se_abstuvo=abstuvo,
                degradada=False,
            )
        except RuntimeError:
            return RespuestaConsulta(
                respuesta=(
                    "Servicio de modelo de lenguaje no disponible. "
                    "Los endpoints deterministas siguen operativos."
                ),
                citas=(
                    CitaDTO(
                        fuente="sistema",
                        referencia="NFR-06",
                        fragmento="respuesta degradada",
                    ),
                ),
                se_abstuvo=True,
                degradada=True,
            )


class FakeCopropiedadDeAsamblea:
    """V2/IDOR: resuelve el dueño con el mismo almacén que usan los casos de uso."""

    def __init__(self, store: InMemoryStore) -> None:
        self._store = store

    def ejecutar(self, asamblea_id: UUID) -> UUID | None:
        asamblea = self._store.asambleas.get(asamblea_id)
        return asamblea.creada.copropiedad_id if asamblea else None


def build_fake_use_cases(
    store: InMemoryStore | None = None,
    llm: FakeLLM | None = None,
) -> dict:
    store = store or InMemoryStore()
    llm = llm or FakeLLM(caido=store.llm_caido)
    return {
        "store": store,
        "llm": llm,
        "registrar_copropiedad": FakeRegistrarCopropiedad(store),
        "cargar_reglamento": FakeCargarReglamento(store, llm),
        "listar_reglas": FakeListarReglas(store),
        "confirmar_regla": FakeConfirmarRegla(store),
        "crear_asamblea": FakeCrearAsamblea(store),
        "ejecutar_auditoria": FakeEjecutarAuditoria(store),
        "obtener_informe": FakeObtenerInforme(store),
        "responder_consulta": FakeResponderConsulta(store, llm),
        "copropiedad_de_asamblea": FakeCopropiedadDeAsamblea(store),
    }
