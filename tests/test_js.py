import os
import shutil
import subprocess
import unittest

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


@unittest.skipUnless(shutil.which("node"), "node no esta instalado")
class PruebasJs(unittest.TestCase):
    def test_funciones_puras_del_panel(self):
        r = subprocess.run(["node", os.path.join(RAIZ, "tests", "js", "panel.test.js")], capture_output=True, text=True, timeout=30)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)

    def test_todos_los_js_tienen_sintaxis_valida(self):
        for d in ("web", os.path.join("web", "panel")):
            for f in sorted(os.listdir(os.path.join(RAIZ, d))):
                if f.endswith(".js"):
                    r = subprocess.run(["node", "--check", os.path.join(RAIZ, d, f)], capture_output=True, text=True, timeout=30)
                    self.assertEqual(r.returncode, 0, "%s: %s" % (f, r.stderr))


if __name__ == "__main__":
    unittest.main()
