from . import medios
from .server import ApiError, route


@route("GET", "/api/medios")
def estado(req):
    return 200, medios.estado()


@route("POST", "/api/medios/accion")
def accion(req):
    q = {"encender": "start", "apagar": "stop"}.get(req.body.get("accion"))
    if not q:
        raise ApiError(400, "accion debe ser encender o apagar")
    if not medios.estado()["instalado"]:
        raise ApiError(409, "Jellyfin no está instalado")
    ok, msg = medios.accion(q)
    if not ok:
        raise ApiError(503, msg)
    return 200, {"ok": True}
