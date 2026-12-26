"""Saludo de bienvenida: primera vez, vuelta a encender y momento del día.

Todo es inyectable (reloj, identificador de arranque, rutas) para poder probarlo sin una Pi.
"""
import configparser
import datetime
import json
import os
import re
import tempfile

BOOT_ID_FILE = "/proc/sys/kernel/random/boot_id"


def parte_del_dia(hora):
    """6-11 -> dia, 12-19 -> tarde, 20-5 -> noche (con su saludo)."""
    if 6 <= hora < 12:
        return "dia", "Buenos días"
    if 12 <= hora < 20:
        return "tarde", "Buenas tardes"
    return "noche", "Buenas noches"


def limpiar_nombre(nombre):
    """Quita caracteres de control y recorta. Vacio si no queda nada."""
    s = re.sub(r"[\x00-\x1f\x7f]", "", str(nombre or "")).strip()
    return s[:40]


def nombre_de_usuario(config_path=None, env=None):
    """Nombre para el saludo: [user] name del config; si falta, el usuario del sistema con mayuscula inicial."""
    env = os.environ if env is None else env
    path = config_path or env.get("PIKER_CONFIG", "/etc/piker/piker.conf")
    cp = configparser.ConfigParser()
    try:
        cp.read(path, encoding="utf-8")
        n = limpiar_nombre(cp.get("user", "name", fallback=""))
    except (configparser.Error, OSError, UnicodeError):
        n = ""
    if n:
        return n
    login = limpiar_nombre(env.get("USER") or env.get("LOGNAME") or "")
    return login[:1].upper() + login[1:] if login else "amigo"


def ajustes_sonido(config_path=None, env=None):
    """[boot] sound (true/false) y volume (0 a 1) del config. Por defecto: sonido suave activado a 0,22."""
    env = os.environ if env is None else env
    path = config_path or env.get("PIKER_CONFIG", "/etc/piker/piker.conf")
    cp = configparser.ConfigParser()
    try:
        cp.read(path, encoding="utf-8")
        activo = cp.getboolean("boot", "sound", fallback=True)
        vol = cp.getfloat("boot", "volume", fallback=0.22)
    except (configparser.Error, OSError, UnicodeError, ValueError):
        activo, vol = True, 0.22
    if vol != vol:                                   # NaN
        vol = 0.22
    return {"activo": bool(activo), "volumen": round(min(1.0, max(0.0, vol)), 3)}


def leer_boot_id(path=BOOT_ID_FILE):
    try:
        with open(path, encoding="utf-8") as f:
            return f.read().strip()
    except OSError:
        return ""


def _leer_estado(path):
    try:
        with open(path, encoding="utf-8") as f:
            d = json.load(f)
        return d if isinstance(d, dict) else {}
    except (OSError, ValueError, UnicodeError):
        return {}


def _guardar_estado(path, estado):
    """Escritura atomica. Si no se puede escribir (disco de solo lectura), el saludo sigue funcionando."""
    try:
        os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
        fd, tmp = tempfile.mkstemp(dir=os.path.dirname(path) or ".", prefix=".estado-")
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(estado, f)
        os.replace(tmp, path)
        return True
    except OSError:
        return False


def saludo(ahora=None, state_path=None, boot_id=None, config_path=None, env=None):
    """Datos para la pantalla de bienvenida.

    Devuelve {"tipo": "primera"|"otra", "linea1": ..., "linea2": ..., "parte": "dia"|"tarde"|"noche", "nombre": ...}.
    Recargar la pagina durante el mismo arranque no cuenta como «otra vez»: se recuerda por boot_id.
    """
    env = os.environ if env is None else env
    ahora = ahora or datetime.datetime.now()
    state_path = state_path or env.get("PIKER_STATE", "/var/lib/piker/estado.json")
    boot_id = leer_boot_id() if boot_id is None else boot_id
    estado = _leer_estado(state_path)
    if not estado.get("visto"):
        tipo = "primera"
    elif boot_id and estado.get("boot_id") == boot_id:
        tipo = estado.get("tipo") if estado.get("tipo") in ("primera", "otra") else "otra"
    else:
        tipo = "otra"
    if estado.get("boot_id") != boot_id or not estado.get("visto"):
        _guardar_estado(state_path, {"visto": True, "boot_id": boot_id, "tipo": tipo, "ultimo": ahora.isoformat(timespec="seconds")})
    nombre = nombre_de_usuario(config_path, env)
    parte, momento = parte_del_dia(ahora.hour)
    return {
        "tipo": tipo,
        "nombre": nombre,
        "linea1": ("Bienvenido, " if tipo == "primera" else "Bienvenido de nuevo, ") + nombre,
        "linea2": momento + ", " + nombre,
        "parte": parte,
        "sonido": ajustes_sonido(config_path, env),
    }
