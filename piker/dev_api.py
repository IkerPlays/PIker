"""Rutas del modo Dev. Responden 403 salvo que [dev] enabled sea true o se haya entrado desde el selector en «Modo Dev»."""
from . import config, dev
from .server import ESTADO, ROUTES, ApiError, route


def _habilitado(req):
    return config.get_bool(req.cfg(), "dev", "enabled") or ESTADO.get("modo") == "dev"


def _activo(req):
    if not _habilitado(req):
        raise ApiError(403, "el modo Dev esta desactivado: entra desde el selector en «Modo Dev» o pon enabled = true en [dev] de piker.conf")


@route("GET", "/api/dev")
def estado(req):
    return 200, {"activo": _habilitado(req)}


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
