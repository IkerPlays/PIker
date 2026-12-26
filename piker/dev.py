"""Modo Dev: registros, servicios y una consola de comandos permitidos. Desactivado por defecto ([dev] enabled = true).

La consola NO es una terminal: solo ejecuta comandos de una lista cerrada, sin shell y sin argumentos libres.
Para una terminal normal, usa la de Raspberry Pi OS.
"""
import subprocess

UNIDADES = ("piker", "piker-oled", "piker-sensor")
MAX_SALIDA = 20000

COMANDOS = {
    "temperatura": ["vcgencmd", "measure_temp"],
    "alimentacion": ["vcgencmd", "get_throttled"],
    "i2c": ["i2cdetect", "-y", "1"],
    "discos": ["lsblk", "-o", "NAME,SIZE,FSTYPE,LABEL,MOUNTPOINT,TRAN"],
    "red": ["ip", "-brief", "addr"],
    "espacio": ["df", "-h", "/"],
    "memoria": ["free", "-h"],
    "encendida": ["uptime"],
    "audio": ["pactl", "info"],
    "usb": ["lsusb"],
    "wifi": ["nmcli", "-t", "-f", "ACTIVE,SSID,SIGNAL", "device", "wifi"],
    "kernel": ["uname", "-a"],
}


def _run(cmd, run=subprocess.run, timeout=15):
    try:
        r = run(cmd, capture_output=True, text=True, timeout=timeout)
    except FileNotFoundError:
        return 127, "", "%s no esta instalado en este equipo" % cmd[0]
    except (OSError, subprocess.SubprocessError) as e:
        return 1, "", str(e)
    return r.returncode, r.stdout or "", r.stderr or ""


def _cortar(txt):
    return txt if len(txt) <= MAX_SALIDA else txt[-MAX_SALIDA:]


def comando(nombre, run=subprocess.run):
    cmd = COMANDOS.get(nombre) if isinstance(nombre, str) else None
    if not cmd:
        return None
    rc, out, err = _run(cmd, run)
    return {"comando": " ".join(cmd), "codigo": rc, "salida": _cortar(out + (("\n" + err) if err.strip() else ""))}


def servicios(run=subprocess.run):
    res = []
    for u in UNIDADES:
        rc, out, _ = _run(["systemctl", "is-active", u + ".service"], run)
        res.append({"unidad": u, "estado": out.strip() or ("desconocido" if rc else "active")})
    return res


def reiniciar(unidad, run=subprocess.run):
    if unidad not in UNIDADES:
        return False, "servicio no valido"
    rc, out, err = _run(["systemctl", "restart", unidad + ".service"], run)
    return rc == 0, "" if rc == 0 else (err or out).strip()[:200]


def registro(unidad, lineas=100, run=subprocess.run):
    if unidad not in UNIDADES:
        return None
    n = lineas if isinstance(lineas, int) and not isinstance(lineas, bool) else 100
    n = max(10, min(500, n))
    rc, out, err = _run(["journalctl", "-u", unidad + ".service", "-n", str(n), "--no-pager", "-o", "short"], run)
    if rc != 0 and not out:
        return {"unidad": unidad, "texto": (err or "no se pudo leer el registro").strip()[:300]}
    return {"unidad": unidad, "texto": _cortar(out)}
