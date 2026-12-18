"""Motor determinista de auditoría (Ley 675 de 2001). Solo biblioteca estándar."""
from .calendario import (
    dias_calendario,
    dias_habiles_entre,
    fecha_limite_impugnacion,
    fecha_segunda_convocatoria,
)
from .convocatoria_acta import auditar_convocatoria, verificar_acta
from .modelos import (
    ANTELACION_MINIMA,
    PLAZO_ACTA_HABILES,
    UMBRAL_CALIFICADA,
    UMBRAL_QUORUM_PRIMERA,
    Hallazgo,
    NivelRiesgo,
    ResultadoMayoria,
    ResultadoQuorum,
    Veredicto,
)
from .quorum_mayorias import verificar_mayoria, verificar_quorum
from .riesgo import estimar_riesgo

__all__ = [
    "ANTELACION_MINIMA", "PLAZO_ACTA_HABILES", "UMBRAL_CALIFICADA",
    "UMBRAL_QUORUM_PRIMERA", "Hallazgo", "NivelRiesgo", "ResultadoMayoria",
    "ResultadoQuorum", "Veredicto", "auditar_convocatoria", "dias_calendario",
    "dias_habiles_entre", "estimar_riesgo", "fecha_limite_impugnacion",
    "fecha_segunda_convocatoria", "verificar_acta", "verificar_mayoria",
    "verificar_quorum",
]
