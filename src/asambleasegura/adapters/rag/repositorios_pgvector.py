"""Adaptadores PostgreSQL + pgvector (requiere el extra `postgres`: psycopg 3).

Usa el esquema provisional adapters/sql/001_conocimiento_normativo.sql.
"""

from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path
from typing import Sequence

from asambleasegura.domain.conocimiento_normativo.errores import VersionDocumentoModificada
from asambleasegura.ports.conocimiento_normativo import FragmentoRecuperado
from asambleasegura.domain.conocimiento_normativo.modelos import (
    Cita,
    DocumentoNormativo,
    EstadoRegla,
    Fragmento,
    ReglaPropia,
    RevisionHumana,
    TipoDocumento,
    TipoRegla,
)

SQL_ESQUEMA = Path(__file__).resolve().parent / "sql" / "001_conocimiento_normativo.sql"


def _vec(v: Sequence[float]) -> str:
    return "[" + ",".join(f"{x:.6f}" for x in v) + "]"


def aplicar_esquema(conexion) -> None:
    with conexion.cursor() as cur:
        cur.execute(SQL_ESQUEMA.read_text(encoding="utf-8"))
    conexion.commit()


class PostgresConocimiento:
    def __init__(self, conexion) -> None:
        self._c = conexion

    def guardar_documento(self, d: DocumentoNormativo) -> None:
        with self._c.cursor() as cur:
            cur.execute(
                """INSERT INTO conocimiento.documento_normativo
                   (id, version, tipo, titulo, huella_sha256, fuente, fecha_consulta, copropiedad_id, texto)
                   VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s)
                   ON CONFLICT (id, version) DO NOTHING""",
                (d.clave, d.version, d.tipo.value, d.titulo, d.huella, d.fuente, d.fecha_consulta,
                 d.copropiedad_id, d.texto),
            )
        self._c.commit()

    def huella_registrada(self, documento_id: str, version: str) -> str | None:
        with self._c.cursor() as cur:
            cur.execute(
                "SELECT huella_sha256 FROM conocimiento.documento_normativo WHERE id = %s AND version = %s",
                (documento_id, version),
            )
            f = cur.fetchone()
        return f[0] if f else None

    def guardar_fragmentos(self, fragmentos, vectores) -> None:
        with self._c.cursor() as cur:
            for f, v in zip(fragmentos, vectores, strict=True):
                cur.execute(
                    """INSERT INTO conocimiento.fragmento_normativo
                       (id, documento_id, version_documento, documento_titulo, tipo, huella_documento,
                        articulo, copropiedad_id, texto, embedding)
                       VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s::vector)
                       ON CONFLICT (id) DO NOTHING""",
                    (f.id, f.documento_id, f.version_documento, f.documento_titulo, f.tipo.value,
                     f.huella_documento, f.articulo, f.copropiedad_id, f.texto, _vec(v)),
                )
        self._c.commit()

    def registrar_version(self, d: DocumentoNormativo, fragmentos, vectores) -> bool:
        """Una sola transacción con candado consultivo por (documento, versión): la comparación
        de huella y la escritura de cabecera y fragmentos no pueden intercalarse."""
        try:
            with self._c.cursor() as cur:
                cur.execute("SELECT pg_advisory_xact_lock(hashtextextended(%s, 0))", (f"{d.clave}@{d.version}",))
                cur.execute(
                    "SELECT huella_sha256 FROM conocimiento.documento_normativo WHERE id = %s AND version = %s",
                    (d.clave, d.version),
                )
                fila = cur.fetchone()
                if fila is not None:
                    if fila[0] != d.huella:
                        raise VersionDocumentoModificada(
                            f"{d.clave}@{d.version} ya existe con otro texto; publique una versión nueva."
                        )
                    self._c.commit()
                    return False
                cur.execute(
                    """INSERT INTO conocimiento.documento_normativo
                       (id, version, tipo, titulo, huella_sha256, fuente, fecha_consulta, copropiedad_id, texto)
                       VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s)""",
                    (d.clave, d.version, d.tipo.value, d.titulo, d.huella, d.fuente, d.fecha_consulta,
                     d.copropiedad_id, d.texto),
                )
                for f, v in zip(fragmentos, vectores, strict=True):
                    cur.execute(
                        """INSERT INTO conocimiento.fragmento_normativo
                           (id, documento_id, version_documento, documento_titulo, tipo, huella_documento,
                            articulo, copropiedad_id, texto, embedding)
                           VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s::vector)""",
                        (f.id, f.documento_id, f.version_documento, f.documento_titulo, f.tipo.value,
                         f.huella_documento, f.articulo, f.copropiedad_id, f.texto, _vec(v)),
                    )
            self._c.commit()
            return True
        except BaseException:
            self._c.rollback()
            raise

    def buscar_similares(self, vector, k, copropiedad_id, solo_copropiedad=False):
        # SQL constante con parámetros ligados (bandit B608): el filtro por
        # copropiedad se decide con un parámetro booleano, no armando texto.
        with self._c.cursor() as cur:
            cur.execute(
                """SELECT id, documento_id, documento_titulo, tipo, version_documento, huella_documento,
                          articulo, texto, copropiedad_id, 1 - (embedding <=> %s::vector) AS similitud
                   FROM conocimiento.fragmento_normativo
                   WHERE (copropiedad_id = %s OR (NOT %s AND copropiedad_id IS NULL))
                   ORDER BY embedding <=> %s::vector
                   LIMIT %s""",
                (_vec(vector), copropiedad_id, bool(solo_copropiedad), _vec(vector), k),
            )
            filas = cur.fetchall()
        return [FragmentoRecuperado(self._fragmento(f[:9]), float(f[9])) for f in filas]

    def obtener_fragmento(self, fragmento_id: str) -> Fragmento | None:
        with self._c.cursor() as cur:
            cur.execute(
                """SELECT id, documento_id, documento_titulo, tipo, version_documento, huella_documento,
                          articulo, texto, copropiedad_id
                   FROM conocimiento.fragmento_normativo WHERE id = %s""",
                (fragmento_id,),
            )
            f = cur.fetchone()
        return self._fragmento(f) if f else None

    @staticmethod
    def _fragmento(f) -> Fragmento:
        return Fragmento(
            id=f[0], documento_id=f[1], documento_titulo=f[2], tipo=TipoDocumento(f[3]),
            version_documento=f[4], huella_documento=f[5], articulo=f[6], texto=f[7],
            copropiedad_id=f[8],
        )


class PostgresReglas:
    def __init__(self, conexion) -> None:
        self._c = conexion

    def guardar(self, r: ReglaPropia) -> None:
        rev = r.revision
        with self._c.cursor() as cur:
            cur.execute(
                """INSERT INTO conocimiento.regla_propia
                   (id, copropiedad_id, documento_id, version_reglamento, tipo, asunto, descripcion,
                    umbral_porcentaje, estado, origen, observaciones, cita, revisor, revisado_en,
                    comentario_revision)
                   VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s::jsonb,%s::jsonb,%s,%s,%s)
                   ON CONFLICT (id) DO UPDATE SET
                     estado = EXCLUDED.estado, umbral_porcentaje = EXCLUDED.umbral_porcentaje,
                     observaciones = EXCLUDED.observaciones, revisor = EXCLUDED.revisor,
                     revisado_en = EXCLUDED.revisado_en, comentario_revision = EXCLUDED.comentario_revision
                   WHERE conocimiento.regla_propia.estado NOT IN ('confirmada', 'rechazada')""",
                (r.id, r.copropiedad_id, r.documento_id, r.version_reglamento, r.tipo.value, r.asunto,
                 r.descripcion, r.umbral_porcentaje, r.estado.value, r.origen,
                 json.dumps(list(r.observaciones), ensure_ascii=False),
                 json.dumps(r.cita.__dict__, ensure_ascii=False),
                 rev.revisor if rev else None, rev.fecha if rev else None,
                 rev.comentario if rev else None),
            )
        self._c.commit()

    # Consultas constantes (bandit B608): nada de f-strings ni concatenación de SQL.
    _SQL_OBTENER = """SELECT id, copropiedad_id, documento_id, version_reglamento, tipo, asunto,
                             descripcion, umbral_porcentaje, estado, origen, observaciones, cita,
                             revisor, revisado_en, comentario_revision
                      FROM conocimiento.regla_propia WHERE id = %s"""
    _SQL_LISTAR = """SELECT id, copropiedad_id, documento_id, version_reglamento, tipo, asunto,
                            descripcion, umbral_porcentaje, estado, origen, observaciones, cita,
                            revisor, revisado_en, comentario_revision
                     FROM conocimiento.regla_propia
                     WHERE copropiedad_id = %s
                       AND (%s::text IS NULL OR version_reglamento = %s)
                       AND (%s::text IS NULL OR estado = %s)"""

    def obtener(self, regla_id: str) -> ReglaPropia | None:
        with self._c.cursor() as cur:
            cur.execute(self._SQL_OBTENER, (regla_id,))
            f = cur.fetchone()
        return self._regla(f) if f else None

    def listar(self, copropiedad_id, version_reglamento=None, estado: EstadoRegla | None = None):
        valor_estado = estado.value if estado is not None else None
        params = (copropiedad_id, version_reglamento, version_reglamento, valor_estado, valor_estado)
        with self._c.cursor() as cur:
            cur.execute(self._SQL_LISTAR, params)
            return [self._regla(f) for f in cur.fetchall()]

    @staticmethod
    def _regla(f) -> ReglaPropia:
        estado = EstadoRegla(f[8])
        revision = None
        if f[12]:
            fecha = f[13] if isinstance(f[13], datetime) else datetime.fromisoformat(str(f[13]))
            revision = RevisionHumana(f[12], fecha, estado, f[14] or "")
        obs = f[10] if isinstance(f[10], list) else json.loads(f[10])
        cita = f[11] if isinstance(f[11], dict) else json.loads(f[11])
        return ReglaPropia(
            id=f[0], copropiedad_id=f[1], documento_id=f[2], version_reglamento=f[3],
            tipo=TipoRegla(f[4]), asunto=f[5], descripcion=f[6],
            umbral_porcentaje=float(f[7]) if f[7] is not None else None,
            cita=Cita(**cita), estado=estado, origen=f[9], observaciones=tuple(obs),
            revision=revision,
        )
