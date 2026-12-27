from . import config, salud, sysinfo
from .server import METER, route


@route("GET", "/api/salud")
def estado(req):
    alertas = salud.evaluar(sysinfo.snapshot(METER), req.cfg())
    return 200, {"nivel": salud.nivel(alertas), "alertas": alertas}
