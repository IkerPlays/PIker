"""Asistente de primer arranque: una lista de pasos con su comprobacion y una explicacion de que hacer en cada uno.
Reutiliza las comprobaciones del diagnostico. Lo ya conseguido se marca solo; lo que no tienes aun (el sensor, por ejemplo) se puede omitir."""
import os
import shutil
import subprocess

from . import config, diagnostico, sysinfo, system
from .voz import ia

PASOS = [
    ("servicios", "Servicios de PIker", "Tres servicios hacen funcionar PIker: el panel, la pantalla pequeña y el sensor. Tienen que estar en marcha.", "dev", True),
    ("fuente", "Fuente de alimentación", "Un SSD, la cámara y la pantalla piden corriente. Con la fuente oficial de 27 W y un cable corto no hay problemas.", None, True),
    ("i2c", "Bus I2C", "La pantalla pequeña y el sensor hablan con la Pi por I2C. Si no sale ningún aparato, mira los cuatro cables de cada uno: VCC, GND, SDA y SCL.", None, True),
    ("oled", "Pantalla pequeña (OLED)", "Debería aparecer en la dirección 3c. Si se ve corrida o con rayas, prueba el chip sh1106 en la pestaña Mini pantalla. Quita el plástico protector.", "oled", False),
    ("sensor", "Sensor BME280", "Mide temperatura, humedad y presión. Tiene que aparecer en la dirección 76 o 77. Si todavía no lo tienes, omite este paso.", "ambiente", False),
    ("wifi", "Wi-Fi", "Conéctate a tu red. Si usas cable, omite este paso.", "wifi", False),
    ("audio", "Audio y micrófono", "Para la voz y las alarmas. Conecta el adaptador USB y prueba el micrófono en la pestaña Audio.", "audio", False),
    ("ia", "IA local (sin internet)", "La voz contesta con una IA que corre dentro de la Pi. Se instala con: sudo /opt/piker/bin/piker-voz-instalar (descarga Whisper, Ollama y el modelo, unos 1,5 GB).", "voz", True),
    ("tactil", "Pantalla táctil", "Su cable USB va aparte del HDMI. Si no responde al tacto, revísalo.", None, False),
    ("copia", "Primera copia de seguridad", "Cuando todo esté a tu gusto, guarda una copia de la configuración para poder volver a ella.", "sistema", True),
]


def _ruta(env=None):
    return config.state_file("primeros.json", env)


def estado_guardado(env=None):
    d = config.read_json(_ruta(env), {}) or {}
    ids = {p[0] for p in PASOS}
    return {"completado": d.get("completado") is True, "omitidos": [i for i in d.get("omitidos", []) if i in ids]}


def _guardar(d, env=None):
    config.write_json(_ruta(env), d)


def omitir(id_, env=None, quitar=False):
    if id_ not in {p[0] for p in PASOS}:
        raise KeyError(id_)
    d = estado_guardado(env)
    s = set(d["omitidos"])
    (s.discard if quitar else s.add)(id_)
    d["omitidos"] = [p[0] for p in PASOS if p[0] in s]
    _guardar(d, env)


def terminar(valor=True, env=None):
    d = estado_guardado(env)
    d["completado"] = bool(valor)
    _guardar(d, env)


def _copia(cp, env):
    return diagnostico._r("copia", "Copia de seguridad", "ok" if system.list_backups(cp, env) else "aviso",
                          "Ya hay una copia." if system.list_backups(cp, env) else "Todavía no hay ninguna.", "Pulsa «Hacer copia ahora» en la pestaña Sistema.")


def _ia(cp):
    url = config.get(cp, "voz", "ollama_url")
    if not config.get_bool(cp, "voz", "ia"):
        return diagnostico._r("ia", "IA local", "aviso", "La IA está desactivada en piker.conf ([voz] ia = false).", "Pon ia = true y reinicia PIker.")
    if not ia.disponible(url):
        return diagnostico._r("ia", "IA local", "fallo", "Ollama no responde en esta Pi.", "Ejecuta: sudo /opt/piker/bin/piker-voz-instalar")
    return diagnostico._r("ia", "IA local", "ok", "Ollama responde. Modelo: %s." % config.get(cp, "voz", "ollama_model"))


def comprobar(id_, cp, snap, env=None, run=subprocess.run, which=shutil.which):
    f = {
        "servicios": lambda: diagnostico.servicios(run, which), "fuente": lambda: diagnostico.alimentacion(snap, cp),
        "i2c": lambda: diagnostico.i2c(cp, run, which), "oled": lambda: diagnostico.oled(cp, env),
        "sensor": lambda: diagnostico.sensor(cp, env), "wifi": lambda: diagnostico.wifi_(cp, run),
        "audio": lambda: diagnostico.audio_(cp, run), "ia": lambda: _ia(cp), "tactil": diagnostico.tactil, "copia": lambda: _copia(cp, env),
    }[id_]
    try:
        return f()
    except Exception as e:                                   # un paso roto no tumba la lista
        return diagnostico._r(id_, id_, "desconocido", "Falló la comprobación: %s" % type(e).__name__)


def todo(cp, env=None, run=subprocess.run, which=shutil.which):
    g = estado_guardado(env)
    snap = sysinfo.snapshot()
    pasos, hechos = [], 0
    for id_, titulo, texto, tab, _obligatorio in PASOS:
        r = comprobar(id_, cp, snap, env, run, which)
        omitido = id_ in g["omitidos"]
        listo = r["estado"] in ("ok", "apagado") or omitido
        hechos += listo
        pasos.append({"id": id_, "titulo": titulo, "texto": texto, "tab": tab, "estado": "omitido" if omitido and r["estado"] != "ok" else r["estado"],
                      "listo": listo, "detalle": r["detalle"], "consejo": r["consejo"]})
    return {"pasos": pasos, "hechos": hechos, "total": len(PASOS), "completado": g["completado"]}
