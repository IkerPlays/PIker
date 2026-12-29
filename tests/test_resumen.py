"""Resumen del dia por voz: junta fecha, tiempo, alarmas, notas, ambiente y actualizaciones; lo que falte se salta."""
import configparser
import datetime
import tempfile
import time
import unittest

from piker import actualizador, alarmas, notas
from piker.voz import contexto, ordenes


class Resumen(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.mkdtemp(prefix="piker-res-")
        self.addCleanup(__import__("shutil").rmtree, self.d, True)
        self.env = {"PIKER_STATE_DIR": self.d}
        self.ctx = contexto.Contexto(configparser.ConfigParser(), self.env)
        self.ahora = datetime.datetime(2026, 5, 4, 8, 30)               # lunes
        self.ctx.ahora = lambda: self.ahora
        self.ctx.tiempo = lambda: "Ahora hay 18 grados y está soleado."

    def test_frases(self):
        for t in ("resumen del día", "dame el resumen", "qué tengo hoy", "empieza el día", "resumen de hoy", "resumen"):
            self.assertEqual(ordenes.interpretar(t), {"accion": "resumen"}, t)
        self.assertEqual(ordenes.interpretar("buenos días"), {"accion": "saludo"})

    def test_vacio_solo_fecha_y_sin_alarmas(self):
        r = self.ctx.resumen_dia()
        self.assertTrue(r.startswith("Buenos días. Son las 8:30 del lunes 4 de mayo."), r)
        self.assertIn("No tienes alarmas ni temporizadores.", r)
        self.assertNotIn("nota", r)
        self.assertNotIn("actualiza", r)

    def test_completo(self):
        alarmas.anadir_alarma("09:00", [0], "Reunion", self.env)
        notas.anadir("comprar pan", self.env)
        notas.anadir("llamar a mama", self.env)
        actualizador._guardar({"fase": "pendiente", "items": [{"id": "apps", "nombre": "Apps", "estado": "pendiente"}]}, self.env)
        self.ctx.ambiente = lambda: {"temp_c": 22.4}
        import piker.tiempo as t
        antes = t.obtener
        t.obtener = lambda env=None: {"ok": True}
        self.addCleanup(setattr, t, "obtener", antes)
        r = self.ctx.resumen_dia()
        self.assertIn("Ahora hay 18 grados", r)
        self.assertIn("Reunion", r)
        self.assertIn("Tienes 2 notas pendientes: comprar pan; llamar a mama.", r)
        self.assertIn("En casa hay 22 grados.", r)
        self.assertIn("Hay 1 actualización pendiente.", r)

    def test_tardes_y_noches(self):
        self.ahora = datetime.datetime(2026, 5, 4, 17, 0)
        self.assertTrue(self.ctx.resumen_dia().startswith("Buenas tardes."))
        self.ahora = datetime.datetime(2026, 5, 4, 22, 0)
        self.assertTrue(self.ctx.resumen_dia().startswith("Buenas noches."))

    def test_ejecutar(self):
        self.assertIn("Son las 8:30", ordenes.ejecutar({"accion": "resumen"}, self.ctx))


if __name__ == "__main__":
    unittest.main()
