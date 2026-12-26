"""Estado de la Pi: temperatura, CPU, memoria, disco, tiempo encendida, red y avisos de la fuente.

Cada lectura devuelve None si no se puede (por ejemplo, en un PC sin /sys/class/thermal).
"""
import os
import shutil
import socket
import subprocess
import time


def _read(path):
    try:
        with open(path, encoding="utf-8") as f:
            return f.read()
    except (OSError, UnicodeError):
        return None


def temp_c(path="/sys/class/thermal/thermal_zone0/temp"):
    t = _read(path)
    try:
        return round(int(t.strip()) / 1000.0, 1)
    except (AttributeError, ValueError):
        return None


def mem(path="/proc/meminfo"):
    t = _read(path)
    if not t:
        return None
    v = {}
    for line in t.splitlines():
        k, _, rest = line.partition(":")
        try:
            v[k] = int(rest.split()[0])
        except (ValueError, IndexError):
            pass
    total, avail = v.get("MemTotal"), v.get("MemAvailable")
    if not total or avail is None:
        return None
    used = total - avail
    return {"total_mb": round(total / 1024), "used_mb": round(used / 1024), "pct": round(100.0 * used / total, 1)}


def disk(path="/", usage=shutil.disk_usage):
    try:
        u = usage(path)
    except OSError:
        return None
    return {"total_gb": round(u.total / 1e9, 1), "used_gb": round(u.used / 1e9, 1), "free_gb": round(u.free / 1e9, 1),
            "pct": round(100.0 * u.used / u.total, 1) if u.total else None}


def uptime_s(path="/proc/uptime"):
    t = _read(path)
    try:
        return int(float(t.split()[0]))
    except (AttributeError, ValueError, IndexError):
        return None


def local_ip():
    """IP de la red principal (no envia nada: conectar un UDP solo elige la ruta)."""
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.settimeout(0.2)
        s.connect(("192.0.2.1", 9))
        return s.getsockname()[0]
    except OSError:
        return None
    finally:
        s.close()


def parse_throttled(out):
    """'throttled=0x50005' -> lista de avisos actuales y pasados."""
    try:
        v = int(out.strip().split("=")[1], 16)
    except (AttributeError, IndexError, ValueError):
        return None
    now = [n for bit, n in ((0, "undervolt"), (1, "freq_cap"), (2, "throttled"), (3, "soft_temp")) if v >> bit & 1]
    ever = [n for bit, n in ((16, "undervolt"), (17, "freq_cap"), (18, "throttled"), (19, "soft_temp")) if v >> bit & 1]
    return {"now": now, "ever": ever}


def throttled(run=subprocess.run):
    try:
        r = run(["vcgencmd", "get_throttled"], capture_output=True, text=True, timeout=3)
    except (OSError, subprocess.SubprocessError):
        return None
    return parse_throttled(r.stdout) if r.returncode == 0 else None


class CpuMeter:
    """Porcentaje de uso de la CPU entre dos llamadas."""

    def __init__(self, path="/proc/stat"):
        self.path, self.prev = path, None

    def read(self):
        t = _read(self.path)
        try:
            vals = [int(x) for x in t.splitlines()[0].split()[1:]]
        except (AttributeError, ValueError, IndexError):
            return None
        total, idle = sum(vals), vals[3] + (vals[4] if len(vals) > 4 else 0)
        prev, self.prev = self.prev, (total, idle)
        if not prev or total <= prev[0]:
            return None
        return round(100.0 * (1 - (idle - prev[1]) / (total - prev[0])), 1)


def snapshot(meter=None):
    return {
        "hora": time.strftime("%Y-%m-%dT%H:%M:%S"),
        "temp_c": temp_c(), "cpu_pct": meter.read() if meter else None, "mem": mem(), "disk": disk(),
        "uptime_s": uptime_s(), "ip": local_ip(), "throttled": throttled(),
        "host": socket.gethostname(),
    }
