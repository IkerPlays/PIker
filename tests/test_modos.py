"""Selector de modos: /api/modo, /api/captura, la pagina del selector y el modo Dev que se abre desde el selector."""
import json
import os
import unittest
import urllib.error
import urllib.request

from piker import server
from tests import test_api

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PNG = b"\x89PNG\r\n\x1a\n" + b"0" * 20


class Modos(test_api.Api):
    def setUp(self):
        super().setUp()
        server.ESTADO.update({"listo": False, "modo": "arranque"})
        server.CAPTURA.update({"datos": None, "tipo": None})
        self.port = self.srv.server_address[1]

    def get(self, ruta):
        return self.pedir(ruta)

    def estado_captura(self):
        try:
            with urllib.request.urlopen(self.base + "/api/captura", timeout=5) as r:
                return r.status
        except urllib.error.HTTPError as e:
            return e.code

    def raw(self, ruta, datos, tipo="application/octet-stream", cabecera=True):
        h = {"Content-Type": tipo}
        if cabecera:
            h["X-Piker"] = "1"
        req = urllib.request.Request("http://127.0.0.1:%d%s" % (self.port, ruta), data=datos, method="POST", headers=h)
        try:
            with urllib.request.urlopen(req, timeout=5) as r:
                return r.status, r.read()
        except urllib.error.HTTPError as e:
            return e.code, e.read()

    def test_listo_pasa_a_selector(self):
        self.assertEqual(self.get("/api/modo")[1]["modo"], "arranque")
        self.post("/api/listo", {})
        self.assertEqual(self.get("/api/modo")[1]["modo"], "selector")

    def test_cambiar_de_modo(self):
        for m in ("system", "dev", "escritorio", "gaming", "selector"):
            c, d = self.post("/api/modo", {"modo": m})
            self.assertEqual((c, d["modo"]), (200, m))
            self.assertEqual(self.get("/api/modo")[1]["modo"], m)

    def test_modo_no_valido(self):
        for m in ("arranque", "hack", "", None, 5):
            self.assertEqual(self.post("/api/modo", {"modo": m})[0], 400, m)

    def test_captura(self):
        self.assertEqual(self.estado_captura(), 404)
        c, _ = self.raw("/api/captura", PNG)
        self.assertEqual(c, 200)
        req = urllib.request.urlopen("http://127.0.0.1:%d/api/captura" % self.port, timeout=5)
        self.assertEqual(req.headers["Content-Type"], "image/png")
        self.assertEqual(req.read(), PNG)

    def test_captura_exige_imagen_y_cabecera_y_limite(self):
        self.assertEqual(self.raw("/api/captura", b"no soy una imagen")[0], 400)
        self.assertEqual(self.raw("/api/captura", PNG, cabecera=False)[0], 403)
        import http.client
        c = http.client.HTTPConnection("127.0.0.1", self.port, timeout=5)          # solo la cabecera: el servidor lo rechaza sin leer el cuerpo
        c.putrequest("POST", "/api/captura")
        c.putheader("X-Piker", "1")
        c.putheader("Content-Length", str(server.MAX_CAPTURA + 1))
        c.endheaders()
        self.assertEqual(c.getresponse().status, 413)
        c.close()
        self.assertEqual(self.estado_captura(), 404)

    def test_la_captura_se_borra_al_elegir_un_modo(self):
        self.raw("/api/captura", PNG)
        self.post("/api/modo", {"modo": "selector"})
        self.assertEqual(self.estado_captura(), 200)
        self.post("/api/modo", {"modo": "escritorio"})
        self.assertEqual(self.estado_captura(), 404)

    def test_las_rutas_json_siguen_limitadas_a_64_kb(self):
        c, _ = self.post("/api/modo", {"modo": "selector", "relleno": "x" * (server.MAX_BODY + 10)})
        self.assertEqual(c, 413)

    def test_dev_solo_en_modo_dev(self):
        self.assertFalse(self.get("/api/dev")[1]["activo"])
        self.assertEqual(self.get("/api/dev/rutas")[0], 403)
        self.post("/api/modo", {"modo": "dev"})
        self.assertTrue(self.get("/api/dev")[1]["activo"])
        self.assertEqual(self.get("/api/dev/rutas")[0], 200)
        self.post("/api/modo", {"modo": "system"})
        self.assertEqual(self.get("/api/dev/rutas")[0], 403)

    def test_pagina_del_selector(self):
        with urllib.request.urlopen("http://127.0.0.1:%d/selector" % self.port, timeout=5) as r:
            html = r.read().decode()
        for texto in ("System Zone", "Modo Dev", "Escritorio", "Gaming Mode"):
            self.assertIn(texto, html)
        for modo in ("system", "dev", "escritorio", "gaming"):
            self.assertIn('data-modo="%s"' % modo, html)

    def test_el_selector_no_usa_estilos_ni_scripts_en_linea(self):
        for f in ("selector.html", "panel.html"):
            html = open(os.path.join(ROOT, "web", f), encoding="utf-8").read()
            self.assertNotIn("<script>", html)
            self.assertNotIn(" style=", html)


if __name__ == "__main__":
    unittest.main()
