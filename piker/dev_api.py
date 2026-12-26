"""Rutas del modo Dev. Si [dev] enabled no esta en true, todas responden 403."""
from . import config, dev
from .server import ROUTES, ApiError, route


def _activo(req):
    if not config.get_bool(req.cfg(), "dev", "enabled"):
        raise ApiError(403, "el modo Dev esta desactivado: pon enabled = true en la seccion [dev] de piker.conf")


@route("GET", "/api/dev")
def estado(req):
    return 200, {"activo": config.get_bool(req.cfg(), "dev", "enabled")}


@route("GET", "/api/dev/rutas")
def rutas(req):
    _activo(req)
    return 200, {"rutas": sorted("%s %s" % k for k in ROUTES)}


@route("GET", "/api/dev/servicios")
def servicios(req):
    _activo(req)
    return 200, {"servicios": dev.servicios()}


@route("POST", "/api/dev/reiniciar")
def reiniciar(req):
    _activo(req)
    ok, msg = dev.reiniciar(req.body.get("unidad"))
    if not ok:
        raise ApiError(400, msg)
    return 200, {"ok": True}


@route("GET", "/api/dev/registro")
def registro(req):
    _activo(req)
    try:
        n = int(req.query.get("lineas", 100))
    except ValueError:
        n = 100
    r = dev.registro(req.query.get("unidad", ""), n)
    if r is None:
        raise ApiError(400, "servicio no valido")
    return 200, r


@route("GET", "/api/dev/comandos")
def comandos(req):
    _activo(req)
    return 200, {"comandos": sorted(dev.COMANDOS)}


@route("POST", "/api/dev/ejecutar")
def ejecutar(req):
    _activo(req)
    r = dev.comando(req.body.get("nombre"))
    if r is None:
        raise ApiError(400, "comando no permitido")
    return 200, r
