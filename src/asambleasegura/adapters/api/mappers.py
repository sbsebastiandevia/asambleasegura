"""Conversión entre esquemas Pydantic (borde HTTP) y DTOs de aplicación.

Los routers no arman DTOs ni respuestas a mano: delegan en estas funciones. Así
el mapeo vive en un solo lugar y los routers quedan como orquestadores finos.
"""

from __future__ import annotations

from uuid import UUID

from ...application import dto
from . import schemas


# --------------------------------------------------------------------------- #
# Entrada: Pydantic *In → comando (DTO)
# --------------------------------------------------------------------------- #
def a_crear_copropiedad(body: schemas.CopropiedadIn) -> dto.CrearCopropiedadCmd:
    return dto.CrearCopropiedadCmd(
        nombre=body.nombre,
        unidades=tuple(
            dto.UnidadCmd(
                identificador=u.identificador,
                coeficiente=u.coeficiente,
                en_mora=u.en_mora,
                propietario_ref=u.propietario_ref,
            )
            for u in body.unidades
        ),
        propietarios=tuple(
            dto.PropietarioCmd(
                nombre=p.nombre,
                direccion_notificacion=p.direccion_notificacion,
                ref=p.ref,
            )
            for p in body.propietarios
        ),
    )


def a_cargar_reglamento(
    copropiedad_id: UUID, body: schemas.ReglamentoIn
) -> dto.CargarReglamentoCmd:
    return dto.CargarReglamentoCmd(
        copropiedad_id=copropiedad_id,
        contenido=body.contenido,
        nombre_archivo=body.nombre_archivo,
    )


def a_confirmar_regla(
    regla_id: UUID, body: schemas.ConfirmarReglaIn
) -> dto.ConfirmarReglaCmd:
    return dto.ConfirmarReglaCmd(
        regla_id=regla_id, confirmada=body.confirmada, revisor=body.revisor
    )


def a_crear_asamblea(body: schemas.AsambleaIn) -> dto.CrearAsambleaCmd:
    return dto.CrearAsambleaCmd(
        copropiedad_id=body.copropiedad_id,
        tipo=dto.TipoAsamblea(body.tipo.value),
        modalidad=dto.ModalidadAsamblea(body.modalidad.value),
        fecha=body.fecha,
        convocatoria=dto.ConvocatoriaCmd(
            fecha_envio=body.convocatoria.fecha_envio,
            orden_del_dia=body.convocatoria.orden_del_dia,
            segunda_convocatoria=body.convocatoria.segunda_convocatoria,
        ),
        asistentes=tuple(
            dto.AsistenteCmd(unidad_id=a.unidad_id, por_poder=a.por_poder)
            for a in body.asistentes
        ),
        votaciones=tuple(
            dto.VotacionCmd(
                decision=v.decision,
                coeficientes_a_favor=v.coeficientes_a_favor,
                coeficientes_en_contra=v.coeficientes_en_contra,
                coeficientes_abstencion=v.coeficientes_abstencion,
                requiere_mayoria_calificada=v.requiere_mayoria_calificada,
            )
            for v in body.votaciones
        ),
        acta=(
            dto.ActaCmd(
                fecha_publicacion=body.acta.fecha_publicacion,
                contenido=body.acta.contenido,
                firmas=body.acta.firmas,
            )
            if body.acta is not None
            else None
        ),
    )


def a_consulta(body: schemas.ConsultaIn) -> dto.ConsultaCmd:
    return dto.ConsultaCmd(pregunta=body.pregunta, copropiedad_id=body.copropiedad_id)


# --------------------------------------------------------------------------- #
# Salida: resultado (DTO) → Pydantic *Out
# --------------------------------------------------------------------------- #
def de_copropiedad(r: dto.CopropiedadCreada) -> schemas.CopropiedadOut:
    return schemas.CopropiedadOut(
        id=r.id,
        nombre=r.nombre,
        total_unidades=r.total_unidades,
        suma_coeficientes=r.suma_coeficientes,
    )


def de_reglamento(r: dto.ReglamentoCargado) -> schemas.ReglamentoOut:
    return schemas.ReglamentoOut(
        reglamento_id=r.reglamento_id,
        copropiedad_id=r.copropiedad_id,
        version=r.version,
        extraccion_en_curso=r.extraccion_en_curso,
    )


def de_regla(r: dto.ReglaExtraida) -> schemas.ReglaOut:
    return schemas.ReglaOut(
        id=r.id,
        reglamento_id=r.reglamento_id,
        descripcion=r.descripcion,
        cita=r.cita,
        estado=schemas.EstadoRegla(r.estado.value),
        umbral=r.umbral,
    )


def de_asamblea(r: dto.AsambleaCreada) -> schemas.AsambleaOut:
    return schemas.AsambleaOut(
        id=r.id,
        copropiedad_id=r.copropiedad_id,
        tipo=schemas.TipoAsamblea(r.tipo.value),
        modalidad=schemas.ModalidadAsamblea(r.modalidad.value),
        total_votaciones=r.total_votaciones,
    )


def _de_hallazgo(h: dto.HallazgoDTO) -> schemas.HallazgoOut:
    return schemas.HallazgoOut(
        id=h.id,
        veredicto=schemas.Veredicto(h.veredicto.value),
        descripcion=h.descripcion,
        cita=h.cita,
        votacion_id=h.votacion_id,
    )


def de_informe(r: dto.InformeAuditoria) -> schemas.InformeAuditoriaOut:
    return schemas.InformeAuditoriaOut(
        id=r.id,
        asamblea_id=r.asamblea_id,
        fecha=r.fecha,
        riesgo=schemas.NivelRiesgo(r.riesgo.value),
        emitida=r.emitida,
        versiones=schemas.VersionesNormaOut(
            version_ley=r.versiones.version_ley,
            version_reglamento=r.versiones.version_reglamento,
            version_reglas=r.versiones.version_reglas,
        ),
        veredictos_por_decision=[
            schemas.VeredictoDecisionOut(
                votacion_id=vd.votacion_id,
                decision=vd.decision,
                veredicto=schemas.Veredicto(vd.veredicto.value),
                hallazgos=[_de_hallazgo(h) for h in vd.hallazgos],
            )
            for vd in r.veredictos_por_decision
        ],
        hallazgos_generales=[_de_hallazgo(h) for h in r.hallazgos_generales],
        fecha_limite_impugnacion=r.fecha_limite_impugnacion,
    )


def de_respuesta_consulta(r: dto.RespuestaConsulta) -> schemas.RespuestaConsultaOut:
    return schemas.RespuestaConsultaOut(
        respuesta=r.respuesta,
        citas=[
            schemas.CitaOut(
                fuente=c.fuente, referencia=c.referencia, fragmento=c.fragmento
            )
            for c in r.citas
        ],
        se_abstuvo=r.se_abstuvo,
        degradada=r.degradada,
    )
