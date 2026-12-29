"""Catalogo de aplicaciones extra: solo se instala lo del catalogo."""
import os
import subprocess
import unittest

from piker import apps
from tests import test_api


class R:
    def __init__(self, rc=0, out=""):
        self.returncode, self.stdout, self.stderr = rc, out, ""


class Catalogo(unittest.TestCase):
    def test_discord_es_legcord_y_hay_basicas(self):
        self.assertEqual(apps.POR_ID["legcord"]["flatpak"], "app.legcord.Legcord")
        self.assertEqual({a["id"] for a in apps.CATALOGO if a["basica"]}, {"legcord", "vlc", "telegram"})
        self.assertNotIn("com.discordapp.Discord", [a["flatpak"] for a in apps.CATALOGO])         # el oficial no existe para ARM

    def test_ids_unicos_y_flatpak_con_forma_valida(self):
        ids = [a["id"] for a in apps.CATALOGO]
        self.assertEqual(len(ids), len(set(ids)))
        for a in apps.CATALOGO:
            self.assertRegex(a["flatpak"], r"^[A-Za-z0-9_.-]+\.[A-Za-z0-9_.-]+$")

    def test_validar(self):
        self.assertEqual([a["id"] for a in apps.validar(["vlc", "vlc", "gimp"])], ["vlc", "gimp"])
        for malo in ([], "vlc", [5], ["nadie"], ["vlc; rm -rf /"], None):
            with self.assertRaises(ValueError):
                apps.validar(malo)

    def test_estado_marca_las_instaladas(self):
        run = lambda c, **k: R(0, "org.videolan.VLC\napp.legcord.Legcord\n")
        d = apps.estado(run, lambda n: "/usr/bin/flatpak", {"PIKER_STATE_DIR": "/tmp/no-existe-piker"})
        marcas = {a["id"]: a["instalada"] for a in d["apps"]}
        self.assertEqual((marcas["vlc"], marcas["legcord"], marcas["gimp"]), (True, True, False))
        self.assertTrue(d["flatpak"])

    def test_sin_flatpak(self):
        d = apps.estado(lambda c, **k: R(0), lambda n: None, {"PIKER_STATE_DIR": "/tmp/no-existe-piker"})
        self.assertFalse(d["flatpak"])
        self.assertFalse(any(a["instalada"] for a in d["apps"]))


class Instalar(unittest.TestCase):
    def test_instala_cada_una_y_sigue_si_una_falla(self):
        vistos = []

        def run(cmd, **kw):
            vistos.append(cmd)
            if cmd[:2] == ["flatpak", "list"]:
                return R(0, "org.videolan.VLC\n")
            if cmd[:2] == ["flatpak", "install"] and "org.mozilla.firefox" in cmd:
                return R(1)
            return R(0)
        ok, msgs = apps.instalar(apps.validar(["vlc", "firefox", "gimp"]), run, lambda n: "/usr/bin/flatpak")
        self.assertFalse(ok)
        self.assertIn("VLC: ya estaba instalada", msgs)
        self.assertTrue(any("Firefox: FALLÓ" in m for m in msgs))
        self.assertTrue(any("GIMP: instalada" in m for m in msgs))
        self.assertIn(["flatpak", "install", "-y", "--noninteractive", "flathub", "org.gimp.GIMP"], vistos)
        self.assertEqual(vistos[0][:2], ["flatpak", "remote-add"])

    def test_quitar(self):
        ok, msgs = apps.quitar(apps.validar(["gimp"]), lambda c, **k: R(0))
        self.assertTrue(ok)
        self.assertEqual(msgs, ["GIMP: quitada"])

    def test_lanzar_pasa_solo_ids_validos_al_trabajo(self):
        vistos = []
        ok, _ = apps.lanzar("instalar", ["legcord", "vlc"], {"PIKER_STATE_DIR": __import__("tempfile").mkdtemp(prefix="piker-apps-")}, lambda c, **k: (vistos.append(c) or R(0)))
        self.assertTrue(ok)
        cmd = vistos[-1]
        self.assertEqual(cmd[cmd.index("--") + 4:], ["instalar", "legcord", "vlc"])
        with self.assertRaises(ValueError):
            apps.lanzar("borrar", ["vlc"])
        with self.assertRaises(ValueError):
            apps.lanzar("instalar", ["x; ls"])

    def test_main_con_ids_malos(self):
        self.assertEqual(apps.main(["x", "instalar", "nadie"]), 2)
        self.assertEqual(apps.main(["x"]), 2)


class Abrir(unittest.TestCase):
    def test_abre_con_el_usuario_y_su_pantalla(self):
        import pwd
        vistos = []
        listar = lambda c, **k: R(0, "app.legcord.Legcord\n")
        yo = pwd.getpwuid(os.getuid()).pw_name
        ok, msg = apps.abrir("legcord", lambda c, **k: vistos.append(c), lambda n: "/usr/bin/" + n, yo, listar, True)
        self.assertTrue(ok, msg)
        self.assertEqual(vistos[0][:4], ["runuser", "-u", yo, "--"])
        self.assertIn("DISPLAY=:0", vistos[0])
        self.assertEqual(vistos[0][-3:], ["flatpak", "run", "app.legcord.Legcord"])

    def test_sin_root_la_abre_directamente(self):
        vistos = []
        ok, _ = apps.abrir("vlc", lambda c, **k: vistos.append(c), lambda n: "/usr/bin/" + n, "x", lambda c, **k: R(0, "org.videolan.VLC\n"), False)
        self.assertTrue(ok)
        self.assertEqual(vistos, [["flatpak", "run", "org.videolan.VLC"]])

    def test_si_no_esta_instalada_no_la_abre(self):
        vistos = []
        ok, msg = apps.abrir("gimp", lambda c, **k: vistos.append(c), lambda n: "/usr/bin/" + n, "x", lambda c, **k: R(0, ""), False)
        self.assertFalse(ok)
        self.assertIn("no está instalada", msg)
        self.assertEqual(vistos, [])

    def test_no_instalada_y_desconocida(self):
        self.assertEqual(apps.abrir("vlc", lambda *a, **k: None, lambda n: None), (False, "Flatpak no está instalado"))
        for malo in ("nadie", None, 5, "vlc; ls"):
            with self.assertRaises(ValueError):
                apps.abrir(malo)


class Api(test_api.Api):
    def test_rutas(self):
        c, d = self.pedir("/api/apps")
        self.assertEqual(c, 200)
        self.assertIn("legcord", [a["id"] for a in d["apps"]])
        self.assertEqual(self.post("/api/apps/instalar", {"ids": ["nadie"]})[0], 400)
        self.assertEqual(self.post("/api/apps/instalar", {})[0], 400)
        self.assertEqual(self.post("/api/apps/quitar", {"ids": "vlc"})[0], 400)
        self.assertEqual(self.post("/api/apps/abrir", {"id": "nadie"})[0], 400)
        self.assertEqual(self.pedir("/api/apps/instalar", "POST", {"ids": ["vlc"]})[0], 403)


if __name__ == "__main__":
    unittest.main()
