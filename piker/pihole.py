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


# ---- asistente: comprueba lo que suele salir mal al montar Pi-hole ----

def _sal(run, cmd, timeout=8):
    try:
        r = run(cmd, capture_output=True, text=True, timeout=timeout)
    except (OSError, subprocess.SubprocessError):
        return None, ""
    return r.returncode, ((r.stdout or "") + (r.stderr or "")).strip()


def comprobar(run=subprocess.run, which=shutil.which):
    """Lista de comprobaciones [{id, titulo, estado: ok|aviso|error|info, detalle, ayuda}]. No cambia nada."""
    out = []
    ins = instalado(which)
    out.append({"id": "instalado", "titulo": "Pi-hole instalado", "estado": "ok" if ins else "error",
                "detalle": "Pi-hole está instalado." if ins else "No se encuentra el comando pihole.",
                "ayuda": "" if ins else "Instálalo con: sudo /opt/piker/bin/piker-pihole-instalar (guía: wiki, «Pi-hole paso a paso»)."})
    rc, txt = _sal(run, ["hostname", "-I"])
    ips = [x for x in txt.split() if x.count(".") == 3] if rc == 0 else []
    ip = ips[0] if ips else ""
    # ¿la IP es fija? (NetworkManager: ipv4.method manual) o la da el router (auto)
    metodo = ""
    rc, activa = _sal(run, ["nmcli", "-t", "-f", "NAME", "connection", "show", "--active"]) if which("nmcli") else (None, "")
    if rc == 0 and activa:
        rc2, m = _sal(run, ["nmcli", "-g", "ipv4.method", "connection", "show", activa.splitlines()[0]])
        metodo = m.strip() if rc2 == 0 else ""
    if not ip:
        out.append({"id": "ip", "titulo": "IP de la Pi", "estado": "error", "detalle": "La Pi no tiene IP: no está conectada a la red.", "ayuda": "Conéctala por cable o Wi-Fi."})
    elif metodo == "manual":
        out.append({"id": "ip", "titulo": "IP fija", "estado": "ok", "detalle": "La Pi tiene IP fija: %s." % ip, "ayuda": ""})
    else:
        out.append({"id": "ip", "titulo": "IP fija", "estado": "aviso", "detalle": "La IP actual es %s y la reparte el router, así que puede cambiar." % ip,
                    "ayuda": "Pi-hole necesita que no cambie: haz una reserva DHCP en el router (recomendado) o ponla fija con nmcli. Si ya hiciste la reserva, ignora este aviso."})
    if ins:
        rc, act = _sal(run, ["systemctl", "is-active", "pihole-FTL"])
        ok = rc == 0 and act.strip() == "active"
        out.append({"id": "servicio", "titulo": "Servicio de Pi-hole", "estado": "ok" if ok else "error",
                    "detalle": "pihole-FTL está en marcha." if ok else "pihole-FTL no está activo.",
                    "ayuda": "" if ok else "Arráncalo con: sudo systemctl restart pihole-FTL (o sudo pihole -r para repararlo)."})
        herr = "nslookup" if which("nslookup") else ("dig" if which("dig") else "")
        if herr:
            cmd = ["nslookup", "-timeout=4", "doubleclick.net", "127.0.0.1"] if herr == "nslookup" else ["dig", "+short", "+time=4", "doubleclick.net", "@127.0.0.1"]
            rc, txt = _sal(run, cmd, 12)
            bloquea = rc is not None and ("0.0.0.0" in txt or ":: " in txt + " " or txt.strip().endswith("::"))
            out.append({"id": "bloqueo", "titulo": "Bloquea anuncios", "estado": "ok" if bloquea else "error",
                        "detalle": "doubleclick.net (una web de anuncios) se bloquea correctamente." if bloquea else "Pi-hole no ha bloqueado la web de anuncios de prueba.",
                        "ayuda": "" if bloquea else "Mira el panel de Pi-hole (http://%s/admin) y que las listas estén descargadas (Tools, Update Gravity)." % (ip or "IP-DE-LA-PI")})
        else:
            out.append({"id": "bloqueo", "titulo": "Bloquea anuncios", "estado": "info", "detalle": "No hay nslookup ni dig para probarlo.", "ayuda": "sudo apt install dnsutils"})
    out.append({"id": "router", "titulo": "Router y aparatos", "estado": "info",
                "detalle": "Esto solo se puede comprobar desde otro aparato.",
                "ayuda": "En tu PC (Windows) abre una terminal y escribe: nslookup doubleclick.net . Debe contestar 0.0.0.0 y mostrar como servidor %s." % (ip or "la IP de la Pi")})
    return out
