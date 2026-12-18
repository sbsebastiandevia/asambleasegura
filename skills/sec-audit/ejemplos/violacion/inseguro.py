"""Violaciones plantadas para validar sec-audit (S1, S2, S3). No usar en producción."""

# S1: secreto hardcodeado
API_KEY = "sk-plantada-para-sec-audit-ejemplo123456"

# S2: SQL concatenado
def buscar_usuario(conn, nombre: str):
    return conn.execute(f"SELECT * FROM usuarios WHERE nombre = '{nombre}'")


# S3: path traversal — open con ruta de usuario
def leer_reglamento(ruta_usuario: str) -> str:
    with open(ruta_usuario, encoding="utf-8") as f:
        return f.read()
