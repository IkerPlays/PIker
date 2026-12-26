import json
import os
import tempfile
import threading
import unittest
import urllib.error
import urllib.request
from http.server import ThreadingHTTPServer

from piker import server


class ArchivoWeb(unittest.TestCase):
    def test_raiz_es_la_pantalla_de_arranque(self):
        self.assertTrue(server.archivo_web("/").endswith("boot.html"))

    def test_no_sale_de_la_carpeta(self):
        for ruta in ("/../README.md", "/../../etc/passwd", "/%2e%2e/README.md", "/assets/../../piker/server.py", "\\boot.html", "/boot.html\x00.png"):
            self.assertIsNone(server.archivo_web(ruta), ruta)

    def test_no_existe(self):
        self.assertIsNone(server.archivo_web("/nada.html"))


class Http(unittest.TestCase):
    def setUp(self):
        d = tempfile.mkdtemp(prefix="piker-test-")
        self.addCleanup(__import__("shutil").rmtree, d, True)
        conf = os.path.join(d, "piker.conf")
        with open(conf, "w", encoding="utf-8") as f:
            f.write("[user]\nname = Iker\n")
        self.old = {k: os.environ.get(k) for k in ("PIKER_STATE", "PIKER_CONFIG")}
        os.environ["PIKER_STATE"] = os.path.join(d, "estado.json")
        os.environ["PIKER_CONFIG"] = conf
        self.addCleanup(self.restaurar)
        self.srv = ThreadingHTTPServer(("127.0.0.1", 0), server.Handler)
        threading.Thread(target=self.srv.serve_forever, daemon=True).start()
        self.addCleanup(self.srv.server_close)
        self.addCleanup(self.srv.shutdown)
        self.base = "http://127.0.0.1:%d" % self.srv.server_address[1]

    def restaurar(self):
        for k, v in self.old.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v

    def get(self, ruta):
        return urllib.request.urlopen(self.base + ruta, timeout=5)

    def test_saludo(self):
        r = self.get("/api/saludo")
        d = json.load(r)
        self.assertEqual(d["nombre"], "Iker")
        self.assertIn(d["tipo"], ("primera", "otra"))
        self.assertTrue(d["linea1"].startswith("Bienvenido"))
        self.assertEqual(r.headers["Cache-Control"], "no-store")

    def test_pagina_y_cabeceras(self):
        r = self.get("/")
        self.assertIn("text/html", r.headers["Content-Type"])
        self.assertIn("default-src 'self'", r.headers["Content-Security-Policy"])
        self.assertEqual(r.headers["X-Content-Type-Options"], "nosniff")
        self.assertIn(b"boot.js", r.read())

    def test_activos(self):
        self.assertIn("image/png", self.get("/assets/logo.png").headers["Content-Type"])
        self.assertIn("css", self.get("/boot.css").headers["Content-Type"])

    def post(self, ruta, cuerpo=b"", cabecera=True):
        req = urllib.request.Request(self.base + ruta, data=cuerpo, method="POST")
        if cabecera:
            req.add_header("X-Piker", "1")
        return urllib.request.urlopen(req, timeout=5)

    def test_listo_solo_despues_de_avisar(self):
        server.ESTADO["listo"] = False
        self.assertFalse(json.load(self.get("/api/arranque"))["listo"])
        self.assertTrue(json.load(self.post("/api/listo"))["listo"])
        self.assertTrue(json.load(self.get("/api/arranque"))["listo"])
        server.ESTADO["listo"] = False

    def test_post_a_otra_ruta_da_404(self):
        with self.assertRaises(urllib.error.HTTPError) as cm:
            self.post("/api/saludo")
        self.assertEqual(cm.exception.code, 404)

    def test_el_logo_esta(self):
        r = self.get("/assets/logo.png")
        self.assertEqual(r.headers["Content-Type"], "image/png")
        self.assertTrue(r.read().startswith(b"\x89PNG"))

    def test_404(self):
        with self.assertRaises(urllib.error.HTTPError) as cm:
            self.get("/../README.md")
        self.assertEqual(cm.exception.code, 404)


if __name__ == "__main__":
    unittest.main()


class ArranqueComoModulo(unittest.TestCase):
    """Regresion: con `python -m piker.server` las rutas de los modulos se registraban en otra copia y daban 404."""

    def test_rutas_disponibles(self):
        import subprocess, sys, time, urllib.request, os
        env = dict(os.environ, PIKER_PORT="8790", PIKER_STATE="/tmp/piker-test-estado.json")
        p = subprocess.Popen([sys.executable, "-m", "piker.server"], env=env, cwd=os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                             stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        try:
            for _ in range(50):
                try:
                    r = urllib.request.urlopen("http://127.0.0.1:8790/api/sensor", timeout=1)
                    self.assertEqual(r.status, 200)
                    return
                except OSError:
                    time.sleep(0.1)
            self.fail("el servidor no respondio")
        finally:
            p.terminate()
            p.wait(5)
