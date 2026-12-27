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


@route("GET", "/api/wifi/avanzado")
def avanzado(req):
    return 200, {"radio": wifi.radio(), "detalles": wifi.detalles(), "pais": wifi.pais(), "guardadas": sorted(wifi.guardadas_lista())}


def _res(r):
    ok, msg = r
    if not ok:
        raise ApiError(400, msg or "no se pudo")
    return 200, {"ok": True, "mensaje": msg}


@route("POST", "/api/wifi/radio")
def radio(req):
    if not isinstance(req.body.get("activo"), bool):
        raise ApiError(400, "activo debe ser true o false")
    return _res(wifi.poner_radio(req.body["activo"]))


@route("POST", "/api/wifi/ip")
def ip(req):
    b = req.body
    return _res(wifi.configurar_ip(b.get("ssid"), b.get("modo"), b.get("ip"), b.get("prefijo", 24), b.get("puerta"), b.get("dns")))


@route("POST", "/api/wifi/autoconectar")
def autoconectar(req):
    if not isinstance(req.body.get("valor"), bool):
        raise ApiError(400, "valor debe ser true o false")
    return _res(wifi.autoconectar(req.body.get("ssid"), req.body["valor"]))


@route("POST", "/api/wifi/oculta")
def oculta(req):
    return _res(wifi.conectar_oculta(req.body.get("ssid"), req.body.get("clave")))


@route("POST", "/api/wifi/pais")
def pais(req):
    return _res(wifi.poner_pais(req.body.get("pais")))
