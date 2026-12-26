import json
import os
import tempfile
import threading
import unittest
import urllib.error
import urllib.request
from http.server import ThreadingHTTPServer

from piker import server


class Api(unittest.TestCase):
    def setUp(self):
        d = tempfile.mkdtemp(prefix="piker-test-")
        self.addCleanup(__import__("shutil").rmtree, d, True)
        self.old = {k: os.environ.get(k) for k in ("PIKER_STATE", "PIKER_CONFIG", "PIKER_STATE_DIR")}
        os.environ["PIKER_STATE"] = os.path.join(d, "estado.json")
        os.environ["PIKER_STATE_DIR"] = d
        os.environ["PIKER_CONFIG"] = os.path.join(d, "piker.conf")
        self.addCleanup(self.restaurar)
        server.cargar_modulos()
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

    def pedir(self, ruta, metodo="GET", cuerpo=None, cabeceras=None):
        data = None if cuerpo is None else (cuerpo if isinstance(cuerpo, bytes) else json.dumps(cuerpo).encode())
        req = urllib.request.Request(self.base + ruta, data=data, method=metodo)
        for k, v in (cabeceras or {}).items():
            req.add_header(k, v)
        try:
            r = urllib.request.urlopen(req, timeout=5)
            return r.status, json.loads(r.read().decode() or "null")
        except urllib.error.HTTPError as e:
            return e.code, json.loads(e.read().decode() or "null") if e.headers.get("Content-Type", "").startswith("application/json") else None

    def post(self, ruta, cuerpo=None, **kw):
        return self.pedir(ruta, "POST", {} if cuerpo is None else cuerpo, dict({"X-Piker": "1"}, **kw))

    def test_estado(self):
        c, d = self.pedir("/api/estado")
        self.assertEqual(c, 200)
        self.assertIn("mem", d)

    def test_post_sin_cabecera_es_403(self):
        c, d = self.pedir("/api/sistema/copia", "POST", {})
        self.assertEqual(c, 403)

    def test_host_ajeno_es_403(self):
        req = urllib.request.Request(self.base + "/api/estado", headers={"Host": "evil.example.com"})
        with self.assertRaises(urllib.error.HTTPError) as cm:
            urllib.request.urlopen(req, timeout=5)
        self.assertEqual(cm.exception.code, 403)

    def test_json_malo(self):
        c, _ = self.pedir("/api/sistema/apagar", "POST", b"{no", {"X-Piker": "1"})
        self.assertEqual(c, 400)
        c, _ = self.pedir("/api/sistema/apagar", "POST", b"[1,2]", {"X-Piker": "1"})
        self.assertEqual(c, 400)

    def test_cuerpo_enorme(self):
        c, _ = self.pedir("/api/sistema/apagar", "POST", b"x" * 70000, {"X-Piker": "1"})
        self.assertEqual(c, 413)

    def test_apagar_exige_confirmar(self):
        c, d = self.post("/api/sistema/apagar", {})
        self.assertEqual(c, 400)
        c, d = self.post("/api/sistema/reiniciar", {"confirmar": "si"})
        self.assertEqual(c, 400)

    def test_ruta_inexistente(self):
        self.assertEqual(self.pedir("/api/nada")[0], 404)
        self.assertEqual(self.post("/api/nada")[0], 404)

    def test_copia_y_lista(self):
        c, d = self.post("/api/sistema/copia")
        self.assertEqual(c, 200)
        c, l = self.pedir("/api/sistema/copias")
        self.assertEqual([x["archivo"] for x in l["copias"]], [d["archivo"]])

    def test_panel(self):
        r = urllib.request.urlopen(self.base + "/panel", timeout=5)
        self.assertIn(b"PIker", r.read())


if __name__ == "__main__":
    unittest.main()
