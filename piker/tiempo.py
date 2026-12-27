"""El tiempo (Open-Meteo, sin clave ni cuenta). Es opcional y esta apagado por defecto: al activarlo, y solo entonces, PIker
envia a open-meteo.com las coordenadas que tu pongas (nada mas). La respuesta se guarda 30 minutos para no repetir peticiones."""
import json
import time
import urllib.error
import urllib.request

from . import config

URL = "https://api.open-meteo.com/v1/forecast"
CACHE_S = 1800
CODIGOS = {0: "Despejado", 1: "Casi despejado", 2: "Nubes y claros", 3: "Nublado", 45: "Niebla", 48: "Niebla con escarcha",
           51: "Llovizna", 53: "Llovizna", 55: "Llovizna fuerte", 61: "Lluvia débil", 63: "Lluvia", 65: "Lluvia fuerte",
           71: "Nieve débil", 73: "Nieve", 75: "Nieve fuerte", 80: "Chubascos", 81: "Chubascos", 82: "Chubascos fuertes",
           95: "Tormenta", 96: "Tormenta con granizo", 99: "Tormenta con granizo"}


def ajustes(env=None):
    d = config.read_json(config.state_file("tiempo-ajustes.json", env), {}) or {}
    try:
        lat, lon = float(d.get("lat")), float(d.get("lon"))
        ok = -90 <= lat <= 90 and -180 <= lon <= 180
    except (TypeError, ValueError):
        lat = lon = None
        ok = False
    return {"activo": d.get("activo") is True and ok, "lat": lat if ok else None, "lon": lon if ok else None,
            "nombre": config.clean_text(d.get("nombre"), 30)}


def guardar(activo, lat, lon, nombre, env=None):
    try:
        lat, lon = round(float(lat), 2), round(float(lon), 2)                 # 2 decimales (~1 km): no hace falta mas precision
    except (TypeError, ValueError):
        raise ValueError("latitud y longitud deben ser números")
    if not (-90 <= lat <= 90 and -180 <= lon <= 180) or lat != lat or lon != lon:
        raise ValueError("coordenadas fuera de rango")
    config.write_json(config.state_file("tiempo-ajustes.json", env), {"activo": bool(activo), "lat": lat, "lon": lon, "nombre": config.clean_text(nombre, 30)})
    try:
        import os
        os.remove(config.state_file("tiempo.json", env))                       # otra ciudad: la cache de la anterior ya no vale
    except OSError:
        pass


def _num(v):
    return round(v, 1) if isinstance(v, (int, float)) and not isinstance(v, bool) else None


def _interpretar(d):
    c, dia = d.get("current") or {}, d.get("daily") or {}
    code = c.get("weather_code")
    dias = []
    for i, f in enumerate((dia.get("time") or [])[:3]):
        def g(k):
            v = dia.get(k) or []
            return _num(v[i]) if i < len(v) else None
        dias.append({"fecha": str(f)[:10], "max": g("temperature_2m_max"), "min": g("temperature_2m_min"), "lluvia_pct": g("precipitation_probability_max")})
    return {"temp_c": _num(c.get("temperature_2m")), "viento_kmh": _num(c.get("wind_speed_10m")), "estado": CODIGOS.get(code, "—"), "dias": dias}


def obtener(env=None, ahora=None, abrir=urllib.request.urlopen):
    """{ok, datos, ts, vieja} o {ok: False, mensaje}. Usa la cache si tiene menos de 30 minutos."""
    a = ajustes(env)
    if not a["activo"]:
        return {"ok": False, "mensaje": "El tiempo está desactivado."}
    ahora = ahora or time.time()
    ruta = config.state_file("tiempo.json", env)
    c = config.read_json(ruta)
    if isinstance(c, dict) and isinstance(c.get("datos"), dict) and ahora - float(c.get("ts", 0) or 0) < CACHE_S:
        return {"ok": True, "datos": c["datos"], "ts": c["ts"], "vieja": False}
    url = "%s?latitude=%.2f&longitude=%.2f&current=temperature_2m,weather_code,wind_speed_10m&daily=temperature_2m_max,temperature_2m_min,precipitation_probability_max&timezone=auto&forecast_days=3" % (URL, a["lat"], a["lon"])
    try:
        with abrir(urllib.request.Request(url, headers={"User-Agent": "PIker"}), timeout=8) as r:
            datos = _interpretar(json.loads(r.read(100000).decode("utf-8", "replace")))
        config.write_json(ruta, {"datos": datos, "ts": ahora})
        return {"ok": True, "datos": datos, "ts": ahora, "vieja": False}
    except (OSError, ValueError, AttributeError):
        if isinstance(c, dict) and isinstance(c.get("datos"), dict):          # sin internet: se enseña lo ultimo que habia
            return {"ok": True, "datos": c["datos"], "ts": c.get("ts"), "vieja": True}
        return {"ok": False, "mensaje": "No pude consultar el tiempo (¿hay internet?)."}
