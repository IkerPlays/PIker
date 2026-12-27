"""Bluetooth con bluetoothctl: listar, buscar, emparejar, conectar, desconectar y olvidar dispositivos. MAC siempre validada."""
import re
import subprocess

MAC = re.compile(r"^([0-9A-F]{2}:){5}[0-9A-F]{2}$")


def _run(cmd, run=subprocess.run, timeout=15):
    try:
        r = run(cmd, capture_output=True, text=True, timeout=timeout)
    except FileNotFoundError:
        return 127, "", "bluetoothctl no esta instalado (sudo apt install bluez)"
    except subprocess.TimeoutExpired:
        return 124, "", "tardo demasiado"
    except (OSError, subprocess.SubprocessError) as e:
        return 1, "", str(e)
    return r.returncode, r.stdout or "", r.stderr or ""


def valida_mac(m):
    return isinstance(m, str) and bool(MAC.match(m))


def parse_dispositivos(texto):
    out = []
    for l in texto.splitlines():
        m = re.match(r"^Device ((?:[0-9A-F]{2}:){5}[0-9A-F]{2}) (.*)$", l.strip())
        if m:
            out.append({"mac": m.group(1), "nombre": m.group(2).strip() or m.group(1)})
    return out


def parse_info(texto):
    d = {}
    for l in texto.splitlines():
        k, _, v = l.strip().partition(":")
        if k in ("Paired", "Connected", "Trusted"):
            d[k.lower()] = v.strip() == "yes"
        elif k == "Icon":
            d["tipo"] = v.strip()
    return d


def listar(run=subprocess.run):
    rc, out, err = _run(["bluetoothctl", "devices"], run)
    if rc != 0:
        return None, err.strip()[:200] or "Bluetooth no disponible"
    res = []
    for d in parse_dispositivos(out)[:30]:
        rc2, o2, _ = _run(["bluetoothctl", "info", d["mac"]], run, 8)
        d.update({"paired": False, "connected": False, "trusted": False, "tipo": ""})
        if rc2 == 0:
            d.update(parse_info(o2))
        res.append({"mac": d["mac"], "nombre": d["nombre"], "emparejado": d["paired"], "conectado": d["connected"], "tipo": d.get("tipo", "")})
    res.sort(key=lambda x: (not x["conectado"], not x["emparejado"], x["nombre"].lower()))
    return res, ""


def buscar(segundos=8, run=subprocess.run):
    segundos = max(3, min(20, int(segundos)))
    _run(["bluetoothctl", "--timeout", str(segundos), "scan", "on"], run, segundos + 6)
    return listar(run)


def _accion(verbo, mac, run, timeout=30):
    if not valida_mac(mac):
        return False, "direccion Bluetooth no valida"
    rc, out, err = _run(["bluetoothctl", verbo, mac], run, timeout)
    txt = (out + err)
    ok = rc == 0 and "Failed" not in txt
    return ok, "" if ok else (txt.strip().splitlines() or ["no se pudo"])[-1][:200]


def emparejar(mac, run=subprocess.run):
    ok, msg = _accion("pair", mac, run, 40)
    if not ok:
        return False, msg
    _accion("trust", mac, run)                              # de confianza: se reconectara solo
    return _accion("connect", mac, run)


def conectar(mac, run=subprocess.run):
    return _accion("connect", mac, run)


def desconectar(mac, run=subprocess.run):
    return _accion("disconnect", mac, run)


def olvidar(mac, run=subprocess.run):
    return _accion("remove", mac, run, 15)
