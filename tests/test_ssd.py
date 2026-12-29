"""Preparar el SSD: lo importante es que NUNCA toque el disco del sistema y que no haga nada sin las dos confirmaciones."""
import json
import os
import tempfile
import unittest

from piker import ssd

LSBLK = {"blockdevices": [
    {"name": "mmcblk0", "path": "/dev/mmcblk0", "size": 64000000000, "type": "disk", "tran": None, "model": None, "mountpoints": [None], "children": [
        {"name": "mmcblk0p1", "path": "/dev/mmcblk0p1", "type": "part", "fstype": "vfat", "mountpoints": ["/boot/firmware"]},
        {"name": "mmcblk0p2", "path": "/dev/mmcblk0p2", "type": "part", "fstype": "ext4", "mountpoints": ["/"]}]},
    {"name": "sda", "path": "/dev/sda", "size": 256060514304, "type": "disk", "tran": "usb", "model": "SSK SHE-C325 ", "mountpoints": [None], "children": [
        {"name": "sda1", "path": "/dev/sda1", "type": "part", "fstype": "ntfs", "label": "Datos", "mountpoints": ["/media/iker/Datos"]}]},
    {"name": "sdb", "path": "/dev/sdb", "size": 500000000000, "type": "disk", "tran": "usb", "model": "Arranque", "mountpoints": [None], "children": [
        {"name": "sdb1", "path": "/dev/sdb1", "type": "part", "fstype": "ext4", "mountpoints": ["/"]}]},
    {"name": "zram0", "path": "/dev/zram0", "size": 2000000000, "type": "disk", "mountpoints": ["[SWAP]"]},
    {"name": "loop0", "path": "/dev/loop0", "size": 1000, "type": "loop", "mountpoints": [None]},
]}


class R:
    def __init__(self, rc=0, out=""):
        self.returncode, self.stdout, self.stderr = rc, out, ""


def sistema_falso(registro, uuid="1234-ABCD"):
    def run(cmd, **kw):
        registro.append(cmd)
        if cmd[0] == "lsblk" and "-b" in cmd:
            return R(0, json.dumps(LSBLK))
        if cmd[0] == "lsblk":
            return R(0, json.dumps({"blockdevices": [{"path": "/dev/sda", "type": "disk", "children": [{"path": "/dev/sda1", "type": "part"}]}]}))
        if cmd[0] == "blkid":
            return R(0, uuid + "\n")
        return R(0)
    return run


class Candidatos(unittest.TestCase):
    def test_solo_el_disco_externo(self):
        c = ssd.candidatos(LSBLK["blockdevices"])
        self.assertEqual([d["path"] for d in c], ["/dev/sda"])

    def test_nunca_la_microsd_ni_un_disco_que_tenga_el_sistema(self):
        self.assertTrue(ssd.es_del_sistema(LSBLK["blockdevices"][0]))
        self.assertTrue(ssd.es_del_sistema(LSBLK["blockdevices"][2]))          # arrancas desde el: tiene «/»
        self.assertTrue(ssd.es_del_sistema(LSBLK["blockdevices"][3]))          # zram

    def test_descripcion_util(self):
        t = ssd.describir(LSBLK["blockdevices"][1])
        self.assertIn("/dev/sda", t)
        self.assertIn("256.1 GB", t)
        self.assertIn("ntfs «Datos»", t)
        self.assertIn("USB", t)


class Plan(unittest.TestCase):
    def test_orden_de_comandos(self):
        p = ssd.plan("/dev/sda", "/dev/sda1", montados=["/media/iker/Datos"])
        self.assertEqual(p[0], ["umount", "/media/iker/Datos"])
        self.assertEqual([c[0] for c in p[1:]], ["wipefs", "parted", "partprobe", "udevadm", "mkfs.ext4"])

    def test_rechaza_lo_que_no_es_un_disco_externo(self):
        for malo in ("/dev/mmcblk0", "/dev/sda1; rm -rf /", "sda", "/dev/../etc/passwd", "/dev/loop0", ""):
            with self.assertRaises(ValueError):
                ssd.plan(malo, malo + "1")
        with self.assertRaises(ValueError):
            ssd.plan("/dev/sda", "/dev/sda1", etiqueta="malo; x")

    def test_fstab(self):
        base = "proc /proc proc defaults 0 0\nUUID=viejo /mnt/ssd ext4 defaults 0 2\n# comentario /mnt/ssd\nUUID=1234-ABCD /otro ext4 defaults 0 2\n"
        n = ssd.actualizar_fstab(base, "1234-ABCD")
        self.assertEqual(n.count("/mnt/ssd"), 2)                               # el comentario + la linea nueva
        self.assertNotIn("UUID=viejo", n)
        self.assertNotIn("/otro", n)                                           # misma UUID: se reemplaza
        self.assertTrue(n.strip().endswith("UUID=1234-ABCD /mnt/ssd ext4 defaults,nofail,noatime,x-systemd.device-timeout=10 0 2"))
        with self.assertRaises(ValueError):
            ssd.actualizar_fstab(base, "x y")


class Asistente(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.mkdtemp(prefix="piker-ssd-")
        self.addCleanup(__import__("shutil").rmtree, self.d, True)
        self.punto = os.path.join(self.d, "mnt")
        self.fstab = os.path.join(self.d, "fstab")
        with open(self.fstab, "w") as f:
            f.write("proc /proc proc defaults 0 0\n")
        self.salida = []
        ssd.PUNTO_ORIGINAL = ssd.PUNTO

    def respuestas(self, *r):
        it = iter(r)
        return lambda prompt="": next(it)

    def destructivos(self, reg):
        return [c for c in reg if c[0] in ("wipefs", "parted", "mkfs.ext4")]

    def test_sin_root_no_hace_nada(self):
        reg = []
        self.assertEqual(ssd.main([], self.respuestas(), sistema_falso(reg), self.salida.append, euid=lambda: 1000), 1)
        self.assertEqual(reg, [])

    def test_lista_no_toca_nada(self):
        reg = []
        self.assertEqual(ssd.main(["--lista"], self.respuestas(), sistema_falso(reg), self.salida.append, euid=lambda: 0), 0)
        self.assertEqual(self.destructivos(reg), [])
        self.assertIn("/dev/sda", "\n".join(self.salida))
        self.assertNotIn("mmcblk", "\n".join(self.salida))

    def test_confirmaciones_incorrectas_no_tocan_nada(self):
        for resp in (("1", "sda", "BORRAR"), ("1", "/dev/sda", "borrar"), ("0",), ("x",), ("9",), ("1", "/dev/mmcblk0", "BORRAR")):
            reg = []
            self.salida.clear()
            self.assertEqual(ssd.main([], self.respuestas(*resp), sistema_falso(reg), self.salida.append, euid=lambda: 0), 1, resp)
            self.assertEqual(self.destructivos(reg), [], resp)

    def test_todo_correcto_formatea_monta_y_deja_fstab(self):
        reg = []
        pm, ssd.PUNTO = ssd.PUNTO, self.punto
        try:
            ok, msg = ssd.preparar(LSBLK["blockdevices"][1], "PIKER-SSD", "", self.punto, sistema_falso(reg), self.fstab, self.salida.append, lambda: 1700000000)
        finally:
            ssd.PUNTO = pm
        self.assertTrue(ok, msg)
        nombres = [c[0] for c in reg if c[0] not in ("lsblk",)]
        self.assertEqual(nombres, ["umount", "wipefs", "parted", "partprobe", "udevadm", "mkfs.ext4", "blkid", "systemctl", "mount"])
        mk = next(c for c in reg if c[0] == "mkfs.ext4")
        self.assertEqual(mk[-1], "/dev/sda1")
        fstab = open(self.fstab).read()
        self.assertIn("UUID=1234-ABCD %s ext4" % self.punto, fstab)
        self.assertTrue(os.path.exists(self.fstab + ".piker-1700000000"))        # copia de seguridad del fstab
        self.assertEqual(open(self.fstab + ".piker-1700000000").read(), "proc /proc proc defaults 0 0\n")

    def test_si_falla_un_paso_se_para(self):
        reg = []

        def run(cmd, **kw):
            reg.append(cmd)
            return R(1, "error") if cmd[0] == "parted" else sistema_falso([])(cmd)
        ok, msg = ssd.preparar(LSBLK["blockdevices"][1], "PIKER-SSD", "", self.punto, run, self.fstab, self.salida.append)
        self.assertFalse(ok)
        self.assertIn("parted", msg)
        self.assertNotIn("mkfs.ext4", [c[0] for c in reg])


if __name__ == "__main__":
    unittest.main()
