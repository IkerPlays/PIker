"""Ruta del diagnostico: ejecuta todas las comprobaciones (tarda unos segundos)."""
from . import diagnostico
from .server import route


@route("GET", "/api/diagnostico")
def r_diagnostico(req):
    return 200, diagnostico.todo(req.cfg())
