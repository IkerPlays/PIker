"""Chat largo con la IA local: las conversaciones se guardan en la Pi (estado/chats.json) y se pueden retomar, renombrar, borrar y exportar.
Nada sale de esta Pi."""
import threading
import time
import uuid

from . import config
from .voz import ia

MAX_CONVERSACIONES = 60
MAX_MENSAJES = 500
CERROJO = threading.RLock()


def _ruta(env=None):
    return config.state_file("chats.json", env)


def _leer(env=None):
    d = config.read_json(_ruta(env))
    if not isinstance(d, dict) or not isinstance(d.get("conversaciones"), list):
        return {"conversaciones": []}
    return {"conversaciones": [c for c in d["conversaciones"] if isinstance(c, dict) and isinstance(c.get("id"), str) and isinstance(c.get("mensajes"), list)]}


def _guardar(d, env=None):
    d["conversaciones"] = sorted(d["conversaciones"], key=lambda c: c.get("actualizada", 0), reverse=True)[:MAX_CONVERSACIONES]
    config.write_json(_ruta(env), d)


def _buscar(d, id_):
    return next((c for c in d["conversaciones"] if c["id"] == id_), None)


def listar(env=None):
    with CERROJO:
        return [{"id": c["id"], "titulo": c.get("titulo", "Sin título"), "actualizada": c.get("actualizada", 0), "mensajes": len(c["mensajes"])}
                for c in sorted(_leer(env)["conversaciones"], key=lambda c: c.get("actualizada", 0), reverse=True)]


def crear(titulo="", env=None, ahora=time.time):
    with CERROJO:
        d = _leer(env)
        c = {"id": uuid.uuid4().hex[:12], "titulo": (config.clean_text(titulo, 60) if titulo else "") or "Conversación nueva", "creada": ahora(), "actualizada": ahora(), "mensajes": []}
        d["conversaciones"].append(c)
        _guardar(d, env)
        return c["id"]


def ver(id_, env=None):
    with CERROJO:
        c = _buscar(_leer(env), id_)
        return None if c is None else dict(c)


def borrar(id_, env=None):
    with CERROJO:
        d = _leer(env)
        n = len(d["conversaciones"])
        d["conversaciones"] = [c for c in d["conversaciones"] if c["id"] != id_]
        if len(d["conversaciones"]) == n:
            return False
        _guardar(d, env)
        return True


def renombrar(id_, titulo, env=None):
    titulo = config.clean_text(titulo, 60)
    if not titulo:
        raise ValueError("el título no puede estar vacío")
    with CERROJO:
        d = _leer(env)
        c = _buscar(d, id_)
        if c is None:
            return False
        c["titulo"] = titulo
        _guardar(d, env)
        return True


def _titulo_de(texto):
    t = " ".join(str(texto).split())
    return (t[:40] + "…") if len(t) > 40 else t


def enviar(id_, texto, cp, env=None, preguntar=ia.conversar, ahora=time.time):
    """Añade la pregunta, consulta a la IA con el historial y guarda la respuesta. Devuelve (ok, mensaje_de_la_ia_o_error).
    Si la IA falla, la pregunta se queda guardada para no perder lo escrito."""
    texto = str(texto or "").strip()[:4000]
    if not texto:
        raise ValueError("falta el texto")
    with CERROJO:
        d = _leer(env)
        c = _buscar(d, id_)
        if c is None:
            raise KeyError(id_)
        if len(c["mensajes"]) >= MAX_MENSAJES:
            raise OverflowError("la conversación es demasiado larga: empieza una nueva")
        if not c["mensajes"] and c.get("titulo") in ("", "Conversación nueva"):
            c["titulo"] = _titulo_de(texto)
        c["mensajes"].append({"rol": "user", "texto": texto, "ts": ahora()})
        c["actualizada"] = ahora()
        _guardar(d, env)
        historial = [{"role": "user" if m["rol"] == "user" else "assistant", "content": m["texto"]} for m in c["mensajes"]]
    ok, r = preguntar(historial, config.get(cp, "voz", "ollama_url"), config.get(cp, "voz", "ollama_model"))      # fuera del cerrojo: tarda
    if ok:
        with CERROJO:
            d = _leer(env)
            c = _buscar(d, id_)
            if c is not None:
                c["mensajes"].append({"rol": "assistant", "texto": r, "ts": ahora()})
                c["actualizada"] = ahora()
                _guardar(d, env)
    return ok, r


def exportar(id_, env=None):
    c = ver(id_, env)
    if c is None:
        return None
    lineas = ["# " + c.get("titulo", "Conversación"), ""]
    for m in c["mensajes"]:
        lineas.append(("Tú: " if m["rol"] == "user" else "PIker: ") + m["texto"])
        lineas.append("")
    return "\n".join(lineas)
