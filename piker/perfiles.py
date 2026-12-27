"""Perfiles: cada persona elige su nombre, su color y los widgets que quiere ver en el Modo Kiosko."""
import re
import threading
import unicodedata

from . import config

LOCK = threading.Lock()
ACENTOS = {"azul": "#8ea2ff", "violeta": "#b48cff", "verde": "#4fd1a5", "naranja": "#ffb86b", "rosa": "#ff8fb8"}
WIDGETS = ("reloj", "ambiente", "musica", "alarmas", "pihole", "sistema", "tiempo", "notas")
MAX_PERFILES = 8


def _por_defecto(cp):
    ws = [w.strip() for w in config.get(cp, "kiosko", "widgets").split(",") if w.strip() in WIDGETS]
    return {"activo": "principal", "perfiles": {"principal": {"nombre": "Principal", "acento": "azul", "widgets": ws or list(WIDGETS)}}}


def _slug(nombre):
    t = unicodedata.normalize("NFKD", nombre.lower())
    t = "".join(c for c in t if not unicodedata.combining(c))
    return re.sub(r"[^a-z0-9]+", "-", t).strip("-")[:20] or "perfil"


def _limpiar(d, cp):
    """Deja solo perfiles validos; si el fichero esta roto o vacio, vuelve al perfil por defecto."""
    base = _por_defecto(cp)
    if not isinstance(d, dict) or not isinstance(d.get("perfiles"), dict):
        return base
    perfiles = {}
    for k, v in d["perfiles"].items():
        if not isinstance(k, str) or not re.fullmatch(r"[a-z0-9-]{1,20}", k) or not isinstance(v, dict):
            continue
        nombre = config.clean_text(v.get("nombre"), 20)
        ws = [w for w in v.get("widgets", []) if w in WIDGETS] if isinstance(v.get("widgets"), list) else list(WIDGETS)
        perfiles[k] = {"nombre": nombre or k, "acento": v.get("acento") if v.get("acento") in ACENTOS else "azul", "widgets": list(dict.fromkeys(ws))}
        if len(perfiles) >= MAX_PERFILES:
            break
    if not perfiles:
        return base
    activo = d.get("activo") if d.get("activo") in perfiles else next(iter(perfiles))
    return {"activo": activo, "perfiles": perfiles}


def _ruta(env):
    return config.state_file("perfiles.json", env)


def leer(cp, env=None):
    return _limpiar(config.read_json(_ruta(env)), cp)


def _guardar(d, env):
    config.write_json(_ruta(env), d)


def activo(cp, env=None):
    d = leer(cp, env)
    p = dict(d["perfiles"][d["activo"]])
    p["id"] = d["activo"]
    p["color"] = ACENTOS[p["acento"]]
    return p


def _validar(nombre, acento, widgets):
    nombre = config.clean_text(nombre, 20)
    if not nombre:
        raise ValueError("falta el nombre")
    if acento not in ACENTOS:
        raise ValueError("color no válido: " + ", ".join(ACENTOS))
    if not isinstance(widgets, list) or any(w not in WIDGETS for w in widgets):
        raise ValueError("widgets no válidos: " + ", ".join(WIDGETS))
    return nombre, acento, list(dict.fromkeys(widgets))


def crear(cp, nombre, acento, widgets, env=None):
    nombre, acento, widgets = _validar(nombre, acento, widgets)
    with LOCK:
        d = leer(cp, env)
        if len(d["perfiles"]) >= MAX_PERFILES:
            raise ValueError("máximo %d perfiles" % MAX_PERFILES)
        base = _slug(nombre)
        pid, n = base, 1
        while pid in d["perfiles"]:
            n += 1
            pid = "%s-%d" % (base[:17], n)
        d["perfiles"][pid] = {"nombre": nombre, "acento": acento, "widgets": widgets}
        _guardar(d, env)
    return pid


def actualizar(cp, pid, nombre, acento, widgets, env=None):
    nombre, acento, widgets = _validar(nombre, acento, widgets)
    with LOCK:
        d = leer(cp, env)
        if pid not in d["perfiles"]:
            raise KeyError(pid)
        d["perfiles"][pid] = {"nombre": nombre, "acento": acento, "widgets": widgets}
        _guardar(d, env)


def borrar(cp, pid, env=None):
    with LOCK:
        d = leer(cp, env)
        if pid not in d["perfiles"]:
            raise KeyError(pid)
        if len(d["perfiles"]) <= 1:
            raise ValueError("tiene que quedar al menos un perfil")
        del d["perfiles"][pid]
        if d["activo"] == pid:
            d["activo"] = next(iter(d["perfiles"]))
        _guardar(d, env)


def activar(cp, pid, env=None):
    with LOCK:
        d = leer(cp, env)
        if pid not in d["perfiles"]:
            raise KeyError(pid)
        d["activo"] = pid
        _guardar(d, env)
