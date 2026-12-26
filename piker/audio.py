"""Audio (adaptador USB con jack): detectar, elegir salida y entrada, volumen y prueba de micro.

Usa `pactl` (PipeWire-Pulse en Raspberry Pi OS Bookworm) y `arecord`. Todo inyectable para probar sin Pi.
"""
import json
import re
import struct
import subprocess
import math


def _run(cmd, run=subprocess.run, timeout=10):
    try:
        r = run(cmd, capture_output=True, timeout=timeout)
    except (OSError, subprocess.SubprocessError) as e:
        return 1, b"", str(e).encode()
    out = r.stdout if isinstance(r.stdout, bytes) else (r.stdout or "").encode()
    return r.returncode, out, (r.stderr if isinstance(r.stderr, bytes) else (r.stderr or "").encode())


def _json(cmd, run):
    rc, out, _ = _run(cmd, run)
    try:
        return json.loads(out.decode("utf-8", "replace")) if rc == 0 else None
    except ValueError:
        return None


def _vol(d):
    try:
        vols = [v.get("value_percent", "0%") for v in (d.get("volume") or {}).values()]
        return int(round(sum(int(x.rstrip("%")) for x in vols) / len(vols))) if vols else None
    except (ValueError, AttributeError, TypeError):
        return None


def _normaliza(lst, default, tipo):
    out = []
    for d in lst or []:
        name = d.get("name", "")
        if tipo == "entrada" and name.endswith(".monitor"):
            continue                                         # los "monitor" son salidas grabables, no micros
        props = d.get("properties") or {}
        out.append({"nombre": name, "descripcion": d.get("description") or name, "predeterminado": name == default,
                    "volumen": _vol(d), "silencio": bool(d.get("mute")),
                    "usb": "usb" in name.lower() or props.get("device.bus") == "usb"})
    return out


def estado(run=subprocess.run):
    info = _json(["pactl", "--format=json", "info"], run)
    if info is None:
        return {"disponible": False, "salidas": [], "entradas": [], "mensaje": "No hay servidor de audio (pactl no responde)"}
    salidas = _normaliza(_json(["pactl", "--format=json", "list", "sinks"], run), info.get("default_sink_name"), "salida")
    entradas = _normaliza(_json(["pactl", "--format=json", "list", "sources"], run), info.get("default_source_name"), "entrada")
    return {"disponible": True, "salidas": salidas, "entradas": entradas,
            "usb": any(d["usb"] for d in salidas + entradas), "mensaje": ""}


def _existe(nombre, tipo, run):
    e = estado(run)
    return nombre in [d["nombre"] for d in e["salidas" if tipo == "salida" else "entradas"]]


def predeterminar(tipo, nombre, run=subprocess.run):
    if tipo not in ("salida", "entrada") or not isinstance(nombre, str) or not _existe(nombre, tipo, run):
        return False, "dispositivo no valido"
    rc, _, e = _run(["pactl", "set-default-" + ("sink" if tipo == "salida" else "source"), nombre], run)
    return rc == 0, "" if rc == 0 else e.decode("utf-8", "replace")[:200]


def volumen(tipo, nombre, pct, run=subprocess.run):
    if isinstance(pct, bool) or not isinstance(pct, (int, float)) or pct != pct:
        return False, "volumen no valido"
    pct = int(max(0, min(100, pct)))                          # nunca por encima del 100 % (distorsiona y daña altavoces)
    if not _existe(nombre, tipo, run):
        return False, "dispositivo no valido"
    rc, _, e = _run(["pactl", "set-" + ("sink" if tipo == "salida" else "source") + "-volume", nombre, "%d%%" % pct], run)
    return rc == 0, "" if rc == 0 else e.decode("utf-8", "replace")[:200]


def silenciar(tipo, nombre, valor, run=subprocess.run):
    if not _existe(nombre, tipo, run):
        return False, "dispositivo no valido"
    rc, _, e = _run(["pactl", "set-" + ("sink" if tipo == "salida" else "source") + "-mute", nombre, "1" if valor else "0"], run)
    return rc == 0, "" if rc == 0 else e.decode("utf-8", "replace")[:200]


def nivel_pcm(datos):
    """Nivel RMS de audio S16_LE mono en 0..100 (escala logaritmica: -60 dB..0 dB)."""
    n = len(datos) // 2
    if n == 0:
        return 0
    muestras = struct.unpack("<%dh" % n, datos[: n * 2])
    rms = math.sqrt(sum(s * s for s in muestras) / n)
    if rms < 1:
        return 0
    db = 20 * math.log10(rms / 32768.0)
    return int(max(0, min(100, round((db + 60) / 60 * 100))))


def probar_microfono(segundos=2, run=subprocess.run):
    """Graba unos segundos de la entrada predeterminada y devuelve el nivel de volumen (0..100)."""
    segundos = max(1, min(5, int(segundos)))
    rc, out, e = _run(["arecord", "-q", "-d", str(segundos), "-f", "S16_LE", "-r", "16000", "-c", "1", "-t", "raw"], run, timeout=segundos + 5)
    if rc != 0 or not out:
        return False, 0, (e.decode("utf-8", "replace").strip()[:200] or "no se pudo grabar")
    return True, nivel_pcm(out), ""


def probar_altavoz(run=subprocess.run):
    """Pitido corto de 440 Hz por la salida predeterminada (generado aqui, sin archivos)."""
    rate = 16000
    datos = b"".join(struct.pack("<h", int(9000 * math.sin(2 * math.pi * 440 * i / rate)) if i < rate * 0.6 else 0) for i in range(rate))
    try:
        r = run(["aplay", "-q", "-f", "S16_LE", "-r", str(rate), "-c", "1", "-t", "raw"], input=datos, capture_output=True, timeout=5)
    except (OSError, subprocess.SubprocessError) as e:
        return False, str(e)[:200]
    return r.returncode == 0, "" if r.returncode == 0 else (r.stderr or b"").decode("utf-8", "replace")[:200]
