"""Pi-Apps: se instala con su instalador oficial y con el usuario normal, nunca como root."""
import os
import pwd
import tempfile
import unittest

from piker import pipapps
from tests import test_api


class R:
    def __init__(self, rc=0, out=""):
        self.returncode, self.stdout, self.stderr = rc, out, ""


YO = pwd.getpwuid(os.getuid()).pw_name
NORMAL = "nobody" if YO == "root" else YO          # un usuario que no sea root (Pi-Apps no se instala como root)
OK = b"#!/bin/bash\necho instalando\n"


class PipApps(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.mkdtemp(prefix="piker-pip-")
        self.addCleanup(__import__("shutil").rmtree, self.d, True)
        self.env = {"PIKER_STATE_DIR": self.d}

    def descargar(self):
        return self.copia

    def test_compatible_solo_arm(self):
        for m in ("aarch64", "armv7l", "arm64"):
            self.assertTrue(pipapps.compatible(m))
        for m in ("x86_64", "i686"):
            self.assertFalse(pipapps.compatible(m))

    def test_estado(self):
        e = pipapps.estado(self.env, lambda c, **k: R(3, "inactive"), YO, "aarch64")
        self.assertEqual((e["instalado"], e["compatible"], e["usuario"]), (False, True, YO))
        self.assertFalse(pipapps.estado(self.env, lambda c, **k: R(3), YO, "x86_64")["compatible"])

    def test_lanzar_rechaza_x86_y_sin_usuario(self):
        self.assertFalse(pipapps.lanzar(self.env, lambda c, **k: R(0), YO, "x86_64")[0])
        vistos = []
        ok, _ = pipapps.lanzar(self.env, lambda c, **k: (vistos.append(c) or R(0)), YO, "aarch64")
        self.assertTrue(ok)
        self.assertEqual(vistos[0][vistos[0].index("--") + 3:], ["piker.pipapps", "instalar"])

    def test_descarga_valida_el_instalador(self):
        class Resp:
            def __init__(s, d): s.d = d
            def read(s, n): return s.d[:n]
            def __enter__(s): return s
            def __exit__(s, *a): pass
        destino = os.path.join(self.d, "copia.sh")
        pipapps.descargar(lambda u, timeout: Resp(OK), destino)
        self.assertEqual(open(destino, "rb").read(), OK)
        for malo in (b"<html>no</html>", b"#!/bin/bash\n" + b"x" * 300000):
            with self.assertRaises(ValueError):
                pipapps.descargar(lambda u, timeout, m=malo: Resp(m), destino)

    def test_instalar_lo_ejecuta_con_el_usuario_normal(self):
        copia = os.path.join(self.d, "copia.sh")
        with open(copia, "wb") as f:
            f.write(OK)
        vistos = []
        ok, msg = pipapps.instalar(lambda c, **k: (vistos.append(c) or R(0)), NORMAL, lambda: copia, "aarch64")
        self.assertTrue(ok, msg)
        self.assertEqual(vistos[0][:5], ["runuser", "-u", NORMAL, "--", "bash"])
        self.assertFalse(os.path.exists(vistos[0][5]))                         # el temporal se borra

    def test_instalar_errores(self):
        copia = os.path.join(self.d, "copia.sh")
        with open(copia, "wb") as f:
            f.write(OK)
        self.assertFalse(pipapps.instalar(lambda c, **k: R(1), NORMAL, lambda: copia, "aarch64")[0])
        self.assertFalse(pipapps.instalar(lambda c, **k: R(0), "root", lambda: copia, "aarch64")[0])
        self.assertFalse(pipapps.instalar(lambda c, **k: R(0), NORMAL, lambda: copia, "x86_64")[0])

        def malo():
            raise OSError("sin red")
        ok, msg = pipapps.instalar(lambda c, **k: R(0), NORMAL, malo, "aarch64")
        self.assertFalse(ok)
        self.assertIn("sin red", msg)

    def test_main(self):
        self.assertEqual(pipapps.main(["x"]), 2)

    def test_abrir_sin_instalar(self):
        self.assertEqual(pipapps.abrir(lambda *a, **k: None, YO), (False, "Pi-Apps no está instalado."))


class Api(test_api.Api):
    def test_rutas(self):
        c, d = self.pedir("/api/pipapps")
        self.assertEqual(c, 200)
        self.assertFalse(d["instalado"])
        self.assertEqual(self.post("/api/pipapps/abrir", {})[0], 409)
        self.assertEqual(self.pedir("/api/pipapps/instalar", "POST", {})[0], 403)


if __name__ == "__main__":
    unittest.main()
