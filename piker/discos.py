"""Espacio de los discos montados: la microSD del sistema, el SSD y las memorias USB. Solo lectura."""
import os
import shutil

from . import sysinfo

PSEUDO = {"proc", "sysfs", "devtmpfs", "devpts", "tmpfs", "cgroup", "cgroup2", "securityfs", "debugfs", "tracefs", "configfs", "fusectl", "pstore",
          "bpf", "autofs", "mqueue", "hugetlbfs", "overlay", "squashfs", "binfmt_misc", "ramfs", "efivarfs", "fuse.gvfsd-fuse", "fuse.portal"}
RAICES = ("/mnt/", "/media/", "/run/media/")
SSD = "/mnt/ssd"


def _desescapar(p):
    return p.replace("\\040", " ").replace("\\011", "\t").replace("\\134", "\\")


def montajes(texto):
    """[(dispositivo, punto, tipo)] de /proc/mounts, solo discos de verdad: el sistema y lo que hay en /mnt y /media."""
    vistos, out = set(), []
    for linea in texto.splitlines():
        c = linea.split()
        if len(c) < 3:
            continue
        dev, punto, tipo = c[0], _desescapar(c[1]), c[2]
        if tipo in PSEUDO or not dev.startswith("/dev/") or punto in vistos:
            continue
        if punto == "/" or punto == "/boot/firmware" or punto.startswith(RAICES):
            vistos.add(punto)
            out.append((dev, punto, tipo))
    return out


def _fstab_pide_ssd(texto):
    for linea in texto.splitlines():
        c = linea.split()
        if len(c) >= 2 and not c[0].startswith("#") and c[1] == SSD:
            return True
    return False


def _leer(ruta):
    try:
        with open(ruta, encoding="utf-8", errors="replace") as f:
            return f.read()
    except OSError:
        return ""


def estado(mounts="/proc/mounts", fstab="/etc/fstab", usage=shutil.disk_usage):
    lista = []
    texto = _leer(mounts)
    for dev, punto, tipo in montajes(texto):
        d = sysinfo.disk(punto, usage)
        if not d or not d["total_gb"]:
            continue
        nombre = "Sistema (microSD)" if punto == "/" else ("Arranque" if punto == "/boot/firmware" else os.path.basename(punto.rstrip("/")) or punto)
        lista.append(dict(d, punto=punto, dispositivo=dev, tipo=tipo, nombre=nombre, lleno=(d["pct"] or 0) >= 90))
    avisos = []
    if _fstab_pide_ssd(_leer(fstab)) and not any(x["punto"] == SSD for x in lista):
        avisos.append("El SSD está en /etc/fstab pero no está conectado o no se montó: mira el cable y la fuente de 27 W, y prueba «sudo mount -a».")
    for x in lista:
        if x["lleno"]:
            avisos.append("%s está casi lleno (%d%%): libera espacio o pasa copias y música al SSD." % (x["nombre"], round(x["pct"])))
    return {"discos": lista, "avisos": avisos}
