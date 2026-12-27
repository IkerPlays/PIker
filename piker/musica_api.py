from . import musica
from .server import ApiError, route


@route("GET", "/api/musica")
def estado(req):
    return 200, musica.estado()


@route("POST", "/api/musica/accion")
def accion(req):
    ok, msg = musica.accion(req.body.get("accion"))
    if not ok:
        raise ApiError(400 if msg == "acción no válida" else 503, msg)
    return 200, {"ok": True}
