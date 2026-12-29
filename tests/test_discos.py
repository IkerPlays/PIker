"""Espacio de discos: solo discos de verdad, avisos de disco lleno y de SSD que no se monto."""
import collections
import os
import tempfile
import unittest

from piker import discos
from tests import test_api

MOUNTS = """/dev/mmcblk0p2 / ext4 rw 0 0
proc /proc proc rw 0 0
tmpfs /run tmpfs rw 0 0
/dev/mmcblk0p1 /boot/firmware vfat rw 0 0
/dev/sda1 /mnt/ssd ext4 rw 0 0
/dev/sdb1 /media/iker/Mi\\040USB exfat rw 0 0
/dev/sdb1 /media/iker/Mi\\040USB exfat rw 0 0
/dev/loop0 /snap/x squashfs ro 0 0
"""
U = collections.namedtuple("U", "total used free")


def usage(p):
    return {"/": U(64e9, 20e9, 44e9), "/boot/firmware": U(5e8, 1e8, 4e8), "/mnt/ssd": U(256e9, 250e9, 6e9), "/media/iker/Mi USB": U(32e9, 1e9, 31e9)}[p]


class Discos(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.mkdtemp(prefix="piker-dis-")
        self.addCleanup(__import__("shutil").rmtree, self.d, True)

    def escribir(self, nombre, txt):
        r = os.path.join(self.d, nombre)
        with open(r, "w") as f:
            f.write(txt)
        return r

    def test_montajes_filtra_y_desescapa(self):
        m = discos.montajes(MOUNTS)
        self.assertEqual([x[1] for x in m], ["/", "/boot/firmware", "/mnt/ssd", "/media/iker/Mi USB"])

    def test_estado_y_avisos(self):
        e = discos.estado(self.escribir("mounts", MOUNTS), self.escribir("fstab", ""), usage)
        n = {x["punto"]: x for x in e["discos"]}
        self.assertEqual(n["/"]["nombre"], "Sistema (microSD)")
        self.assertEqual(n["/mnt/ssd"]["nombre"], "ssd")
        self.assertTrue(n["/mnt/ssd"]["lleno"])
        self.assertFalse(n["/"]["lleno"])
        self.assertEqual(n["/"]["free_gb"], 44.0)
        self.assertEqual(len(e["avisos"]), 1)
        self.assertIn("ssd está casi lleno (98%)", e["avisos"][0])

    def test_ssd_en_fstab_pero_sin_montar(self):
        mounts = "/dev/mmcblk0p2 / ext4 rw 0 0\n"
        fstab = "proc /proc proc defaults 0 0\nUUID=1234-ABCD /mnt/ssd ext4 defaults,nofail 0 2\n"
        e = discos.estado(self.escribir("mounts", mounts), self.escribir("fstab", fstab), usage)
        self.assertEqual(len(e["avisos"]), 1)
        self.assertIn("no está conectado", e["avisos"][0])
        fstab2 = "# UUID=1 /mnt/ssd ext4 defaults 0 2\n"
        self.assertEqual(discos.estado(self.escribir("mounts", mounts), self.escribir("fstab2", fstab2), usage)["avisos"], [])

    def test_sin_archivos_no_falla(self):
        self.assertEqual(discos.estado("/no/existe", "/no/existe"), {"discos": [], "avisos": []})


class Api(test_api.Api):
    def test_ruta(self):
        c, d = self.pedir("/api/discos")
        self.assertEqual(c, 200)
        self.assertIn("discos", d)
        self.assertIn("avisos", d)


if __name__ == "__main__":
    unittest.main()
