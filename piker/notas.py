"""Notas rapidas y tareas: una lista corta que se ve en el Modo Kiosko."""
import threading
import time

from . import config

LOCK = threading.Lock()
MAX = 50


def _ruta(env=None):
    return config.state_file("notas.json", env)


def listar(env=None):
    d = config.read_json(_ruta(env), [])
    out = []
    for n in d if isinstance(d, list) else []:
        if isinstance(n, dict) and isinstance(n.get("id"), int) and isinstance(n.get("texto"), str):
            out.append({"id": n["id"], "texto": n["texto"][:200], "hecha": n.get("hecha") is True, "ts": n.get("ts", 0)})
    return out[:MAX]


def _guardar(l, env):
    config.write_json(_ruta(env), l)


def anadir(texto, env=None, ahora=None):
    t = config.clean_text(texto, 200)
    if not t:
        raise ValueError("la nota está vacía")
    with LOCK:
        l = listar(env)
        if len(l) >= MAX:
            raise ValueError("máximo %d notas: borra alguna" % MAX)
        nid = max([n["id"] for n in l], default=0) + 1
        l.append({"id": nid, "texto": t, "hecha": False, "ts": round(ahora or time.time())})
        _guardar(l, env)
    return nid


def marcar(nid, hecha, env=None):
    with LOCK:
        l = listar(env)
        for n in l:
            if n["id"] == nid:
                n["hecha"] = bool(hecha)
                _guardar(l, env)
                return True
    return False


def borrar(nid, env=None):
    with LOCK:
        l = listar(env)
        r = [n for n in l if n["id"] != nid]
        if len(r) == len(l):
            return False
        _guardar(r, env)
        return True
