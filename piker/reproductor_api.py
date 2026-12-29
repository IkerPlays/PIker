"""Rutas del reproductor de musica local (mpv en segundo plano)."""
from . import config, reproductor
from .server import ApiError, route

ACCIONES = ("alternar", "play", "pausa", "siguiente", "anterior", "parar", "aleatorio", "repetir")


def _hacer(fn, *args):
    try:
        return fn(*args)
    except ValueError as e:
        raise ApiError(400, str(e))
    except OSError as e:
        raise ApiError(503, str(e) or "El reproductor no responde")


@route("GET", "/api/reproductor")
def estado(req):
    return 200, reproductor.estado(req.cfg())


@route("GET", "/api/reproductor/biblioteca")
def biblioteca(req):
    cp = req.cfg()
    q = (req.query.get("q", "") or "").strip().lower()[:80]
    try:
        pagina = max(0, int(req.query.get("pagina", "0")))
    except ValueError:
        pagina = 0
    todas = reproductor.biblioteca(cp, refrescar=req.query.get("refrescar") == "1")
    if q:
        todas = [p for p in todas if q in p["titulo"].lower() or q in p["carpeta"].lower()]
    por = 100
    return 200, {"total": len(todas), "pagina": pagina, "por_pagina": por, "pistas": todas[pagina * por:(pagina + 1) * por],
                 "carpetas": reproductor.carpetas(cp)}


@route("POST", "/api/reproductor/reproducir")
def reproducir(req):
    ids = req.body.get("ids")
    if not isinstance(ids, list) or not ids or not all(isinstance(i, str) for i in ids):
        raise ApiError(400, "faltan las canciones (ids)")
    n = _hacer(reproductor.reproducir, ids, req.body.get("indice", 0), req.cfg())
    return 200, {"en_cola": n}


@route("POST", "/api/reproductor/todo")
def todo(req):
    n = _hacer(reproductor.reproducir_todo, req.cfg(), None, req.body.get("aleatorio") is True)
    return 200, {"en_cola": n}


@route("POST", "/api/reproductor/accion")
def accion(req):
    a = req.body.get("accion")
    if a not in ACCIONES:
        raise ApiError(400, "acción no válida")
    if not reproductor.R.vivo():
        raise ApiError(409, "No hay nada sonando: elige una canción primero.")
    if a == "alternar":
        _hacer(reproductor.alternar)
    elif a == "play":
        _hacer(reproductor.poner_pausa, False)
    elif a == "pausa":
        _hacer(reproductor.poner_pausa, True)
    elif a == "siguiente":
        _hacer(reproductor.siguiente)
    elif a == "anterior":
        _hacer(reproductor.anterior)
    elif a == "parar":
        _hacer(reproductor.parar)
    elif a == "aleatorio":
        _hacer(reproductor.poner_aleatorio, req.body.get("valor") is True)
    elif a == "repetir":
        _hacer(reproductor.poner_repetir, req.body.get("valor") is True)
    return 200, {"ok": True}


@route("POST", "/api/reproductor/volumen")
def volumen(req):
    if not reproductor.R.vivo():
        raise ApiError(409, "No hay nada sonando: elige una canción primero.")
    _hacer(reproductor.volumen, req.body.get("valor"))
    return 200, {"ok": True}


@route("POST", "/api/reproductor/buscar")
def buscar(req):
    if not reproductor.R.vivo():
        raise ApiError(409, "No hay nada sonando.")
    _hacer(reproductor.buscar, req.body.get("segundos"))
    return 200, {"ok": True}


@route("GET", "/api/reproductor/cola")
def cola(req):
    return 200, {"cola": reproductor.cola()}


@route("POST", "/api/reproductor/cola/anadir")
def cola_anadir(req):
    ids = req.body.get("ids")
    if not isinstance(ids, list) or not ids or not all(isinstance(i, str) for i in ids):
        raise ApiError(400, "faltan las canciones (ids)")
    n = _hacer(reproductor.anadir, ids, req.body.get("siguiente") is True, req.cfg())
    return 200, {"anadidas": n}


@route("POST", "/api/reproductor/cola/quitar")
def cola_quitar(req):
    if not reproductor.R.vivo():
        raise ApiError(409, "No hay nada sonando.")
    _hacer(reproductor.quitar, req.body.get("indice"))
    return 200, {"ok": True}


@route("POST", "/api/reproductor/cola/saltar")
def cola_saltar(req):
    if not reproductor.R.vivo():
        raise ApiError(409, "No hay nada sonando.")
    _hacer(reproductor.saltar, req.body.get("indice"))
    return 200, {"ok": True}


@route("POST", "/api/reproductor/cola/mover")
def cola_mover(req):
    if not reproductor.R.vivo():
        raise ApiError(409, "No hay nada sonando.")
    _hacer(reproductor.mover, req.body.get("indice"), req.body.get("delta"))
    return 200, {"ok": True}


@route("GET", "/api/reproductor/letra")
def letra(req):
    return 200, _hacer(reproductor.letra_actual, req.cfg())
