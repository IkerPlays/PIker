"""Rutas del chat largo con la IA local."""
from . import chat, config
from .server import ApiError, Raw, route
from .voz import entrada


def _id(req, de_donde):
    v = de_donde.get("id") if isinstance(de_donde, dict) else None
    if not isinstance(v, str) or not v or len(v) > 40:
        raise ApiError(400, "falta el id de la conversación")
    return v


@route("GET", "/api/chat")
def lista(req):
    return 200, {"conversaciones": chat.listar()}


@route("POST", "/api/chat/nueva")
def nueva(req):
    return 200, {"id": chat.crear(req.body.get("titulo") or "")}


@route("GET", "/api/chat/ver")
def ver(req):
    c = chat.ver(_id(req, req.query))
    if c is None:
        raise ApiError(404, "esa conversación no existe")
    return 200, c


@route("POST", "/api/chat/enviar")
def enviar(req):
    id_ = _id(req, req.body)
    try:
        ok, r = chat.enviar(id_, req.body.get("texto"), req.cfg())
    except KeyError:
        raise ApiError(404, "esa conversación no existe")
    except ValueError as e:
        raise ApiError(400, str(e))
    except OverflowError as e:
        raise ApiError(409, str(e))
    if not ok:
        raise ApiError(503, r)
    return 200, {"respuesta": r}


@route("POST", "/api/chat/borrar")
def borrar(req):
    if not chat.borrar(_id(req, req.body)):
        raise ApiError(404, "esa conversación no existe")
    return 200, {"ok": True}


@route("POST", "/api/chat/renombrar")
def renombrar(req):
    try:
        ok = chat.renombrar(_id(req, req.body), req.body.get("titulo"))
    except ValueError as e:
        raise ApiError(400, str(e))
    if not ok:
        raise ApiError(404, "esa conversación no existe")
    return 200, {"ok": True}


@route("GET", "/api/chat/exportar")
def exportar(req):
    t = chat.exportar(_id(req, req.query))
    if t is None:
        raise ApiError(404, "esa conversación no existe")
    return 200, Raw(t.encode("utf-8"), "text/plain; charset=utf-8")


@route("POST", "/api/chat/dictar")
def dictar(req):
    """Graba unos segundos con el micro y devuelve solo el texto (para escribir en el chat con la voz)."""
    cp = req.cfg()
    if not config.get_bool(cp, "voz", "enabled"):
        raise ApiError(403, "el asistente de voz esta desactivado: pon enabled = true en la seccion [voz] de piker.conf")
    seg = req.body.get("segundos", 8)
    if isinstance(seg, bool) or not isinstance(seg, (int, float)) or not 1 <= seg <= 30:
        raise ApiError(400, "segundos debe estar entre 1 y 30")
    ok, texto = entrada.escuchar(seg, config.get(cp, "voz", "whisper_model"), config.get(cp, "voz", "idioma"))
    if not ok:
        raise ApiError(503, texto)
    return 200, {"texto": texto}
