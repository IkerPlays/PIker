"""Rutas de audio (adaptador USB con jack)."""
from . import audio
from .server import ApiError, route


@route("GET", "/api/audio")
def estado(req):
    return 200, audio.estado()


def _tipo(req):
    t = req.body.get("tipo")
    if t not in ("salida", "entrada"):
        raise ApiError(400, "tipo debe ser salida o entrada")
    return t


def _resultado(r):
    ok, msg = r
    if not ok:
        raise ApiError(400, msg or "no se pudo")
    return 200, {"ok": True}


@route("POST", "/api/audio/predeterminado")
def predeterminado(req):
    return _resultado(audio.predeterminar(_tipo(req), req.body.get("nombre")))


@route("POST", "/api/audio/volumen")
def volumen(req):
    return _resultado(audio.volumen(_tipo(req), req.body.get("nombre"), req.body.get("pct")))


@route("POST", "/api/audio/silencio")
def silencio(req):
    return _resultado(audio.silenciar(_tipo(req), req.body.get("nombre"), bool(req.body.get("silencio"))))


@route("POST", "/api/audio/probar-microfono")
def probar_micro(req):
    ok, nivel, msg = audio.probar_microfono(2)
    if not ok:
        raise ApiError(500, msg)
    return 200, {"nivel": nivel}


@route("POST", "/api/audio/probar-altavoz")
def probar_altavoz(req):
    return _resultado(audio.probar_altavoz())
