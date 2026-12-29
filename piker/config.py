"""Configuracion comun de PIker: /etc/piker/piker.conf (o PIKER_CONFIG) con valores por defecto.

Todas las lecturas toleran archivos que faltan, rotos o con valores raros: devuelven el valor por defecto.
"""
import configparser
import os
import re

DEFAULTS = {
    ("user", "name"): "",
    ("boot", "sound"): "true",
    ("boot", "volume"): "0.22",
    ("display", "brightness"): "100",
    ("display", "night_mode"): "auto",          # auto | on | off
    ("display", "night_from"): "21",
    ("display", "night_to"): "7",
    ("display", "night_level"): "40",
    ("saver", "enabled"): "true",
    ("saver", "after_minutes"): "5",
    ("saver", "photos_dir"): "",
    ("oled", "enabled"): "true",
    ("voz", "enabled"): "true",
    ("voz", "ia"): "true",                                  # si no entiende una orden, pregunta a la IA local (Ollama)
    ("voz", "ollama_url"): "http://127.0.0.1:11434",        # solo se admite una direccion de esta misma Pi
    ("voz", "ollama_model"): "qwen2.5:1.5b",
    ("voz", "whisper_model"): "base",
    ("voz", "idioma"): "es",
    ("voz", "hablar"): "true",                              # responde en voz alta
    ("voz", "segundos"): "5",                               # cuanto escucha cada vez
    ("voz", "piper_model"): "",                             # ruta a una voz de Piper; si esta vacia se usa espeak-ng
    ("pihole", "url"): "http://127.0.0.1",                  # Pi-hole en esta misma Pi (solo se admiten direcciones locales)
    ("pihole", "password"): "",                             # solo hace falta con Pi-hole v6 para leer las estadisticas
    ("actualizar", "automatico"): "true",                    # descarga e instala solo lo que haya nuevo (PIker, Pi-hole, aplicaciones, sistema)
    ("actualizar", "revisar_min"): "30",                     # cada cuantos minutos pregunta si hay novedades (ademas de al arrancar)
    ("actualizar", "abrir_panel"): "true",                   # abre la ventana «Actualizaciones» cuando haya algo
    ("actualizar", "componentes"): "piker,pihole,apps,sistema",
    ("musica", "carpetas"): "",                              # carpetas con tu musica, separadas por comas (vacio = las habituales)
    ("musica", "volumen"): "70",                             # volumen inicial del reproductor (0-130)
    ("kiosko", "widgets"): "reloj,ambiente,musica,alarmas,pihole,sistema",
    ("oled", "height"): "64",                   # 64 o 32
    ("oled", "rotate_s"): "6",
    ("oled", "pages"): "reloj,sistema,red,wifi,bluetooth,ambiente,grafica,alarmas,salud,actualizaciones",
    ("oled", "chip"): "ssd1306",                # ssd1306 | sh1106
    ("oled", "address"): "0x3C",
    ("oled", "bus"): "1",
    ("oled", "rotate"): "false",
    ("oled", "contrast"): "120",
    ("oled", "off_from"): "-1",
    ("oled", "off_to"): "-1",
    ("sensor", "enabled"): "true",
    ("sensor", "address"): "0x76",
    ("sensor", "bus"): "1",
    ("sensor", "interval_s"): "60",
    ("sensor", "alert_temp_max"): "0",         # 0 = sin alerta
    ("sensor", "alert_temp_min"): "0",
    ("sensor", "alert_hum_max"): "0",
    ("sensor", "temp_offset"): "0",             # correccion en grados si el sensor mide caliente
    ("sd", "photos_dest"): "",
    ("backup", "dir"): "",
    ("backup", "keep"): "5",
    ("gestures", "enabled"): "true",
    ("gestures", "edge_px"): "40",
    ("dev", "enabled"): "false",
    ("health", "enabled"): "true",
    ("health", "temp_warn"): "70",
    ("health", "temp_crit"): "80",
    ("health", "disk_warn"): "90",
    ("health", "mem_warn"): "92",
    ("backup", "auto"): "true",
    ("bluetooth", "reconnect"): "true",
}


def path(env=None):
    env = os.environ if env is None else env
    return env.get("PIKER_CONFIG", "/etc/piker/piker.conf")


def load(config_path=None, env=None):
    cp = configparser.ConfigParser(interpolation=None, inline_comment_prefixes=("#",))
    try:
        cp.read(config_path or path(env), encoding="utf-8")
    except (configparser.Error, OSError, UnicodeError):
        cp = configparser.ConfigParser(interpolation=None)
    return cp


def get(cp, section, key):
    try:
        v = cp.get(section, key, fallback=None)
    except (configparser.Error, ValueError):
        v = None
    if v is None or v.strip() == "":
        return DEFAULTS.get((section, key), "")
    return v.strip()


def get_bool(cp, section, key):
    v = get(cp, section, key).lower()
    if v in ("1", "true", "yes", "si", "sí", "on"):
        return True
    if v in ("0", "false", "no", "off"):
        return False
    return DEFAULTS.get((section, key), "false").lower() in ("1", "true", "yes", "si", "on")


def get_int(cp, section, key, lo=None, hi=None):
    raw = get(cp, section, key)
    try:
        v = int(str(raw), 0)
    except ValueError:
        v = int(DEFAULTS.get((section, key), "0"), 0)
    if lo is not None:
        v = max(lo, v)
    if hi is not None:
        v = min(hi, v)
    return v


def get_float(cp, section, key, lo=None, hi=None):
    try:
        v = float(get(cp, section, key))
        if v != v:
            raise ValueError
    except ValueError:
        v = float(DEFAULTS.get((section, key), "0"))
    if lo is not None:
        v = max(lo, v)
    if hi is not None:
        v = min(hi, v)
    return v


def state_dir(env=None):
    env = os.environ if env is None else env
    return env.get("PIKER_STATE_DIR") or os.path.dirname(env.get("PIKER_STATE", "/var/lib/piker/estado.json"))


def clean_text(s, n=60):
    return re.sub(r"[\x00-\x1f\x7f]", "", str(s or "")).strip()[:n]


def state_file(name, env=None):
    return os.path.join(state_dir(env), name)


def write_json(path, obj):
    """Escritura atomica de un JSON (para que otro proceso nunca lea un archivo a medias)."""
    import json
    import tempfile
    d = os.path.dirname(path) or "."
    os.makedirs(d, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=d, prefix=".tmp-")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(obj, f, ensure_ascii=False)
        os.replace(tmp, path)
    except OSError:
        try:
            os.remove(tmp)
        except OSError:
            pass
        raise


def read_json(path, default=None):
    import json
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError, UnicodeError):
        return default
