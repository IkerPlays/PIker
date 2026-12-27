"""Diagnostico en un clic: comprueba las piezas de PIker y, si algo falla, dice por que y como arreglarlo.
Cada comprobacion devuelve {id, nombre, estado: ok|aviso|fallo|apagado|desconocido, detalle, consejo}."""
import os
import re
import shutil
import subprocess
import time

from . import audio, bluetooth, config, salud, sysinfo, wifi


def _r(id_, nombre, estado, detalle="", consejo=""):
    return {"id": id_, "nombre": nombre, "estado": estado, "detalle": detalle, "consejo": consejo}


def _run(cmd, run=subprocess.run, timeout=8):
    try:
        p = run(cmd, capture_output=True, text=True, timeout=timeout)
        return p.returncode, (p.stdout or "") + (p.stderr or "")
    except (OSError, subprocess.SubprocessError):
        return None, ""


def i2c(cp, run=subprocess.run, which=shutil.which, existe=os.path.exists):
    if not existe("/dev/i2c-1"):
        return _r("i2c", "Bus I2C", "fallo", "No existe /dev/i2c-1.", "Activa I2C: sudo raspi-config nonint do_i2c 0 y reinicia.")
    if not which("i2cdetect"):
        return _r("i2c", "Bus I2C", "aviso", "Activo, pero falta i2cdetect.", "sudo apt install i2c-tools")
    rc, out = _run(["i2cdetect", "-y", "1"], run)
    if rc is None or rc != 0:
        return _r("i2c", "Bus I2C", "aviso", "No pude leer el bus.", "Revisa que tu usuario esté en el grupo i2c.")
    vistos = set(re.findall(r"\b([0-9a-f]{2})\b", "\n".join(l.split(":", 1)[1] for l in out.splitlines() if ":" in l)))
    vistos.discard("--")
    return _r("i2c", "Bus I2C", "ok", "Dispositivos: %s." % (", ".join(sorted(vistos)) or "ninguno"), "") if vistos else \
        _r("i2c", "Bus I2C", "aviso", "El bus funciona pero no ve ningún aparato.", "Revisa los cables de la pantalla pequeña y del sensor (SDA, SCL, VCC, GND).")


def _dir_ok(vistos_texto, direccion):
    return direccion.lower().replace("0x", "").zfill(2) in vistos_texto


def oled(cp, env=None, run=subprocess.run, which=shutil.which):
    if not config.get_bool(cp, "oled", "enabled"):
        return _r("oled", "Pantalla pequeña (OLED)", "apagado", "Desactivada en piker.conf.", "")
    e = config.read_json(config.state_file("oled-estado.json", env), {}) or {}
    if e.get("ok"):
        return _r("oled", "Pantalla pequeña (OLED)", "ok", "Funciona (%s en %s)." % (config.get(cp, "oled", "chip"), config.get(cp, "oled", "address")))
    msg = e.get("mensaje") or "El servicio no ha dicho nada todavía."
    consejo = "Mira los cables (GND, VCC, SCL, SDA), que I2C esté activo y que `sudo i2cdetect -y 1` muestre 3c. Si sale corrida, prueba chip = sh1106."
    return _r("oled", "Pantalla pequeña (OLED)", "fallo", msg, consejo)


def sensor(cp, env=None):
    if not config.get_bool(cp, "sensor", "enabled"):
        return _r("sensor", "Sensor BME280", "apagado", "Desactivado en piker.conf.", "")
    e = config.read_json(config.state_file("sensor-estado.json", env), {}) or {}
    m = config.read_json(config.state_file("sensor.json", env))
    if e.get("ok") and isinstance(m, dict) and time.time() - float(m.get("ts", 0) or 0) < 600:
        return _r("sensor", "Sensor BME280", "ok", "%.1f °C, %.0f %%, %.0f hPa." % (m.get("temp_c", 0), m.get("hum_pct", 0), m.get("pres_hpa", 0)))
    return _r("sensor", "Sensor BME280", "fallo", e.get("mensaje") or "Sin medidas recientes.",
              "Comprueba los cuatro cables y que salga 76 o 77 en `sudo i2cdetect -y 1`. Si el chip es un BMP280 no mide humedad.")


def audio_(cp, run=subprocess.run):
    e = audio.estado(run=run)
    if not e.get("disponible"):
        return _r("audio", "Audio", "fallo", e.get("mensaje") or "No hay servidor de audio.", "sudo apt install pipewire-pulse y reinicia la sesión.")
    if not e["entradas"] or not any(not x.get("monitor") for x in e["entradas"]):
        return _r("audio", "Audio", "aviso", "Hay salida de audio, pero no veo micrófono.", "Conecta el adaptador USB con micrófono y mira la pestaña Audio.")
    return _r("audio", "Audio", "ok", ("Adaptador USB detectado. " if e.get("usb") else "Sin adaptador USB (se usa el integrado). ") +
              "%d salida(s), %d entrada(s)." % (len(e["salidas"]), len(e["entradas"])))


def wifi_(cp, run=subprocess.run):
    r = wifi.radio(run=run)
    if r is None:
        return _r("wifi", "Wi-Fi", "aviso", "NetworkManager no responde.", "sudo systemctl status NetworkManager")
    if not r:
        return _r("wifi", "Wi-Fi", "aviso", "El Wi-Fi está apagado.", "Enciéndelo desde la pestaña Wi-Fi.")
    a = wifi.actual(run=run)
    if a and a.get("ssid"):
        return _r("wifi", "Wi-Fi", "ok", "Conectado a %s (%s%%)." % (a["ssid"], a.get("senal", "?")))
    return _r("wifi", "Wi-Fi", "aviso", "Encendido, pero sin conexión.", "Elige una red en la pestaña Wi-Fi.")


def bluetooth_(cp, run=subprocess.run):
    a = bluetooth.adaptador(run=run)
    if not a:
        return _r("bluetooth", "Bluetooth", "aviso", "No encuentro el adaptador.", "sudo systemctl status bluetooth")
    return _r("bluetooth", "Bluetooth", "ok" if a.get("encendido") else "aviso", "Encendido." if a.get("encendido") else "Apagado.",
              "" if a.get("encendido") else "Enciéndelo desde la pestaña Bluetooth.")


def tactil(leer=lambda: open("/proc/bus/input/devices", encoding="utf-8", errors="replace").read()):
    try:
        txt = leer()
    except OSError:
        return _r("tactil", "Pantalla táctil", "desconocido", "No pude leer los dispositivos de entrada.")
    if re.search(r"touch|ft5|goodix|ili2|eGalax|wacom", txt, re.I):
        return _r("tactil", "Pantalla táctil", "ok", "Detectada.")
    return _r("tactil", "Pantalla táctil", "aviso", "No veo ninguna pantalla táctil.", "Revisa el cable USB de la táctil (suele ir aparte del HDMI).")


def camara(run=subprocess.run, which=shutil.which):
    cmd = next((c for c in ("rpicam-hello", "libcamera-hello") if which(c)), None)
    if not cmd:
        if any(os.path.exists(p) for p in ("/dev/video0", "/dev/video1")):
            return _r("camara", "Cámara", "ok", "Detectada como cámara USB.")
        return _r("camara", "Cámara", "desconocido", "No hay herramientas de cámara de Raspberry Pi ni /dev/video0.", "Conecta la cámara; si es USB debería aparecer en /dev/video0.")
    rc, out = _run([cmd, "--list-cameras"], run, 10)
    if rc == 0 and re.search(r"^\s*0\s*:", out, re.M):
        return _r("camara", "Cámara", "ok", "Detectada.")
    return _r("camara", "Cámara", "aviso", "No se ve ninguna cámara de la Pi.", "Si es USB, mira /dev/video0; si va por el cable plano, revisa que esté bien insertado.")


def alimentacion(snap, cp):
    thr = (snap.get("throttled") or {}).get("now") or []
    t = snap.get("temp_c")
    if "undervolt" in thr:
        return _r("fuente", "Fuente y temperatura", "fallo", "Fuente floja: la Pi va con poca corriente.", "Usa la fuente oficial de 27 W y un cable corto. Un SSD por USB necesita buena fuente.")
    if "throttled" in thr or "soft_temp" in thr:
        return _r("fuente", "Fuente y temperatura", "aviso", "CPU limitada por calor o corriente.", "Mejora la ventilación (disipador o ventilador).")
    return _r("fuente", "Fuente y temperatura", "ok", "Sin límites activos." + (" %.0f °C." % t if t is not None else ""))


def almacenamiento(snap, cp):
    dk, m = snap.get("disk") or {}, snap.get("mem") or {}
    partes = []
    if dk.get("pct") is not None:
        partes.append("disco al %.0f %%" % dk["pct"])
    if m.get("pct") is not None:
        partes.append("memoria al %.0f %%" % m["pct"])
    mal = [a for a in salud.evaluar(snap, cp) if a["id"] in ("disco", "memoria")]
    return _r("disco", "Disco y memoria", "aviso" if mal else "ok", ", ".join(partes).capitalize() + ".",
              "Borra copias o archivos que no uses desde la pestaña Sistema." if mal else "")


def servicios(run=subprocess.run, which=shutil.which):
    if not which("systemctl"):
        return _r("servicios", "Servicios de PIker", "desconocido", "No hay systemd.")
    mal = []
    for s in ("piker", "piker-oled", "piker-sensor"):
        rc, out = _run(["systemctl", "is-active", s + ".service"], run, 5)
        if rc is None or out.strip() not in ("active", "activating"):
            mal.append(s)
    if mal:
        return _r("servicios", "Servicios de PIker", "fallo", "Parados: %s." % ", ".join(mal), "Mira el registro en Modo Dev, o: journalctl -u %s -n 50" % mal[0])
    return _r("servicios", "Servicios de PIker", "ok", "Los tres están en marcha.")


def todo(cp, env=None, run=subprocess.run, which=shutil.which):
    snap = sysinfo.snapshot()
    comprobaciones = [
        lambda: servicios(run, which), lambda: alimentacion(snap, cp), lambda: almacenamiento(snap, cp), lambda: i2c(cp, run, which),
        lambda: oled(cp, env), lambda: sensor(cp, env), lambda: audio_(cp, run), lambda: wifi_(cp, run), lambda: bluetooth_(cp, run),
        tactil, lambda: camara(run, which),
    ]
    res = []
    for c in comprobaciones:
        try:
            res.append(c())
        except Exception as e:                              # una comprobacion rota no tumba el diagnostico
            res.append(_r("error", "Comprobación", "desconocido", "Falló: %s" % type(e).__name__))
    cuenta = {k: sum(1 for r in res if r["estado"] == k) for k in ("ok", "aviso", "fallo", "apagado", "desconocido")}
    return {"resultados": res, "resumen": cuenta, "hora": time.strftime("%Y-%m-%dT%H:%M:%S")}
