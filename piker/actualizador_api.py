"""Rutas del actualizador: ver que hay pendiente, buscar ahora y actualizar ahora."""
from . import actualizador, trabajos
from .server import ApiError, route


@route("GET", "/api/actualizador")
def estado(req):
    d = actualizador.estado()
    d["ajustes"] = actualizador.ajustes(req.cfg())
    d["pendientes"] = sum(1 for i in d["items"] if i.get("estado") in ("pendiente", "aplicando"))
    return 200, d


def _lanzar(aplicar):
    ok, msg = actualizador.lanzar(aplicar)
    if not ok:
        raise ApiError(409 if "ya hay" in msg else 503, msg)
    return 200, {"ok": True}


@route("POST", "/api/actualizador/revisar")
def revisar(req):
    return _lanzar(False)


@route("POST", "/api/actualizador/aplicar")
def aplicar(req):
    return _lanzar(True)
