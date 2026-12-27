import time

from . import alarmas
from .server import ApiError, route


@route("GET", "/api/alarmas")
def estado(req):
    d = alarmas.estado()
    d["ahora"] = time.time()
    d.pop("disparadas", None)
    return 200, d


@route("POST", "/api/alarmas/nueva")
def nueva(req):
    try:
        return 200, alarmas.anadir_alarma(req.body.get("hora"), req.body.get("dias", [0, 1, 2, 3, 4, 5, 6]), req.body.get("etiqueta", ""))
    except ValueError as e:
        raise ApiError(400, str(e))


@route("POST", "/api/alarmas/activar")
def activar(req):
    if not alarmas.cambiar_alarma(req.body.get("id"), req.body.get("activa", True)):
        raise ApiError(404, "alarma no encontrada")
    return 200, {"ok": True}


@route("POST", "/api/alarmas/borrar")
def borrar(req):
    if not alarmas.borrar_alarma(req.body.get("id")):
        raise ApiError(404, "alarma no encontrada")
    return 200, {"ok": True}


@route("POST", "/api/temporizador/nuevo")
def temporizador(req):
    try:
        return 200, alarmas.anadir_temporizador(req.body.get("segundos"), req.body.get("etiqueta", ""))
    except ValueError as e:
        raise ApiError(400, str(e))


@route("POST", "/api/temporizador/cancelar")
def cancelar(req):
    if not alarmas.cancelar_temporizador(req.body.get("id")):
        raise ApiError(404, "temporizador no encontrado")
    return 200, {"ok": True}


@route("POST", "/api/alarmas/parar")
def parar(req):
    return 200, {"ok": True, "estaba_sonando": alarmas.parar()}


@route("POST", "/api/alarmas/posponer")
def posponer(req):
    t = alarmas.posponer(5)
    return 200, {"ok": True, "temporizador": t}
