"""MQTT minimo (solo publicar, sin dependencias): manda las medidas de la Pi a un broker de tu red, por ejemplo el de Home Assistant.
Esta apagado por defecto y solo habla con el servidor que pongas en [mqtt] host. Con Home Assistant, los sensores aparecen solos."""
import json
import re
import socket
import threading
import time

from . import config, sysinfo

LOCK = threading.Lock()
ULTIMO = {"ts": 0.0, "ok": None, "mensaje": "sin enviar todavia"}


def _cadena(s):
    b = s.encode("utf-8")
    return len(b).to_bytes(2, "big") + b


def _longitud(n):
    out = bytearray()
    while True:
        d, n = n % 128, n // 128
        out.append(d | (128 if n else 0))
        if not n:
            return bytes(out)


def paquete_connect(cliente, usuario="", clave=""):
    flags = 0x02                                              # sesion limpia
    cuerpo = _cadena(cliente)
    if usuario:
        flags |= 0x80
        cuerpo += _cadena(usuario)
        if clave:
            flags |= 0x40
            cuerpo += _cadena(clave)
    var = _cadena("MQTT") + bytes([4, flags]) + (60).to_bytes(2, "big")
    cuerpo = var + cuerpo
    return b"\x10" + _longitud(len(cuerpo)) + cuerpo


def paquete_publish(tema, datos, retener=False):
    cuerpo = _cadena(tema) + datos
    return bytes([0x30 | (1 if retener else 0)]) + _longitud(len(cuerpo)) + cuerpo


def tema_valido(t):
    return bool(re.fullmatch(r"[A-Za-z0-9_-]{1,30}(/[A-Za-z0-9_-]{1,30}){0,3}", t or ""))


def enviar(host, puerto, mensajes, usuario="", clave="", cliente="piker", timeout=6, conectar=socket.create_connection):
    """Manda [(tema, texto, retener)] en una sola conexion. Devuelve (ok, mensaje)."""
    try:
        with conectar((host, puerto), timeout=timeout) as s:
            s.settimeout(timeout)
            s.sendall(paquete_connect(cliente, usuario, clave))
            r = s.recv(4)
            if len(r) < 4 or r[0] != 0x20:
                return False, "El servidor no contestó como un broker MQTT."
            if r[3] != 0:
                return False, {4: "usuario o contraseña incorrectos", 5: "no autorizado"}.get(r[3], "el broker rechazó la conexión (%d)" % r[3])
            for tema, texto, retener in mensajes:
                s.sendall(paquete_publish(tema, texto.encode("utf-8"), retener))
            s.sendall(b"\xe0\x00")                            # DISCONNECT
        return True, "Enviado (%d mensajes)." % len(mensajes)
    except (OSError, ValueError) as e:
        return False, "No pude conectar con el broker: %s" % (getattr(e, "strerror", None) or type(e).__name__)


SENSORES = [("temperatura", "Temperatura", "temp_c", "°C", "temperature"), ("humedad", "Humedad", "hum_pct", "%", "humidity"),
            ("presion", "Presión", "pres_hpa", "hPa", "pressure"), ("cpu_temp", "Temperatura de la CPU", "cpu_temp", "°C", "temperature")]


def mensajes(cp, env=None, snap=None, ahora=None):
    """Lo que se publica: un tema por medida (con retain) y, si esta activado, los avisos de Home Assistant."""
    pre = config.get(cp, "mqtt", "prefix")
    if not tema_valido(pre):
        return []
    m = config.read_json(config.state_file("sensor.json", env))
    ahora = ahora or time.time()
    valores = {}
    if isinstance(m, dict) and ahora - float(m.get("ts", 0) or 0) < 600:
        for k in ("temp_c", "hum_pct", "pres_hpa"):
            if isinstance(m.get(k), (int, float)):
                valores[k] = m[k]
    snap = snap if snap is not None else sysinfo.snapshot()
    if snap.get("temp_c") is not None:
        valores["cpu_temp"] = snap["temp_c"]
    out = []
    if config.get_bool(cp, "mqtt", "discovery"):
        for id_, nombre, clave, unidad, clase in SENSORES:
            if clave in valores:
                cfg = {"name": nombre, "unique_id": "piker_" + id_, "state_topic": "%s/%s" % (pre, id_), "unit_of_measurement": unidad,
                       "device_class": clase, "device": {"identifiers": ["piker"], "name": "PIker", "manufacturer": "Raspberry Pi"}}
                out.append(("homeassistant/sensor/piker/%s/config" % id_, json.dumps(cfg), True))
    for id_, _n, clave, _u, _c in SENSORES:
        if clave in valores:
            out.append(("%s/%s" % (pre, id_), str(round(valores[clave], 2)), True))
    return out


def paso(cp, env=None, ahora=None, conectar=socket.create_connection, sincrono=False):
    """Publica si toca (en un hilo aparte: un broker lento no debe frenar las alarmas). Devuelve True si lo intento."""
    if not config.get_bool(cp, "mqtt", "enabled"):
        return False
    host = config.get(cp, "mqtt", "host")
    ahora = ahora or time.time()
    if not host or ahora - ULTIMO["ts"] < config.get_int(cp, "mqtt", "every_s", 10, 3600):
        return False
    ULTIMO["ts"] = ahora
    msgs = mensajes(cp, env, ahora=ahora)
    if not msgs:
        ULTIMO.update(ok=None, mensaje="No hay medidas que enviar todavía.")
        return True
    args = (host, config.get_int(cp, "mqtt", "port", 1, 65535), msgs, config.get(cp, "mqtt", "user"), config.get(cp, "mqtt", "password"))

    def trabajo():
        ok, msg = enviar(*args, conectar=conectar)
        ULTIMO.update(ok=ok, mensaje=msg)
    if sincrono:
        trabajo()
    else:
        threading.Thread(target=trabajo, daemon=True).start()
    return True
