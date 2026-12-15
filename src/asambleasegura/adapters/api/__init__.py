"""Adaptador de entrada HTTP (FastAPI).

Contiene los esquemas Pydantic, los routers y el ensamblado de la app. Esta capa
no accede a la base de datos: cada router depende de un puerto de
``application.ports`` inyectado como dependencia.
"""
