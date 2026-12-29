from . import config, pihole
from .server import ApiError, route


@route("GET", "/api/pihole")
def estado(req):
    cp = req.cfg()
    ins = pihole.instalado()
    st = pihole.estadisticas(config.get(cp, "pihole", "url"), config.get(cp, "pihole", "password")) if ins else None
    return 200, {"instalado": ins, "estadisticas": st,
                 "nota": "" if st or not ins else "Pi-hole v6 pide contraseña: ponla en [pihole] password de piker.conf para ver las estadísticas."}


@route("POST", "/api/pihole/bloqueo")
def bloqueo(req):
    activo = req.body.get("activo")
    if not isinstance(activo, bool):
        raise ApiError(400, "activo debe ser true o false")
    m = req.body.get("minutos", 0)
    if isinstance(m, bool) or not isinstance(m, (int, float)) or not 0 <= m <= 1440:
        raise ApiError(400, "minutos debe estar entre 0 y 1440")
    ok, msg = pihole.poner(activo, m)
    if not ok:
        raise ApiError(503, msg)
    return 200, {"ok": True}


@route("GET", "/api/pihole/comprobar")
def comprobar(req):
    return 200, {"pasos": pihole.comprobar()}
