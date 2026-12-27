"""Diagnostico: cada comprobacion con datos simulados."""
import os
import subprocess
import tempfile
import unittest

from piker import config, diagnostico as d
from tests import test_api


def cp(txt=""):
    f = tempfile.mkdtemp(prefix="piker-test-") + "/c.conf"
    open(f, "w").write(txt)
    os.environ["PIKER_CONFIG"] = f
    return config.load()


def env_estado():
    base = tempfile.mkdtemp(prefix="piker-test-")
    os.environ["PIKER_STATE_DIR"] = base
    return base


class Comprobaciones(unittest.TestCase):
    def tearDown(self):
        os.environ.pop("PIKER_CONFIG", None)
        os.environ.pop("PIKER_STATE_DIR", None)

    def test_i2c(self):
        self.assertEqual(d.i2c(cp(), existe=lambda p: False)["estado"], "fallo")
        self.assertEqual(d.i2c(cp(), which=lambda n: None, existe=lambda p: True)["estado"], "aviso")
        tabla = "     0  1  2  3  4  5  6  7  8  9  a  b  c  d  e  f\n30: -- -- -- -- -- -- -- -- -- -- -- -- 3c -- -- --\n70: -- -- -- -- -- -- 76 --\n"
        run = lambda c, **k: subprocess.CompletedProcess(c, 0, tabla, "")
        r = d.i2c(cp(), run=run, which=lambda n: "/x", existe=lambda p: True)
        self.assertEqual(r["estado"], "ok")
        self.assertIn("3c", r["detalle"])
        self.assertIn("76", r["detalle"])
        vacio = lambda c, **k: subprocess.CompletedProcess(c, 0, "30: -- -- --\n", "")
        self.assertEqual(d.i2c(cp(), run=vacio, which=lambda n: "/x", existe=lambda p: True)["estado"], "aviso")

    def test_oled(self):
        self.assertEqual(d.oled(cp("[oled]\nenabled = false\n"))["estado"], "apagado")
        base = env_estado()
        self.assertEqual(d.oled(cp())["estado"], "fallo")
        config.write_json(config.state_file("oled-estado.json"), {"ok": True})
        self.assertEqual(d.oled(cp())["estado"], "ok")

    def test_sensor(self):
        env_estado()
        c = cp()
        self.assertEqual(d.sensor(c)["estado"], "fallo")
        import time
        config.write_json(config.state_file("sensor-estado.json"), {"ok": True})
        config.write_json(config.state_file("sensor.json"), {"temp_c": 21.5, "hum_pct": 40, "pres_hpa": 1012, "ts": time.time()})
        self.assertEqual(d.sensor(c)["estado"], "ok")
        config.write_json(config.state_file("sensor.json"), {"temp_c": 21.5, "hum_pct": 40, "pres_hpa": 1012, "ts": time.time() - 9999})
        self.assertEqual(d.sensor(c)["estado"], "fallo")

    def test_fuente_y_disco(self):
        c = cp()
        self.assertEqual(d.alimentacion({"throttled": {"now": ["undervolt"]}}, c)["estado"], "fallo")
        self.assertEqual(d.alimentacion({"throttled": {"now": ["soft_temp"]}}, c)["estado"], "aviso")
        self.assertEqual(d.alimentacion({"temp_c": 50, "throttled": {"now": []}}, c)["estado"], "ok")
        self.assertEqual(d.almacenamiento({"disk": {"pct": 99}, "mem": {"pct": 10}}, c)["estado"], "aviso")
        self.assertEqual(d.almacenamiento({"disk": {"pct": 10}, "mem": {"pct": 10}}, c)["estado"], "ok")

    def test_tactil(self):
        self.assertEqual(d.tactil(lambda: "N: Name=\"ILITEK ILITEK-TP touch\"")["estado"], "ok")
        self.assertEqual(d.tactil(lambda: "N: Name=\"Logitech Mouse\"")["estado"], "aviso")

    def test_servicios(self):
        activo = lambda c, **k: subprocess.CompletedProcess(c, 0, "active\n", "")
        self.assertEqual(d.servicios(activo, lambda n: "/x")["estado"], "ok")
        parado = lambda c, **k: subprocess.CompletedProcess(c, 3, "inactive\n", "")
        r = d.servicios(parado, lambda n: "/x")
        self.assertEqual(r["estado"], "fallo")
        self.assertIn("piker-oled", r["detalle"])
        self.assertEqual(d.servicios(activo, lambda n: None)["estado"], "desconocido")

    def test_todo_nunca_lanza_y_cuenta(self):
        env_estado()
        r = d.todo(cp(), run=lambda c, **k: (_ for _ in ()).throw(OSError("x")), which=lambda n: None)
        self.assertGreaterEqual(len(r["resultados"]), 10)
        self.assertEqual(sum(r["resumen"].values()), len(r["resultados"]))
        for x in r["resultados"]:
            self.assertIn(x["estado"], ("ok", "aviso", "fallo", "apagado", "desconocido"))
            for k in ("id", "nombre", "detalle", "consejo"):
                self.assertIn(k, x)


class Api(test_api.Api):
    def test_diagnostico(self):
        c, r = self.pedir("/api/diagnostico")
        self.assertEqual(c, 200)
        self.assertIn("resumen", r)
        self.assertTrue(r["resultados"])


if __name__ == "__main__":
    unittest.main()
