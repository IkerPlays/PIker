import json
import math
import os
import struct
import tempfile
import unittest

from piker import audio, sd


class R:
    def __init__(self, rc=0, out="", err=""):
        self.returncode, self.stdout, self.stderr = rc, out, err


LSBLK = json.dumps({"blockdevices": [
    {"name": "mmcblk0", "path": "/dev/mmcblk0", "type": "disk", "rm": False, "tran": None, "children": [
        {"name": "mmcblk0p1", "path": "/dev/mmcblk0p1", "type": "part", "fstype": "vfat", "mountpoint": "/boot/firmware", "rm": False},
        {"name": "mmcblk0p2", "path": "/dev/mmcblk0p2", "type": "part", "fstype": "ext4", "mountpoint": "/", "rm": False}]},
    {"name": "sda", "path": "/dev/sda", "type": "disk", "rm": True, "tran": "usb", "children": [
        {"name": "sda1", "path": "/dev/sda1", "type": "part", "fstype": "exfat", "label": "CAMARA", "size": "64G", "mountpoint": None, "rm": True}]},
    {"name": "sdb", "path": "/dev/sdb", "type": "disk", "rm": False, "tran": "sata", "children": [
        {"name": "sdb1", "path": "/dev/sdb1", "type": "part", "fstype": "ext4", "mountpoint": "/", "rm": False}]}]})


class Lector(unittest.TestCase):
    def test_solo_extraibles_y_nunca_el_sistema(self):
        d = sd.parse_lsblk(LSBLK)
        self.assertEqual([x["dev"] for x in d], ["/dev/sda1"])
        self.assertEqual(d[0]["etiqueta"], "CAMARA")

    def test_lsblk_roto(self):
        self.assertEqual(sd.parse_lsblk("no json"), [])
        self.assertEqual(sd.parse_lsblk("{}"), [])

    def test_no_monta_lo_que_no_es_extraible(self):
        run = lambda cmd, **k: R(0, LSBLK)
        for dev in ("/dev/mmcblk0p2", "/dev/sdb1", "/etc/passwd", "/dev/sda1; rm -rf /", None, "../../dev/sda1"):
            self.assertFalse(sd.montar(dev, run)[0], dev)
            self.assertFalse(sd.expulsar(dev, run)[0], dev)

    def test_montar_ok(self):
        def run(cmd, **k):
            return R(0, LSBLK) if cmd[0] == "lsblk" else R(0, "Mounted /dev/sda1 at /media/pi/CAMARA\n")
        self.assertEqual(sd.montar("/dev/sda1", run), (True, "montada", "/media/pi/CAMARA"))

    def test_montar_ya_montada(self):
        def run(cmd, **k):
            return R(0, LSBLK) if cmd[0] == "lsblk" else R(1, "", "Error mounting: already mounted at `/media/pi/CAMARA'.")
        ok, msg, punto = sd.montar("/dev/sda1", run)
        self.assertEqual((ok, punto), (True, "/media/pi/CAMARA"))

    def test_expulsar_apaga_el_disco(self):
        vistos = []

        def run(cmd, **k):
            vistos.append(cmd)
            return R(0, LSBLK) if cmd[0] == "lsblk" else R(0, "")
        self.assertTrue(sd.expulsar("/dev/sda1", run)[0])
        self.assertIn(["udisksctl", "power-off", "-b", "/dev/sda", "--no-user-interaction"], vistos)

    def test_expulsar_falla_si_esta_ocupada(self):
        run = lambda cmd, **k: R(0, LSBLK) if cmd[0] == "lsblk" else R(1, "", "target is busy")
        ok, msg = sd.expulsar("/dev/sda1", run)
        self.assertFalse(ok)
        self.assertIn("busy", msg)


class Importar(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.mkdtemp(prefix="piker-test-")
        self.addCleanup(__import__("shutil").rmtree, self.d, True)
        self.o, self.dst = os.path.join(self.d, "sd"), os.path.join(self.d, "fotos")
        os.makedirs(os.path.join(self.o, "DCIM", "100"))
        os.makedirs(os.path.join(self.o, ".Trash"))

    def f(self, rel, datos=b"x"):
        p = os.path.join(self.o, rel)
        with open(p, "wb") as fh:
            fh.write(datos)
        return p

    def test_copia_solo_fotos(self):
        self.f("DCIM/100/a.jpg")
        self.f("DCIM/100/b.PNG")
        self.f("DCIM/100/doc.txt")
        self.f(".Trash/x.jpg")
        r = sd.importar(self.o, self.dst)
        self.assertEqual(r["copiadas"], 2)
        self.assertEqual(sorted(os.listdir(self.dst)), ["a.jpg", "b.PNG"])

    def test_no_sobreescribe_ni_repite(self):
        self.f("DCIM/100/a.jpg", b"1234")
        sd.importar(self.o, self.dst)
        r = sd.importar(self.o, self.dst)
        self.assertEqual((r["copiadas"], r["omitidas"]), (0, 1))
        os.makedirs(os.path.join(self.o, "DCIM", "101"))
        self.f("DCIM/101/a.jpg", b"otra foto distinta")
        r = sd.importar(self.o, self.dst)
        self.assertEqual(r["copiadas"], 1)
        self.assertEqual(sorted(os.listdir(self.dst)), ["a-1.jpg", "a.jpg"])
        with open(os.path.join(self.dst, "a.jpg"), "rb") as fh:
            self.assertEqual(fh.read(), b"1234")

    def test_ignora_enlaces_simbolicos(self):
        secreto = os.path.join(self.d, "secreto.jpg")
        open(secreto, "w").write("privado")
        os.symlink(secreto, os.path.join(self.o, "DCIM", "enlace.jpg"))
        os.symlink(self.d, os.path.join(self.o, "DCIM", "carpeta"))
        self.assertEqual(sd.importar(self.o, self.dst)["copiadas"], 0)

    def test_limite(self):
        for i in range(5):
            self.f("DCIM/100/%d.jpg" % i)
        self.assertEqual(len(sd.buscar_fotos(self.o, limite=3)), 3)


def pactl(info=None, sinks=None, sources=None, log=None):
    info = info or {"default_sink_name": "usb-sink", "default_source_name": "usb-mic"}
    sinks = sinks if sinks is not None else [
        {"name": "usb-sink", "description": "USB Audio", "mute": False, "volume": {"front-left": {"value_percent": "60%"}, "front-right": {"value_percent": "70%"}}, "properties": {"device.bus": "usb"}},
        {"name": "hdmi-sink", "description": "HDMI", "mute": True, "volume": {}, "properties": {}}]
    sources = sources if sources is not None else [
        {"name": "usb-mic", "description": "Micro USB", "mute": False, "volume": {"mono": {"value_percent": "80%"}}, "properties": {"device.bus": "usb"}},
        {"name": "usb-sink.monitor", "description": "Monitor", "mute": False, "volume": {}, "properties": {}}]

    def run(cmd, **k):
        if log is not None:
            log.append(cmd)
        if cmd[:2] == ["pactl", "--format=json"]:
            return R(0, json.dumps({"info": info, "sinks": sinks, "sources": sources}[cmd[2] if cmd[2] == "info" else cmd[3]]).encode())
        return R(0, b"")
    return run


class Audio(unittest.TestCase):
    def test_estado(self):
        e = audio.estado(pactl())
        self.assertTrue(e["disponible"] and e["usb"])
        self.assertEqual([s["nombre"] for s in e["salidas"]], ["usb-sink", "hdmi-sink"])
        self.assertEqual(e["salidas"][0]["volumen"], 65)
        self.assertTrue(e["salidas"][0]["predeterminado"])
        self.assertEqual([s["nombre"] for s in e["entradas"]], ["usb-mic"])         # sin el monitor

    def test_sin_audio(self):
        e = audio.estado(lambda *a, **k: R(1, b""))
        self.assertFalse(e["disponible"])

    def test_volumen_se_limita_a_100(self):
        log = []
        self.assertTrue(audio.volumen("salida", "usb-sink", 500, pactl(log=log))[0])
        self.assertIn(["pactl", "set-sink-volume", "usb-sink", "100%"], log)
        self.assertIn(["pactl", "set-sink-volume", "usb-sink", "0%"] if audio.volumen("salida", "usb-sink", -5, pactl(log=log)) else [], log)

    def test_volumen_valores_raros(self):
        for v in (None, "alto", float("nan"), True):
            self.assertFalse(audio.volumen("salida", "usb-sink", v, pactl())[0], v)

    def test_solo_dispositivos_que_existen(self):
        log = []
        self.assertFalse(audio.predeterminar("salida", "no-existe; rm -rf /", pactl(log=log))[0])
        self.assertFalse(audio.volumen("salida", "-x", 50, pactl(log=log))[0])
        self.assertFalse(audio.predeterminar("otro", "usb-sink", pactl())[0])
        self.assertFalse([c for c in log if c[1].startswith("set-")])
        self.assertTrue(audio.predeterminar("entrada", "usb-mic", pactl(log=log))[0])
        self.assertIn(["pactl", "set-default-source", "usb-mic"], log)

    def test_nivel(self):
        self.assertEqual(audio.nivel_pcm(b"\x00\x00" * 1000), 0)
        self.assertEqual(audio.nivel_pcm(b""), 0)
        fuerte = struct.pack("<1000h", *[int(30000 * math.sin(i / 5)) for i in range(1000)])
        suave = struct.pack("<1000h", *[int(300 * math.sin(i / 5)) for i in range(1000)])
        self.assertGreater(audio.nivel_pcm(fuerte), audio.nivel_pcm(suave))
        self.assertLessEqual(audio.nivel_pcm(fuerte), 100)

    def test_probar_microfono(self):
        datos = struct.pack("<500h", *[int(10000 * math.sin(i / 3)) for i in range(500)])
        ok, nivel, _ = audio.probar_microfono(2, lambda *a, **k: R(0, datos))
        self.assertTrue(ok)
        self.assertGreater(nivel, 30)
        self.assertFalse(audio.probar_microfono(2, lambda *a, **k: R(1, b"", b"sin dispositivo"))[0])

    def test_sin_arecord(self):
        def run(*a, **k):
            raise FileNotFoundError
        self.assertFalse(audio.probar_microfono(2, run)[0])
        self.assertFalse(audio.probar_altavoz(run)[0])


if __name__ == "__main__":
    unittest.main()
