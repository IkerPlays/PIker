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
