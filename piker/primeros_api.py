from . import primeros
from .server import ApiError, route


@route("GET", "/api/primeros")
def todo(req):
    return 200, primeros.todo(req.cfg())


@route("GET", "/api/primeros/resumen")
def resumen(req):
    """Ligero (no comprueba nada): lo usa el selector para saber si ofrecer los primeros pasos."""
    return 200, {"completado": primeros.estado_guardado()["completado"]}


@route("POST", "/api/primeros/omitir")
def omitir(req):
    id_ = req.body.get("id")
    if not isinstance(id_, str):
        raise ApiError(400, "falta el id")
    try:
        primeros.omitir(id_, quitar=req.body.get("omitir") is False)
    except KeyError:
        raise ApiError(404, "no existe ese paso")
    return 200, {"ok": True}


@route("POST", "/api/primeros/terminar")
def terminar(req):
    primeros.terminar(req.body.get("completado") is not False)
    return 200, {"ok": True}
