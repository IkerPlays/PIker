"""Lector de tarjetas SD / memorias USB: detectar, montar, importar fotos y expulsar con seguridad.

Seguridad: solo toca dispositivos USB o extraibles con nombre /dev/sdXN o /dev/mmcblkNpM distintos del disco del sistema,
y nunca sobreescribe archivos al copiar.
"""
import json
import os
import re
import shutil
import subprocess

DEV_RE = re.compile(r"^/dev/(sd[a-z]\d{0,2}|mmcblk[1-9]p\d{1,2})$")      # mmcblk0 es la microSD donde vive el sistema
FOTOS = (".jpg", ".jpeg", ".png", ".heic", ".webp", ".gif", ".mp4", ".mov")
MAX_ARCHIVOS = 5000


def _run(cmd, run=subprocess.run, timeout=30):
    try:
        r = run(cmd, capture_output=True, text=True, timeout=timeout)
    except (OSError, subprocess.SubprocessError) as e:
        return 1, "", str(e)
    return r.returncode, r.stdout or "", r.stderr or ""


def parse_lsblk(texto):
    """JSON de `lsblk -J -o NAME,PATH,SIZE,FSTYPE,LABEL,MOUNTPOINT,RM,TRAN,TYPE,HOTPLUG` -> lista de particiones extraibles."""
    try:
        data = json.loads(texto)
    except ValueError:
        return []
    out = []

    def visita(n, padre=None):
        tran = n.get("tran") or (padre or {}).get("tran")
        rm = n.get("rm") in (True, 1, "1") or n.get("hotplug") in (True, 1, "1") or tran == "usb"
        if n.get("type") in ("part", "disk") and rm and DEV_RE.match(n.get("path") or "") and not n.get("children"):
            if n.get("mountpoint") in ("/", "/boot", "/boot/firmware"):
                return
            if n.get("fstype"):
                out.append({"dev": n["path"], "etiqueta": n.get("label") or "", "tam": n.get("size") or "", "tipo": n.get("fstype"),
                            "montada": n.get("mountpoint")})
        for h in n.get("children") or []:
            visita(h, n)
    for d in data.get("blockdevices", []):
        visita(d)
    return out


def listar(run=subprocess.run):
    rc, out, _ = _run(["lsblk", "-J", "-o", "NAME,PATH,SIZE,FSTYPE,LABEL,MOUNTPOINT,RM,TRAN,TYPE,HOTPLUG"], run)
    return parse_lsblk(out) if rc == 0 else []


def _valida(dev, run):
    if not isinstance(dev, str) or not DEV_RE.match(dev):
        return "dispositivo no valido"
    if dev not in [d["dev"] for d in listar(run)]:
        return "ese dispositivo no es una tarjeta o memoria extraible"
    return None


def montar(dev, run=subprocess.run):
    err = _valida(dev, run)
    if err:
        return False, err, None
    rc, out, e = _run(["udisksctl", "mount", "-b", dev, "--no-user-interaction"], run)
    m = re.search(r" at (/\S.*?)\.?\s*$", out.strip())
    if rc != 0:
        m2 = re.search(r"mounted at [`']?(/.+?)[`']?\.?\s*$", e.strip())
        if m2:                                                # ya estaba montada
            return True, "ya estaba montada", m2.group(1)
        return False, (e or out).strip()[:200] or "no se pudo montar", None
    return True, "montada", m.group(1) if m else None


def expulsar(dev, run=subprocess.run):
    err = _valida(dev, run)
    if err:
        return False, err
    rc, out, e = _run(["udisksctl", "unmount", "-b", dev, "--no-user-interaction"], run)
    if rc != 0 and "not mounted" not in e.lower():
        return False, (e or out).strip()[:200] or "no se pudo desmontar (¿hay algo abierto?)"
    base = re.sub(r"p?\d+$", "", dev) if "mmcblk" not in dev else re.sub(r"p\d+$", "", dev)
    _run(["udisksctl", "power-off", "-b", base, "--no-user-interaction"], run)
    return True, "Ya puedes sacarla"


def buscar_fotos(raiz, limite=MAX_ARCHIVOS):
    """Fotos y videos bajo `raiz`, sin seguir enlaces simbolicos."""
    res = []
    for d, dirs, files in os.walk(raiz, followlinks=False):
        dirs[:] = [x for x in dirs if not x.startswith((".", "$")) and x != "System Volume Information"]
        for f in files:
            p = os.path.join(d, f)
            if f.lower().endswith(FOTOS) and not f.startswith(".") and os.path.isfile(p) and not os.path.islink(p):
                res.append(p)
                if len(res) >= limite:
                    return res
    return sorted(res)


def _unico(dest, nombre):
    base, ext = os.path.splitext(nombre)
    p, i = os.path.join(dest, nombre), 1
    while os.path.exists(p):
        p = os.path.join(dest, "%s-%d%s" % (base, i, ext))
        i += 1
    return p


def importar(origen, destino, limite=MAX_ARCHIVOS):
    """Copia fotos al destino sin sobreescribir. Omite las que ya estan (mismo nombre y tamaño). Devuelve estadisticas."""
    os.makedirs(destino, exist_ok=True)
    copiadas = omitidas = errores = 0
    bytes_ = 0
    libre = shutil.disk_usage(destino).free
    for p in buscar_fotos(origen, limite):
        nombre = os.path.basename(p)
        ya = os.path.join(destino, nombre)
        try:
            tam = os.path.getsize(p)
            if os.path.exists(ya) and os.path.getsize(ya) == tam:
                omitidas += 1
                continue
            if tam + 50 * 1024 * 1024 > libre - bytes_:                   # dejar 50 MB libres
                errores += 1
                break
            nuevo = _unico(destino, nombre)
            shutil.copyfile(p, nuevo)
            copiadas += 1
            bytes_ += tam
        except OSError:
            errores += 1
    return {"copiadas": copiadas, "omitidas": omitidas, "errores": errores, "mb": round(bytes_ / 1e6, 1)}
