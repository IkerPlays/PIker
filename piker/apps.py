"""Aplicaciones extra (Flatpak, de Flathub). Solo se instalan las del catalogo de abajo, todas con version para ARM64 (aarch64):
el catalogo se comprobo contra Flathub. El Discord oficial NO tiene version para ARM en Linux, por eso se usa Legcord."""
import os
import pwd
import re
import shutil
import subprocess
import sys

from . import trabajos

REMOTO = "https://dl.flathub.org/repo/flathub.flatpakrepo"

# id (nuestro), nombre, flatpak, descripcion, basica (se instala con PIker)
CATALOGO = [
    {"id": "legcord", "nombre": "Discord (Legcord)", "flatpak": "app.legcord.Legcord", "basica": True,
     "texto": "Cliente de Discord: chats, servidores y voz. El Discord oficial no existe para la Pi; Legcord es un cliente alternativo que usa tu misma cuenta."},
    {"id": "vlc", "nombre": "VLC", "flatpak": "org.videolan.VLC", "basica": True, "texto": "Reproductor de vídeo y música que abre casi cualquier formato."},
    {"id": "telegram", "nombre": "Telegram", "flatpak": "org.telegram.desktop", "basica": True, "texto": "Mensajería Telegram para el escritorio."},
    {"id": "vesktop", "nombre": "Vesktop (otro Discord)", "flatpak": "dev.vencord.Vesktop", "basica": False,
     "texto": "Otro cliente de Discord, con más ajustes y plugins. Elige Legcord o este; no hace falta tener los dos."},
    {"id": "firefox", "nombre": "Firefox", "flatpak": "org.mozilla.firefox", "basica": False, "texto": "Navegador alternativo a Chromium."},
    {"id": "libreoffice", "nombre": "LibreOffice", "flatpak": "org.libreoffice.LibreOffice", "basica": False, "texto": "Documentos, hojas de cálculo y presentaciones. Ocupa más de 1 GB."},
    {"id": "gimp", "nombre": "GIMP", "flatpak": "org.gimp.GIMP", "basica": False, "texto": "Edición de imágenes."},
    {"id": "audacity", "nombre": "Audacity", "flatpak": "org.audacityteam.Audacity", "basica": False, "texto": "Grabar y editar audio."},
]
POR_ID = {a["id"]: a for a in CATALOGO}


def instaladas(run=subprocess.run, which=shutil.which):
    """Conjunto de ids flatpak instalados, o None si no hay flatpak."""
    if not which("flatpak"):
        return None
    try:
        r = run(["flatpak", "list", "--app", "--columns=application"], capture_output=True, text=True, timeout=20)
    except (OSError, subprocess.SubprocessError):
        return set()
    return {l.strip() for l in (r.stdout or "").splitlines() if l.strip()} if r.returncode == 0 else set()


def estado(run=subprocess.run, which=shutil.which, env=None):
    ins = instaladas(run, which)
    t = trabajos.estado("apps", env, run)
    return {"flatpak": ins is not None, "trabajo": {"estado": t["estado"], "registro": t["registro"][-15:]},
            "apps": [dict(a, instalada=bool(ins) and a["flatpak"] in ins) for a in CATALOGO]}


def validar(ids):
    """Lista de apps del catalogo a partir de ids; ValueError si alguno no existe (nada que no sea del catalogo llega a flatpak)."""
    if not isinstance(ids, list) or not ids or not all(isinstance(i, str) for i in ids):
        raise ValueError("faltan las aplicaciones")
    malas = [i for i in ids if i not in POR_ID]
    if malas:
        raise ValueError("aplicación desconocida: %s" % re.sub(r"[^\w.-]", "", malas[0])[:30])
    return [POR_ID[i] for i in dict.fromkeys(ids)]


def lanzar(accion, ids, env=None, run=subprocess.run):
    if accion not in ("instalar", "quitar"):
        raise ValueError("acción no válida")
    apps = validar(ids)
    return trabajos.lanzar("apps", [sys.executable or "/usr/bin/python3", "-m", "piker.apps", accion] + [a["id"] for a in apps], env, run)


def abrir(id_, run=subprocess.Popen, which=shutil.which, usuario=None, listar=subprocess.run, es_root=None):
    """Abre una app instalada, en la sesion del usuario (el servidor corre como root: se lanza con su usuario y su pantalla)."""
    a = POR_ID.get(id_) if isinstance(id_, str) else None
    if not a:
        raise ValueError("aplicación desconocida")
    if not which("flatpak"):
        return False, "Flatpak no está instalado"
    if a["flatpak"] not in (instaladas(listar, which) or set()):
        return False, "%s no está instalada" % a["nombre"]
    usuario = usuario or os.environ.get("PIKER_USUARIO") or _usuario_sesion()
    cmd = ["flatpak", "run", a["flatpak"]]
    if (os.geteuid() == 0 if es_root is None else es_root) and usuario:
        uid = pwd.getpwnam(usuario).pw_uid
        cmd = ["runuser", "-u", usuario, "--", "env", "XDG_RUNTIME_DIR=/run/user/%d" % uid, "DISPLAY=:0", "WAYLAND_DISPLAY=wayland-0"] + cmd
    try:
        run(cmd, start_new_session=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, stdin=subprocess.DEVNULL)
    except OSError as e:
        return False, "No pude abrirla: %s" % e
    return True, "Abriendo %s…" % a["nombre"]


def _usuario_sesion():
    """Primer usuario normal (uid 1000+), que es quien usa el escritorio de la Pi."""
    for u in pwd.getpwall():
        if 1000 <= u.pw_uid < 60000 and u.pw_shell not in ("/usr/sbin/nologin", "/bin/false"):
            return u.pw_name
    return None


# ---- lo que hace el trabajo (corre como root, fuera del servidor) ----

def instalar(apps, run=subprocess.run, which=shutil.which):
    """Instala cada app por separado: si una falla, las demas siguen. Devuelve (ok_todas, [mensajes])."""
    if not which("flatpak"):
        run(["apt-get", "install", "-y", "flatpak"])
    run(["flatpak", "remote-add", "--if-not-exists", "flathub", REMOTO])
    ya = instaladas(run, which) or set()
    ok, msgs = True, []
    for a in apps:
        if a["flatpak"] in ya:
            msgs.append("%s: ya estaba instalada" % a["nombre"])
            continue
        print("==> Instalando %s (%s)" % (a["nombre"], a["flatpak"]), flush=True)
        r = run(["flatpak", "install", "-y", "--noninteractive", "flathub", a["flatpak"]])
        if r.returncode == 0:
            msgs.append("%s: instalada" % a["nombre"])
        else:
            ok = False
            msgs.append("%s: FALLÓ (¿sin internet o sin espacio?)" % a["nombre"])
    return ok, msgs


def quitar(apps, run=subprocess.run):
    ok, msgs = True, []
    for a in apps:
        r = run(["flatpak", "uninstall", "-y", "--noninteractive", a["flatpak"]])
        ok = ok and r.returncode == 0
        msgs.append("%s: %s" % (a["nombre"], "quitada" if r.returncode == 0 else "FALLÓ"))
    return ok, msgs


def main(argv):
    if len(argv) < 3 or argv[1] not in ("instalar", "quitar"):
        print("Uso: python3 -m piker.apps instalar|quitar --basicas | id [id...]", file=sys.stderr)
        return 2
    ids = [a["id"] for a in CATALOGO if a["basica"]] if argv[2] == "--basicas" else argv[2:]
    try:
        apps = validar(ids)
    except ValueError as e:
        print(e, file=sys.stderr)
        return 2
    ok, msgs = (instalar if argv[1] == "instalar" else quitar)(apps)
    print("\n".join(msgs))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv))
