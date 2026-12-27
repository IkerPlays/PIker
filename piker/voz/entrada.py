"""Escuchar: graba con el micro (arecord) y lo pasa a texto con Whisper."""
import os
import re
import subprocess
import sys
import tempfile

VENV_PY = "/opt/piker/venv/bin/python"
MODELO = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,40}(/[A-Za-z0-9][A-Za-z0-9._-]{0,40})?$")      # «base» o «usuario/modelo»; nunca una ruta
IDIOMA = re.compile(r"^[a-z]{2,3}$")


def python_whisper(existe=os.path.exists):
    """Python que tiene faster-whisper: el del entorno de PIker si existe; si no, el del sistema (si lo trae)."""
    if existe(VENV_PY):
        return VENV_PY
    import importlib.util
    return sys.executable if importlib.util.find_spec("faster_whisper") else None


def grabar(segundos, ruta, run=subprocess.run):
    segundos = int(max(1, min(15, segundos)))
    try:
        r = run(["arecord", "-q", "-f", "S16_LE", "-r", "16000", "-c", "1", "-d", str(segundos), ruta], capture_output=True, timeout=segundos + 10)
    except FileNotFoundError:
        return False, "Falta arecord (sudo apt install alsa-utils)."
    except subprocess.SubprocessError:
        return False, "La grabación tardó demasiado."
    if r.returncode != 0:
        return False, "No pude grabar: revisa el micrófono en la pestaña Audio."
    return True, ""


def transcribir(ruta, modelo="base", idioma="es", run=subprocess.run, py=None):
    py = py or python_whisper()
    if not py:
        return False, "Falta Whisper: ejecuta  sudo /opt/piker/bin/piker-voz-instalar"
    if not MODELO.match(modelo) or ".." in modelo or not IDIOMA.match(idioma):
        return False, "Modelo o idioma no válidos en piker.conf."
    try:
        r = run([py, "-m", "piker.voz.transcribir", ruta, modelo, idioma], capture_output=True, text=True, timeout=180,
                cwd=os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
    except subprocess.SubprocessError:
        return False, "Whisper tardó demasiado."
    if r.returncode != 0:
        return False, ((r.stderr or "").strip().splitlines() or ["Whisper falló."])[-1][:200]
    return True, r.stdout.strip()


def escuchar(segundos, modelo, idioma, grabador=grabar, transcriptor=transcribir):
    d = tempfile.mkdtemp(prefix="piker-voz-")
    ruta = os.path.join(d, "voz.wav")
    try:
        ok, msg = grabador(segundos, ruta)
        if not ok:
            return False, msg
        return transcriptor(ruta, modelo, idioma)
    finally:
        try:
            os.remove(ruta)
            os.rmdir(d)
        except OSError:
            pass
