"""La voz esta disponible en todos los modos: boton flotante en las paginas web y comando/boton para el escritorio."""
import os
import subprocess
import unittest

from tests import test_api

RAIZ = os.path.join(os.path.dirname(__file__), "..")


def leer(*p):
    with open(os.path.join(RAIZ, *p), encoding="utf-8") as f:
        return f.read()


class PaginasWeb(unittest.TestCase):
    def test_el_boton_esta_en_selector_panel_y_kiosko(self):
        for html in ("selector.html", "panel.html", "kiosko.html"):
            t = leer("web", html)
            self.assertIn("voz-flotante.js", t, html)
            self.assertIn("voz-flotante.css", t, html)

    def test_no_esta_en_la_bienvenida(self):
        self.assertNotIn("voz-flotante", leer("web", "boot.html"))

    def test_sin_estilos_ni_scripts_en_linea(self):
        t = leer("web", "voz-flotante.js")
        self.assertNotIn("innerHTML", t)
        self.assertIn("X-Piker", t)


class Escritorio(unittest.TestCase):
    def test_scripts_validos(self):
        self.assertEqual(subprocess.run(["bash", "-n", os.path.join(RAIZ, "bin", "piker-hablar")]).returncode, 0)
        subprocess.run(["python3", "-m", "py_compile", os.path.join(RAIZ, "bin", "piker-voz-boton")], check=True)

    def test_sin_tkinter_sale_sin_error(self):
        r = subprocess.run(["python3", "-c", "import sys; sys.modules['tkinter'] = None; exec(open(sys.argv[1]).read())", os.path.join(RAIZ, "bin", "piker-voz-boton")],
                           capture_output=True, text=True, timeout=20)
        self.assertEqual(r.returncode, 0)
        self.assertIn("python3-tk", r.stderr)

    def test_lanzadores(self):
        for f in ("piker-hablar.desktop", "piker-voz-boton.desktop", "piker-chat.desktop", "piker-musica.desktop"):
            t = leer("config", f)
            self.assertIn("Exec=/opt/piker/bin/", t, f)


class Api(test_api.Api):
    def test_piker_hablar_con_texto(self):
        puerto = self.base.rsplit(":", 1)[1]
        env = dict(os.environ, PIKER_PORT=puerto, PATH="/usr/bin:/bin")
        r = subprocess.run([os.path.join(RAIZ, "bin", "piker-hablar"), "qué hora es"], capture_output=True, text=True, env=env, timeout=30)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("qué hora es", r.stdout)
        self.assertRegex(r.stdout, r"\d")                              # contesta con la hora

    def test_piker_hablar_sin_servidor(self):
        env = dict(os.environ, PIKER_PORT="1", PATH="/usr/bin:/bin")
        r = subprocess.run([os.path.join(RAIZ, "bin", "piker-hablar"), "hola"], capture_output=True, text=True, env=env, timeout=30)
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("no esta en marcha", r.stdout)


if __name__ == "__main__":
    unittest.main()
