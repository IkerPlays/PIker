"""Copias: restaurar (con proteccion contra rutas peligrosas), borrar, descargar y novedades del actualizador."""
import io
import os
import subprocess
import tarfile
import tempfile
import unittest

from piker import config, system
from tests import test_api


def entorno():
    base = tempfile.mkdtemp(prefix="piker-test-")
    conf = os.path.join(base, "piker.conf")
    open(conf, "w").write("[voz]\nsegundos = 5\n")
    estado = os.path.join(base, "estado")
    os.makedirs(estado)
    open(os.path.join(estado, "alarmas.json"), "w").write('{"a": 1}')
    return base, {"PIKER_CONFIG": conf, "PIKER_STATE_DIR": estado}


class Restaurar(unittest.TestCase):
    def test_ciclo_completo(self):
        base, env = entorno()
        cp = config.load(env)
        c = system.make_backup(cp, env)
        open(os.path.join(env["PIKER_STATE_DIR"], "alarmas.json"), "w").write("cambiado")
        r = system.restaurar_copia(cp, c["archivo"], env)
        self.assertEqual(open(os.path.join(env["PIKER_STATE_DIR"], "alarmas.json")).read(), '{"a": 1}')
        self.assertGreaterEqual(r["restaurados"], 2)
        self.assertTrue(system.ruta_copia(cp, r["copia_de_seguridad"], env))     # hizo copia de seguridad antes

    def test_nombres_peligrosos(self):
        base, env = entorno()
        cp = config.load(env)
        for n in ("../x.tar.gz", "/etc/passwd", "piker-1.tar.gz", "", None, 5, "piker-20260101-000000.tar.gz/../a"):
            self.assertIsNone(system.ruta_copia(cp, n, env), n)
        with self.assertRaises(ValueError):
            system.restaurar_copia(cp, "piker-20260101-000000.tar.gz", env)

    def test_copia_maliciosa(self):
        base, env = entorno()
        cp = config.load(env)
        dest = system.backup_dir(cp, env)
        os.makedirs(dest, exist_ok=True)
        fuera = os.path.join(base, "fuera.txt")
        for i, nombre in enumerate(("estado/../../fuera.txt", "/tmp/piker-malo.txt", "estado/../fuera.txt")):
            ruta = os.path.join(dest, "piker-20260101-00000%d.tar.gz" % i)
            with tarfile.open(ruta, "w:gz") as t:
                ti = tarfile.TarInfo(nombre)
                ti.size = 3
                t.addfile(ti, io.BytesIO(b"mal"))
            with self.assertRaises(ValueError):
                system.restaurar_copia(cp, os.path.basename(ruta), env)
        self.assertFalse(os.path.exists(fuera))
        self.assertFalse(os.path.exists("/tmp/piker-malo.txt"))

    def test_enlaces_rechazados(self):
        base, env = entorno()
        cp = config.load(env)
        dest = system.backup_dir(cp, env)
        os.makedirs(dest, exist_ok=True)
        ruta = os.path.join(dest, "piker-20260101-000009.tar.gz")
        with tarfile.open(ruta, "w:gz") as t:
            ti = tarfile.TarInfo("estado/enlace")
            ti.type, ti.linkname = tarfile.SYMTYPE, "/etc/passwd"
            t.addfile(ti)
        with self.assertRaises(ValueError):
            system.restaurar_copia(cp, os.path.basename(ruta), env)

    def test_borrar(self):
        base, env = entorno()
        cp = config.load(env)
        c = system.make_backup(cp, env)
        self.assertTrue(system.borrar_copia(cp, c["archivo"], env))
        self.assertFalse(system.borrar_copia(cp, c["archivo"], env))


class Novedades(unittest.TestCase):
    def run_(self, salidas):
        def run(cmd, **k):
            clave = " ".join(cmd[3:])
            for pref, (rc, out) in salidas.items():
                if clave.startswith(pref):
                    return subprocess.CompletedProcess(cmd, rc, out, "fallo" if rc else "")
            return subprocess.CompletedProcess(cmd, 1, "", "?")
        return run

    def test_hay_novedades(self):
        r = system.hay_actualizacion(self.run_({"rev-parse": (0, "abc1234"), "fetch": (0, ""), "rev-list": (0, "2"), "log": (0, "Uno\nDos\n")}))
        self.assertEqual((r["version"], r["nuevas"], r["cambios"]), ("abc1234", 2, ["Uno", "Dos"]))

    def test_al_dia_y_errores(self):
        self.assertEqual(system.hay_actualizacion(self.run_({"rev-parse": (0, "abc"), "fetch": (0, ""), "rev-list": (0, "0")}))["nuevas"], 0)
        self.assertIn("error", system.hay_actualizacion(self.run_({"rev-parse": (1, "")})))
        self.assertIn("error", system.hay_actualizacion(self.run_({"rev-parse": (0, "abc"), "fetch": (1, "")})))

    def test_volver_solo_acepta_ids(self):
        for malo in ("; rm -rf /", "--help", "main", "", None, "abc"):
            self.assertFalse(system.volver_atras(malo, run=lambda *a, **k: self.fail("no debia ejecutar"))[0], malo)
        vistos = []
        ok, _ = system.volver_atras("abc1234", run=lambda c, **k: (vistos.append(c), subprocess.CompletedProcess(c, 0, "", ""))[1])
        self.assertTrue(ok)


class Api(test_api.Api):
    def test_rutas(self):
        c, d = self.post("/api/sistema/copia", {})
        self.assertEqual(c, 200)
        n = d["archivo"]
        self.assertEqual(self.post("/api/sistema/copia/restaurar", {"archivo": n})[0], 400)           # falta confirmar
        self.assertEqual(self.post("/api/sistema/copia/restaurar", {"archivo": n, "confirmar": True})[0], 200)
        self.assertEqual(self.post("/api/sistema/copia/restaurar", {"archivo": "../x", "confirmar": True})[0], 400)
        self.assertEqual(self.post("/api/sistema/copia/borrar", {"archivo": n, "confirmar": True})[0], 200)
        self.assertEqual(self.post("/api/sistema/copia/borrar", {"archivo": n, "confirmar": True})[0], 404)
        self.assertEqual(self.pedir("/api/sistema/copia/descargar?archivo=" + n)[0], 404)


if __name__ == "__main__":
    unittest.main()
