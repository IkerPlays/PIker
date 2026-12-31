"""Pi-Apps (https://github.com/Botspot/pi-apps): tienda de aplicaciones para Raspberry Pi. Se instala con su instalador oficial,
que NO funciona como root: se ejecuta con el usuario normal (el del escritorio) y deja Pi-Apps en ~/pi-apps."""
import os
import platform
import pwd
import subprocess
import sys
import tempfile
import urllib.request

from . import apps, trabajos

URL = "https://raw.githubusercontent.com/Botspot/pi-apps/master/install"
COPIA = "/root/pi-apps-install.sh"                 # copia del instalador, para que puedas revisarlo
MAX_BYTES = 200 * 1024


def usuario():
    return os.environ.get("PIKER_USUARIO") or os.environ.get("SUDO_USER") or apps._usuario_sesion()


def carpeta(user=None):
    user = user or usuario()
    try:
        return os.path.join(pwd.getpwnam(user).pw_dir, "pi-apps") if user else None
    except KeyError:
        return None


def compatible(maquina=None):
    return (maquina or platform.machine()).lower() in ("aarch64", "arm64", "armv7l", "armv8l", "armhf")


def estado(env=None, run=subprocess.run, user=None, maquina=None):
    user = user or usuario()
    c = carpeta(user)
    t = trabajos.estado("pipapps", env, run)
    return {"usuario": user, "compatible": compatible(maquina), "instalado": bool(c and os.path.isfile(os.path.join(c, "gui"))),
            "trabajo": {"estado": t["estado"], "registro": t["registro"][-15:]}}


def lanzar(env=None, run=subprocess.run, user=None, maquina=None):
    user = user or usuario()
    if not user:
        return False, "No encuentro el usuario del escritorio."
    if not compatible(maquina):
        return False, "Pi-Apps solo funciona en Raspberry Pi (procesador ARM)."
    return trabajos.lanzar("pipapps", [sys.executable or "/usr/bin/python3", "-m", "piker.pipapps", "instalar"], env, run)


def abrir(run=subprocess.Popen, user=None):
    user = user or usuario()
    c = carpeta(user)
    if not c or not os.path.isfile(os.path.join(c, "gui")):
        return False, "Pi-Apps no está instalado."
    uid = pwd.getpwnam(user).pw_uid
    cmd = [os.path.join(c, "gui")]
    if os.geteuid() == 0:
        cmd = ["runuser", "-u", user, "--", "env", "XDG_RUNTIME_DIR=/run/user/%d" % uid, "DISPLAY=:0", "WAYLAND_DISPLAY=wayland-0"] + cmd
    try:
        run(cmd, start_new_session=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, stdin=subprocess.DEVNULL)
    except OSError as e:
        return False, "No pude abrirlo: %s" % e
    return True, "Abriendo Pi-Apps…"


# ---- lo que hace el trabajo (corre como root, fuera del servidor) ----

def descargar(abrir_url=urllib.request.urlopen, destino=COPIA):
    with abrir_url(URL, timeout=60) as r:
        datos = r.read(MAX_BYTES + 1)
    if len(datos) > MAX_BYTES or not datos.startswith(b"#!/bin/bash"):
        raise ValueError("El instalador descargado no tiene el aspecto esperado: no lo ejecuto.")
    with open(destino, "wb") as f:
        f.write(datos)
    os.chmod(destino, 0o644)
    return destino


def instalar(run=subprocess.run, user=None, descargar_fn=descargar, maquina=None):
    user = user or usuario()
    if not user or user == "root":
        return False, "No hay un usuario normal para instalar Pi-Apps."
    if not compatible(maquina):
        return False, "Pi-Apps solo funciona en Raspberry Pi (procesador ARM)."
    c = carpeta(user)
    if c and os.path.isfile(os.path.join(c, "gui")):
        return True, "Pi-Apps ya estaba instalado."
    try:
        ruta = descargar_fn()
    except (OSError, ValueError) as e:
        return False, "No pude descargar el instalador de Pi-Apps: %s" % e
    print("==> Instalando Pi-Apps para %s (copia del instalador: %s)" % (user, ruta), flush=True)
    # una copia legible para el usuario (el instalador oficial no admite root y no puede leer /root)
    tmp = tempfile.NamedTemporaryFile("wb", prefix="pi-apps-install-", suffix=".sh", delete=False, dir="/tmp")
    try:
        with open(ruta, "rb") as f:
            tmp.write(f.read())
        tmp.close()
        os.chmod(tmp.name, 0o755)
        uid = pwd.getpwnam(user).pw_uid
        try:
            os.chown(tmp.name, uid, -1)
        except OSError:
            os.chmod(tmp.name, 0o755)            # sin poder cambiar el dueno, basta con que cualquiera pueda leerlo
        r = run(["runuser", "-u", user, "--", "bash", tmp.name], timeout=3600)
    finally:
        try:
            os.remove(tmp.name)
        except OSError:
            pass
    if r.returncode != 0:
        return False, "El instalador de Pi-Apps terminó con error (código %s). Mira el registro." % r.returncode
    return True, "Pi-Apps instalado en %s." % c


def main(argv):
    if len(argv) < 2 or argv[1] != "instalar":
        print("Uso: python3 -m piker.pipapps instalar", file=sys.stderr)
        return 2
    ok, msg = instalar()
    print(msg)
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv))
