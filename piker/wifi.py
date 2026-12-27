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
