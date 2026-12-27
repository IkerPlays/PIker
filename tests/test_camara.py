"""Camara: fotos, limites, nombres seguros y timelapse (con una camara de mentira)."""
import datetime
import os
import subprocess
import tempfile
import threading
import unittest

from piker import camara
from tests import test_api

JPG = b"\xff\xd8\xff\xe0" + b"0" * 50


def run_ok(cmd, **k):
    open(cmd[-1], "wb").write(JPG)
    return subprocess.CompletedProcess(cmd, 0, b"", b"")


def con(exe):
    return lambda n: "/usr/bin/" + n if n == exe else None


class Camara(unittest.TestCase):
    def env(self):
        d = tempfile.mkdtemp(prefix="piker-test-")
        self.addCleanup(os.environ.pop, "PIKER_STATE_DIR", None)
        os.environ["PIKER_STATE_DIR"] = d

    def test_herramienta_por_prioridad(self):
        self.assertEqual(camara.herramienta(con("rpicam-still"))("/x.jpg")[0], "rpicam-still")
        self.assertEqual(camara.herramienta(con("libcamera-still"))("/x.jpg")[0], "libcamera-still")
        self.assertEqual(camara.herramienta(con("fswebcam"), lambda p: True)("/x.jpg")[0], "fswebcam")
        self.assertIsNone(camara.herramienta(con("fswebcam"), lambda p: False))        # sin /dev/video0 no vale
        self.assertIsNone(camara.herramienta(lambda n: None))

    def test_sin_camara(self):
        ok, msg = camara.hacer_foto("/tmp/x.jpg", which=lambda n: None)
        self.assertFalse(ok)
        self.assertIn("cámara", msg)

    def test_guardar_y_listar(self):
        self.env()
        t = datetime.datetime(2026, 12, 27, 18, 0, 0)
        ok, n1 = camara.guardar_foto(None, t, run_ok, con("rpicam-still"))
        ok2, n2 = camara.guardar_foto(None, t, run_ok, con("rpicam-still"))              # mismo segundo: no pisa
        self.assertTrue(ok and ok2)
        self.assertNotEqual(n1, n2)
        self.assertEqual(len(camara.listar()), 2)
        self.assertTrue(camara.borrar(n1))
        self.assertFalse(camara.borrar(n1))

    def test_foto_mala_no_se_guarda(self):
        self.env()
        def run_malo(cmd, **k):
            open(cmd[-1], "wb").write(b"no soy una foto")
            return subprocess.CompletedProcess(cmd, 0, b"", b"")
        ok, msg = camara.guardar_foto(None, None, run_malo, con("rpicam-still"))
        self.assertFalse(ok)
        self.assertEqual(camara.listar(), [])
        ok, _ = camara.guardar_foto(None, None, lambda c, **k: subprocess.CompletedProcess(c, 1, b"", b"x"), con("rpicam-still"))
        self.assertFalse(ok)

    def test_nombres_seguros(self):
        self.env()
        for n in ("../x.jpg", "/etc/passwd", "foto.jpg", "", None, "foto-20260101-000000.jpg/../x"):
            self.assertIsNone(camara.ruta_foto(n), n)

    def test_limite_de_fotos(self):
        self.env()
        os.makedirs(camara.carpeta())
        for i in range(12):
            open(os.path.join(camara.carpeta(), "foto-20260101-0000%02d.jpg" % i), "wb").write(JPG)
        camara.limpiar(None, 5)
        self.assertEqual(len(camara.listar()), 5)
        self.assertEqual(camara.listar()[0]["archivo"], "foto-20260101-000011.jpg")        # se queda con las nuevas

    def test_foto_al_momento_no_deja_rastro(self):
        self.env()
        ok, datos = camara.foto_al_momento(run_ok, con("rpicam-still"))
        self.assertTrue(ok)
        self.assertEqual(datos[:3], b"\xff\xd8\xff")
        self.assertEqual(camara.listar(), [])

    def test_timelapse(self):
        self.env()
        self.assertFalse(camara.iniciar_timelapse(None, 1, 5)[0])         # cada < 5 s
        self.assertFalse(camara.iniciar_timelapse(None, 10, 1)[0])
        self.assertFalse(camara.iniciar_timelapse(None, True, 5)[0])
        hechas = threading.Event()
        def hacer(env):
            hechas.set()
            return True, "x"
        camara.TIMELAPSE["activo"] = False
        self.assertTrue(camara.iniciar_timelapse(None, 10, 5, hacer)[0])
        self.assertEqual(camara.iniciar_timelapse(None, 10, 5, hacer), (False, "Ya hay un timelapse en marcha."))
        self.assertTrue(hechas.wait(3))
        camara.parar_timelapse()
        for _ in range(50):
            if not camara.TIMELAPSE["activo"]:
                break
            threading.Event().wait(0.05)
        self.assertFalse(camara.TIMELAPSE["activo"])


class Api(test_api.Api):
    def test_estado_y_errores(self):
        c, d = self.pedir("/api/camara")
        self.assertEqual(c, 200)
        self.assertIn("disponible", d)
        self.assertEqual(self.pedir("/api/camara/foto?archivo=../x")[0], 404)
        self.assertEqual(self.post("/api/camara/borrar", {"archivo": "x"})[0], 404)
        self.assertEqual(self.post("/api/camara/timelapse", {"cada": 1, "total": 5})[0], 400)
        self.assertEqual(self.pedir("/api/camara/fotos")[1]["fotos"], [])


if __name__ == "__main__":
    unittest.main()
