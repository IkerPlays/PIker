"""Servidor de medios (Jellyfin): detecta si esta instalado y en marcha, y dice donde abrirlo desde otro aparato."""
import shutil
import subprocess

from . import sysinfo

PUERTO = 8096


def estado(run=subprocess.run, which=shutil.which, ip=sysinfo.local_ip):
    if not which("systemctl"):
        return {"instalado": False, "activo": False, "url": None}
    try:
        r = run(["systemctl", "is-active", "jellyfin.service"], capture_output=True, text=True, timeout=5)
        txt = (r.stdout or "").strip()
    except (OSError, subprocess.SubprocessError):
        txt = ""
    try:
        e = run(["systemctl", "cat", "jellyfin.service"], capture_output=True, text=True, timeout=5)
        instalado = e.returncode == 0
    except (OSError, subprocess.SubprocessError):
        instalado = False
    activo = txt == "active"
    direccion = ip()
    return {"instalado": instalado, "activo": activo, "url": "http://%s:%d" % (direccion, PUERTO) if instalado and direccion else None}


def accion(que, run=subprocess.run):
    """Arranca o para el servidor (no hace falta tenerlo siempre encendido: gasta CPU y calor)."""
    if que not in ("start", "stop"):
        return False, "acción no válida"
    try:
        r = run(["systemctl", que, "jellyfin.service"], capture_output=True, text=True, timeout=30)
    except (OSError, subprocess.SubprocessError):
        return False, "No pude hablar con systemd."
    return r.returncode == 0, "" if r.returncode == 0 else ((r.stderr or "error").strip()[:200])
