"""Musica: controla cualquier reproductor de la sesion (Spotify, VLC, YouTube Music en el navegador...) por MPRIS con playerctl."""
import shutil
import subprocess

ACCIONES = {"play": "play", "pausa": "pause", "alternar": "play-pause", "siguiente": "next", "anterior": "previous"}


def _pc(args, run=subprocess.run, which=shutil.which):
    exe = which("playerctl")
    if not exe:
        return None, None
    try:
        r = run([exe] + args, capture_output=True, text=True, timeout=4)
    except (OSError, subprocess.SubprocessError):
        return None, None
    return r.returncode, (r.stdout or "").strip()


def estado(run=subprocess.run, which=shutil.which):
    """{disponible, hay_reproductor, reproduciendo, titulo, artista, reproductor}"""
    if not which("playerctl"):
        return {"disponible": False, "hay_reproductor": False}
    rc, out = _pc(["metadata", "--format", "{{status}}\t{{title}}\t{{artist}}\t{{playerName}}"], run, which)
    if rc != 0 or not out:
        return {"disponible": True, "hay_reproductor": False}
    p = (out.split("\t") + ["", "", "", ""])[:4]
    return {"disponible": True, "hay_reproductor": True, "reproduciendo": p[0] == "Playing", "titulo": p[1][:120], "artista": p[2][:120], "reproductor": p[3][:30]}


def accion(nombre, run=subprocess.run, which=shutil.which):
    if nombre not in ACCIONES:
        return False, "acción no válida"
    rc, _ = _pc([ACCIONES[nombre]], run, which)
    if rc is None:
        return False, "Falta playerctl (sudo apt install playerctl)."
    return rc == 0, "" if rc == 0 else "No hay ningún reproductor abierto."
