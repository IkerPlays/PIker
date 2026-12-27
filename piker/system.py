"""Acciones del sistema: apagar, reiniciar, copias de seguridad y actualizar. Todo inyectable para probarlo sin una Pi."""
import datetime
import os
import re
import subprocess
import tarfile

from . import config

POWER = {"apagar": ["systemctl", "poweroff"], "reiniciar": ["systemctl", "reboot"]}
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def power(action, run=subprocess.run):
    """Solo acepta acciones de una lista cerrada. Devuelve (ok, mensaje)."""
    cmd = POWER.get(action)
    if not cmd:
        return False, "accion no valida"
    try:
        r = run(cmd, capture_output=True, text=True, timeout=10)
    except (OSError, subprocess.SubprocessError) as e:
        return False, "no se pudo: %s" % e
    return (r.returncode == 0), ("" if r.returncode == 0 else (r.stderr or "error").strip()[:200])


def backup_dir(cp, env=None):
    d = config.get(cp, "backup", "dir")
    return d or os.path.join(config.state_dir(env), "copias")


def make_backup(cp, env=None, now=None):
    """tar.gz con la configuracion y el estado (sin la propia carpeta de copias). Borra las mas antiguas."""
    env = os.environ if env is None else env
    now = now or datetime.datetime.now()
    dest = backup_dir(cp, env)
    os.makedirs(dest, exist_ok=True)
    name = "piker-%s.tar.gz" % now.strftime("%Y%m%d-%H%M%S")
    while os.path.exists(os.path.join(dest, name)):          # dos copias en el mismo segundo: la segunda no pisa a la primera
        now += datetime.timedelta(seconds=1)
        name = "piker-%s.tar.gz" % now.strftime("%Y%m%d-%H%M%S")
    out = os.path.join(dest, name)
    sources = [(config.path(env), "piker.conf"), (config.state_dir(env), "estado")]
    skip = os.path.realpath(dest)

    def sin_copias(ti):                       # no meter las copias dentro de la copia
        return None if os.path.realpath(os.path.join(os.path.realpath(sources[1][0]), ti.name.partition("/")[2])) in (skip,) or \
            os.path.realpath(os.path.join(os.path.realpath(sources[1][0]), ti.name.partition("/")[2])).startswith(skip + os.sep) else ti

    with tarfile.open(out, "w:gz") as tar:
        for src, arc in sources:
            if not os.path.exists(src):
                continue
            tar.add(src, arcname=arc, filter=sin_copias if arc == "estado" else None)
    keep = config.get_int(cp, "backup", "keep", 1, 100)
    viejas = sorted(f for f in os.listdir(dest) if re.fullmatch(r"piker-\d{8}-\d{6}\.tar\.gz", f))
    for f in viejas[:-keep]:
        try:
            os.remove(os.path.join(dest, f))
        except OSError:
            pass
    return {"archivo": name, "ruta": out, "bytes": os.path.getsize(out)}


def list_backups(cp, env=None):
    dest = backup_dir(cp, env)
    try:
        names = sorted((f for f in os.listdir(dest) if re.fullmatch(r"piker-\d{8}-\d{6}\.tar\.gz", f)), reverse=True)
    except OSError:
        return []
    return [{"archivo": f, "bytes": os.path.getsize(os.path.join(dest, f))} for f in names]


def _git(args, run=subprocess.run, root=ROOT):
    try:
        r = run(["git", "-C", root] + args, capture_output=True, text=True, timeout=60)
    except (OSError, subprocess.SubprocessError) as e:
        return None, str(e)
    return (r.stdout or "").strip(), ("" if r.returncode == 0 else (r.stderr or "error").strip()[:300])


def version(run=subprocess.run, root=ROOT):
    out, err = _git(["rev-parse", "--short", "HEAD"], run, root)
    return out if not err and out else None


def update(run=subprocess.run, root=ROOT):
    """git pull --ff-only: nunca pisa cambios locales ni hace merges. Devuelve (ok, antes, despues, mensaje)."""
    antes = version(run, root)
    if antes is None:
        return False, None, None, "esto no es una copia de git"
    out, err = _git(["pull", "--ff-only"], run, root)
    if err:
        return False, antes, antes, err
    despues = version(run, root)
    return True, antes, despues, ("Ya estaba actualizado" if antes == despues else "Actualizado: reinicia PIker para usar la nueva version")


# ---- restaurar, borrar y comprobar actualizaciones ----

NOMBRE_COPIA = re.compile(r"piker-\d{8}-\d{6}\.tar\.gz")
MAX_COPIA = 64 * 1024 * 1024


def ruta_copia(cp, nombre, env=None):
    """Ruta de una copia por su nombre; None si el nombre no es de una copia (nunca deja salir de la carpeta)."""
    if not isinstance(nombre, str) or not NOMBRE_COPIA.fullmatch(nombre):
        return None
    p = os.path.join(backup_dir(cp, env), nombre)
    return p if os.path.isfile(p) else None


def borrar_copia(cp, nombre, env=None):
    p = ruta_copia(cp, nombre, env)
    if not p:
        return False
    os.remove(p)
    return True


def restaurar_copia(cp, nombre, env=None):
    """Restaura configuracion y estado desde una copia. Antes hace otra copia por si te arrepientes.
    Solo acepta ficheros normales dentro de piker.conf y estado/, sin rutas absolutas ni «..» ni enlaces."""
    env = os.environ if env is None else env
    p = ruta_copia(cp, nombre, env)
    if not p:
        raise ValueError("copia no encontrada")
    if os.path.getsize(p) > MAX_COPIA:
        raise ValueError("copia demasiado grande")
    estado = os.path.realpath(config.state_dir(env))
    seguridad = make_backup(cp, env)
    dest_conf = config.path(env)
    n = 0
    with tarfile.open(p, "r:gz") as tar:
        for m in tar.getmembers():
            nom = m.name
            partes = nom.split("/")
            if nom.startswith("/") or ".." in partes or not (m.isfile() or m.isdir()):
                raise ValueError("la copia contiene algo no permitido: %s" % nom[:60])
            if nom == "piker.conf" and m.isfile():
                destino = dest_conf
            elif partes[0] == "estado" and len(partes) > 1 and partes[1] != "copias":
                destino = os.path.realpath(os.path.join(estado, *partes[1:]))
                if not destino.startswith(estado + os.sep):
                    raise ValueError("ruta no permitida")
            else:
                continue
            if m.isdir():
                os.makedirs(destino, exist_ok=True)
                continue
            os.makedirs(os.path.dirname(destino), exist_ok=True)
            with tar.extractfile(m) as f, open(destino, "wb") as o:
                o.write(f.read(MAX_COPIA))
            n += 1
    return {"restaurados": n, "copia_de_seguridad": seguridad["archivo"]}


def hay_actualizacion(run=subprocess.run, root=ROOT):
    """Mira si hay cambios nuevos sin aplicarlos: {version, nuevas, cambios[]} o {error}."""
    antes = version(run, root)
    if antes is None:
        return {"error": "esto no es una copia de git (instala con install.sh desde un clon)"}
    _, err = _git(["fetch", "--quiet"], run, root)
    if err:
        return {"version": antes, "error": "no pude consultar si hay novedades: " + err}
    n, err = _git(["rev-list", "--count", "HEAD..@{u}"], run, root)
    if err or not (n or "0").isdigit():
        return {"version": antes, "error": "no se puede comparar con la versión remota"}
    cambios = []
    if int(n):
        txt, _ = _git(["log", "--format=%s", "-n", "10", "HEAD..@{u}"], run, root)
        cambios = [l.strip()[:120] for l in (txt or "").splitlines() if l.strip()]
    return {"version": antes, "nuevas": int(n), "cambios": cambios}


def volver_atras(version_id, run=subprocess.run, root=ROOT):
    """Vuelve a una version anterior (la que habia antes de actualizar). Solo acepta un id de git corto o largo."""
    if not isinstance(version_id, str) or not re.fullmatch(r"[0-9a-f]{7,40}", version_id):
        return False, "versión no válida"
    out, err = _git(["checkout", "--quiet", version_id, "--", "piker", "web", "bin"], run, root)
    return (not err), (err or "Vuelto a la versión %s: reinicia PIker" % version_id)


def reiniciar_servicio(run=subprocess.run):
    """Reinicia PIker unos segundos despues (para dar tiempo a contestar al panel)."""
    try:
        run(["systemd-run", "--on-active=3", "systemctl", "restart", "piker.service"], capture_output=True, timeout=10)
        return True
    except (OSError, subprocess.SubprocessError):
        return False
