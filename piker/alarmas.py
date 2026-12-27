"""Alarmas y temporizadores. Se guardan en alarmas.json; el hilo de tareas llama a tick() cada pocos segundos."""
import datetime
import re
import threading
import time
import uuid

from . import config

LOCK = threading.RLock()
MAX_ELEMENTOS = 20
HORA = re.compile(r"^([01]\d|2[0-3]):[0-5]\d$")
VACIO = {"alarmas": [], "temporizadores": [], "sonando": None, "disparadas": {}}


def _ruta(env=None):
    return config.state_file("alarmas.json", env)


def _leer(env=None):
    d = config.read_json(_ruta(env), None)
    out = {k: (list(v) if isinstance(v, list) else (dict(v) if isinstance(v, dict) else v)) for k, v in VACIO.items()}
    if isinstance(d, dict):
        for k in ("alarmas", "temporizadores"):
            if isinstance(d.get(k), list):
                out[k] = [x for x in d[k] if isinstance(x, dict)]
        if isinstance(d.get("sonando"), dict):
            out["sonando"] = d["sonando"]
        if isinstance(d.get("disparadas"), dict):
            out["disparadas"] = d["disparadas"]
    return out


def _guardar(d, env=None):
    config.write_json(_ruta(env), d)


def estado(env=None):
    with LOCK:
        return _leer(env)


def _etq(s):
    return config.clean_text(s, 40)


def anadir_alarma(hora, dias, etiqueta="", env=None):
    if not isinstance(hora, str) or not HORA.match(hora):
        raise ValueError("la hora debe ser HH:MM")
    if not isinstance(dias, list) or not all(isinstance(x, int) and not isinstance(x, bool) and 0 <= x <= 6 for x in dias):
        raise ValueError("los dias deben ser numeros de 0 (lunes) a 6 (domingo)")
    with LOCK:
        d = _leer(env)
        if len(d["alarmas"]) >= MAX_ELEMENTOS:
            raise ValueError("ya hay demasiadas alarmas")
        a = {"id": uuid.uuid4().hex[:8], "hora": hora, "dias": sorted(set(dias)), "etiqueta": _etq(etiqueta), "activa": True}
        d["alarmas"].append(a)
        _guardar(d, env)
        return a


def cambiar_alarma(id_, activa, env=None):
    with LOCK:
        d = _leer(env)
        for a in d["alarmas"]:
            if a.get("id") == id_:
                a["activa"] = bool(activa)
                _guardar(d, env)
                return True
    return False


def borrar_alarma(id_, env=None):
    with LOCK:
        d = _leer(env)
        n = len(d["alarmas"])
        d["alarmas"] = [a for a in d["alarmas"] if a.get("id") != id_]
        _guardar(d, env)
        return len(d["alarmas"]) < n


def anadir_temporizador(segundos, etiqueta="", env=None, ahora=None):
    if isinstance(segundos, bool) or not isinstance(segundos, (int, float)) or segundos != segundos or not 1 <= segundos <= 86400:
        raise ValueError("los segundos deben estar entre 1 y 86400")
    with LOCK:
        d = _leer(env)
        if len(d["temporizadores"]) >= MAX_ELEMENTOS:
            raise ValueError("ya hay demasiados temporizadores")
        t = {"id": uuid.uuid4().hex[:8], "fin": (ahora or time.time()) + int(segundos), "total": int(segundos), "etiqueta": _etq(etiqueta)}
        d["temporizadores"].append(t)
        _guardar(d, env)
        return t


def cancelar_temporizador(id_, env=None):
    with LOCK:
        d = _leer(env)
        n = len(d["temporizadores"])
        d["temporizadores"] = [t for t in d["temporizadores"] if t.get("id") != id_]
        _guardar(d, env)
        return len(d["temporizadores"]) < n


def tick(env=None, ahora=None, dt=None):
    """Dispara lo que toque. Devuelve la lista de textos de lo que ha empezado a sonar ahora mismo."""
    ahora = ahora or time.time()
    dt = dt or datetime.datetime.fromtimestamp(ahora)
    nuevos = []
    with LOCK:
        d = _leer(env)
        cambiado = False
        hoy = dt.strftime("%Y-%m-%d")
        hhmm = dt.strftime("%H:%M")
        d["disparadas"] = {k: v for k, v in d["disparadas"].items() if v == hoy}              # solo se recuerda lo de hoy
        for a in d["alarmas"]:
            if a.get("activa") and a.get("hora") == hhmm and dt.weekday() in a.get("dias", []) and d["disparadas"].get(a.get("id")) != hoy:
                d["disparadas"][a["id"]] = hoy
                texto = a.get("etiqueta") or "Alarma %s" % hhmm
                if not d["sonando"]:
                    d["sonando"] = {"tipo": "alarma", "id": a["id"], "texto": texto, "desde": ahora}
                nuevos.append(texto)
                cambiado = True
        quedan = []
        for t in d["temporizadores"]:
            if t.get("fin", 0) <= ahora:
                texto = t.get("etiqueta") or "Temporizador terminado"
                if not d["sonando"]:
                    d["sonando"] = {"tipo": "temporizador", "id": t.get("id"), "texto": texto, "desde": ahora}
                nuevos.append(texto)
                cambiado = True
            else:
                quedan.append(t)
        d["temporizadores"] = quedan
        if d["sonando"] and ahora - float(d["sonando"].get("desde", ahora)) > 600:           # nadie la paro en 10 min: se calla sola
            d["sonando"] = None
            cambiado = True
        if cambiado:
            _guardar(d, env)
    return nuevos


def parar(env=None):
    with LOCK:
        d = _leer(env)
        hubo = d["sonando"] is not None
        d["sonando"] = None
        _guardar(d, env)
        return hubo


def posponer(minutos=5, env=None, ahora=None):
    with LOCK:
        d = _leer(env)
        s = d["sonando"]
        d["sonando"] = None
        _guardar(d, env)
    if not s:
        return None
    return anadir_temporizador(int(max(1, min(60, minutos))) * 60, "Pospuesta: " + str(s.get("texto", ""))[:30], env, ahora)


def siguiente(env=None, ahora=None, dt=None):
    """Lo proximo que va a sonar: {'texto', 'faltan_s'} o None. Para la mini pantalla."""
    ahora = ahora or time.time()
    dt = dt or datetime.datetime.fromtimestamp(ahora)
    d = estado(env)
    cand = [{"texto": t.get("etiqueta") or "Temporizador", "faltan_s": max(0, int(t.get("fin", 0) - ahora))} for t in d["temporizadores"]]
    for a in d["alarmas"]:
        if not a.get("activa") or not a.get("dias"):
            continue
        h, m = int(a["hora"][:2]), int(a["hora"][3:])
        for off in range(0, 8):
            c = (dt + datetime.timedelta(days=off)).replace(hour=h, minute=m, second=0, microsecond=0)
            if c > dt and c.weekday() in a["dias"]:
                cand.append({"texto": a.get("etiqueta") or "Alarma %s" % a["hora"], "faltan_s": int((c - dt).total_seconds())})
                break
    return min(cand, key=lambda x: x["faltan_s"]) if cand else None
