"""Repositorios en memoria: dobles de prueba y modo demo sin base de datos."""

from __future__ import annotations

import math
import threading
from typing import Sequence

from asambleasegura.domain.conocimiento_normativo.errores import VersionDocumentoModificada
from asambleasegura.ports.conocimiento_normativo import FragmentoRecuperado
from asambleasegura.domain.conocimiento_normativo.modelos import DocumentoNormativo, EstadoRegla, Fragmento, ReglaPropia


def coseno(a: Sequence[float], b: Sequence[float]) -> float:
    num = sum(x * y for x, y in zip(a, b))
    den = math.sqrt(sum(x * x for x in a)) * math.sqrt(sum(y * y for y in b))
    return num / den if den else 0.0


class ConocimientoEnMemoria:
    def __init__(self) -> None:
        self.documentos: dict[str, DocumentoNormativo] = {}
        self._fragmentos: dict[str, tuple[Fragmento, list[float]]] = {}
        self._candado = threading.Lock()

    def guardar_documento(self, documento: DocumentoNormativo) -> None:
        self.documentos.setdefault(f"{documento.clave}@{documento.version}", documento)

    def huella_registrada(self, documento_id: str, version: str) -> str | None:
        d = self.documentos.get(f"{documento_id}@{version}")
        return d.huella if d else None

    def guardar_fragmentos(self, fragmentos, vectores) -> None:
        for f, v in zip(fragmentos, vectores, strict=True):
            self._fragmentos.setdefault(f.id, (f, list(v)))  # versiones inmutables

    def registrar_version(self, documento, fragmentos, vectores) -> bool:
        with self._candado:
            previa = self.huella_registrada(documento.clave, documento.version)
            if previa is not None:
                if previa != documento.huella:
                    raise VersionDocumentoModificada(
                        f"{documento.clave}@{documento.version} ya existe con otro texto; publique una versión nueva."
                    )
                return False
            self.guardar_documento(documento)
            self.guardar_fragmentos(fragmentos, vectores)
            return True

    def buscar_similares(self, vector, k, copropiedad_id, solo_copropiedad=False):
        def admitido(f):
            if solo_copropiedad:
                return f.copropiedad_id is not None and f.copropiedad_id == copropiedad_id
            # La ley aplica a todas; un reglamento solo a su copropiedad.
            return f.copropiedad_id is None or f.copropiedad_id == copropiedad_id

        candidatos = [
            FragmentoRecuperado(f, coseno(vector, v))
            for f, v in self._fragmentos.values()
            if admitido(f)
        ]
        return sorted(candidatos, key=lambda r: r.puntaje, reverse=True)[:k]

    def obtener_fragmento(self, fragmento_id: str) -> Fragmento | None:
        par = self._fragmentos.get(fragmento_id)
        return par[0] if par else None


class ReglasEnMemoria:
    def __init__(self) -> None:
        self._reglas: dict[str, ReglaPropia] = {}

    def guardar(self, regla: ReglaPropia) -> None:
        previa = self._reglas.get(regla.id)
        if previa is not None and previa.estado in (EstadoRegla.CONFIRMADA, EstadoRegla.RECHAZADA):
            return  # mismo resguardo que la base de datos: un estado terminal no se sobrescribe
        self._reglas[regla.id] = regla

    def obtener(self, regla_id: str) -> ReglaPropia | None:
        return self._reglas.get(regla_id)

    def listar(self, copropiedad_id, version_reglamento=None, estado: EstadoRegla | None = None):
        return [
            r
            for r in self._reglas.values()
            if r.copropiedad_id == copropiedad_id
            and (version_reglamento is None or r.version_reglamento == version_reglamento)
            and (estado is None or r.estado is estado)
        ]


class EventosEnMemoria:
    def __init__(self) -> None:
        self.publicados: list[tuple[str, dict]] = []

    def publicar(self, nombre: str, datos: dict) -> None:
        self.publicados.append((nombre, datos))
