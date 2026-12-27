"""Pi-hole (bloqueador de anuncios en la red) instalado en esta misma Pi: estadisticas y pausar/reanudar."""
import json
import shutil
import subprocess
import urllib.error
import urllib.parse
import urllib.request

LOCALES = ("127.0.0.1", "localhost", "::1")


def url_valida(url):
    try:
        u = urllib.parse.urlparse(url)
    except ValueError:
        return False
    return u.scheme == "http" and (u.hostname or "") in LOCALES


def instalado(which=shutil.which):
    return bool(which("pihole"))


def _get(url, abrir, cabeceras=None, datos=None):
    req = urllib.request.Request(url, data=datos, headers=cabeceras or {}, method="POST" if datos is not None else "GET")
    with abrir(req, timeout=3) as r:
        return json.loads(r.read(200000).decode("utf-8", "replace"))


def _num(d, *claves):
    for k in claves:
        v = d.get(k) if isinstance(d, dict) else None
        if isinstance(v, (int, float)) and not isinstance(v, bool):
            return v
        if isinstance(v, str):
            try:
                return float(v.replace(",", ""))
            except ValueError:
                pass
    return None


def estadisticas(url, password="", abrir=urllib.request.urlopen):
    """{consultas, bloqueadas, pct, dominios, activo} o None si no se puede leer (v5 sin clave; v6 con clave en piker.conf)."""
    if not url_valida(url):
        return None
    base = url.rstrip("/")
    try:
        d = _get(base + "/admin/api.php?summaryRaw", abrir)                         # Pi-hole v5
        if isinstance(d, dict) and "dns_queries_today" in d:
            return {"consultas": _num(d, "dns_queries_today"), "bloqueadas": _num(d, "ads_blocked_today"), "pct": _num(d, "ads_percentage_today"),
                    "dominios": _num(d, "domains_being_blocked"), "activo": d.get("status") == "enabled"}
    except (OSError, ValueError):
        pass
    if not password:
        return None
    try:                                                                            # Pi-hole v6: hace falta iniciar sesion
        a = _get(base + "/api/auth", abrir, {"Content-Type": "application/json"}, json.dumps({"password": password}).encode())
        sid = ((a.get("session") or {}).get("sid")) if isinstance(a, dict) else None
        if not sid:
            return None
        d = _get(base + "/api/stats/summary", abrir, {"sid": sid})
        q = d.get("queries") or {}
        g = d.get("gravity") or {}
        return {"consultas": _num(q, "total"), "bloqueadas": _num(q, "blocked"), "pct": _num(q, "percent_blocked"),
                "dominios": _num(g, "domains_being_blocked"), "activo": None}
    except (OSError, ValueError, AttributeError):
        return None


def poner(activo, minutos=0, run=subprocess.run, which=shutil.which):
    """Activa el bloqueo, o lo pausa `minutos` (0 = hasta que lo actives). Devuelve (ok, mensaje)."""
    exe = which("pihole")
    if not exe:
        return False, "Pi-hole no está instalado."
    if activo:
        cmd = [exe, "enable"]
    else:
        m = int(max(0, min(1440, minutos)))
        cmd = [exe, "disable"] + (["%dm" % m] if m else [])
    try:
        r = run(cmd, capture_output=True, text=True, timeout=20)
    except (OSError, subprocess.SubprocessError):
        return False, "No pude hablar con Pi-hole."
    return r.returncode == 0, "" if r.returncode == 0 else ((r.stderr or r.stdout or "error").strip()[:200])
