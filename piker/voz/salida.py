"""Hablar: Piper si hay una voz configurada; si no, espeak-ng."""
import os
import shutil
import subprocess


def _limpio(t):
    return "".join(c for c in str(t) if c.isprintable())[:600]


def hablar(texto, piper_model="", run=subprocess.run, which=shutil.which):
    texto = _limpio(texto).strip()
    if not texto:
        return False, "No hay nada que decir."
    try:
        if piper_model and os.path.isfile(piper_model) and which("piper") and which("aplay"):
            p = run(["piper", "--model", piper_model, "--output-raw"], input=texto.encode(), capture_output=True, timeout=30)
            if p.returncode == 0 and p.stdout:
                a = run(["aplay", "-q", "-r", "22050", "-f", "S16_LE", "-t", "raw", "-"], input=p.stdout, capture_output=True, timeout=60)
                return a.returncode == 0, "" if a.returncode == 0 else "aplay falló"
        motor = which("espeak-ng") or which("espeak")
        if not motor:
            return False, "No hay voz: instala espeak-ng (sudo apt install espeak-ng)."
        r = run([motor, "-v", "es", "-s", "150", "--", texto], capture_output=True, timeout=60)
        return r.returncode == 0, "" if r.returncode == 0 else "espeak falló"
    except (OSError, subprocess.SubprocessError):
        return False, "No pude hablar."


def disponible(piper_model="", which=shutil.which):
    return bool((piper_model and os.path.isfile(piper_model) and which("piper")) or which("espeak-ng") or which("espeak"))
