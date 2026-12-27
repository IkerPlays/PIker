"""El tiempo (Open-Meteo, opcional) y las notas."""
import json
import os
import tempfile
import unittest
import urllib.error

from piker import config, notas, tiempo
from tests import test_api

RESP = json.dumps({"current": {"temperature_2m": 18.46, "weather_code": 61, "wind_speed_10m": 12.0},
                   "daily": {"time": ["2026-12-27", "2026-12-28", "2026-12-29"], "temperature_2m_max": [19, 20, 17], "temperature_2m_min": [9, 8, 7], "precipitation_probability_max": [80, 10, 0]}}).encode()


class R:
    def __init__(s, d): s.d = d
    def read(s, n=-1): return s.d
    def __enter__(s): return s
    def __exit__(s, *a): return False


class Base(unittest.TestCase):
    def setUp(self):
        d = tempfile.mkdtemp(prefix="piker-test-")
        os.environ["PIKER_STATE_DIR"] = d
        self.addCleanup(os.environ.pop, "PIKER_STATE_DIR", None)


class Tiempo(Base):
    def test_apagado_por_defecto_y_no_conecta(self):
        r = tiempo.obtener(abrir=lambda *a, **k: self.fail("no debia conectar"))
        self.assertFalse(r["ok"])

    def test_guardar_valida_y_redondea(self):
        tiempo.guardar(True, 40.41678, -3.70379, "Madrid")
        a = tiempo.ajustes()
        self.assertEqual((a["activo"], a["lat"], a["lon"], a["nombre"]), (True, 40.42, -3.7, "Madrid"))
        for malo in ((91, 0), (0, 181), ("x", 0), (None, None), (float("nan"), 0)):
            with self.assertRaises(ValueError, msg=str(malo)):
                tiempo.guardar(True, malo[0], malo[1], "x")

    def test_consulta_cache_y_sin_internet(self):
        tiempo.guardar(True, 40.4, -3.7, "Madrid")
        vistas = []
        def abrir(req, timeout):
            vistas.append(req.full_url)
            return R(RESP)
        r = tiempo.obtener(ahora=1000.0, abrir=abrir)
        self.assertEqual((r["datos"]["temp_c"], r["datos"]["estado"], len(r["datos"]["dias"])), (18.5, "Lluvia débil", 3))
        self.assertIn("latitude=40.40", vistas[0])
        self.assertNotIn("Madrid", vistas[0])                                         # el nombre no sale de la Pi
        tiempo.obtener(ahora=1100.0, abrir=abrir)
        self.assertEqual(len(vistas), 1)                                              # cache de 30 min
        def sin_red(req, timeout): raise urllib.error.URLError("sin red")
        r = tiempo.obtener(ahora=1000.0 + 4000, abrir=sin_red)
        self.assertTrue(r["ok"] and r["vieja"])                                       # ensena lo ultimo
        tiempo.guardar(True, 41.0, 2.1, "Barcelona")                                  # otra ciudad: cache borrada
        self.assertFalse(tiempo.obtener(ahora=9000.0, abrir=sin_red)["ok"])

    def test_respuesta_rara(self):
        tiempo.guardar(True, 1, 1, "")
        r = tiempo.obtener(abrir=lambda req, timeout: R(b'{"current": 5, "daily": []}'))
        self.assertFalse(r["ok"])


class Notas(Base):
    def test_ciclo(self):
        a = notas.anadir("Comprar <b>pan</b>")
        b = notas.anadir("Llamar")
        self.assertEqual((a, b), (1, 2))
        self.assertTrue(notas.marcar(a, True))
        self.assertTrue(notas.listar()[0]["hecha"])
        self.assertTrue(notas.borrar(a))
        self.assertFalse(notas.borrar(a))
        self.assertFalse(notas.marcar(99, True))
        self.assertEqual(notas.anadir("otra"), 3)                                     # ids no se reutilizan

    def test_limites(self):
        with self.assertRaises(ValueError):
            notas.anadir("   ")
        for i in range(notas.MAX):
            notas.anadir("n%d" % i)
        with self.assertRaises(ValueError):
            notas.anadir("una mas")

    def test_fichero_roto(self):
        open(config.state_file("notas.json"), "w").write('[1, "x", {"id": "a"}, {"id": 2, "texto": "ok"}]')
        self.assertEqual([n["texto"] for n in notas.listar()], ["ok"])


class Api(test_api.Api):
    def test_notas(self):
        self.assertEqual(self.post("/api/notas/anadir", {"texto": ""})[0], 400)
        c, d = self.post("/api/notas/anadir", {"texto": "Hola"})
        self.assertEqual(self.post("/api/notas/marcar", {"id": d["id"], "hecha": True})[0], 200)
        self.assertEqual(self.post("/api/notas/marcar", {"id": "1"})[0], 400)
        self.assertEqual(self.post("/api/notas/borrar", {"id": 99})[0], 404)
        self.assertEqual(self.post("/api/notas/borrar", {"id": d["id"]})[0], 200)

    def test_tiempo_y_kiosko(self):
        self.assertFalse(self.pedir("/api/tiempo")[1]["ok"])
        self.assertEqual(self.post("/api/tiempo/ajustes", {"activo": True, "lat": 200, "lon": 0})[0], 400)
        self.assertEqual(self.post("/api/tiempo/ajustes", {"activo": "si", "lat": 1, "lon": 1})[0], 400)
        self.post("/api/perfiles/crear", {"nombre": "T", "acento": "azul", "widgets": ["tiempo", "notas"]})
        self.post("/api/perfiles/activar", {"id": "t"})
        self.post("/api/notas/anadir", {"texto": "pendiente"})
        d = self.pedir("/api/kiosko")[1]["datos"]
        self.assertEqual(d["notas"][0]["texto"], "pendiente")
        self.assertFalse(d["tiempo"]["ok"])


if __name__ == "__main__":
    unittest.main()
