"""Preparar un SSD (o disco USB) para guardar datos: lo formatea en ext4, lo monta en /mnt/ssd y lo deja puesto en /etc/fstab.
BORRA TODO el disco elegido, asi que va con muchas protecciones: nunca ofrece el disco del sistema (la microSD), pide que escribas el
nombre exacto del disco y la palabra BORRAR, y no hace nada sin ellas. Uso: sudo /opt/piker/bin/piker-ssd-preparar"""
import json
import os
import re
import subprocess
import sys
import time

PUNTO = "/mnt/ssd"
ETIQUETA = "PIKER-SSD"
CARPETAS = ("Música", "Videos", "Copias", "Datos")
NO_OFRECER = ("/dev/mmcblk", "/dev/loop", "/dev/zram", "/dev/ram", "/dev/sr", "/dev/fd")


def _run(cmd, run=subprocess.run, timeout=600):
    r = run(cmd, capture_output=True, text=True, timeout=timeout)
    return r.returncode, ((r.stdout or "") + (r.stderr or "")).strip()


def tamano(n):
    try:
        n = float(n)
    except (TypeError, ValueError):
        return "?"
    for u in ("B", "KB", "MB", "GB", "TB"):
        if n < 1000 or u == "TB":
            return ("%.0f %s" if u in ("B", "KB", "MB") else "%.1f %s") % (n, u)
        n /= 1000


def discos(run=subprocess.run):
    rc, out = _run(["lsblk", "-J", "-b", "-o", "NAME,PATH,SIZE,MODEL,TRAN,TYPE,RM,MOUNTPOINTS,FSTYPE,LABEL"], run, 20)
    if rc != 0:
        raise OSError("no pude ejecutar lsblk: " + out[:200])
    try:
        return json.loads(out).get("blockdevices", [])
    except ValueError:
        raise OSError("lsblk dio una respuesta que no entiendo")


def _montajes(d):
    m = [x for x in (d.get("mountpoints") or []) if x]
    for h in d.get("children") or []:
        m += _montajes(h)
    return m


def es_del_sistema(d):
    """True si el disco contiene el sistema (/ o /boot) o es una microSD/zram/loop: no se ofrece nunca."""
    if any((d.get("path") or "").startswith(p) for p in NO_OFRECER):
        return True
    return any(m == "/" or m.startswith("/boot") or m == "[SWAP]" for m in _montajes(d))


def candidatos(lista):
    return [d for d in lista if d.get("type") == "disk" and d.get("path") and not es_del_sistema(d)]


def describir(d):
    hijos = d.get("children") or []
    cont = ", ".join("%s %s%s" % (h.get("name"), h.get("fstype") or "sin formato", " «%s»" % h["label"] if h.get("label") else "") for h in hijos) or "sin particiones"
    return "%s  %s  %s  (%s)  contiene: %s" % (d["path"], tamano(d.get("size")), (d.get("model") or "").strip() or "disco", (d.get("tran") or "?").upper(), cont)


def plan(disco, particion, etiqueta=ETIQUETA, punto=PUNTO, montados=()):
    """Comandos, en orden, que preparan el disco. Solo se construyen con rutas /dev/... validadas."""
    if not re.fullmatch(r"/dev/(sd[a-z]+|nvme\d+n\d+|vd[a-z]+)", disco):
        raise ValueError("disco no válido: %s" % disco)
    if not re.fullmatch(r"[A-Za-z0-9_-]{1,16}", etiqueta):
        raise ValueError("etiqueta no válida")
    cmds = [["umount", m] for m in montados]
    cmds += [["wipefs", "-a", disco],
             ["parted", "-s", disco, "mklabel", "gpt", "mkpart", "datos", "ext4", "1MiB", "100%"],
             ["partprobe", disco], ["udevadm", "settle"],
             ["mkfs.ext4", "-F", "-m", "1", "-L", etiqueta, particion]]
    return cmds


def actualizar_fstab(texto, uuid, punto=PUNTO):
    """Devuelve el fstab con una unica linea para `punto` (quita las anteriores de ese punto o de ese UUID)."""
    if not re.fullmatch(r"[0-9A-Fa-f-]{8,40}", uuid):
        raise ValueError("UUID no válido")
    nuevas = []
    for l in texto.splitlines():
        campos = l.split()
        if campos and not l.lstrip().startswith("#") and (campos[1:2] == [punto] or campos[0] == "UUID=" + uuid):
            continue
        nuevas.append(l)
    nuevas.append("UUID=%s %s ext4 defaults,nofail,noatime,x-systemd.device-timeout=10 0 2" % (uuid, punto))
    return "\n".join(nuevas) + "\n"


def preparar(disco, etiqueta, usuario, punto=PUNTO, run=subprocess.run, fstab="/etc/fstab", escribir=print, ahora=time.time):
    """Hace todo. Devuelve (ok, mensaje). `disco` es un dict de lsblk del disco ya elegido y confirmado."""
    ruta = disco["path"]
    montados = sorted(set(_montajes(disco)), key=len, reverse=True)
    hijo = None
    pre = plan(ruta, ruta + "1", etiqueta, punto, montados)
    for cmd in pre[:-1]:                                              # todo menos mkfs: aun no se sabe el nombre de la particion
        escribir("$ " + " ".join(cmd))
        rc, out = _run(cmd, run)
        if rc != 0:
            return False, "Falló «%s»: %s" % (" ".join(cmd), out[-300:])
    rc, out = _run(["lsblk", "-J", "-o", "PATH,TYPE", ruta], run, 20)
    try:
        hijos = [h for h in json.loads(out)["blockdevices"][0].get("children", []) if h.get("type") == "part"]
        hijo = hijos[0]["path"]
    except (ValueError, KeyError, IndexError):
        return False, "No encuentro la partición nueva de %s" % ruta
    if not hijo.startswith(ruta):
        return False, "La partición %s no es de %s" % (hijo, ruta)
    mk = ["mkfs.ext4", "-F", "-m", "1", "-L", etiqueta, hijo]
    escribir("$ " + " ".join(mk))
    rc, out = _run(mk, run, 1800)
    if rc != 0:
        return False, "Falló mkfs.ext4: %s" % out[-300:]
    rc, uuid = _run(["blkid", "-s", "UUID", "-o", "value", hijo], run, 20)
    if rc != 0 or not re.fullmatch(r"[0-9A-Fa-f-]{8,40}", uuid.strip()):
        return False, "No pude leer el UUID de %s" % hijo
    uuid = uuid.strip()
    os.makedirs(punto, exist_ok=True)
    try:
        with open(fstab, encoding="utf-8") as f:
            actual = f.read()
        with open("%s.piker-%d" % (fstab, int(ahora())), "w", encoding="utf-8") as f:         # copia de seguridad del fstab
            f.write(actual)
        with open(fstab, "w", encoding="utf-8") as f:
            f.write(actualizar_fstab(actual, uuid, punto))
    except OSError as e:
        return False, "No pude actualizar %s: %s" % (fstab, e)
    _run(["systemctl", "daemon-reload"], run, 30)
    rc, out = _run(["mount", punto], run, 60)
    if rc != 0:
        return False, "El disco quedó formateado pero no se pudo montar en %s: %s" % (punto, out[-200:])
    if usuario:
        _run(["chown", "%s:%s" % (usuario, usuario), punto], run, 20)
        for c in CARPETAS:
            os.makedirs(os.path.join(punto, c), exist_ok=True)
            _run(["chown", "%s:%s" % (usuario, usuario), os.path.join(punto, c)], run, 20)
    return True, "Listo: %s montado en %s (UUID %s)" % (hijo, punto, uuid)


def main(argv, entrada=input, run=subprocess.run, escribir=print, euid=os.geteuid):
    if euid() != 0:
        escribir("Ejecuta con sudo:  sudo /opt/piker/bin/piker-ssd-preparar")
        return 1
    try:
        lista = candidatos(discos(run))
    except OSError as e:
        escribir(str(e))
        return 1
    if not lista:
        escribir("No veo ningún disco externo. Conecta el SSD (con su caja USB), espera 10 segundos y vuelve a ejecutarlo.\n"
                 "Nunca se ofrece la microSD del sistema.")
        return 1
    escribir("Discos que se pueden preparar (la microSD del sistema NO aparece):\n")
    for i, d in enumerate(lista, 1):
        escribir("  %d) %s" % (i, describir(d)))
    if "--lista" in argv:
        return 0
    try:
        n = int(entrada("\nNúmero del disco a preparar (0 para cancelar): ").strip())
    except ValueError:
        escribir("Cancelado.")
        return 1
    if not 1 <= n <= len(lista):
        escribir("Cancelado.")
        return 1
    d = lista[n - 1]
    escribir("\nVas a BORRAR TODO el contenido de:\n  %s\n" % describir(d))
    if entrada("Para seguir, escribe el nombre exacto del disco (%s): " % d["path"]).strip() != d["path"]:
        escribir("No coincide. No se ha tocado nada.")
        return 1
    if entrada("Escribe BORRAR en mayúsculas para confirmar: ").strip() != "BORRAR":
        escribir("No se ha tocado nada.")
        return 1
    ok, msg = preparar(d, ETIQUETA, os.environ.get("SUDO_USER", ""), PUNTO, run, escribir=escribir)
    escribir(("\n" if ok else "\nERROR: ") + msg)
    if ok:
        escribir("\nCarpetas creadas en %s: %s.\nPara usar el SSD con PIker, en /etc/piker/piker.conf:\n  [backup]\n  dir = %s/Copias\n  [musica]\n  carpetas = %s/Música"
                 % (PUNTO, ", ".join(CARPETAS), PUNTO, PUNTO))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv))
