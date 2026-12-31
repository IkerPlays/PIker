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


@route("GET", "/api/pipapps")
def pipapps_estado(req):
    from . import pipapps
    return 200, pipapps.estado()


@route("POST", "/api/pipapps/instalar")
def pipapps_instalar(req):
    from . import pipapps
    ok, msg = pipapps.lanzar()
    if not ok:
        raise ApiError(409 if "ya hay" in msg else 503, msg)
    return 200, {"ok": True}


@route("POST", "/api/pipapps/abrir")
def pipapps_abrir(req):
    from . import pipapps
    ok, msg = pipapps.abrir()
    if not ok:
        raise ApiError(409, msg)
    return 200, {"ok": True, "mensaje": msg}
