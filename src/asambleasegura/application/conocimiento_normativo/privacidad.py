"""Minimización y anonimización de datos personales antes de llamar al LLM (NFR-08).

Estrategia en dos pasos:
1. `anonimizar` reemplaza los datos detectados por marcadores ([CORREO], [DOCUMENTO]...).
2. `verificar_sin_datos_personales` vuelve a escanear; si algo sigue apareciendo, la
   solicitud se bloquea con PrivacidadBloqueada y no sale del sistema.

Limitación conocida (ver docs/specs/rol-c/decisiones-provisionales.md): los nombres
propios solo se detectan si (a) los provee el contexto Copropiedad o (b) van precedidos
de un tratamiento ("señora", "Sr.", "propietario"...). Un nombre suelto sin contexto
puede no detectarse; por eso NFR-08 queda "pendiente de validación" y no "cumplido".
"""

from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass, field

from asambleasegura.ports.conocimiento_normativo import PrivacidadBloqueada

_PALABRA_NOMBRE = r"[A-ZÁÉÍÓÚÑ][a-záéíóúñ]+"
_NOMBRE = rf"{_PALABRA_NOMBRE}(?:\s+(?:de\s+(?:la\s+)?)?{_PALABRA_NOMBRE}){{1,3}}"
_TRATAMIENTO = (
    r"(?i:señora|señor|sra\.?|sr\.?|don|doña|propietari[oa]|administrador[a]?|"
    r"copropietari[oa]|residente|arrendatari[oa]|revisor[a]? fiscal)"
)

PATRONES: dict[str, re.Pattern[str]] = {
    "CORREO": re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+", re.IGNORECASE),
    "TELEFONO": re.compile(r"(?<!\d)(?:\+?57[\s-]?)?3\d{2}[\s-]?\d{3}[\s-]?\d{4}(?!\d)"),
    "DOCUMENTO": re.compile(
        r"(?:(?:c\.?\s?c\.?|c[eé]dula(?:\s+de\s+ciudadan[ií]a)?|nit|pasaporte|"
        r"identificad[oa]\s+con(?:\s+c[eé]dula)?)\s*(?:n[oº°.]*\s*)?)?"
        r"(?<![\d.])\d{1,3}(?:\.\d{3}){2,3}(?![\d.])"
        r"|(?<!\d)\d{7,10}(?!\d)",
        re.IGNORECASE,
    ),
    "DIRECCION": re.compile(
        r"\b(?:calle|cl|carrera|cra|kr|avenida|av|diagonal|dg|transversal|tv)\.?\s*"
        r"\d+[a-z]?\s*(?:#|n[oº°.]*)\s*\d+[a-z]?\s*-\s*\d+",
        re.IGNORECASE,
    ),
    # El tratamiento es insensible a mayúsculas; el nombre exige mayúscula inicial.
    "NOMBRE": re.compile(rf"\b{_TRATAMIENTO}\s+({_NOMBRE})"),
}


def _sin_tildes(texto: str) -> str:
    return "".join(
        c for c in unicodedata.normalize("NFD", texto) if unicodedata.category(c) != "Mn"
    )


@dataclass
class ResultadoAnonimizacion:
    texto: str
    reemplazos: dict[str, int] = field(default_factory=dict)

    @property
    def hubo_datos_personales(self) -> bool:
        return any(self.reemplazos.values())


class GuardiaPrivacidad:
    def __init__(self, nombres_conocidos: list[str] | None = None) -> None:
        self._nombres = sorted(
            {n.strip() for n in (nombres_conocidos or []) if len(n.strip()) >= 3},
            key=len,
            reverse=True,
        )

    def con_nombres(self, nombres: list[str]) -> "GuardiaPrivacidad":
        return GuardiaPrivacidad(self._nombres + list(nombres))

    def anonimizar(self, texto: str) -> ResultadoAnonimizacion:
        resultado = ResultadoAnonimizacion(texto=texto)
        t = texto
        # Nombres conocidos (lista del contexto Copropiedad): por nombre completo y por partes.
        for nombre in self._nombres:
            patron = re.compile(re.escape(nombre), re.IGNORECASE)
            t, n = patron.subn("[PERSONA]", t)
            if n == 0:
                patron = re.compile(re.escape(_sin_tildes(nombre)), re.IGNORECASE)
                t2, n = patron.subn("[PERSONA]", _sin_tildes(t))
                if n:
                    t = t2
            resultado.reemplazos["PERSONA"] = resultado.reemplazos.get("PERSONA", 0) + n
        for etiqueta in ("CORREO", "DIRECCION", "TELEFONO", "DOCUMENTO"):
            t, n = PATRONES[etiqueta].subn(f"[{etiqueta}]", t)
            resultado.reemplazos[etiqueta] = resultado.reemplazos.get(etiqueta, 0) + n

        def _nombre(m: re.Match[str]) -> str:
            return m.group(0).replace(m.group(1), "[PERSONA]")

        t, n = PATRONES["NOMBRE"].subn(_nombre, t)
        resultado.reemplazos["PERSONA"] = resultado.reemplazos.get("PERSONA", 0) + n
        resultado.texto = t
        return resultado

    def detectar(self, texto: str) -> list[str]:
        """Devuelve las categorías de datos personales que siguen presentes."""
        hallados = [e for e, p in PATRONES.items() if p.search(texto)]
        plano = _sin_tildes(texto).casefold()
        if any(_sin_tildes(n).casefold() in plano for n in self._nombres):
            hallados.append("PERSONA_CONOCIDA")
        return hallados

    def verificar_sin_datos_personales(self, texto: str) -> None:
        hallados = self.detectar(texto)
        if hallados:
            raise PrivacidadBloqueada(
                "Solicitud bloqueada: persisten datos personales tras anonimizar "
                f"({', '.join(sorted(set(hallados)))})."
            )

    def preparar_para_llm(self, texto: str) -> ResultadoAnonimizacion:
        """Anonimiza y verifica. Lanza PrivacidadBloqueada si no puede garantizar 0 datos."""
        resultado = self.anonimizar(texto)
        self.verificar_sin_datos_personales(resultado.texto)
        return resultado
