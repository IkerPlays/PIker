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
