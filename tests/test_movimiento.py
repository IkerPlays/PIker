"""Deteccion de movimiento y CSV del sensor."""
import io
import os
import tempfile
import unittest

from PIL import Image

from piker import config, movimiento
from tests import test_api


def jpg(color, cuadro=None):
    im = Image.new("RGB", (160, 120), color)
    if cuadro:
        im.paste((255, 255, 255), cuadro)
    b = io.BytesIO()
    im.save(b, "JPEG")
    return b.getvalue()


class Movimiento(unittest.TestCase):
    def setUp(self):
        d = tempfile.mkdtemp(prefix="piker-test-")
        os.environ["PIKER_STATE_DIR"] = d
        self.addCleanup(os.environ.pop, "PIKER_STATE_DIR", None)

    def test_diferencia(self):
        quieta = jpg((40, 40, 40))
        self.assertLess(movimiento.diferencia(quieta, jpg((42, 41, 40))), 1)               # ruido suave: nada
        self.assertGreater(movimiento.diferencia(quieta, jpg((40, 40, 40), (20, 20, 120, 100))), 40)
        self.assertIsNone(movimiento.diferencia(b"no es una foto", quieta))

    def test_paso_avisa_guarda_y_respeta_el_enfriamiento(self):
        a, b = jpg((40, 40, 40)), jpg((40, 40, 40), (10, 10, 150, 110))
        guardadas = []
        guardar = lambda env=None: (guardadas.append(1), (True, "foto-20260101-000000.jpg"))[1]
        f, aviso = movimiento.paso(None, foto_ahora=lambda: (True, a), guardar_foto=guardar)
        self.assertFalse(aviso)                                                                # la primera vez solo mira
        f, aviso = movimiento.paso(a, foto_ahora=lambda: (True, b), guardar_foto=guardar, ahora=1000.0)
        self.assertTrue(aviso)
        self.assertEqual(len(guardadas), 1)
        self.assertEqual(movimiento.ajustes()["eventos"][-1]["foto"], "foto-20260101-000000.jpg")
        self.assertIn("Movimiento", config.read_json(config.state_file("oled-aviso.json"))["texto"])
        f, aviso = movimiento.paso(a, foto_ahora=lambda: (True, b), guardar_foto=guardar, ahora=1010.0, ultimo_aviso=1000.0)
        self.assertFalse(aviso)                                                                # 10 s despues: aun en enfriamiento
        f, aviso = movimiento.paso(a, foto_ahora=lambda: (True, a), guardar_foto=guardar, ahora=2000.0)
        self.assertFalse(aviso)                                                                # sin cambios: nada

    def test_camara_que_falla(self):
        prev = jpg((1, 1, 1))
        self.assertEqual(movimiento.paso(prev, foto_ahora=lambda: (False, "x")), (prev, False))

    def test_ajustes(self):
        self.assertEqual((movimiento.ajustes()["activo"], movimiento.ajustes()["sensibilidad"]), (False, "media"))
        movimiento.guardar(True, "alta")
        self.assertEqual((movimiento.ajustes()["activo"], movimiento.ajustes()["sensibilidad"]), (True, "alta"))
        with self.assertRaises(ValueError):
            movimiento.guardar(None, "extrema")

    def test_eventos_limitados(self):
        for i in range(70):
            movimiento.registrar_evento(None, 10, ahora=i)
        self.assertEqual(len(movimiento.ajustes()["eventos"]), movimiento.MAX_EVENTOS)


class Api(test_api.Api):
    def test_movimiento(self):
        self.assertFalse(self.pedir("/api/movimiento")[1]["activo"])
        self.assertEqual(self.post("/api/movimiento", {"activo": "si"})[0], 400)
        self.assertEqual(self.post("/api/movimiento", {"sensibilidad": "x"})[0], 400)
        self.assertEqual(self.post("/api/movimiento", {"activo": False, "sensibilidad": "alta"})[0], 200)

    def test_csv(self):
        import time
        from piker.sensor import history
        history.add(config.state_file("sensor-historial.jsonl"), {"temp_c": 21.5, "hum_pct": 40.0, "pres_hpa": 1012.0})
        history.add(config.state_file("sensor-historial.jsonl"), {"temp_c": 22.0, "hum_pct": None, "pres_hpa": None})
        import urllib.request
        txt = urllib.request.urlopen(self.base + "/api/sensor/csv?rango=1h").read().decode()
        lineas = txt.strip().split("\n")
        self.assertEqual(lineas[0], "fecha,temperatura_c,humedad_pct,presion_hpa")
        self.assertEqual(len(lineas), 3)
        self.assertTrue(lineas[1].endswith(",21.5,40.0,1012.0"))
        self.assertTrue(lineas[2].endswith(",22.0,,"))
        self.assertEqual(self.pedir("/api/sensor/csv?rango=1y")[0], 400)


if __name__ == "__main__":
    unittest.main()
