"""Rutas de perfiles y datos del Modo Kiosko (todo lo de los widgets en una sola llamada)."""
import time

from . import alarmas, config, musica, notas, perfiles, pihole, sysinfo, tiempo
from .server import METER, ApiError, route


def _pid(req):
    p = req.body.get("id")
    if not isinstance(p, str):
        raise ApiError(400, "falta el id del perfil")
    return p


@route("GET", "/api/perfiles")
def lista(req):
    d = perfiles.leer(req.cfg())
    return 200, {"activo": d["activo"], "perfiles": [dict(v, id=k, color=perfiles.ACENTOS[v["acento"]]) for k, v in d["perfiles"].items()],
                 "colores": perfiles.ACENTOS, "widgets": list(perfiles.WIDGETS)}


def _datos(req):
    return req.body.get("nombre"), req.body.get("acento", "azul"), req.body.get("widgets", list(perfiles.WIDGETS))


@route("POST", "/api/perfiles/crear")
def crear(req):
    try:
        return 200, {"id": perfiles.crear(req.cfg(), *_datos(req))}
    except ValueError as e:
        raise ApiError(400, str(e))


@route("POST", "/api/perfiles/actualizar")
def actualizar(req):
    try:
        perfiles.actualizar(req.cfg(), _pid(req), *_datos(req))
    except KeyError:
        raise ApiError(404, "no existe ese perfil")
    except ValueError as e:
        raise ApiError(400, str(e))
    return 200, {"ok": True}


@route("POST", "/api/perfiles/borrar")
def borrar(req):
    try:
        perfiles.borrar(req.cfg(), _pid(req))
    except KeyError:
        raise ApiError(404, "no existe ese perfil")
    except ValueError as e:
        raise ApiError(400, str(e))
    return 200, {"ok": True}


@route("POST", "/api/perfiles/activar")
def activar(req):
    try:
        perfiles.activar(req.cfg(), _pid(req))
    except KeyError:
        raise ApiError(404, "no existe ese perfil")
    return 200, {"ok": True}


@route("GET", "/api/kiosko")
def kiosko(req):
    """Todo lo que necesitan los widgets del perfil activo. Solo se calcula lo que ese perfil muestra."""
    cp = req.cfg()
    p = perfiles.activo(cp)
    ws, datos = p["widgets"], {}
    if "ambiente" in ws:
        m = config.read_json(config.state_file("sensor.json"))
        datos["ambiente"] = m if isinstance(m, dict) and time.time() - float(m.get("ts", 0) or 0) < 600 else None
    if "sistema" in ws:
        s = sysinfo.snapshot(METER)
        datos["sistema"] = {"temp_c": s["temp_c"], "cpu_pct": s["cpu_pct"], "mem": s["mem"], "ip": s["ip"]}
    if "alarmas" in ws:
        datos["alarmas"] = alarmas.siguiente()
    if "musica" in ws:
        datos["musica"] = musica.estado()
    if "tiempo" in ws:
        datos["tiempo"] = tiempo.obtener()
    if "notas" in ws:
        datos["notas"] = [n for n in notas.listar() if not n["hecha"]][:5]
    if "pihole" in ws:
        ins = pihole.instalado()
        datos["pihole"] = {"instalado": ins, "estadisticas": pihole.estadisticas(config.get(cp, "pihole", "url"), config.get(cp, "pihole", "password")) if ins else None}
    return 200, {"perfil": p, "widgets": ws, "datos": datos}
