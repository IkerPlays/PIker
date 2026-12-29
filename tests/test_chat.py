"""Chat largo con la IA local: historial guardado, recorte de contexto y rutas."""
import json
import os
import tempfile
import unittest

from piker import chat, config
from piker.voz import ia
from tests import test_api


def cfg():
    import configparser
    cp = configparser.ConfigParser()
    cp.read_dict({"voz": {"ollama_url": "http://127.0.0.1:11434", "ollama_model": "m"}})
    return cp


class Chat(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.mkdtemp(prefix="piker-test-")
        self.addCleanup(__import__("shutil").rmtree, self.d, True)
        self.env = {"PIKER_STATE_DIR": self.d}

    def test_crear_listar_borrar(self):
        a = chat.crear("", self.env)
        b = chat.crear("Recetas", self.env)
        self.assertEqual({c["titulo"] for c in chat.listar(self.env)}, {"Conversación nueva", "Recetas"})
        self.assertTrue(chat.borrar(a, self.env))
        self.assertFalse(chat.borrar(a, self.env))
        self.assertEqual([c["id"] for c in chat.listar(self.env)], [b])

    def test_enviar_guarda_pregunta_y_respuesta_y_manda_el_historial(self):
        visto = []

        def falsa(mensajes, url, modelo):
            visto.append([m["content"] for m in mensajes])
            return True, "respuesta %d" % len(visto)
        i = chat.crear("", self.env)
        self.assertEqual(chat.enviar(i, "hola qué tal", cfg(), self.env, falsa), (True, "respuesta 1"))
        chat.enviar(i, "y ahora", cfg(), self.env, falsa)
        self.assertEqual(visto[1], ["hola qué tal", "respuesta 1", "y ahora"])
        c = chat.ver(i, self.env)
        self.assertEqual([m["rol"] for m in c["mensajes"]], ["user", "assistant", "user", "assistant"])
        self.assertEqual(c["titulo"], "hola qué tal")                  # el titulo sale de la primera pregunta

    def test_si_la_ia_falla_la_pregunta_se_conserva(self):
        i = chat.crear("", self.env)
        ok, msg = chat.enviar(i, "pregunta larga", cfg(), self.env, lambda *a: (False, "sin Ollama"))
        self.assertEqual((ok, msg), (False, "sin Ollama"))
        self.assertEqual([m["texto"] for m in chat.ver(i, self.env)["mensajes"]], ["pregunta larga"])

    def test_errores(self):
        i = chat.crear("", self.env)
        with self.assertRaises(ValueError):
            chat.enviar(i, "   ", cfg(), self.env)
        with self.assertRaises(KeyError):
            chat.enviar("nadie", "hola", cfg(), self.env)
        with self.assertRaises(ValueError):
            chat.renombrar(i, "\n", self.env)

    def test_renombrar_y_exportar(self):
        i = chat.crear("", self.env)
        chat.enviar(i, "hola", cfg(), self.env, lambda *a: (True, "buenas"))
        self.assertTrue(chat.renombrar(i, "Saludos", self.env))
        t = chat.exportar(i, self.env)
        self.assertIn("# Saludos", t)
        self.assertIn("Tú: hola", t)
        self.assertIn("PIker: buenas", t)
        self.assertIsNone(chat.exportar("nadie", self.env))

    def test_limite_de_conversaciones_y_mensajes(self):
        for _ in range(chat.MAX_CONVERSACIONES + 5):
            chat.crear("x", self.env)
        self.assertEqual(len(chat.listar(self.env)), chat.MAX_CONVERSACIONES)
        i = chat.crear("", self.env)
        d = chat._leer(self.env)
        chat._buscar(d, i)["mensajes"] = [{"rol": "user", "texto": "x", "ts": 0}] * chat.MAX_MENSAJES
        chat._guardar(d, self.env)
        with self.assertRaises(OverflowError):
            chat.enviar(i, "otra", cfg(), self.env)

    def test_archivo_corrupto_no_rompe(self):
        with open(config.state_file("chats.json", self.env), "w") as f:
            f.write("{no es json")
        self.assertEqual(chat.listar(self.env), [])
        self.assertTrue(chat.crear("a", self.env))


class IaConversar(unittest.TestCase):
    def test_recorta_lo_antiguo(self):
        m = [{"role": "user", "content": "a" * 4000}, {"role": "assistant", "content": "b" * 4000}, {"role": "user", "content": "c" * 100}]
        r = ia.recortar(m, 5000)
        self.assertEqual([x["content"][0] for x in r], ["b", "c"])

    def test_solo_local_y_hay_que_acabar_en_pregunta(self):
        self.assertFalse(ia.conversar([{"role": "user", "content": "hola"}], "http://ejemplo.com", "m")[0])
        self.assertFalse(ia.conversar([{"role": "assistant", "content": "hola"}], "http://127.0.0.1:11434", "m")[0])

    def test_peticion_y_respuesta(self):
        cuerpo = {}

        class R:
            def __enter__(s): return s
            def __exit__(s, *a): return False
            def read(s): return json.dumps({"message": {"content": " vale "}}).encode()

        def abrir(req, timeout):
            cuerpo.update(json.loads(req.data))
            return R()
        ok, t = ia.conversar([{"role": "user", "content": "hola"}], "http://127.0.0.1:11434", "m", abrir)
        self.assertEqual((ok, t), (True, "vale"))
        self.assertEqual(cuerpo["messages"][0]["role"], "system")
        self.assertEqual(cuerpo["messages"][-1]["content"], "hola")


class Api(test_api.Api):
    def test_rutas_del_chat(self):
        with open(os.environ["PIKER_CONFIG"], "w") as f:                 # un Ollama que no responde, aunque haya uno real en esta maquina
            f.write("[voz]\nollama_url = http://127.0.0.1:1\n")
        c, r = self.post("/api/chat/nueva", {})
        self.assertEqual(c, 200)
        i = r["id"]
        self.assertEqual(self.pedir("/api/chat")[1]["conversaciones"][0]["id"], i)
        self.assertEqual(self.pedir("/api/chat/ver?id=" + i)[0], 200)
        self.assertEqual(self.pedir("/api/chat/ver?id=nadie")[0], 404)
        self.assertEqual(self.pedir("/api/chat/ver")[0], 400)
        self.assertEqual(self.post("/api/chat/enviar", {"id": i, "texto": ""})[0], 400)
        self.assertEqual(self.post("/api/chat/enviar", {"id": "nadie", "texto": "hola"})[0], 404)
        self.assertEqual(self.post("/api/chat/enviar", {"id": i, "texto": "hola"})[0], 503)     # no hay Ollama en las pruebas
        self.assertEqual(len(self.pedir("/api/chat/ver?id=" + i)[1]["mensajes"]), 1)           # la pregunta se guardo
        self.assertEqual(self.post("/api/chat/renombrar", {"id": i, "titulo": "Nuevo"})[0], 200)
        self.assertEqual(self.post("/api/chat/renombrar", {"id": i, "titulo": ""})[0], 400)
        self.assertEqual(self.post("/api/chat/dictar", {"segundos": 99})[0], 400)
        self.assertEqual(self.post("/api/chat/borrar", {"id": i})[0], 200)
        self.assertEqual(self.post("/api/chat/borrar", {"id": i})[0], 404)

    def test_las_escrituras_exigen_cabecera(self):
        self.assertEqual(self.pedir("/api/chat/nueva", "POST", {})[0], 403)


if __name__ == "__main__":
    unittest.main()
