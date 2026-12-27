"""Rutas de la camara."""
from . import camara
from .server import ApiError, Raw, route


@route("GET", "/api/camara")
def estado(req):
    return 200, camara.estado()


@route("GET", "/api/camara/ahora")
def ahora(req):
    ok, r = camara.foto_al_momento()
    if not ok:
        raise ApiError(503, r)
    return 200, Raw(r, "image/jpeg")


@route("POST", "/api/camara/capturar")
def capturar(req):
    ok, r = camara.guardar_foto()
    if not ok:
        raise ApiError(503, r)
    return 200, {"archivo": r}


@route("GET", "/api/camara/fotos")
def fotos(req):
    return 200, {"fotos": camara.listar()}


@route("GET", "/api/camara/foto")
def foto(req):
    p = camara.ruta_foto(req.query.get("archivo", ""))
    if not p:
        raise ApiError(404, "no existe esa foto")
    with open(p, "rb") as f:
        return 200, Raw(f.read(8 * 1024 * 1024), "image/jpeg")


@route("POST", "/api/camara/borrar")
def borrar(req):
    if not camara.borrar(req.body.get("archivo")):
        raise ApiError(404, "no existe esa foto")
    return 200, {"ok": True}


@route("POST", "/api/camara/timelapse")
def timelapse(req):
    if req.body.get("parar") is True:
        return 200, {"ok": True, "estaba_activo": camara.parar_timelapse()}
    ok, msg = camara.iniciar_timelapse(None, req.body.get("cada"), req.body.get("total"))
    if not ok:
        raise ApiError(409 if "Ya hay" in msg else 400, msg)
    return 200, {"ok": True}


from . import movimiento                                    # noqa: E402


@route("GET", "/api/movimiento")
def mov_estado(req):
    return 200, movimiento.ajustes()


@route("POST", "/api/movimiento")
def mov_poner(req):
    activo = req.body.get("activo")
    if activo is not None and not isinstance(activo, bool):
        raise ApiError(400, "activo debe ser true o false")
    try:
        r = movimiento.guardar(activo, req.body.get("sensibilidad"))
    except ValueError as e:
        raise ApiError(400, str(e))
    if r["activo"] and not camara.estado()["disponible"]:
        raise ApiError(503, "Activado, pero no encuentro la cámara: conéctala.")
    return 200, r
