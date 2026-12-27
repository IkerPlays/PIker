"""Rutas del sensor: ultima medida, historial y resumen."""
import time

from . import config
from .sensor import history
from .server import ApiError, Raw, route

RANGOS = {"1h": 3600, "24h": 86400, "7d": 7 * 86400}


@route("GET", "/api/sensor")
def ahora(req):
    cp = req.cfg()
    est = config.read_json(config.state_file("sensor-estado.json"), {}) or {}
    m = config.read_json(config.state_file("sensor.json"))
    vieja = not isinstance(m, dict) or time.time() - float(m.get("ts", 0) or 0) > 600
    return 200, {"activado": config.get_bool(cp, "sensor", "enabled"), "ok": est.get("ok"), "mensaje": est.get("mensaje", "sin datos del servicio"),
                 "chip": est.get("chip"), "medida": None if vieja else m}


@route("GET", "/api/sensor/historial")
def historial(req):
    r = req.query.get("rango", "24h")
    if r not in RANGOS:
        raise ApiError(400, "rango debe ser 1h, 24h o 7d")
    pts = history.read(config.state_file("sensor-historial.jsonl"), time.time() - RANGOS[r])
    return 200, {"rango": r, "puntos": pts, "resumen": history.resumen(pts)}


@route("GET", "/api/sensor/csv")
def csv_(req):
    """Todas las medidas del rango en CSV (se abre con Excel o LibreOffice)."""
    r = req.query.get("rango", "7d")
    if r not in RANGOS:
        raise ApiError(400, "rango debe ser 1h, 24h o 7d")
    pts = history.read(config.state_file("sensor-historial.jsonl"), time.time() - RANGOS[r], 100000)
    filas = ["fecha,temperatura_c,humedad_pct,presion_hpa"]
    for p in pts:
        f = time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(p["ts"]))
        filas.append(",".join([f] + ["" if p.get(k) is None else str(p[k]) for k in ("temp_c", "hum_pct", "pres_hpa")]))
    return 200, Raw(("\n".join(filas) + "\n").encode("utf-8"), "text/csv; charset=utf-8")
