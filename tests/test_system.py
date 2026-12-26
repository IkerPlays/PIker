import datetime
import os
import subprocess
import tarfile
import tempfile
import unittest

from piker import config, system


class R:
    def __init__(self, rc=0, out="", err=""):
        self.returncode, self.stdout, self.stderr = rc, out, err


class Power(unittest.TestCase):
    def test_solo_acciones_conocidas(self):
        llamadas = []
        self.assertEqual(system.power("borrar todo", run=lambda *a, **k: llamadas.append(a)), (False, "accion no valida"))
        self.assertEqual(llamadas, [])

    def test_apagar_y_reiniciar(self):
        vistos = []
        run = lambda cmd, **k: (vistos.append(cmd), R())[1]
        self.assertEqual(system.power("apagar", run=run), (True, ""))
        self.assertEqual(system.power("reiniciar", run=run), (True, ""))
        self.assertEqual(vistos, [["systemctl", "poweroff"], ["systemctl", "reboot"]])

    def test_error(self):
        self.assertEqual(system.power("apagar", run=lambda *a, **k: R(1, "", "denegado"))[0], False)

        def raro(*a, **k):
            raise subprocess.TimeoutExpired("x", 1)
        self.assertFalse(system.power("apagar", run=raro)[0])


class Copias(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.mkdtemp(prefix="piker-test-")
        self.addCleanup(__import__("shutil").rmtree, self.d, True)
        self.estado = os.path.join(self.d, "estado")
        os.makedirs(self.estado)
        with open(os.path.join(self.estado, "estado.json"), "w") as f:
            f.write("{}")
        self.conf = os.path.join(self.d, "piker.conf")
        with open(self.conf, "w") as f:
            f.write("[backup]\nkeep = 2\n")
        self.env = {"PIKER_CONFIG": self.conf, "PIKER_STATE_DIR": self.estado}
        self.cp = config.load(self.conf)

    def test_crea_copia_sin_meterse_a_si_misma(self):
        r1 = system.make_backup(self.cp, self.env, datetime.datetime(2026, 1, 1, 10, 0, 0))
        r2 = system.make_backup(self.cp, self.env, datetime.datetime(2026, 1, 1, 10, 0, 1))
        with tarfile.open(r2["ruta"]) as t:
            nombres = t.getnames()
        self.assertIn("piker.conf", nombres)
        self.assertIn("estado/estado.json", nombres)
        self.assertFalse([n for n in nombres if "copias" in n], nombres)
        self.assertTrue(r1["bytes"] > 0)

    def test_conserva_solo_las_ultimas(self):
        for s in range(4):
            system.make_backup(self.cp, self.env, datetime.datetime(2026, 1, 1, 10, 0, s))
        nombres = [c["archivo"] for c in system.list_backups(self.cp, self.env)]
        self.assertEqual(nombres, ["piker-20260101-100003.tar.gz", "piker-20260101-100002.tar.gz"])

    def test_listar_sin_carpeta(self):
        self.assertEqual(system.list_backups(config.load(os.path.join(self.d, "x")), {"PIKER_STATE_DIR": os.path.join(self.d, "nada")}), [])

    def test_destino_configurable(self):
        dest = os.path.join(self.d, "usb")
        with open(self.conf, "w") as f:
            f.write("[backup]\ndir = %s\n" % dest)
        r = system.make_backup(config.load(self.conf), self.env)
        self.assertTrue(r["ruta"].startswith(dest))


class Actualizar(unittest.TestCase):
    def test_no_es_git(self):
        ok, a, d, msg = system.update(run=lambda *x, **k: R(128, "", "fatal: not a git repository"))
        self.assertFalse(ok)
        self.assertIn("git", msg)

    def test_ya_actualizado(self):
        run = lambda cmd, **k: R(0, "abc123\n")
        ok, a, d, msg = system.update(run=run)
        self.assertTrue(ok)
        self.assertEqual((a, d), ("abc123", "abc123"))
        self.assertIn("Ya estaba", msg)

    def test_actualiza_y_usa_ff_only(self):
        vistos, versiones = [], iter(["aaa", "bbb"])

        def run(cmd, **k):
            vistos.append(cmd)
            if "rev-parse" in cmd:
                return R(0, next(versiones))
            return R(0, "ok")
        ok, a, d, msg = system.update(run=run)
        self.assertEqual((ok, a, d), (True, "aaa", "bbb"))
        self.assertTrue(any("--ff-only" in c for c in vistos))

    def test_fallo_al_bajar(self):
        def run(cmd, **k):
            return R(0, "aaa") if "rev-parse" in cmd else R(1, "", "cambios locales")
        ok, a, d, msg = system.update(run=run)
        self.assertFalse(ok)
        self.assertIn("cambios locales", msg)


if __name__ == "__main__":
    unittest.main()
