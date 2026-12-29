"""Actualizador: mira que hay que actualizar (PIker, Pi-hole, aplicaciones y paquetes del sistema) y, en automatico, lo descarga e instala.

Reparto de trabajo (por los permisos del servicio):
  * El SERVIDOR solo lee el estado (actualizaciones.json) y, cada cierto tiempo y al arrancar, lanza el trabajo «actualizar» con systemd-run.
  * El TRABAJO (python3 -m piker.actualizador ciclo) corre como root fuera del servicio: consulta, descarga e instala, y va apuntando el progreso.
  * Una ventana (bin/piker-actualizador-aviso) mira el estado cada 30 s y abre el panel «Actualizaciones» cuando hay algo."""
import fcntl
import os
import re
import shutil
import subprocess
import sys
import time

from . import config, sucesos, system, trabajos

COMPONENTES = {"piker": "PIker", "pihole": "Pi-hole", "apps": "Aplicaciones", "sistema": "Sistema (paquetes de Raspberry Pi OS)"}
ARRANQUE = time.time()
LANZADO = {"t": None}                                # cuando se lanzo la ultima comprobacion desde este servidor
ENTORNO_APT = dict(os.environ, DEBIAN_FRONTEND="noninteractive", LC_ALL="C")


def _ruta(env=None):
    return config.state_file("actualizaciones.json", env)


def _run(cmd, run, timeout=120, env=None):
    try:
        r = run(cmd, capture_output=True, text=True, timeout=timeout, **({"env": env} if env else {}))
    except (OSError, subprocess.SubprocessError) as e:
        return None, str(e)
    return r.returncode, ((r.stdout or "") + (r.stderr or "")).strip()


def ajustes(cp):
    comps = [c.strip() for c in config.get(cp, "actualizar", "componentes").split(",") if c.strip() in COMPONENTES]
    return {"automatico": config.get_bool(cp, "actualizar", "automatico"), "revisar_min": config.get_int(cp, "actualizar", "revisar_min", 1, 1440),
            "abrir_panel": config.get_bool(cp, "actualizar", "abrir_panel"), "componentes": comps}


# ---------- revisar ----------

def _item(id_, detalle, cuantos):
    return {"id": id_, "nombre": COMPONENTES[id_], "detalle": detalle[:300], "cuantos": cuantos, "estado": "pendiente", "msg": ""}


def revisar_piker(run=subprocess.run):
    r = system.hay_actualizacion(run)
    if "error" in r:
        return None, "PIker: " + r["error"]
    if not r.get("nuevas"):
        return None, None
    cambios = "; ".join(r.get("cambios", [])[:3])
    return _item("piker", "%d cambio(s) nuevo(s)%s" % (r["nuevas"], (": " + cambios) if cambios else ""), r["nuevas"]), None


def revisar_pihole(run=subprocess.run, which=shutil.which):
    if not which("pihole"):
        return None, None
    rc, out = _run(["pihole", "-v"], run, 30)
    if rc is None:
        return None, "Pi-hole: no pude consultar su versión"
    nuevas = []
    for m in re.finditer(r"(Core|Web|FTL|Pi-hole)\b[^\n]*?version is\s+v?([\w.\-]+)\s*\(Latest:\s*v?([\w.\-]+)\)", out, re.I):
        if m.group(3).lower() not in ("n/a", "", "unknown") and m.group(2) != m.group(3):
            nuevas.append("%s %s -> %s" % (m.group(1), m.group(2), m.group(3)))
    return (_item("pihole", ", ".join(nuevas), len(nuevas)), None) if nuevas else (None, None)


def revisar_apps(run=subprocess.run, which=shutil.which):
    if not which("flatpak"):
        return None, None
    rc, out = _run(["flatpak", "remote-ls", "--updates", "--columns=application,name"], run, 90)
    if rc != 0:
        return None, "Aplicaciones: no pude consultar Flathub (%s)" % (out.splitlines()[-1][:100] if out else "sin respuesta")
    nombres = [(l.split("\t") + [""])[1] or l.split("\t")[0] for l in out.splitlines() if l.strip()]
    return (_item("apps", ", ".join(nombres[:6]) + ("…" if len(nombres) > 6 else ""), len(nombres)), None) if nombres else (None, None)


def revisar_sistema(run=subprocess.run, which=shutil.which):
    if not which("apt-get"):
        return None, None
    rc, out = _run(["apt-get", "update", "-qq"], run, 240, ENTORNO_APT)
    aviso = None if rc == 0 else "Sistema: apt update falló (¿sin internet?); se usa la lista anterior"
    rc, out = _run(["apt", "list", "--upgradable"], run, 60, ENTORNO_APT)
    if rc is None:
        return None, aviso or "Sistema: no pude consultar los paquetes"
    pkgs = [l.split("/")[0] for l in out.splitlines() if "[upgradable" in l]
    if not pkgs:
        return None, aviso
    return _item("sistema", "%d paquete(s): %s%s" % (len(pkgs), ", ".join(pkgs[:6]), "…" if len(pkgs) > 6 else ""), len(pkgs)), aviso


def revisar(cp, run=subprocess.run, which=shutil.which):
    """(items pendientes, avisos)"""
    quiere = ajustes(cp)["componentes"]
    fn = {"piker": lambda: revisar_piker(run), "pihole": lambda: revisar_pihole(run, which), "apps": lambda: revisar_apps(run, which),
          "sistema": lambda: revisar_sistema(run, which)}
    items, avisos = [], []
    for c in COMPONENTES:
        if c not in quiere:
            continue
        try:
            it, av = fn[c]()
        except Exception as e:                                        # una comprobacion rota no tumba las demas
            it, av = None, "%s: %s" % (COMPONENTES[c], type(e).__name__)
        if it:
            items.append(it)
        if av:
            avisos.append(av)
    return items, avisos


# ---------- aplicar ----------

def aplicar_item(id_, cp, env=None, run=subprocess.run, which=shutil.which):
    """Descarga e instala una cosa. Devuelve (ok, mensaje, hay_que_reiniciar_piker)."""
    if id_ == "piker":
        try:
            system.make_backup(cp, env)                                # copia de seguridad antes de tocar PIker
        except Exception:
            pass
        ok, antes, despues, msg = system.update(run)
        if not ok:
            return False, msg, False
        if antes != despues:
            instalador = os.path.join(system.ROOT, "install.sh")
            if os.path.isfile(instalador):
                rc, out = _run(["bash", instalador, "--rapido"], run, 600)
                if rc != 0:
                    return False, "Se bajó la versión nueva pero falló install.sh: %s" % (out.splitlines()[-1][:150] if out else "sin salida"), True
            return True, "PIker %s -> %s" % (antes, despues), True
        return True, "PIker ya estaba al día", False
    cmds = {"pihole": (["pihole", "-up"], 1800, None),
            "apps": (["flatpak", "update", "-y", "--noninteractive"], 3600, None),
            "sistema": (["apt-get", "-y", "-o", "Dpkg::Options::=--force-confold", "upgrade"], 3600, ENTORNO_APT)}
    if id_ not in cmds:
        return False, "componente desconocido", False
    cmd, tiempo, ent = cmds[id_]
    if not which(cmd[0]):
        return False, "%s no está instalado" % cmd[0], False
    rc, out = _run(cmd, run, tiempo, ent)
    ult = out.splitlines()[-1][:150] if out else ""
    return (rc == 0), (ult or "listo") if rc == 0 else ("falló: " + ult), False


# ---------- estado y ciclo ----------

def leer(env=None):
    d = config.read_json(_ruta(env))
    if not isinstance(d, dict) or not isinstance(d.get("items"), list):
        return {"fase": "nunca", "items": [], "avisos": [], "ultima_revision": None, "reinicio_necesario": False}
    return d


def _guardar(d, env=None):
    d["ts"] = time.time()
    config.write_json(_ruta(env), d)


def ciclo(cp, env=None, aplicar=False, run=subprocess.run, which=shutil.which, reiniciar=None):
    """Revisa y, si esta en automatico (o se pide con aplicar), instala. Lo ejecuta el trabajo «actualizar»."""
    aj = ajustes(cp)
    d = leer(env)
    d.update(fase="revisando", avisos=[])
    _guardar(d, env)
    items, avisos = revisar(cp, run, which)
    d.update(items=items, avisos=avisos, ultima_revision=time.time(), fase="pendiente" if items else "al_dia")
    _guardar(d, env)
    if items and (aj["automatico"] or aplicar):
        d["fase"] = "aplicando"
        _guardar(d, env)
        reiniciar_piker = False
        for it in items:
            it["estado"] = "aplicando"
            _guardar(d, env)
            ok, msg, reinicio = aplicar_item(it["id"], cp, env, run, which)
            it.update(estado="hecho" if ok else "error", msg=msg[:300])
            reiniciar_piker = reiniciar_piker or reinicio
            sucesos.anadir("actualizacion", "%s: %s" % (it["nombre"], msg), env)
            _guardar(d, env)
        d["fase"] = "error" if any(i["estado"] == "error" for i in items) else "al_dia"
        d["reinicio_necesario"] = os.path.exists("/var/run/reboot-required")
        _guardar(d, env)
        if reiniciar_piker:                                           # lo ultimo: el estado ya esta guardado y este trabajo no depende del servicio
            (reiniciar or (lambda: _run(["systemctl", "restart", "piker.service"], run, 60)))()
    else:
        d["reinicio_necesario"] = os.path.exists("/var/run/reboot-required")
        _guardar(d, env)
    return d


# ---------- desde el servidor ----------

def estado(env=None, run=subprocess.run):
    d = leer(env)
    t = trabajos.estado("actualizar", env, run)
    d["trabajo"] = {"estado": t["estado"], "registro": t["registro"][-12:]}
    if t["estado"] == "en_marcha" and d.get("fase") == "nunca":
        d["fase"] = "revisando"
    return d


def lanzar(aplicar=False, env=None, run=subprocess.run):
    cmd = [sys.executable or "/usr/bin/python3", "-m", "piker.actualizador", "ciclo"] + (["--aplicar"] if aplicar else [])
    LANZADO["t"] = time.time()
    return trabajos.lanzar("actualizar", cmd, env, run)


def programar(cp, env=None, ahora=None, lanzar_fn=None):
    """Se llama a menudo desde las tareas: lanza la comprobacion 30 s despues de arrancar y luego cada [actualizar] revisar_min minutos."""
    t = ahora if ahora is not None else time.time()
    aj = ajustes(cp)
    if not aj["componentes"]:
        return False
    vencida = (LANZADO["t"] is None and t - ARRANQUE >= 30) or (LANZADO["t"] is not None and t - LANZADO["t"] >= aj["revisar_min"] * 60)
    if not vencida:
        return False
    ok, _ = (lanzar_fn or lanzar)(False, env)
    LANZADO["t"] = t
    return ok


def main(argv):
    cp = config.load()
    if len(argv) >= 2 and argv[1] == "ciclo":
        bloqueo = open(config.state_file("actualizador.lock"), "w")
        try:
            fcntl.flock(bloqueo, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            print("Ya hay otra comprobación en marcha")
            return 0
        d = ciclo(cp, None, aplicar="--aplicar" in argv)
        print("Fase final: %s; %d cosa(s) por actualizar/actualizadas" % (d["fase"], len(d["items"])))
        return 0 if d["fase"] != "error" else 1
    print("Uso: python3 -m piker.actualizador ciclo [--aplicar]", file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv))
