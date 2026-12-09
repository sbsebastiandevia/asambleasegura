"""EJEMPLO CON VIOLACIONES A PROPÓSITO (no es código del producto)."""
import psycopg  # H3: librería externa en el dominio
from ..infrastructure.repo import Repo  # H1: el dominio importa infraestructura
from ...otro.domain.modelo import Secreto  # H5: interior de otro contexto
from ..adapters.llm import Gemini  # H1: el dominio (motor) llama a la IA a través de un adaptador
