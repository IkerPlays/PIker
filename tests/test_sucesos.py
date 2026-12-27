"""Registro de sucesos."""
import os
import tempfile
import unittest

from piker import config, sucesos
from tests import test_api


class Sucesos(unittest.TestCase):
    def setUp(self):
        d = tempfile.mkdtemp(prefix="piker-test-")
        os.environ["PIKER_STATE_DIR"] = d
        self.addCleanup(os.environ.pop, "PIKER_STATE_DIR", None)

    def test_anadir_y_listar_nuevos_primero(self):
        sucesos.anadir("modo", "Modo: kiosko", ahora=100)
        sucesos.anadir("alarma", "Sonó: Pasta", ahora=200)
        l = sucesos.listar()
        self.assertEqual([x["texto"] for x in l], ["Sonó: Pasta", "Modo: kiosko"])
        self.assertEqual([x["texto"] for x in sucesos.listar(tipo="modo")], ["Modo: kiosko"])
        self.assertEqual(len(sucesos.listar(1)), 1)

    def test_tipo_raro_y_texto_vacio(self):
        sucesos.anadir("hackeo", "algo")
        self.assertEqual(sucesos.listar()[0]["tipo"], "sistema")
        sucesos.anadir("modo", "   ")
        self.assertEqual(len(sucesos.listar()), 1)

    def test_nunca_lanza(self):
        os.environ["PIKER_STATE_DIR"] = "/proc/no-existe/nada"
        sucesos.anadir("modo", "x")                          # no debe lanzar aunque no se pueda escribir
        self.assertEqual(sucesos.listar(), [])

    def test_lineas_rotas(self):
        sucesos.anadir("modo", "bien", ahora=1)
        open(config.state_file("sucesos.jsonl"), "a").write("{roto\n[1]\n")
        self.assertEqual(len(sucesos.listar()), 1)

    def test_se_recorta(self):
        for i in range(sucesos.MAX_LINEAS + 50):
            sucesos.anadir("modo", "n%d" % i, ahora=i)
        n = len(open(config.state_file("sucesos.jsonl")).readlines())
        self.assertLessEqual(n, sucesos.MAX_LINEAS)


class Api(test_api.Api):
    def test_api_y_cambio_de_modo(self):
        self.post("/api/modo", {"modo": "kiosko"})
        self.post("/api/modo", {"modo": "kiosko"})           # repetido: no se apunta dos veces
        l = self.pedir("/api/sucesos")[1]["sucesos"]
        self.assertEqual([x["texto"] for x in l if x["tipo"] == "modo"], ["Modo: kiosko"])
        self.post("/api/sistema/copia", {})
        self.assertTrue(self.pedir("/api/sucesos?tipo=copia")[1]["sucesos"])
        self.assertEqual(self.pedir("/api/sucesos?tipo=x")[0], 400)
        self.assertEqual(self.pedir("/api/sucesos?n=abc")[0], 400)


if __name__ == "__main__":
    unittest.main()
