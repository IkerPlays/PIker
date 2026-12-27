"""El lanzador cierra Chromium cuando la pagina avisa de que ha terminado (con un Chromium de mentira)."""
import os
import shutil
import subprocess
import sys
import tempfile
import threading
import time
import unittest
import urllib.request
from http.server import ThreadingHTTPServer

from piker import server

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


@unittest.skipUnless(shutil.which("bash") and shutil.which("curl") and os.name != "nt", "hace falta bash y curl")
class Lanzador(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.mkdtemp(prefix="piker-test-")
        self.addCleanup(shutil.rmtree, self.d, True)
        self.pidfile = os.path.join(self.d, "chromium.pid")
        fake = os.path.join(self.d, "chromium")
        with open(fake, "w") as f:
            f.write("#!/bin/sh\necho $$ > '%s'\nexec sleep 60\n" % self.pidfile)
        os.chmod(fake, 0o755)
        server.ESTADO.update({"listo": False, "modo": "arranque"})
        server.CAPTURA.update({"datos": None, "tipo": None})
        self.srv = ThreadingHTTPServer(("127.0.0.1", 0), server.Handler)
        threading.Thread(target=self.srv.serve_forever, daemon=True).start()
        self.addCleanup(self.srv.server_close)
        self.addCleanup(self.srv.shutdown)
        self.port = self.srv.server_address[1]

    def lanzar(self, max_s="20"):
        env = dict(os.environ, PATH=self.d + os.pathsep + os.environ["PATH"], PIKER_PORT=str(self.port), PIKER_MAX_SEGUNDOS=max_s, TMPDIR=self.d)
        return subprocess.Popen(["bash", os.path.join(ROOT, "bin", "piker-pantalla")], env=env, stderr=subprocess.PIPE)

    def vivo(self, pid):
        try:
            os.kill(pid, 0)
        except OSError:
            return False
        try:                                   # un proceso zombie no cuenta como vivo
            with open("/proc/%d/stat" % pid) as f:
                return f.read().split(")")[-1].split()[0] != "Z"
        except OSError:
            return True

    def esperar(self, cond, s=10):
        fin = time.time() + s
        while time.time() < fin:
            if cond():
                return True
            time.sleep(0.1)
        return False

    def post(self, ruta, cuerpo=b""):
        return urllib.request.urlopen(urllib.request.Request("http://127.0.0.1:%d%s" % (self.port, ruta), data=cuerpo, method="POST",
                                                             headers={"X-Piker": "1", "Content-Type": "application/json"}), timeout=5)

    def arrancar(self):
        p = self.lanzar()
        self.addCleanup(lambda: p.poll() is None and p.kill())
        self.assertTrue(self.esperar(lambda: os.path.exists(self.pidfile)))
        return p, int(open(self.pidfile).read())

    def test_tras_la_bienvenida_sigue_abierto_el_selector(self):
        p, pid = self.arrancar()
        time.sleep(0.5)
        self.assertTrue(self.vivo(pid))
        self.post("/api/listo")
        time.sleep(1)
        self.assertEqual(server.ESTADO["modo"], "selector")
        self.assertTrue(self.vivo(pid))                    # el selector esta en pantalla: Chromium no se cierra
        self.assertIsNone(p.poll())

    def test_system_y_dev_mantienen_chromium(self):
        p, pid = self.arrancar()
        for modo in ("system", "dev"):
            self.post("/api/modo", b'{"modo": "%s"}' % modo.encode())
            time.sleep(1)
            self.assertTrue(self.vivo(pid), modo)
            self.assertIsNone(p.poll(), modo)

    def test_escritorio_y_gaming_cierran_chromium(self):
        for modo in ("escritorio", "gaming"):
            server.ESTADO["modo"] = "selector"
            os.path.exists(self.pidfile) and os.remove(self.pidfile)
            p, pid = self.arrancar()
            self.post("/api/modo", b'{"modo": "%s"}' % modo.encode())
            self.assertTrue(self.esperar(lambda: p.poll() is not None), "el lanzador no termino (%s)" % modo)
            self.assertEqual(p.returncode, 0)
            self.assertTrue(self.esperar(lambda: not self.vivo(pid)), "Chromium sigue abierto (%s)" % modo)

    def test_volver_al_selector_guarda_la_captura_y_abre_chromium(self):
        grim = os.path.join(self.d, "grim")
        with open(grim, "w") as f:                          # un grim de mentira que escribe un PNG minimo
            f.write("#!/bin/sh\nprintf '\\211PNG\\r\\n\\032\\n0000' > \"$1\"\n")
        os.chmod(grim, 0o755)
        server.ESTADO["modo"] = "gaming"
        env = dict(os.environ, PATH=self.d + os.pathsep + os.environ["PATH"], PIKER_PORT=str(self.port), TMPDIR=self.d)
        p = subprocess.Popen(["bash", os.path.join(ROOT, "bin", "piker-selector")], env=env, stderr=subprocess.PIPE)
        self.addCleanup(lambda: p.poll() is None and p.kill())
        self.assertTrue(self.esperar(lambda: os.path.exists(self.pidfile)), "no abrio Chromium")
        self.assertEqual(server.ESTADO["modo"], "selector")
        self.assertEqual(server.CAPTURA["tipo"], "image/png")
        pid = int(open(self.pidfile).read())
        self.post("/api/modo", b'{"modo": "escritorio"}')   # y elegir de nuevo el escritorio lo cierra
        self.assertTrue(self.esperar(lambda: p.poll() is not None), "no termino")
        self.assertTrue(self.esperar(lambda: not self.vivo(pid)))

    def test_si_la_pagina_falla_no_tapa_el_escritorio(self):
        p = self.lanzar(max_s="2")
        self.addCleanup(lambda: p.poll() is None and p.kill())
        self.assertTrue(self.esperar(lambda: p.poll() is not None, 8), "no salto el limite de seguridad")
        self.assertTrue(self.esperar(lambda: os.path.exists(self.pidfile)))
        pid = int(open(self.pidfile).read())
        self.assertTrue(self.esperar(lambda: not self.vivo(pid)))


if __name__ == "__main__":
    unittest.main()
