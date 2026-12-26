"""Rutas de la OLED: estado y avisos cortos que se muestran a pantalla completa."""
import time

from . import config
from .server import ApiError, route


@route("GET", "/api/oled/estado")
def estado(req):
    e = config.read_json(config.state_file("oled-estado.json"), {}) or {}
    cp = req.cfg()
    return 200, {"activada": config.get_bool(cp, "oled", "enabled"), "ok": e.get("ok"), "mensaje": e.get("mensaje", "sin datos del servicio"),
                 "chip": config.get(cp, "oled", "chip"), "direccion": config.get(cp, "oled", "address"), "altura": config.get_int(cp, "oled", "height")}


@route("POST", "/api/oled/aviso")
def aviso(req):
    texto = config.clean_text(req.body.get("texto"), 120)
    if not texto:
        raise ApiError(400, "falta el texto")
    try:
        seg = float(req.body.get("segundos", 5))
    except (TypeError, ValueError):
        raise ApiError(400, "segundos no valido")
    if seg != seg or not 1 <= seg <= 30:
        raise ApiError(400, "segundos debe estar entre 1 y 30")
    try:
        config.write_json(config.state_file("oled-aviso.json"), {"texto": texto, "hasta": time.time() + seg})
    except OSError as e:
        raise ApiError(500, "no se pudo guardar el aviso: %s" % e.strerror)
    return 200, {"ok": True}
