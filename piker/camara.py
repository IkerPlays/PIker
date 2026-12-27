"""Camara: foto al momento, fotos guardadas y timelapse. Usa lo que haya: rpicam-still, libcamera-still, fswebcam o ffmpeg."""
import datetime
import os
import re
import shutil
import subprocess
import tempfile
import threading
import time

from . import config

LOCK = threading.Lock()                         # la camara solo la usa una cosa a la vez
NOMBRE = re.compile(r"foto-\d{8}-\d{6}(-\d+)?\.jpg")
MAX_FOTOS = 300                                 # al pasar de aqui se borran las mas antiguas (la SD no es infinita)
TIMELAPSE = {"activo": False, "hechas": 0, "total": 0, "cada": 0, "stop": threading.Event()}


def herramienta(which=shutil.which, existe=os.path.exists):
    """Comando para hacer una foto, o None. Devuelve una funcion ruta -> lista de argumentos."""
    for exe in ("rpicam-still", "libcamera-still"):
        if which(exe):
            return lambda ruta, e=exe: [e, "-n", "-t", "400", "--width", "1280", "--height", "720", "-o", ruta]
    if which("fswebcam") and existe("/dev/video0"):
        return lambda ruta: ["fswebcam", "-q", "-r", "1280x720", "--no-banner", "-S", "3", ruta]
    if which("ffmpeg") and existe("/dev/video0"):
        return lambda ruta: ["ffmpeg", "-loglevel", "error", "-y", "-f", "v4l2", "-i", "/dev/video0", "-frames:v", "1", ruta]
    return None


def carpeta(env=None):
    return os.path.join(config.state_dir(env), "fotos")


def _es_jpeg(ruta):
    try:
        with open(ruta, "rb") as f:
            return f.read(3) == b"\xff\xd8\xff"
    except OSError:
        return False


def hacer_foto(ruta, run=subprocess.run, which=shutil.which, existe=os.path.exists):
    """Hace una foto en `ruta`. Devuelve (ok, mensaje)."""
    cmd = herramienta(which, existe)
    if not cmd:
        return False, "No encuentro la cámara (conéctala y, para una de la Pi, instala rpicam-apps; para una USB, fswebcam)."
    if not LOCK.acquire(timeout=20):
        return False, "La cámara está ocupada."
    try:
        r = run(cmd(ruta), capture_output=True, timeout=30)
    except (OSError, subprocess.SubprocessError):
        return False, "La cámara no respondió."
    finally:
        LOCK.release()
    if r.returncode != 0 or not _es_jpeg(ruta):
        return False, "No se pudo hacer la foto: ¿está la cámara bien conectada?"
    return True, ""


def foto_al_momento(run=subprocess.run, which=shutil.which, existe=os.path.exists):
    """JPEG de ahora mismo, sin guardarlo. Devuelve (ok, bytes o mensaje)."""
    d = tempfile.mkdtemp(prefix="piker-cam-")
    ruta = os.path.join(d, "f.jpg")
    try:
        ok, msg = hacer_foto(ruta, run, which, existe)
        if not ok:
            return False, msg
        with open(ruta, "rb") as f:
            return True, f.read(8 * 1024 * 1024)
    finally:
        shutil.rmtree(d, ignore_errors=True)


def guardar_foto(env=None, ahora=None, run=subprocess.run, which=shutil.which, existe=os.path.exists):
    ahora = ahora or datetime.datetime.now()
    d = carpeta(env)
    os.makedirs(d, exist_ok=True)
    base = "foto-%s" % ahora.strftime("%Y%m%d-%H%M%S")
    nombre, n = base + ".jpg", 1
    while os.path.exists(os.path.join(d, nombre)):
        n += 1
        nombre = "%s-%d.jpg" % (base, n)
    ruta = os.path.join(d, nombre)
    ok, msg = hacer_foto(ruta, run, which, existe)
    if not ok:
        try:
            os.remove(ruta)
        except OSError:
            pass
        return False, msg
    limpiar(env)
    return True, nombre


def limpiar(env=None, maximo=MAX_FOTOS):
    fs = listar(env)
    for f in fs[maximo:]:
        borrar(f["archivo"], env)


def listar(env=None):
    try:
        nombres = sorted((f for f in os.listdir(carpeta(env)) if NOMBRE.fullmatch(f)), reverse=True)
    except OSError:
        return []
    return [{"archivo": f, "bytes": os.path.getsize(os.path.join(carpeta(env), f))} for f in nombres]


def ruta_foto(nombre, env=None):
    if not isinstance(nombre, str) or not NOMBRE.fullmatch(nombre):
        return None
    p = os.path.join(carpeta(env), nombre)
    return p if os.path.isfile(p) else None


def borrar(nombre, env=None):
    p = ruta_foto(nombre, env)
    if not p:
        return False
    os.remove(p)
    return True


def _bucle_timelapse(env, cada, total, hacer):
    for _ in range(total):
        if TIMELAPSE["stop"].is_set():
            break
        ok, _msg = hacer(env)
        if ok:
            TIMELAPSE["hechas"] += 1
        if TIMELAPSE["stop"].wait(cada):
            break
    TIMELAPSE["activo"] = False


def iniciar_timelapse(env, cada, total, hacer=guardar_foto):
    """Una foto cada `cada` segundos, `total` veces, en segundo plano."""
    if TIMELAPSE["activo"]:
        return False, "Ya hay un timelapse en marcha."
    if isinstance(cada, bool) or not isinstance(cada, (int, float)) or not 5 <= cada <= 3600:
        return False, "cada debe estar entre 5 y 3600 segundos"
    if isinstance(total, bool) or not isinstance(total, int) or not 2 <= total <= MAX_FOTOS:
        return False, "total debe estar entre 2 y %d" % MAX_FOTOS
    TIMELAPSE.update(activo=True, hechas=0, total=total, cada=cada)
    TIMELAPSE["stop"].clear()
    threading.Thread(target=_bucle_timelapse, args=(env, cada, total, hacer), daemon=True).start()
    return True, ""


def parar_timelapse():
    TIMELAPSE["stop"].set()
    return TIMELAPSE["activo"]


def estado(env=None, which=shutil.which, existe=os.path.exists):
    return {"disponible": herramienta(which, existe) is not None, "fotos": len(listar(env)),
            "timelapse": {k: TIMELAPSE[k] for k in ("activo", "hechas", "total", "cada")}}
