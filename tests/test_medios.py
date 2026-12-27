import subprocess
import unittest

from piker import medios
from tests import test_api


def run_de(activo, instalado):
    def run(cmd, **k):
        if cmd[1] == "is-active":
            return subprocess.CompletedProcess(cmd, 0 if activo else 3, "active\n" if activo else "inactive\n", "")
        if cmd[1] == "cat":
            return subprocess.CompletedProcess(cmd, 0 if instalado else 1, "", "")
        return subprocess.CompletedProcess(cmd, 0, "", "")
    return run


class Medios(unittest.TestCase):
    def test_estados(self):
        w = lambda n: "/bin/" + n
        e = medios.estado(run_de(True, True), w, lambda: "192.168.1.9")
        self.assertEqual((e["instalado"], e["activo"], e["url"]), (True, True, "http://192.168.1.9:8096"))
        e = medios.estado(run_de(False, True), w, lambda: "192.168.1.9")
        self.assertEqual((e["activo"], e["url"]), (False, "http://192.168.1.9:8096"))
        e = medios.estado(run_de(False, False), w, lambda: "192.168.1.9")
        self.assertEqual((e["instalado"], e["url"]), (False, None))
        self.assertFalse(medios.estado(which=lambda n: None)["instalado"])

    def test_sin_ip(self):
        self.assertIsNone(medios.estado(run_de(True, True), lambda n: "/x", lambda: None)["url"])

    def test_accion_solo_start_o_stop(self):
        self.assertFalse(medios.accion("restart; reboot")[0])
        vistos = []
        run = lambda c, **k: (vistos.append(c), subprocess.CompletedProcess(c, 0, "", ""))[1]
        self.assertTrue(medios.accion("start", run)[0])
        self.assertEqual(vistos[0], ["systemctl", "start", "jellyfin.service"])


class Api(test_api.Api):
    def test_api(self):
        self.assertIn("instalado", self.pedir("/api/medios")[1])
        self.assertEqual(self.post("/api/medios/accion", {"accion": "x"})[0], 400)
        self.assertIn(self.post("/api/medios/accion", {"accion": "encender"})[0], (409, 503))   # aqui no hay Jellyfin


if __name__ == "__main__":
    unittest.main()
