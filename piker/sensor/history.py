"""Historial del sensor: una muestra cada cierto tiempo, guardada en JSON Lines (rotado para no llenar la SD)."""
import json
import os
import time

MAX_LINEAS = 20000        # ~14 dias a 1 muestra por minuto
KEEP = 15000


def add(path, muestra, now=None):
    now = now or time.time()
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    with open(path, "a", encoding="utf-8") as f:
        f.write(json.dumps(dict(muestra, ts=round(now)), ensure_ascii=False) + "\n")
    try:
        if os.path.getsize(path) > MAX_LINEAS * 90:
            _recortar(path)
    except OSError:
        pass


def _recortar(path):
    with open(path, encoding="utf-8", errors="replace") as f:
        lineas = f.readlines()
    if len(lineas) <= MAX_LINEAS:
        return
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        f.writelines(lineas[-KEEP:])
    os.replace(tmp, path)


def read(path, desde=0, max_puntos=200):
    """Muestras desde `desde` (epoch), reducidas a como mucho `max_puntos` haciendo medias por tramos."""
    pts = []
    try:
        with open(path, encoding="utf-8", errors="replace") as f:
            for line in f:
                try:
                    m = json.loads(line)
                    if isinstance(m, dict) and float(m["ts"]) >= desde and m.get("temp_c") is not None:
                        pts.append(m)
                except (ValueError, KeyError, TypeError):
                    continue                              # linea rota (apagon a medias): se ignora
    except OSError:
        return []
    if len(pts) <= max_puntos:
        return pts
    paso = len(pts) / max_puntos
    out = []
    for i in range(max_puntos):
        tramo = pts[int(i * paso): max(int(i * paso) + 1, int((i + 1) * paso))]
        r = {"ts": tramo[len(tramo) // 2]["ts"]}
        for k in ("temp_c", "hum_pct", "pres_hpa"):
            v = [m[k] for m in tramo if m.get(k) is not None]
            r[k] = round(sum(v) / len(v), 2) if v else None
        out.append(r)
    return out


def resumen(pts):
    out = {}
    for k in ("temp_c", "hum_pct", "pres_hpa"):
        v = [m[k] for m in pts if m.get(k) is not None]
        out[k] = {"min": min(v), "max": max(v)} if v else None
    return out
