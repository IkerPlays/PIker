"""Wi-Fi con NetworkManager (nmcli): ver redes, conectar, olvidar. Sin shell; la contraseña va por la entrada estandar, no por argumentos."""
import re
import subprocess


def _run(cmd, run=subprocess.run, timeout=40, entrada=None):
    try:
        r = run(cmd, capture_output=True, text=True, timeout=timeout, input=entrada)
    except FileNotFoundError:
        return 127, "", "nmcli no esta instalado (NetworkManager)"
    except (OSError, subprocess.SubprocessError) as e:
        return 1, "", str(e)
    return r.returncode, r.stdout or "", r.stderr or ""


def campos(linea):
    """Divide una linea de `nmcli -t`: separa por ':' sin escapar y deshace los '\\:' y '\\\\'."""
    out, cur, i = [], "", 0
    while i < len(linea):
        c = linea[i]
        if c == "\\" and i + 1 < len(linea):
            cur += linea[i + 1]
            i += 2
            continue
        if c == ":":
            out.append(cur)
            cur = ""
        else:
            cur += c
        i += 1
    out.append(cur)
    return out


def valida_ssid(s):
    return isinstance(s, str) and 1 <= len(s.encode("utf-8", "ignore")) <= 32 and not s.startswith("-") and not re.search(r"[\x00-\x1f\x7f]", s)


def valida_clave(p):
    return p is None or p == "" or (isinstance(p, str) and 8 <= len(p) <= 63 and not re.search(r"[\x00-\x1f\x7f]", p))


def redes(run=subprocess.run, reescanear=False):
    cmd = ["nmcli", "-t", "-f", "IN-USE,SSID,SIGNAL,SECURITY", "device", "wifi", "list", "--rescan", "yes" if reescanear else "auto"]
    rc, out, err = _run(cmd, run, timeout=30)
    if rc != 0:
        return None, (err.strip() or "no se pudo leer el Wi-Fi")[:200]
    guardadas = guardadas_lista(run)
    vistas = {}
    for l in out.splitlines():
        f = campos(l)
        if len(f) < 4 or not f[1]:
            continue
        try:
            señal = int(f[2])
        except ValueError:
            señal = 0
        r = {"ssid": f[1], "senal": señal, "segura": bool(f[3].strip()), "conectada": f[0].strip() == "*", "guardada": f[1] in guardadas}
        previa = vistas.get(f[1])
        if previa is None or (not previa["conectada"] and (r["conectada"] or señal > previa["senal"])):
            vistas[f[1]] = r                                  # un mismo nombre puede salir varias veces (varios routers): nos quedamos con la mejor
    res = sorted(vistas.values(), key=lambda r: (not r["conectada"], -r["senal"]))
    return res, ""


def guardadas_lista(run=subprocess.run):
    rc, out, _ = _run(["nmcli", "-t", "-f", "NAME,TYPE", "connection", "show"], run, timeout=10)
    if rc != 0:
        return set()
    return {campos(l)[0] for l in out.splitlines() if len(campos(l)) >= 2 and campos(l)[1] in ("802-11-wireless", "wifi")}


def actual(run=subprocess.run):
    """(ssid, señal) de la red conectada, o None."""
    rc, out, _ = _run(["nmcli", "-t", "-f", "IN-USE,SSID,SIGNAL", "device", "wifi", "list", "--rescan", "no"], run, timeout=10)
    if rc != 0:
        return None
    for l in out.splitlines():
        f = campos(l)
        if len(f) >= 3 and f[0].strip() == "*" and f[1]:
            try:
                return {"ssid": f[1], "senal": int(f[2])}
            except ValueError:
                return {"ssid": f[1], "senal": 0}
    return None


def conectar(ssid, clave, run=subprocess.run):
    if not valida_ssid(ssid):
        return False, "nombre de red no valido"
    if not valida_clave(clave):
        return False, "la contraseña debe tener entre 8 y 63 caracteres"
    cmd = ["nmcli", "--ask", "device", "wifi", "connect", ssid]
    rc, out, err = _run(cmd, run, timeout=60, entrada=(clave + "\n") if clave else "\n")
    if rc == 0:
        return True, "Conectada a %s" % ssid
    txt = (err or out).lower()
    if "secrets were required" in txt or "password" in txt or "802-1x" in txt:
        return False, "Contraseña incorrecta"
    if "no network with ssid" in txt:
        return False, "No encuentro esa red"
    return False, ((err or out).strip() or "no se pudo conectar")[:200]


def olvidar(ssid, run=subprocess.run):
    if not valida_ssid(ssid) or ssid not in guardadas_lista(run):
        return False, "esa red no esta guardada"
    rc, out, err = _run(["nmcli", "connection", "delete", "id", ssid], run, timeout=15)
    return rc == 0, "" if rc == 0 else (err or out).strip()[:200]


# ---------------- ajustes avanzados ----------------
import ipaddress

PAIS = re.compile(r"^[A-Z]{2}$")


def dispositivo(run=subprocess.run):
    """Nombre de la interfaz Wi-Fi (wlan0...) o None."""
    rc, out, _ = _run(["nmcli", "-t", "-f", "DEVICE,TYPE", "device"], run, timeout=10)
    if rc != 0:
        return None
    for l in out.splitlines():
        f = campos(l)
        if len(f) >= 2 and f[1] == "wifi":
            return f[0]
    return None


def radio(run=subprocess.run):
    rc, out, _ = _run(["nmcli", "radio", "wifi"], run, timeout=10)
    return out.strip() == "enabled" if rc == 0 else None


def poner_radio(activo, run=subprocess.run):
    rc, out, err = _run(["nmcli", "radio", "wifi", "on" if activo else "off"], run, timeout=10)
    return rc == 0, "" if rc == 0 else (err or out).strip()[:200]


def detalles(run=subprocess.run):
    """IP, puerta de enlace, DNS y MAC de la conexion Wi-Fi activa."""
    dev = dispositivo(run)
    if not dev:
        return None
    rc, out, _ = _run(["nmcli", "-t", "-f", "GENERAL.HWADDR,GENERAL.CONNECTION,IP4.ADDRESS,IP4.GATEWAY,IP4.DNS", "device", "show", dev], run, timeout=10)
    if rc != 0:
        return None
    d = {"dispositivo": dev, "mac": "", "conexion": "", "ip": "", "puerta": "", "dns": []}
    for l in out.splitlines():
        k, _, v = l.partition(":")
        v = v.replace("\\:", ":")
        if k == "GENERAL.HWADDR":
            d["mac"] = v
        elif k == "GENERAL.CONNECTION":
            d["conexion"] = v if v != "--" else ""
        elif k.startswith("IP4.ADDRESS") and not d["ip"]:
            d["ip"] = v
        elif k == "IP4.GATEWAY":
            d["puerta"] = v
        elif k.startswith("IP4.DNS"):
            d["dns"].append(v)
    return d


def _ip(s):
    try:
        return str(ipaddress.IPv4Address(s)) if isinstance(s, str) else None
    except ValueError:
        return None


def configurar_ip(ssid, modo, ip=None, prefijo=24, puerta=None, dns=None, run=subprocess.run):
    """Cambia una red guardada a DHCP (automatica) o a IP fija. Todo validado; nada pasa por shell."""
    if not valida_ssid(ssid) or ssid not in guardadas_lista(run):
        return False, "esa red no esta guardada"
    if modo == "auto":
        args = ["ipv4.method", "auto", "ipv4.addresses", "", "ipv4.gateway", "", "ipv4.dns", ""]
    elif modo == "manual":
        ip4, gw = _ip(ip), _ip(puerta)
        if not ip4 or not gw:
            return False, "la IP y la puerta de enlace deben ser direcciones IPv4 validas"
        if isinstance(prefijo, bool) or not isinstance(prefijo, int) or not 8 <= prefijo <= 30:
            return False, "la mascara debe estar entre /8 y /30"
        servidores = []
        for x in (dns or []):
            v = _ip(x)
            if not v:
                return False, "un servidor DNS no es valido: %s" % str(x)[:40]
            servidores.append(v)
        if len(servidores) > 3:
            return False, "como mucho 3 servidores DNS"
        if ipaddress.IPv4Address(gw) not in ipaddress.IPv4Network("%s/%d" % (ip4, prefijo), strict=False):
            return False, "la puerta de enlace debe estar en la misma red que la IP"
        args = ["ipv4.method", "manual", "ipv4.addresses", "%s/%d" % (ip4, prefijo), "ipv4.gateway", gw, "ipv4.dns", ",".join(servidores)]
    else:
        return False, "modo debe ser auto o manual"
    rc, out, err = _run(["nmcli", "connection", "modify", "id", ssid] + args, run, timeout=15)
    if rc != 0:
        return False, (err or out).strip()[:200] or "no se pudo guardar"
    _run(["nmcli", "connection", "up", "id", ssid], run, timeout=40)          # aplicar ya (si no esta conectada, no pasa nada)
    return True, "Guardado"


def autoconectar(ssid, valor, run=subprocess.run):
    if not valida_ssid(ssid) or ssid not in guardadas_lista(run):
        return False, "esa red no esta guardada"
    rc, out, err = _run(["nmcli", "connection", "modify", "id", ssid, "connection.autoconnect", "yes" if valor else "no"], run, timeout=10)
    return rc == 0, "" if rc == 0 else (err or out).strip()[:200]


def conectar_oculta(ssid, clave, run=subprocess.run):
    if not valida_ssid(ssid):
        return False, "nombre de red no valido"
    if not valida_clave(clave):
        return False, "la contraseña debe tener entre 8 y 63 caracteres"
    rc, out, err = _run(["nmcli", "--ask", "device", "wifi", "connect", ssid, "hidden", "yes"], run, timeout=60, entrada=(clave + "\n") if clave else "\n")
    return rc == 0, ("Conectada a %s" % ssid) if rc == 0 else ((err or out).strip()[:200] or "no se pudo conectar")


def pais(run=subprocess.run):
    rc, out, _ = _run(["iw", "reg", "get"], run, timeout=10)
    m = re.search(r"country ([A-Z]{2}|00)", out) if rc == 0 else None
    return m.group(1) if m else None


def poner_pais(codigo, run=subprocess.run):
    """El pais regulatorio decide que canales Wi-Fi se pueden usar. Solo dos letras mayusculas."""
    if not isinstance(codigo, str) or not PAIS.match(codigo):
        return False, "el pais debe ser un codigo de 2 letras, por ejemplo ES"
    rc, out, err = _run(["raspi-config", "nonint", "do_wifi_country", codigo], run, timeout=20)
    return rc == 0, "" if rc == 0 else (err or out).strip()[:200] or "no se pudo cambiar el pais"
