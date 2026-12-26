import os
import subprocess
import tempfile
import unittest

from piker import dev
from tests import test_api


class R:
    def __init__(self, rc=0, out="", err=""):
        self.returncode, self.stdout, self.stderr = rc, out, err


class Logica(unittest.TestCase):
    def test_comando_permitido(self):
        vistos = []
        r = dev.comando("temperatura", lambda cmd, **k: (vistos.append(cmd), R(0, "temp=51.0'C\n"))[1])
        self.assertEqual(vistos, [["vcgencmd", "measure_temp"]])
        self.assertIn("51.0", r["salida"])

    def test_comando_no_permitido(self):
        llamado = []
        for n in ("rm -rf /", "temperatura; reboot", "", None, ["ls"], "../bin/sh"):
            self.assertIsNone(dev.comando(n, lambda *a, **k: llamado.append(1)), n)
        self.assertEqual(llamado, [])

    def test_ningun_comando_usa_shell(self):
        for n, cmd in dev.COMANDOS.items():
            self.assertIsInstance(cmd, list, n)
            self.assertNotIn(cmd[0], ("sh", "bash", "sudo", "su"), n)

    def test_programa_que_falta(self):
        def run(*a, **k):
            raise FileNotFoundError
        self.assertIn("no esta instalado", dev.comando("i2c", run)["salida"])

    def test_salida_enorme_se_corta(self):
        r = dev.comando("usb", lambda *a, **k: R(0, "x" * 100000))
        self.assertLessEqual(len(r["salida"]), dev.MAX_SALIDA)

    def test_reiniciar_solo_unidades_de_piker(self):
        vistos = []
        run = lambda cmd, **k: (vistos.append(cmd), R())[1]
        self.assertTrue(dev.reiniciar("piker-oled", run)[0])
        for malo in ("ssh", "piker.service; poweroff", "", None, "../x"):
            self.assertFalse(dev.reiniciar(malo, run)[0], malo)
        self.assertEqual(vistos, [["systemctl", "restart", "piker-oled.service"]])

    def test_registro_limita_lineas(self):
        vistos = []
        dev.registro("piker", 99999, lambda cmd, **k: (vistos.append(cmd), R(0, "a"))[1])
        dev.registro("piker", "mucho", lambda cmd, **k: (vistos.append(cmd), R(0, "a"))[1])
        self.assertEqual([c[c.index("-n") + 1] for c in vistos], ["500", "100"])
        self.assertIsNone(dev.registro("sshd", 10, lambda *a, **k: R()))

    def test_servicios(self):
        s = dev.servicios(lambda cmd, **k: R(0, "active\n") if "piker.service" in cmd else R(3, "inactive\n"))
        self.assertEqual([(x["unidad"], x["estado"]) for x in s], [("piker", "active"), ("piker-oled", "inactive"), ("piker-sensor", "inactive")])


class Rutas(test_api.Api):
    def activar(self):
        with open(os.environ["PIKER_CONFIG"], "w") as f:
            f.write("[dev]\nenabled = true\n")

    def test_desactivado_por_defecto(self):
        self.assertEqual(self.pedir("/api/dev")[1], {"activo": False})
        for ruta in ("/api/dev/rutas", "/api/dev/servicios", "/api/dev/comandos", "/api/dev/registro?unidad=piker"):
            self.assertEqual(self.pedir(ruta)[0], 403, ruta)
        for ruta in ("/api/dev/ejecutar", "/api/dev/reiniciar"):
            self.assertEqual(self.post(ruta, {"nombre": "red", "unidad": "piker"})[0], 403, ruta)

    def test_activado(self):
        self.activar()
        self.assertTrue(self.pedir("/api/dev")[1]["activo"])
        c, d = self.pedir("/api/dev/rutas")
        self.assertEqual(c, 200)
        self.assertIn("GET /api/estado", d["rutas"])
        self.assertIn("red", self.pedir("/api/dev/comandos")[1]["comandos"])
        self.assertEqual(self.post("/api/dev/ejecutar", {"nombre": "borrar todo"})[0], 400)
        self.assertEqual(self.post("/api/dev/reiniciar", {"unidad": "ssh"})[0], 400)
        self.assertEqual(self.pedir("/api/dev/registro?unidad=ssh")[0], 400)


if __name__ == "__main__":
    unittest.main()
