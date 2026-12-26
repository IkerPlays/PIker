import os
import tempfile
import unittest

from piker import config, display


class Base(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.mkdtemp(prefix="piker-test-")
        self.addCleanup(__import__("shutil").rmtree, self.d, True)
        self.env = {"PIKER_STATE_DIR": self.d}
        self.conf = os.path.join(self.d, "piker.conf")

    def cp(self, txt=""):
        with open(self.conf, "w") as f:
            f.write(txt)
        return config.load(self.conf)


class Noche(Base):
    def test_horario(self):
        self.assertTrue(display.noche_activa("auto", 23, 21, 7))
        self.assertTrue(display.noche_activa("auto", 3, 21, 7))
        self.assertFalse(display.noche_activa("auto", 12, 21, 7))
        self.assertFalse(display.noche_activa("auto", 7, 21, 7))
        self.assertTrue(display.noche_activa("auto", 21, 21, 7))
        self.assertTrue(display.noche_activa("auto", 2, 0, 6))
        self.assertFalse(display.noche_activa("auto", 12, 5, 5))

    def test_manual_manda(self):
        self.assertTrue(display.noche_activa("on", 12, 21, 7))
        self.assertFalse(display.noche_activa("off", 23, 21, 7))


class Ajustes(Base):
    def test_valores_por_defecto(self):
        a = display.ajustes(self.cp(), self.env)
        self.assertEqual((a["noche"], a["noche_desde"], a["noche_hasta"], a["salvapantallas_min"]), ("auto", 21, 7, 5))
        self.assertTrue(a["salvapantallas"] and a["gestos"])

    def test_config_con_basura_vuelve_a_defecto(self):
        a = display.ajustes(self.cp("[display]\nnight_mode = quizas\nnight_from = 99\nbrightness = mucho\n"), self.env)
        self.assertEqual(a["noche"], "auto")
        self.assertEqual(a["noche_desde"], 23)               # se limita a 0..23
        self.assertEqual(a["brillo"], 100)

    def test_guardar_manda_sobre_config(self):
        cp = self.cp("[display]\nnight_mode = off\n")
        self.assertEqual(display.guardar({"noche": "on", "brillo": 40}, self.env), [])
        a = display.ajustes(cp, self.env)
        self.assertEqual((a["noche"], a["brillo"]), ("on", 40))

    def test_guardar_valida(self):
        for malo in ({"noche": "siempre"}, {"brillo": 500}, {"brillo": True}, {"brillo": float("nan")}, {"salvapantallas": "si"}, {"rm": 1}):
            self.assertTrue(display.guardar(malo, self.env), malo)
        self.assertFalse(os.path.exists(display.ajustes_path(self.env)))          # nada guardado si hay un error

    def test_archivo_de_ajustes_roto(self):
        with open(display.ajustes_path(self.env), "w") as f:
            f.write("{no json")
        self.assertEqual(display.ajustes(self.cp(), self.env)["noche"], "auto")
        with open(display.ajustes_path(self.env), "w") as f:
            f.write('{"noche": "hackeado", "brillo": "x", "gestos": 3}')
        a = display.ajustes(self.cp(), self.env)
        self.assertEqual((a["noche"], a["brillo"], a["gestos"]), ("auto", 100, True))

    def test_guardado_acumula(self):
        display.guardar({"noche": "on"}, self.env)
        display.guardar({"brillo": 50}, self.env)
        a = display.ajustes(self.cp(), self.env)
        self.assertEqual((a["noche"], a["brillo"]), ("on", 50))


class Brillo(unittest.TestCase):
    def test_sin_brightnessctl(self):
        ok, msg = display.poner_brillo(50, which=lambda x: None)
        self.assertFalse(ok)

    def test_llama_con_porcentaje_limitado(self):
        vistos = []

        class R:
            returncode, stdout, stderr = 0, "", ""
        display.poner_brillo(1000, run=lambda cmd, **k: (vistos.append(cmd), R())[1], which=lambda x: "/usr/bin/brightnessctl")
        display.poner_brillo(-5, run=lambda cmd, **k: (vistos.append(cmd), R())[1], which=lambda x: "/usr/bin/brightnessctl")
        self.assertEqual([v[2] for v in vistos], ["100%", "5%"])      # nunca a 0 %: la pantalla quedaria negra sin forma de volver


class Fotos(Base):
    def setUp(self):
        super().setUp()
        self.f = os.path.join(self.d, "fotos")
        os.makedirs(self.f)

    def crear(self, n, datos=b"x"):
        p = os.path.join(self.f, n)
        with open(p, "wb") as fh:
            fh.write(datos)
        return p

    def test_lista_solo_imagenes(self):
        self.crear("b.jpg")
        self.crear("a.PNG")
        self.crear("notas.txt")
        self.crear(".oculta.jpg")
        self.assertEqual(display.listar_fotos(self.f), ["a.PNG", "b.jpg"])
        self.assertEqual(display.listar_fotos(os.path.join(self.d, "no")), [])

    def test_leer(self):
        self.crear("a.jpg", b"JPEGDATA")
        self.assertEqual(display.leer_foto(self.f, "a.jpg"), (b"JPEGDATA", "image/jpeg"))

    def test_leer_rechaza_rutas_y_enlaces(self):
        secreto = os.path.join(self.d, "secreto.jpg")
        open(secreto, "w").write("privado")
        os.symlink(secreto, os.path.join(self.f, "enlace.jpg"))
        self.crear("a.jpg")
        for n in ("../secreto.jpg", "..", ".", "enlace.jpg", "a.jpg/../../secreto.jpg", "/etc/passwd", "a.txt", "", None, "a\x00.jpg", "..\\x.jpg"):
            self.assertIsNone(display.leer_foto(self.f, n), n)

    def test_leer_rechaza_archivos_enormes(self):
        p = self.crear("grande.jpg")
        with open(p, "wb") as fh:
            fh.truncate(display.MAX_FOTO + 1)
        self.assertIsNone(display.leer_foto(self.f, "grande.jpg"))


if __name__ == "__main__":
    unittest.main()
