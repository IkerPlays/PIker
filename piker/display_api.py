"""Rutas de pantalla: ajustes (modo noche, brillo, salvapantallas, gestos) y fotos."""
from urllib.parse import unquote

from . import config, display
from .server import ApiError, Raw, route


@route("GET", "/api/pantalla")
def estado(req):
    d = display.estado_pantalla(req.cfg())
    d["brillo_real"] = display.tiene_brillo()
    return 200, d


@route("POST", "/api/pantalla")
def cambiar(req):
    if not req.body:
        raise ApiError(400, "no hay nada que cambiar")
    errores = display.guardar(req.body)
    if errores:
        raise ApiError(400, "; ".join(errores))
    nota = ""
    if "brillo" in req.body and display.tiene_brillo():
        ok, nota = display.poner_brillo(req.body["brillo"])
    d = display.estado_pantalla(req.cfg())
    d["nota"] = nota
    return 200, d


@route("GET", "/api/fotos")
def fotos(req):
    return 200, {"fotos": display.listar_fotos(display.carpeta_fotos(req.cfg()))}


@route("GET", "/api/foto")
def foto(req):
    r = display.leer_foto(display.carpeta_fotos(req.cfg()), unquote(req.query.get("n", "")))
    if not r:
        raise ApiError(404, "foto no encontrada")
    return 200, Raw(*r)
