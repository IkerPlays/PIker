"""Asistente de primer arranque."""
import os
import subprocess
import tempfile
import unittest

from piker import config, primeros
from tests import test_api


class Primeros(unittest.TestCase):
    def setUp(self):
        d = tempfile.mkdtemp(prefix="piker-test-")
        os.environ["PIKER_STATE_DIR"] = d
        os.environ["PIKER_CONFIG"] = os.path.join(d, "c.conf")
        open(os.environ["PIKER_CONFIG"], "w").write("")
        self.cp = config.load()
        for k in ("PIKER_STATE_DIR", "PIKER_CONFIG"):
            self.addCleanup(os.environ.pop, k, None)

    def test_lista_completa_y_sin_excepciones(self):
        r = primeros.todo(self.cp, run=lambda c, **k: (_ for _ in ()).throw(OSError("x")), which=lambda n: None)
        self.assertEqual(r["total"], 10)
        self.assertEqual([p["id"] for p in r["pasos"]], [p[0] for p in primeros.PASOS])
        for p in r["pasos"]:
            for k in ("titulo", "texto", "estado", "listo", "detalle", "consejo"):
                self.assertIn(k, p)
        self.assertFalse(r["completado"])

    def test_omitir_cuenta_como_hecho(self):
        antes = primeros.todo(self.cp, which=lambda n: None)["hechos"]
        primeros.omitir("sensor")
        d = primeros.todo(self.cp, which=lambda n: None)
        sensor = next(p for p in d["pasos"] if p["id"] == "sensor")
        self.assertEqual((sensor["estado"], sensor["listo"]), ("omitido", True))
        self.assertEqual(d["hechos"], antes + 1)
        primeros.omitir("sensor", quitar=True)
        self.assertEqual(primeros.todo(self.cp, which=lambda n: None)["hechos"], antes)

    def test_omitir_id_raro(self):
        with self.assertRaises(KeyError):
            primeros.omitir("../x")

    def test_terminar(self):
        self.assertFalse(primeros.estado_guardado()["completado"])
        primeros.terminar()
        self.assertTrue(primeros.estado_guardado()["completado"])
        primeros.terminar(False)
        self.assertFalse(primeros.estado_guardado()["completado"])

    def test_fichero_roto(self):
        open(config.state_file("primeros.json"), "w").write("{rotisimo")
        self.assertEqual(primeros.estado_guardado(), {"completado": False, "omitidos": []})
        config.write_json(config.state_file("primeros.json"), {"completado": "si", "omitidos": ["x", "sensor", 5]})
        self.assertEqual(primeros.estado_guardado(), {"completado": False, "omitidos": ["sensor"]})

    def test_copia(self):
        from piker import system
        self.assertEqual(primeros.comprobar("copia", self.cp, {})["estado"], "aviso")
        system.make_backup(self.cp)
        self.assertEqual(primeros.comprobar("copia", self.cp, {})["estado"], "ok")


class Api(test_api.Api):
    def test_rutas(self):
        self.assertEqual(self.pedir("/api/primeros/resumen")[1], {"completado": False})
        c, d = self.pedir("/api/primeros")
        self.assertEqual((c, d["total"]), (200, 10))
        self.assertEqual(self.post("/api/primeros/omitir", {"id": "sensor"})[0], 200)
        self.assertEqual(self.post("/api/primeros/omitir", {"id": "zzz"})[0], 404)
        self.assertEqual(self.post("/api/primeros/omitir", {"id": 5})[0], 400)
        self.post("/api/primeros/terminar", {})
        self.assertTrue(self.pedir("/api/primeros/resumen")[1]["completado"])


if __name__ == "__main__":
    unittest.main()


class PasoIA(unittest.TestCase):
    def test_ia_falla_si_ollama_no_responde(self):
        import configparser
        from piker import primeros as p
        cp = configparser.ConfigParser()
        cp.read_dict({"voz": {"ia": "true", "ollama_url": "http://127.0.0.1:1", "ollama_model": "x"}})
        r = p._ia(cp)
        self.assertEqual(r["estado"], "fallo")
        self.assertIn("piker-voz-instalar", r["consejo"])
