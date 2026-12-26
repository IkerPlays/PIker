import datetime
import json
import os
import tempfile
import unittest

from piker import welcome


def t(h):
    return datetime.datetime(2026, 12, 26, h, 30)


class Base(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.mkdtemp(prefix="piker-test-")
        self.addCleanup(__import__("shutil").rmtree, self.d, True)
        self.estado = os.path.join(self.d, "estado.json")
        self.conf = os.path.join(self.d, "piker.conf")
        with open(self.conf, "w", encoding="utf-8") as f:
            f.write("[user]\nname = Iker\n")

    def hola(self, h=10, boot="A"):
        return welcome.saludo(t(h), self.estado, boot, self.conf, env={})


class ParteDelDia(unittest.TestCase):
    def test_limites(self):
        casos = {0: "noche", 5: "noche", 6: "dia", 11: "dia", 12: "tarde", 19: "tarde", 20: "noche", 23: "noche"}
        for h, esperado in casos.items():
            self.assertEqual(welcome.parte_del_dia(h)[0], esperado, h)
        self.assertEqual(welcome.parte_del_dia(8)[1], "Buenos días")
        self.assertEqual(welcome.parte_del_dia(15)[1], "Buenas tardes")
        self.assertEqual(welcome.parte_del_dia(22)[1], "Buenas noches")


class Saludo(Base):
    def test_primera_vez(self):
        s = self.hola()
        self.assertEqual(s["tipo"], "primera")
        self.assertEqual(s["linea1"], "Bienvenido, Iker")
        self.assertEqual(s["linea2"], "Buenos días, Iker")

    def test_otro_arranque(self):
        self.hola(boot="A")
        s = self.hola(h=16, boot="B")
        self.assertEqual(s["tipo"], "otra")
        self.assertEqual(s["linea1"], "Bienvenido de nuevo, Iker")
        self.assertEqual(s["linea2"], "Buenas tardes, Iker")

    def test_recargar_en_el_mismo_arranque_no_cambia(self):
        self.assertEqual(self.hola(boot="A")["tipo"], "primera")
        self.assertEqual(self.hola(boot="A")["tipo"], "primera")      # recarga de la pagina
        self.assertEqual(self.hola(boot="B")["tipo"], "otra")
        self.assertEqual(self.hola(boot="B")["tipo"], "otra")

    def test_noche(self):
        self.assertEqual(self.hola(h=23)["linea2"], "Buenas noches, Iker")

    def test_estado_corrupto_cuenta_como_primera(self):
        with open(self.estado, "w", encoding="utf-8") as f:
            f.write("{no es json")
        self.assertEqual(self.hola()["tipo"], "primera")

    def test_sin_poder_escribir_no_falla(self):
        s = welcome.saludo(t(9), os.path.join(self.estado, "no", "existe", "x.json"), "A", self.conf, env={})
        self.assertEqual(s["tipo"], "primera")
        open(os.path.join(self.d, "archivo"), "w").close()
        s = welcome.saludo(t(9), os.path.join(self.d, "archivo", "x.json"), "A", self.conf, env={})
        self.assertEqual(s["linea1"], "Bienvenido, Iker")

    def test_estado_se_guarda(self):
        self.hola(boot="A")
        with open(self.estado, encoding="utf-8") as f:
            d = json.load(f)
        self.assertTrue(d["visto"])
        self.assertEqual(d["boot_id"], "A")


class Nombre(Base):
    def test_del_config(self):
        self.assertEqual(welcome.nombre_de_usuario(self.conf, {}), "Iker")

    def test_sin_config_usa_el_usuario_del_sistema(self):
        self.assertEqual(welcome.nombre_de_usuario(os.path.join(self.d, "nada"), {"USER": "maria"}), "Maria")

    def test_sin_nada(self):
        self.assertEqual(welcome.nombre_de_usuario(os.path.join(self.d, "nada"), {}), "amigo")

    def test_limpia_control_y_recorta(self):
        with open(self.conf, "w", encoding="utf-8") as f:
            f.write("[user]\nname = A\tB" + "x" * 80 + "\n")
        n = welcome.nombre_de_usuario(self.conf, {})
        self.assertLessEqual(len(n), 40)
        self.assertNotIn("\t", n)

    def test_config_roto_no_falla(self):
        with open(self.conf, "wb") as f:
            f.write(b"\xff\xfe[user\nname")
        self.assertEqual(welcome.nombre_de_usuario(self.conf, {"USER": "ana"}), "Ana")

    def test_acentos(self):
        with open(self.conf, "w", encoding="utf-8") as f:
            f.write("[user]\nname = Raúl\n")
        self.assertEqual(welcome.nombre_de_usuario(self.conf, {}), "Raúl")


class Sonido(Base):
    def escribir(self, txt):
        with open(self.conf, "w", encoding="utf-8") as f:
            f.write(txt)

    def test_por_defecto(self):
        self.assertEqual(welcome.ajustes_sonido(os.path.join(self.d, "nada"), {}), {"activo": True, "volumen": 0.22})

    def test_del_config(self):
        self.escribir("[boot]\nsound = false\nvolume = 0.5\n")
        self.assertEqual(welcome.ajustes_sonido(self.conf, {}), {"activo": False, "volumen": 0.5})

    def test_volumen_acotado(self):
        self.escribir("[boot]\nvolume = 7\n")
        self.assertEqual(welcome.ajustes_sonido(self.conf, {})["volumen"], 1.0)
        self.escribir("[boot]\nvolume = -3\n")
        self.assertEqual(welcome.ajustes_sonido(self.conf, {})["volumen"], 0.0)

    def test_valores_raros_no_fallan(self):
        for txt in ("[boot]\nvolume = mucho\n", "[boot]\nsound = quizas\n", "[boot]\nvolume = nan\n"):
            self.escribir(txt)
            r = welcome.ajustes_sonido(self.conf, {})
            self.assertTrue(0.0 <= r["volumen"] <= 1.0)

    def test_va_en_el_saludo(self):
        self.assertIn("sonido", self.hola())


if __name__ == "__main__":
    unittest.main()
