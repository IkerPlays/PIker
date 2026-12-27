"""Registro de sucesos: una linea por cosa importante (arranque, cambios de modo, alarmas, avisos, movimiento, copias...).
Sirve para saber que paso cuando no estabas mirando. Se recorta solo para no llenar la tarjeta SD. Nunca lanza errores."""
import json
import os
import time

from . import config

MAX_LINEAS = 1500
KEEP = 1000
TIPOS = ("arranque", "modo", "alarma", "salud", "movimiento", "copia", "actualizacion", "sistema")


def _ruta(env=None):
    return config.state_file("sucesos.jsonl", env)


def anadir(tipo, texto, env=None, ahora=None):
    try:
        ruta = _ruta(env)
        os.makedirs(os.path.dirname(ruta) or ".", exist_ok=True)
        t = config.clean_text(texto, 160)
        if not t:
            return
        with open(ruta, "a", encoding="utf-8") as f:
            f.write(json.dumps({"ts": round(ahora or time.time()), "tipo": tipo if tipo in TIPOS else "sistema", "texto": t}, ensure_ascii=False) + "\n")
        if os.path.getsize(ruta) > MAX_LINEAS * 40:
            _recortar(ruta)
    except Exception:
        pass


def _recortar(ruta):
    with open(ruta, encoding="utf-8", errors="replace") as f:
        l = f.readlines()
    if len(l) <= MAX_LINEAS:
        return
    with open(ruta + ".tmp", "w", encoding="utf-8") as f:
        f.writelines(l[-KEEP:])
    os.replace(ruta + ".tmp", ruta)


def listar(n=100, tipo=None, env=None):
    """Los ultimos `n` sucesos (los mas nuevos primero), opcionalmente de un solo tipo."""
    out = []
    try:
        with open(_ruta(env), encoding="utf-8", errors="replace") as f:
            for linea in f:
                try:
                    d = json.loads(linea)
                    if isinstance(d, dict) and isinstance(d.get("ts"), (int, float)) and isinstance(d.get("texto"), str) and (not tipo or d.get("tipo") == tipo):
                        out.append({"ts": d["ts"], "tipo": d.get("tipo", "sistema"), "texto": d["texto"][:160]})
                except ValueError:
                    continue                                   # linea rota por un apagon: se ignora
    except OSError:
        return []
    return out[-max(1, min(500, n)):][::-1]
