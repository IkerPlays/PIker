from . import bluetooth, config
from .server import ApiError, route


def _guarda_ultimo(mac):
    config.write_json(config.state_file("bluetooth.json"), {"ultimo": mac})


@route("GET", "/api/bluetooth")
def listar(req):
    r, err = bluetooth.listar()
    if r is None:
        raise ApiError(503, err)
    return 200, {"dispositivos": r}


@route("POST", "/api/bluetooth/buscar")
def buscar(req):
    r, err = bluetooth.buscar(8)
    if r is None:
        raise ApiError(503, err)
    return 200, {"dispositivos": r}


def _hacer(fn, req, recordar=False):
    mac = req.body.get("mac")
    ok, msg = fn(mac)
    if not ok:
        raise ApiError(400, msg)
    if recordar:
        _guarda_ultimo(mac)
    return 200, {"ok": True}


@route("POST", "/api/bluetooth/emparejar")
def emparejar(req):
    return _hacer(bluetooth.emparejar, req, True)


@route("POST", "/api/bluetooth/conectar")
def conectar(req):
    return _hacer(bluetooth.conectar, req, True)


@route("POST", "/api/bluetooth/desconectar")
def desconectar(req):
    return _hacer(bluetooth.desconectar, req)


@route("POST", "/api/bluetooth/olvidar")
def olvidar(req):
    return _hacer(bluetooth.olvidar, req)


@route("GET", "/api/bluetooth/adaptador")
def adaptador(req):
    a = bluetooth.adaptador()
    if a is None:
        raise ApiError(503, "No encuentro el adaptador Bluetooth")
    return 200, a


@route("POST", "/api/bluetooth/adaptador")
def poner_adaptador(req):
    ok, msg = bluetooth.poner_adaptador(req.body.get("clave"), req.body.get("valor"))
    if not ok:
        raise ApiError(400, msg)
    return 200, {"ok": True}


@route("POST", "/api/bluetooth/nombre")
def nombre(req):
    ok, msg = bluetooth.poner_nombre(req.body.get("nombre"))
    if not ok:
        raise ApiError(400, msg)
    return 200, {"ok": True}


@route("POST", "/api/bluetooth/confianza")
def confianza(req):
    if not isinstance(req.body.get("valor"), bool):
        raise ApiError(400, "valor debe ser true o false")
    ok, msg = bluetooth.confianza(req.body.get("mac"), req.body["valor"])
    if not ok:
        raise ApiError(400, msg)
    return 200, {"ok": True}


@route("POST", "/api/bluetooth/emparejar-pin")
def emparejar_pin(req):
    ok, msg = bluetooth.emparejar_con_pin(req.body.get("mac"), req.body.get("pin"))
    if not ok:
        raise ApiError(400, msg)
    _guarda_ultimo(req.body["mac"])
    return 200, {"ok": True}
