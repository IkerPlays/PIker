from . import sucesos
from .server import ApiError, route


@route("GET", "/api/sucesos")
def lista(req):
    tipo = req.query.get("tipo") or None
    if tipo and tipo not in sucesos.TIPOS:
        raise ApiError(400, "tipo debe ser uno de: " + ", ".join(sucesos.TIPOS))
    try:
        n = int(req.query.get("n", "100"))
    except ValueError:
        raise ApiError(400, "n debe ser un número")
    return 200, {"sucesos": sucesos.listar(n, tipo), "tipos": list(sucesos.TIPOS)}
