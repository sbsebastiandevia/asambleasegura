"""Servicios de dominio: fragmentación por artículo y verificación de citas.

La verificación es determinista: una cita solo es válida si su texto aparece
literalmente (tras normalizar espacios) dentro del fragmento que dice citar.
"""

from __future__ import annotations

import re
import unicodedata

from asambleasegura.domain.conocimiento_normativo.errores import CitaNoVerificable
from asambleasegura.domain.conocimiento_normativo.modelos import Cita, DocumentoNormativo, Fragmento, normalizar_texto

_ARTICULO = re.compile(r"(?m)^\s*ART[IÍ]CULO\s+(\d+[A-Za-z]?)\.?", re.IGNORECASE)
_NUMEROS_ESCRITOS = {
    "diez": "10", "quince": "15", "veinte": "20", "treinta": "30", "cuarenta": "40",
    "cincuenta": "50", "sesenta": "60", "setenta": "70", "ochenta": "80", "noventa": "90",
}


def fragmentar_por_articulo(documento: DocumentoNormativo) -> list[Fragmento]:
    """Divide el documento en un fragmento por artículo (incluye sus parágrafos)."""
    texto = documento.texto
    marcas = list(_ARTICULO.finditer(texto))
    fragmentos: list[Fragmento] = []
    for i, m in enumerate(marcas):
        fin = marcas[i + 1].start() if i + 1 < len(marcas) else len(texto)
        cuerpo = texto[m.start():fin].strip()
        articulo = m.group(1)
        fragmentos.append(
            Fragmento(
                id=f"{documento.clave}@{documento.version}#art-{articulo}",
                documento_id=documento.clave,
                documento_titulo=documento.titulo,
                tipo=documento.tipo,
                version_documento=documento.version,
                huella_documento=documento.huella,
                articulo=articulo,
                texto=cuerpo,
                copropiedad_id=documento.copropiedad_id,
            )
        )
    return fragmentos


def construir_cita(fragmento: Fragmento, texto_citado: str) -> Cita:
    """Crea la cita solo si el texto aparece literalmente en el fragmento."""
    citado = normalizar_texto(texto_citado)
    if len(citado) < 12:
        raise CitaNoVerificable("La cita es demasiado corta para ser verificable.")
    original = normalizar_texto(fragmento.texto)
    # Comparación insensible a mayúsculas y tildes; se guarda el texto ORIGINAL de la fuente.
    inicio = _comparable(original).find(_comparable(citado))
    if inicio < 0 or len(_comparable(original)) != len(original):
        raise CitaNoVerificable(
            f"El texto citado no aparece en {fragmento.referencia}: «{citado[:80]}»"
        )
    citado = original[inicio:inicio + len(citado)]
    return Cita(
        fragmento_id=fragmento.id,
        documento_id=fragmento.documento_id,
        version_documento=fragmento.version_documento,
        huella_documento=fragmento.huella_documento,
        articulo=fragmento.articulo,
        referencia=fragmento.referencia,
        texto=citado,
    )


def _comparable(texto: str) -> str:
    sin_marcas = "".join(
        c for c in unicodedata.normalize("NFD", texto) if unicodedata.category(c) != "Mn"
    )
    return unicodedata.normalize("NFC", sin_marcas).casefold()


def numeros_en(texto: str) -> set[str]:
    """Números (en cifras y algunos escritos en letras) presentes en un texto."""
    t = normalizar_texto(texto).casefold()
    encontrados = {n.lstrip("0") or "0" for n in re.findall(r"\d+", t.replace(".", ""))}
    for palabra, cifra in _NUMEROS_ESCRITOS.items():
        if re.search(rf"\b{palabra}\b", t):
            encontrados.add(cifra)
    return encontrados


def numero_respaldado(valor: float, texto: str) -> bool:
    """True si el número aparece en el texto (evita umbrales inventados por el modelo)."""
    entero = str(int(valor)) if float(valor).is_integer() else str(valor)
    return entero in numeros_en(texto)
