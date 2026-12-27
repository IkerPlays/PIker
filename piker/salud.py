"""Avisos de salud del sistema: calor, disco, memoria y fuente de alimentacion."""
from . import config


def evaluar(snap, cp):
    """Lista de avisos [{id, nivel: critico|aviso, texto}] a partir de una lectura de sysinfo.snapshot()."""
    if not config.get_bool(cp, "health", "enabled"):
        return []
    out = []
    t = snap.get("temp_c")
    if t is not None:
        if t >= config.get_float(cp, "health", "temp_crit"):
            out.append({"id": "calor", "nivel": "critico", "texto": "Temperatura muy alta: %.0f C" % t})
        elif t >= config.get_float(cp, "health", "temp_warn"):
            out.append({"id": "calor", "nivel": "aviso", "texto": "Temperatura alta: %.0f C" % t})
    thr = (snap.get("throttled") or {}).get("now") or []
    if "undervolt" in thr:
        out.append({"id": "fuente", "nivel": "critico", "texto": "Fuente floja: usa la de 27 W"})
    elif "throttled" in thr or "soft_temp" in thr:
        out.append({"id": "limitada", "nivel": "aviso", "texto": "CPU limitada por calor o corriente"})
    dk = snap.get("disk") or {}
    if dk.get("pct") is not None and dk["pct"] >= config.get_float(cp, "health", "disk_warn"):
        out.append({"id": "disco", "nivel": "critico" if dk["pct"] >= 97 else "aviso", "texto": "Disco casi lleno: %.0f%%" % dk["pct"]})
    m = snap.get("mem") or {}
    if m.get("pct") is not None and m["pct"] >= config.get_float(cp, "health", "mem_warn"):
        out.append({"id": "memoria", "nivel": "aviso", "texto": "Memoria casi llena: %.0f%%" % m["pct"]})
    return out


def nivel(alertas):
    if any(a["nivel"] == "critico" for a in alertas):
        return "critico"
    return "aviso" if alertas else "ok"
