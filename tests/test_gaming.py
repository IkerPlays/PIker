"""Gaming Mode: catalogo, estado de instalacion, accesos directos y fondo (con pcmanfm de mentira)."""
import os
import re
import shutil
import subprocess
import tempfile
import unittest

from piker import gaming
from tests import test_api

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


class Catalogo(unittest.TestCase):
    def test_estado_sin_nada_instalado(self):
        r = gaming.estado(run=lambda *a, **k: subprocess.CompletedProcess(a, 1, "", ""), which=lambda n: None)
        self.assertEqual({j["id"] for j in r["juegos"]}, {j["id"] for j in gaming.CATALOGO})
        self.assertFalse(any(j["instalado"] for j in r["juegos"]))
        self.assertIn("piker-gaming-instalar", r["comando"])

    def test_detecta_binario_apt_y_flatpak(self):
        def run(cmd, **k):
            if cmd[0] == "dpkg-query":
                return subprocess.CompletedProcess(cmd, 0, "install ok installed" if cmd[-1] == "supertuxkart" else "", "")
            if cmd[0] == "flatpak":
                return subprocess.CompletedProcess(cmd, 0, "com.moonlight_stream.Moonlight\n", "")
            return subprocess.CompletedProcess(cmd, 1, "", "")
        r = {j["id"]: j["instalado"] for j in gaming.estado(run=run, which=lambda n: "/usr/bin/" + n if n in ("retroarch", "flatpak") else None)["juegos"]}
        self.assertTrue(r["retroarch"])
        self.assertTrue(r["supertuxkart"])
        self.assertTrue(r["moonlight"])
        self.assertFalse(r["steam"])
        self.assertFalse(r["minetest"])

    def test_si_falta_dpkg_no_falla(self):
        def run(*a, **k):
            raise FileNotFoundError("dpkg-query")
        self.assertFalse(any(j["instalado"] for j in gaming.estado(run=run, which=lambda n: None)["juegos"]))

    def test_el_instalador_cubre_los_paquetes_del_catalogo(self):
        sh = open(os.path.join(ROOT, "bin", "piker-gaming-instalar"), encoding="utf-8").read()
        for j in gaming.CATALOGO:
            for p in j["apt"]:
                self.assertRegex(sh, r"\b%s\b" % re.escape(p))
            if j["flatpak"]:
                self.assertIn(j["flatpak"], sh)


class Api(test_api.Api):
    def test_ruta(self):
        c, d = self.pedir("/api/gaming")
        self.assertEqual(c, 200)
        self.assertGreaterEqual(len(d["juegos"]), 4)


@unittest.skipUnless(shutil.which("bash") and os.name != "nt", "hace falta bash")
class Modo(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.mkdtemp(prefix="piker-test-")
        self.addCleanup(shutil.rmtree, self.d, True)
        self.home = os.path.join(self.d, "home")
        self.escritorio = os.path.join(self.home, "Desktop")
        self.apps = os.path.join(self.d, "apps")
        for c in (self.escritorio, self.apps, os.path.join(self.home, ".config", "pcmanfm", "LXDE-pi")):
            os.makedirs(c)
        with open(os.path.join(self.home, ".config", "pcmanfm", "LXDE-pi", "desktop-items-0.conf"), "w") as f:
            f.write("[*]\nwallpaper=/usr/share/fondo-original.png\n")
        self.registro = os.path.join(self.d, "pcmanfm.log")
        fake = os.path.join(self.d, "pcmanfm")
        with open(fake, "w") as f:
            f.write("#!/bin/sh\necho \"$@\" >> '%s'\n" % self.registro)
        os.chmod(fake, 0o755)
        with open(os.path.join(self.apps, "retroarch.desktop"), "w") as f:
            f.write("[Desktop Entry]\nType=Application\nName=RetroArch\nExec=retroarch\n")
        # el script busca en /usr/share/applications: lo reescribimos hacia la carpeta de pruebas
        sh = open(os.path.join(ROOT, "bin", "piker-modo"), encoding="utf-8").read().replace("/usr/share/applications", self.apps)
        os.makedirs(os.path.join(self.d, "bin"))
        self.script = os.path.join(self.d, "bin", "piker-modo")
        with open(self.script, "w") as f:
            f.write(sh)
        os.chmod(self.script, 0o755)
        os.makedirs(os.path.join(self.d, "web", "assets"))
        shutil.copy(os.path.join(ROOT, "web", "assets", "gaming-fondo.png"), os.path.join(self.d, "web", "assets", "gaming-fondo.png"))

    def correr(self, modo):
        env = dict(os.environ, HOME=self.home, PATH=self.d + os.pathsep + os.environ["PATH"], PIKER_STATE_DIR=os.path.join(self.d, "estado"),
                   PIKER_DESKTOP_DIR=self.escritorio)
        return subprocess.run(["bash", self.script, modo], env=env, capture_output=True, text=True, timeout=20)

    def test_gaming_pone_fondo_y_accesos_y_escritorio_los_quita(self):
        self.assertEqual(self.correr("gaming").returncode, 0)
        self.assertTrue(os.path.exists(os.path.join(self.escritorio, "piker-juego-retroarch.desktop")))
        log = open(self.registro).read()
        self.assertIn("gaming-fondo.png", log)
        with open(os.path.join(self.escritorio, "mi-archivo.txt"), "w") as f:
            f.write("mio")
        self.assertEqual(self.correr("escritorio").returncode, 0)
        self.assertFalse(os.path.exists(os.path.join(self.escritorio, "piker-juego-retroarch.desktop")))
        self.assertTrue(os.path.exists(os.path.join(self.escritorio, "mi-archivo.txt")))   # no toca lo del usuario
        self.assertIn("/usr/share/fondo-original.png", open(self.registro).read())          # devuelve el fondo de siempre

    def test_modo_desconocido_no_hace_nada(self):
        self.assertEqual(self.correr("selector").returncode, 0)
        self.assertEqual(os.listdir(self.escritorio), [])


if __name__ == "__main__":
    unittest.main()
