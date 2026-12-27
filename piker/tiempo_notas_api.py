"""Rutas del tiempo y de las notas."""
from . import notas, tiempo
from .server import ApiError, route


@route("GET", "/api/tiempo")
def r_tiempo(req):
    r = tiempo.obtener()
    r["ajustes"] = tiempo.ajustes()
    return 200, r


@route("POST", "/api/tiempo/ajustes")
def r_tiempo_ajustes(req):
    b = req.body
    if not isinstance(b.get("activo"), bool):
        raise ApiError(400, "activo debe ser true o false")
    try:
        tiempo.guardar(b["activo"], b.get("lat"), b.get("lon"), b.get("nombre"))
    except ValueError as e:
        raise ApiError(400, str(e))
    return 200, {"ok": True}


@route("GET", "/api/notas")
def r_notas(req):
    return 200, {"notas": notas.listar()}


def _id(req):
    n = req.body.get("id")
    if isinstance(n, bool) or not isinstance(n, int):
        raise ApiError(400, "falta el id")
    return n


@route("POST", "/api/notas/anadir")
def r_anadir(req):
    try:
        return 200, {"id": notas.anadir(req.body.get("texto"))}
    except ValueError as e:
        raise ApiError(400, str(e))


@route("POST", "/api/notas/marcar")
def r_marcar(req):
    if not notas.marcar(_id(req), req.body.get("hecha") is not False):
        raise ApiError(404, "no existe esa nota")
    return 200, {"ok": True}


@route("POST", "/api/notas/borrar")
def r_borrar(req):
    if not notas.borrar(_id(req)):
        raise ApiError(404, "no existe esa nota")
    return 200, {"ok": True}
