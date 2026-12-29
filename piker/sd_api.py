"""Rutas del lector de tarjetas."""
import os

from . import config, sd
from .server import ApiError, route


def _destino(cp):
    d = config.get(cp, "sd", "photos_dest")
    return d or config.state_file("fotos")


@route("GET", "/api/sd")
def listar(req):
    return 200, {"dispositivos": sd.listar()}


@route("POST", "/api/sd/montar")
def montar(req):
    ok, msg, punto = sd.montar(req.body.get("dev"))
    if not ok:
        raise ApiError(400, msg)
    return 200, {"ok": True, "mensaje": msg, "punto": punto}


@route("POST", "/api/sd/importar")
def importar(req):
    dev = req.body.get("dev")
    ok, msg, punto = sd.montar(dev)
    if not ok or not punto:
        raise ApiError(400, msg or "no se pudo montar")
    try:
        r = sd.importar(punto, _destino(req.cfg()))
    except OSError as e:
        raise ApiError(500, "no se pudo copiar: %s" % e.strerror)
    r["destino"] = _destino(req.cfg())
    return 200, r


@route("POST", "/api/sd/expulsar")
def expulsar(req):
    ok, msg = sd.expulsar(req.body.get("dev"))
    if not ok:
        raise ApiError(400, msg)
    return 200, {"ok": True, "mensaje": msg}


@route("GET", "/api/discos")
def discos(req):
    from . import discos as _d
    return 200, _d.estado()
