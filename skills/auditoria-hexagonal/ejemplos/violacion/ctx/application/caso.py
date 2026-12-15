"""EJEMPLO CON VIOLACIONES A PROPÓSITO."""
import httpx  # H4: E/S en la aplicación
from ..infrastructure.repo import Repo  # H2: la aplicación importa infraestructura
from ..domain.regla import Regla  # permitido
