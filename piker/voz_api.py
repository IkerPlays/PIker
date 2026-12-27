"""Rutas del asistente de voz: estado, escuchar con el micro, enviar una orden escrita y hacer hablar a PIker."""
import shutil
import threading

from . import config
from .server import ApiError, route
from .voz import asistente, contexto, entrada, ia, salida

OCUPADO = threading.Lock()                       # solo una grabacion a la vez


def _activo(req):
    if not config.get_bool(req.cfg(), "voz", "enabled"):
        raise ApiError(403, "el asistente de voz esta desactivado: pon enabled = true en la seccion [voz] de piker.conf")


def _hablar_async(cp, texto):
    modelo = config.get(cp, "voz", "piper_model")
    threading.Thread(target=salida.hablar, args=(texto, modelo), daemon=True).start()


def _responder(req, texto, hablar):
    cp = req.cfg()
    r = asistente.ordenar(texto, cp, contexto.Contexto(cp))
    r["texto"] = texto
    if hablar and config.get_bool(cp, "voz", "hablar") and r["respuesta"]:
        _hablar_async(cp, r["respuesta"])
        r["hablando"] = True
    return r


@route("GET", "/api/voz")
def estado(req):
    cp = req.cfg()
    url = config.get(cp, "voz", "ollama_url")
    return 200, {"activo": config.get_bool(cp, "voz", "enabled"), "hablar": config.get_bool(cp, "voz", "hablar"),
                 "ia_activada": config.get_bool(cp, "voz", "ia"), "ia_disponible": ia.disponible(url), "modelo_ia": config.get(cp, "voz", "ollama_model"),
                 "whisper": bool(entrada.python_whisper()), "modelo_whisper": config.get(cp, "voz", "whisper_model"),
                 "microfono": bool(shutil.which("arecord")), "voz_salida": salida.disponible(config.get(cp, "voz", "piper_model")),
                 "segundos": config.get_int(cp, "voz", "segundos", 1, 15)}


@route("POST", "/api/voz/ordenar")
def ordenar(req):
    _activo(req)
    texto = req.body.get("texto")
    if not isinstance(texto, str) or not texto.strip():
        raise ApiError(400, "falta el texto")
    return 200, _responder(req, texto, req.body.get("hablar") is not False)


@route("POST", "/api/voz/escuchar")
def escuchar(req):
    _activo(req)
    cp = req.cfg()
    seg = req.body.get("segundos")
    seg = config.get_int(cp, "voz", "segundos", 1, 15) if seg is None else seg
    if isinstance(seg, bool) or not isinstance(seg, (int, float)) or not 1 <= seg <= 15:
        raise ApiError(400, "segundos debe estar entre 1 y 15")
    if not OCUPADO.acquire(blocking=False):
        raise ApiError(409, "ya estoy escuchando")
    try:
        ok, texto = entrada.escuchar(seg, config.get(cp, "voz", "whisper_model"), config.get(cp, "voz", "idioma"))
    finally:
        OCUPADO.release()
    if not ok:
        raise ApiError(503, texto)
    return 200, _responder(req, texto, True)


@route("POST", "/api/voz/hablar")
def hablar(req):
    _activo(req)
    texto = req.body.get("texto")
    if not isinstance(texto, str) or not texto.strip():
        raise ApiError(400, "falta el texto")
    ok, msg = salida.hablar(texto[:300], config.get(req.cfg(), "voz", "piper_model"))
    if not ok:
        raise ApiError(503, msg)
    return 200, {"ok": True}
