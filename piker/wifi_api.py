from . import wifi
from .server import ApiError, route


@route("GET", "/api/wifi")
def listar(req):
    r, err = wifi.redes(reescanear=req.query.get("escanear") == "1")
    if r is None:
        raise ApiError(503, err)
    return 200, {"redes": r, "actual": wifi.actual()}


@route("POST", "/api/wifi/conectar")
def conectar(req):
    ok, msg = wifi.conectar(req.body.get("ssid"), req.body.get("clave"))
    if not ok:
        raise ApiError(400, msg)
    return 200, {"ok": True, "mensaje": msg}


@route("POST", "/api/wifi/olvidar")
def olvidar(req):
    ok, msg = wifi.olvidar(req.body.get("ssid"))
    if not ok:
        raise ApiError(400, msg)
    return 200, {"ok": True}
