"""Ruta del Gaming Mode: lista de juegos y si estan instalados."""
from . import gaming
from .server import route


@route("GET", "/api/gaming")
def r_gaming(req):
    return 200, gaming.estado()
