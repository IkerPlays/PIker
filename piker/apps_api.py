"""Rutas de las aplicaciones extra: catalogo, estado, instalar y quitar."""
from . import apps
from .server import ApiError, route


@route("GET", "/api/apps")
def estado(req):
    return 200, apps.estado()


def _lanzar(accion, req):
    try:
        ok, msg = apps.lanzar(accion, req.body.get("ids"))
    except ValueError as e:
        raise ApiError(400, str(e))
    if not ok:
        raise ApiError(409 if "ya hay" in msg else 503, msg)
    return 200, {"ok": True}


@route("POST", "/api/apps/instalar")
def instalar(req):
    return _lanzar("instalar", req)


@route("POST", "/api/apps/quitar")
def quitar(req):
    return _lanzar("quitar", req)


@route("POST", "/api/apps/abrir")
def abrir(req):
    try:
        ok, msg = apps.abrir(req.body.get("id"))
    except ValueError as e:
        raise ApiError(400, str(e))
    if not ok:
        raise ApiError(409, msg)
    return 200, {"ok": True, "mensaje": msg}
