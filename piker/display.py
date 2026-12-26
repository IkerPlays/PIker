"""Pantalla: modo noche (horario o manual), brillo, salvapantallas y fotos.

Los ajustes que se cambian desde el panel se guardan en ajustes.json (en el directorio de estado), porque
/etc/piker/piker.conf es solo del usuario y el servicio no puede escribirlo. Ese archivo manda sobre el config.
"""
import datetime
import glob
import os
import re
import shutil
import subprocess

from . import config

MODOS_NOCHE = ("auto", "on", "off")
EXT_FOTO = {".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".png": "image/png", ".webp": "image/webp", ".gif": "image/gif"}
MAX_FOTO = 8 * 1024 * 1024
NOMBRE_FOTO = re.compile(r"^[^/\\\x00]{1,200}$")


def ajustes_path(env=None):
    return config.state_file("ajustes.json", env)


def ajustes(cp, env=None):
    """Ajustes efectivos = config + lo guardado desde el panel (validado: un archivo roto nunca rompe nada)."""
    a = {
        "noche": config.get(cp, "display", "night_mode") if config.get(cp, "display", "night_mode") in MODOS_NOCHE else "auto",
        "noche_desde": config.get_int(cp, "display", "night_from", 0, 23),
        "noche_hasta": config.get_int(cp, "display", "night_to", 0, 23),
        "noche_nivel": config.get_int(cp, "display", "night_level", 10, 100),
        "brillo": config.get_int(cp, "display", "brightness", 5, 100),
        "salvapantallas": config.get_bool(cp, "saver", "enabled"),
        "salvapantallas_min": config.get_int(cp, "saver", "after_minutes", 1, 120),
        "gestos": config.get_bool(cp, "gestures", "enabled"),
        "borde_px": config.get_int(cp, "gestures", "edge_px", 10, 200),
    }
    g = config.read_json(ajustes_path(env), {})
    if isinstance(g, dict):
        if g.get("noche") in MODOS_NOCHE:
            a["noche"] = g["noche"]
        for k, lo, hi in (("brillo", 5, 100), ("noche_nivel", 10, 100), ("salvapantallas_min", 1, 120)):
            v = g.get(k)
            if isinstance(v, (int, float)) and not isinstance(v, bool) and v == v:
                a[k] = int(max(lo, min(hi, v)))
        if isinstance(g.get("salvapantallas"), bool):
            a["salvapantallas"] = g["salvapantallas"]
        if isinstance(g.get("gestos"), bool):
            a["gestos"] = g["gestos"]
    return a


def guardar(cambios, env=None):
    """Guarda solo claves conocidas y validas. Devuelve la lista de errores (vacia = todo bien)."""
    errores, nuevo = [], {}
    for k, v in cambios.items():
        if k == "noche":
            if v in MODOS_NOCHE:
                nuevo[k] = v
            else:
                errores.append("noche debe ser auto, on u off")
        elif k in ("brillo", "noche_nivel", "salvapantallas_min"):
            lo, hi = {"brillo": (5, 100), "noche_nivel": (10, 100), "salvapantallas_min": (1, 120)}[k]
            if isinstance(v, bool) or not isinstance(v, (int, float)) or v != v or not lo <= v <= hi:
                errores.append("%s debe estar entre %d y %d" % (k, lo, hi))
            else:
                nuevo[k] = int(v)
        elif k in ("salvapantallas", "gestos"):
            if isinstance(v, bool):
                nuevo[k] = v
            else:
                errores.append("%s debe ser true o false" % k)
        else:
            errores.append("ajuste desconocido: %s" % k)
    if nuevo and not errores:
        actual = config.read_json(ajustes_path(env), {})
        actual = actual if isinstance(actual, dict) else {}
        actual.update(nuevo)
        config.write_json(ajustes_path(env), actual)
    return errores


def noche_activa(modo, hora, desde, hasta):
    if modo == "on":
        return True
    if modo == "off" or desde == hasta:
        return False
    return desde <= hora < hasta if desde < hasta else (hora >= desde or hora < hasta)


def estado_pantalla(cp, env=None, ahora=None):
    a = ajustes(cp, env)
    ahora = ahora or datetime.datetime.now()
    a["noche_activa"] = noche_activa(a["noche"], ahora.hour, a["noche_desde"], a["noche_hasta"])
    return a


# ---- brillo real de la pantalla (si el hardware lo permite) ----

def _brightnessctl(run=subprocess.run, which=shutil.which):
    return which("brightnessctl")


def poner_brillo(pct, run=subprocess.run, which=shutil.which):
    """Cambia el brillo de la retroiluminacion. Devuelve (ok, mensaje). Muchas pantallas HDMI no lo permiten."""
    pct = int(max(5, min(100, pct)))
    bc = _brightnessctl(run, which)
    if not bc:
        return False, "no hay control de brillo en este equipo (instala brightnessctl o usa los botones de la pantalla)"
    try:
        r = run([bc, "set", "%d%%" % pct], capture_output=True, text=True, timeout=5)
    except (OSError, subprocess.SubprocessError) as e:
        return False, str(e)[:200]
    return (r.returncode == 0), ("" if r.returncode == 0 else (r.stderr or r.stdout or "no se pudo").strip()[:200])


def tiene_brillo(which=shutil.which, glob_=glob.glob):
    return bool(which("brightnessctl") and glob_("/sys/class/backlight/*"))


# ---- fotos del salvapantallas ----

def carpeta_fotos(cp, env=None):
    d = config.get(cp, "saver", "photos_dir")
    return d or os.path.join(os.path.expanduser("~"), "Imágenes", "PIker")


def listar_fotos(carpeta, limite=300):
    try:
        nombres = sorted(n for n in os.listdir(carpeta) if os.path.splitext(n)[1].lower() in EXT_FOTO and not n.startswith("."))
    except OSError:
        return []
    out = []
    for n in nombres:
        p = os.path.join(carpeta, n)
        if os.path.isfile(p) and not os.path.islink(p):
            out.append(n)
            if len(out) >= limite:
                break
    return out


def leer_foto(carpeta, nombre):
    """(bytes, tipo) o None. Solo archivos de imagen directos de la carpeta: nada de rutas, enlaces ni archivos enormes."""
    if not isinstance(nombre, str) or not NOMBRE_FOTO.match(nombre) or nombre in (".", ".."):
        return None
    ext = os.path.splitext(nombre)[1].lower()
    if ext not in EXT_FOTO:
        return None
    p = os.path.join(carpeta, nombre)
    try:
        if os.path.islink(p) or not os.path.isfile(p) or os.path.getsize(p) > MAX_FOTO:
            return None
        if os.path.realpath(os.path.dirname(p)) != os.path.realpath(carpeta):
            return None
        with open(p, "rb") as f:
            return f.read(), EXT_FOTO[ext]
    except OSError:
        return None
