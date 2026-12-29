"""Trabajos largos (actualizar, instalar aplicaciones): se lanzan con systemd-run para que corran FUERA del servidor de PIker,
con permisos completos y sin morir si PIker se reinicia a mitad. bin/piker-trabajo apunta su estado y su registro."""
import os
import re
import subprocess
import time

from . import config

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WRAPPER = os.path.join(ROOT, "bin", "piker-trabajo")
NOMBRE = re.compile(r"[a-z0-9-]{1,30}")
MAX_SEGUNDOS = 3 * 3600                                # un trabajo «en marcha» mas viejo que esto se da por muerto


def _rutas(nombre, env=None):
    return config.state_file("trabajo-%s.json" % nombre, env), config.state_file("trabajo-%s.log" % nombre, env)


def estado(nombre, env=None, run=subprocess.run, ahora=time.time):
    """{estado: nada|en_marcha|ok|error, inicio, fin, registro: [ultimas lineas]}"""
    if not NOMBRE.fullmatch(nombre):
        raise ValueError("nombre de trabajo no válido")
    ruta, log = _rutas(nombre, env)
    d = config.read_json(ruta)
    d = d if isinstance(d, dict) and d.get("estado") in ("en_marcha", "ok", "error") else {"estado": "nada"}
    if d["estado"] == "en_marcha":
        vieja = ahora() - float(d.get("inicio") or 0) > MAX_SEGUNDOS
        try:
            r = run(["systemctl", "is-active", "piker-trabajo-%s.service" % nombre], capture_output=True, text=True, timeout=5)
            muerto = r.stdout.strip() not in ("active", "activating", "deactivating") and ahora() - float(d.get("inicio") or 0) > 15
        except (OSError, subprocess.SubprocessError):
            muerto = False
        if vieja or muerto:
            d = {"estado": "error", "codigo": -1, "inicio": d.get("inicio"), "fin": None, "mensaje": "el trabajo se interrumpió"}
    try:
        with open(log, "r", encoding="utf-8", errors="replace") as f:
            lineas = [re.sub(r"[\x00-\x08\x0b-\x1f\x7f]", "", l.rstrip())[:300] for l in f.readlines()[-40:]]
    except OSError:
        lineas = []
    d["registro"] = lineas
    return d


def en_marcha(nombre, env=None, run=subprocess.run):
    return estado(nombre, env, run)["estado"] == "en_marcha"


def lanzar(nombre, comando, env=None, run=subprocess.run):
    """Lanza `comando` (lista de argumentos construida por PIker, nunca por el usuario). Devuelve (ok, mensaje)."""
    if not NOMBRE.fullmatch(nombre):
        raise ValueError("nombre de trabajo no válido")
    if en_marcha(nombre, env, run):
        return False, "ya hay un trabajo «%s» en marcha" % nombre
    ruta, _ = _rutas(nombre, env)
    cmd = ["systemd-run", "--unit=piker-trabajo-%s" % nombre, "--collect", "--quiet", "--nice=10",
           "--setenv=PIKER_STATE_DIR=%s" % config.state_dir(env), "--setenv=PYTHONPATH=%s" % ROOT,
           WRAPPER, nombre, "--"] + [str(c) for c in comando]
    previo = config.read_json(ruta)
    config.write_json(ruta, {"estado": "en_marcha", "inicio": time.time()})       # antes de lanzar: asi el trabajo puede acabar y apuntar su resultado sin que lo pisemos
    try:
        r = run(cmd, capture_output=True, text=True, timeout=15)
        fallo = None if r.returncode == 0 else "no pude lanzar el trabajo: %s" % ((r.stderr or "").strip()[:200] or "error")
    except (OSError, subprocess.SubprocessError) as e:
        fallo = "no pude lanzar el trabajo (¿systemd-run?): %s" % e
    if fallo:
        if isinstance(previo, dict):
            config.write_json(ruta, previo)
        else:
            try:
                os.remove(ruta)
            except OSError:
                pass
        return False, fallo
    return True, "en marcha"
