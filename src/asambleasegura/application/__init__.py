"""Capa de aplicación: puertos (interfaces) y DTOs de los casos de uso.

Esta capa es independiente de FastAPI y de SQLAlchemy. Los routers (adaptador
de entrada) dependen de los puertos definidos aquí; la capa de dominio provee
las implementaciones (casos de uso) y el composition root las inyecta. Ningún
objeto de esta capa conoce la base de datos.
"""
