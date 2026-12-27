"""Asistente de voz: ordenes en español, IA local, grabar/transcribir, hablar y la API."""
import datetime
import os
import subprocess
import tempfile
import unittest
import urllib.error

from piker import config
from piker.voz import asistente, entrada, ia, ordenes, salida
from tests import test_api

AHORA = datetime.datetime(2026, 12, 27, 17, 26)


class Falso:
    """Contexto de mentira: apunta lo que se le pide."""

    def __init__(self, sensor=None, sonando=True):
        self.hecho, self.sensor, self.sonando = [], sensor, sonando

    def ahora(self): return AHORA
    def ambiente(self): return self.sensor
    def temp_cpu(self): return 51.4
    def resumen_sistema(self): return "Todo en orden."
    def temporizador(self, s): self.hecho.append(("temporizador", s))
    def alarma(self, h): self.hecho.append(("alarma", h))
    def parar(self): return self.sonando
    def posponer(self): return self.sonando
    def volumen(self, o): self.hecho.append(("volumen", o)); return "ok volumen"
    def brillo(self, o): self.hecho.append(("brillo", o)); return "ok brillo"
    def noche(self, m): self.hecho.append(("noche", m))
    def nota(self, t): self.hecho.append(("nota", t)); return True
    def tiempo(self): return "Ahora hay 18 grados."


class Reglas(unittest.TestCase):
    def acc(self, t):
        return ordenes.interpretar(ordenes.quitar_nombre(t))

    def test_acciones(self):
        casos = {
            "PIker, qué hora es": "hora", "¿qué día es hoy?": "fecha", "dime la fecha": "fecha",
            "qué temperatura hace": "ambiente", "qué humedad hay": "ambiente", "temperatura de la raspberry": "temp_cpu",
            "cómo está el sistema": "sistema", "para la alarma": "parar_alarma", "pospón la alarma": "posponer",
            "apaga la raspberry": "peligro", "reinicia el sistema": "peligro", "qué puedes hacer": "ayuda", "hola": "saludo",
            "activa el modo noche": "noche", "sube el volumen": "volumen", "sube el brillo": "brillo",
        }
        for texto, accion in casos.items():
            self.assertEqual((self.acc(texto) or {}).get("accion"), accion, texto)

    def test_temporizadores(self):
        casos = {"pon un temporizador de cinco minutos": 300, "avísame en 10 minutos": 600, "temporizador de media hora": 1800,
                 "pon un temporizador de una hora y media": 5400, "temporizador de 30 segundos": 30,
                 "temporizador de veinte y cinco minutos": 1500, "pon un temporizador de dos horas": 7200, "cuenta atrás de un cuarto de hora": 900}
        for texto, seg in casos.items():
            self.assertEqual(self.acc(texto)["segundos"], seg, texto)

    def test_temporizador_sin_tiempo_pregunta(self):
        o = self.acc("pon un temporizador")
        self.assertIsNone(o["segundos"])
        self.assertIn("cuánto", ordenes.ejecutar(o, Falso()))

    def test_alarmas(self):
        casos = {"despiértame a las siete y media": (7, 30), "alarma a las 7:30": (7, 30), "alarma a las ocho de la tarde": (20, 0),
                 "alarma a las seis menos cuarto": (5, 45), "pon una alarma a las 9 de la noche": (21, 0), "alarma a las doce y cuarto": (12, 15)}
        for texto, hm in casos.items():
            self.assertEqual(self.acc(texto)["hora"], hm, texto)
        self.assertIsNone(self.acc("pon una alarma")["hora"])

    def test_volumen_y_brillo(self):
        self.assertEqual(self.acc("volumen al 40")["pct"], 40)
        self.assertEqual(self.acc("baja el volumen")["delta"], -10)
        self.assertTrue(self.acc("silencia")["silencio"])
        self.assertEqual(self.acc("pon el brillo al cincuenta")["pct"], 50)
        self.assertEqual(self.acc("baja el brillo")["delta"], -20)
        self.assertEqual(self.acc("quita el modo noche")["modo"], "off")

    def test_notas_y_tiempo(self):
        o = self.acc("PIker, anota comprar pan y leche")
        self.assertEqual((o["accion"], o["texto"]), ("nota", "comprar pan y leche"))
        self.assertEqual(self.acc("apúntame que tengo médico el lunes")["texto"], "tengo medico el lunes")
        self.assertEqual(self.acc("qué tiempo hace")["accion"], "tiempo")
        self.assertEqual(self.acc("va a llover hoy")["accion"], "tiempo")
        self.assertNotEqual((self.acc("pon un temporizador de cinco minutos") or {}).get("accion"), "tiempo")
        f = Falso()
        self.assertEqual(ordenes.ejecutar(self.acc("anota pan"), f), "Anotado.")
        self.assertIn(("nota", "pan"), f.hecho)

    def test_no_entiende_lo_que_no_es_una_orden(self):
        for t in ("cuéntame un chiste", "quién ganó el mundial", "", "   "):
            self.assertIsNone(self.acc(t), t)

    def test_nunca_apaga_ni_reinicia(self):
        f = Falso()
        r = ordenes.ejecutar(self.acc("apaga la raspberry"), f)
        self.assertIn("Sistema", r)
        self.assertEqual(f.hecho, [])

    def test_respuestas(self):
        f = Falso(sensor={"temp_c": 22.44, "hum_pct": 48.2, "pres_hpa": 1013.2})
        r = lambda t: ordenes.ejecutar(self.acc(t), f)
        self.assertEqual(r("qué hora es"), "Son las 17:26.")
        self.assertEqual(r("qué día es"), "Hoy es domingo 27 de diciembre de 2026.")
        self.assertEqual(r("qué temperatura hace"), "Hay 22.4 grados.")
        self.assertEqual(r("qué humedad hay"), "La humedad es del 48 por ciento.")
        self.assertIn("5 minutos", r("temporizador de cinco minutos"))
        self.assertIn(("temporizador", 300), f.hecho)
        self.assertEqual(r("alarma a las 7:30"), "Alarma puesta a las 7:30.")
        self.assertEqual(ordenes.ejecutar(self.acc("qué temperatura hace"), Falso()), "No tengo lectura del sensor ahora mismo.")
        self.assertEqual(ordenes.ejecutar(self.acc("para la alarma"), Falso(sonando=False)), "No hay ninguna alarma sonando.")

    def test_normalizar_y_nombre(self):
        self.assertEqual(ordenes.normalizar("¿Qué HORA es?"), "que hora es")
        self.assertEqual(ordenes.quitar_nombre("Oye PIker, qué hora es"), "qué hora es")
        self.assertEqual(ordenes.hablar_duracion(3720), "1 hora y 2 minutos")


class Asistente(unittest.TestCase):
    def cp(self, **c):
        d = tempfile.mkdtemp(prefix="piker-test-")
        os.environ["PIKER_CONFIG"] = os.path.join(d, "c.conf")
        self.addCleanup(os.environ.pop, "PIKER_CONFIG", None)
        txt = "[voz]\n" + "".join("%s = %s\n" % kv for kv in c.items())
        open(os.environ["PIKER_CONFIG"], "w").write(txt)
        return config.load()

    def test_orden_por_reglas_no_usa_la_ia(self):
        def prohibido(*a, **k):
            raise AssertionError("no debia llamar a la IA")
        r = asistente.ordenar("qué hora es", self.cp(), Falso(), preguntar=prohibido)
        self.assertEqual((r["fuente"], r["respuesta"]), ("reglas", "Son las 17:26."))

    def test_lo_desconocido_va_a_la_ia(self):
        llamadas = []
        def ia_falsa(texto, url, modelo, contexto=""):
            llamadas.append((texto, url, modelo, contexto))
            return True, "Porque sí."
        r = asistente.ordenar("por qué el cielo es azul", self.cp(), Falso(sensor={"temp_c": 20.0}), preguntar=ia_falsa)
        self.assertEqual((r["fuente"], r["respuesta"], r["entendido"]), ("ia", "Porque sí.", True))
        self.assertIn("17:26", llamadas[0][3])
        self.assertIn("20.0", llamadas[0][3])

    def test_sin_ia_lo_dice(self):
        r = asistente.ordenar("cuéntame un chiste", self.cp(ia="false"), Falso())
        self.assertFalse(r["entendido"])
        self.assertIn("ayuda", r["respuesta"])

    def test_texto_vacio_y_orden_que_falla(self):
        self.assertFalse(asistente.ordenar("  ", self.cp(), Falso())["entendido"])
        class Roto(Falso):
            def ambiente(self): raise RuntimeError("x")
        r = asistente.ordenar("qué temperatura hace", self.cp(), Roto())
        self.assertEqual(r["respuesta"], "No he podido hacerlo.")


class Ollama(unittest.TestCase):
    def test_solo_direcciones_locales(self):
        for u in ("http://127.0.0.1:11434", "http://localhost:11434"):
            self.assertTrue(ia.url_valida(u), u)
        for u in ("http://192.168.1.5:11434", "https://127.0.0.1:11434", "http://evil.com", "ftp://127.0.0.1", "", "127.0.0.1"):
            self.assertFalse(ia.url_valida(u), u)
        self.assertFalse(ia.disponible("http://evil.com"))
        ok, msg = ia.preguntar("hola", "http://evil.com", "m")
        self.assertFalse(ok)
        self.assertIn("esta misma Pi", msg)

    def test_pregunta_y_errores(self):
        class R:
            def __init__(s, d, status=200): s.d, s.status = d, status
            def read(s): return s.d
            def __enter__(s): return s
            def __exit__(s, *a): return False
        ok, t = ia.preguntar("hola", "http://127.0.0.1:11434", "m", abrir=lambda req, timeout: R(b'{"message": {"content": " Hola. "}}'))
        self.assertEqual((ok, t), (True, "Hola."))
        def error404(req, timeout): raise urllib.error.HTTPError("u", 404, "x", {}, None)
        self.assertIn("modelo", ia.preguntar("hola", "http://127.0.0.1:11434", "qwen", abrir=error404)[1])
        def caido(req, timeout): raise ConnectionRefusedError()
        self.assertIn("Ollama", ia.preguntar("hola", "http://127.0.0.1:11434", "m", abrir=caido)[1])
        self.assertFalse(ia.preguntar("hola", "http://127.0.0.1:11434", "m", abrir=lambda req, timeout: R(b"no es json"))[0])
        self.assertFalse(ia.preguntar("hola", "http://127.0.0.1:11434", "m", abrir=lambda req, timeout: R(b'{"message": {"content": ""}}'))[0])


class Entrada(unittest.TestCase):
    def test_grabar_usa_arecord_con_limites(self):
        vistos = []
        def run(cmd, **k):
            vistos.append(cmd)
            return subprocess.CompletedProcess(cmd, 0, b"", b"")
        self.assertTrue(entrada.grabar(99, "/tmp/x.wav", run)[0])
        self.assertEqual(vistos[0][0], "arecord")
        self.assertEqual(vistos[0][vistos[0].index("-d") + 1], "15")          # nunca mas de 15 s

    def test_grabar_errores(self):
        def sin_arecord(cmd, **k): raise FileNotFoundError()
        self.assertIn("arecord", entrada.grabar(5, "/tmp/x.wav", sin_arecord)[1])
        self.assertIn("micrófono", entrada.grabar(5, "/tmp/x.wav", lambda c, **k: subprocess.CompletedProcess(c, 1, b"", b"err"))[1])

    def test_transcribir(self):
        run = lambda cmd, **k: subprocess.CompletedProcess(cmd, 0, "hola mundo\n", "")
        self.assertEqual(entrada.transcribir("/tmp/x.wav", run=run, py="/usr/bin/python3"), (True, "hola mundo"))
        self.assertIn("piker-voz-instalar", entrada.transcribir("/tmp/x.wav", run=run, py=None) [1] if entrada.python_whisper(existe=lambda p: False) is None else "piker-voz-instalar")
        for malo in ("../../etc/passwd", "/etc/passwd", "a/b/c", "..", "base; ls"):
            self.assertFalse(entrada.transcribir("/tmp/x.wav", malo, "es", run=run, py="/p")[0], malo)
        self.assertTrue(entrada.transcribir("/tmp/x.wav", "Systran/faster-whisper-small", "es", run=run, py="/p")[0])
        self.assertFalse(entrada.transcribir("/tmp/x.wav", "base", "es; rm", run=run, py="/p")[0])
        malo = lambda cmd, **k: subprocess.CompletedProcess(cmd, 3, "", "Falta faster-whisper\n")
        self.assertEqual(entrada.transcribir("/tmp/x.wav", run=malo, py="/p"), (False, "Falta faster-whisper"))

    def test_escuchar_borra_el_audio(self):
        rutas = []
        def grab(s, ruta):
            rutas.append(ruta); open(ruta, "wb").write(b"x"); return True, ""
        self.assertEqual(entrada.escuchar(3, "base", "es", grab, lambda r, m, i: (True, "hola")), (True, "hola"))
        self.assertFalse(os.path.exists(rutas[0]))
        self.assertFalse(os.path.exists(os.path.dirname(rutas[0])))
        self.assertEqual(entrada.escuchar(3, "base", "es", lambda s, r: (False, "sin micro"), None), (False, "sin micro"))


class Salida(unittest.TestCase):
    def test_espeak_y_sin_voz(self):
        vistos = []
        run = lambda cmd, **k: (vistos.append(cmd), subprocess.CompletedProcess(cmd, 0, b"", b""))[1]
        self.assertTrue(salida.hablar("Hola", run=run, which=lambda n: "/usr/bin/" + n if n == "espeak-ng" else None)[0])
        self.assertEqual(vistos[0][:4], ["/usr/bin/espeak-ng", "-v", "es", "-s"])
        self.assertEqual(vistos[0][-2:], ["--", "Hola"])                       # el texto va tras «--»: no puede ser una opcion
        self.assertFalse(salida.hablar("Hola", which=lambda n: None)[0])
        self.assertFalse(salida.hablar("   ")[0])
        self.assertFalse(salida.disponible(which=lambda n: None))


class Api(test_api.Api):
    def test_estado(self):
        c, d = self.pedir("/api/voz")
        self.assertEqual(c, 200)
        for k in ("activo", "ia_disponible", "whisper", "microfono", "voz_salida", "segundos"):
            self.assertIn(k, d)

    def test_ordenar(self):
        c, d = self.post("/api/voz/ordenar", {"texto": "qué hora es", "hablar": False})
        self.assertEqual(c, 200)
        self.assertRegex(d["respuesta"], r"^Son las \d+:\d\d\.$")
        self.assertEqual(d["fuente"], "reglas")
        self.assertEqual(self.post("/api/voz/ordenar", {"texto": ""})[0], 400)
        self.assertEqual(self.post("/api/voz/ordenar", {"texto": 5})[0], 400)
        self.assertEqual(self.post("/api/voz/ordenar", {"texto": "hola"}, **{"X-Piker": "0"})[0], 403)

    def test_orden_de_voz_crea_un_temporizador(self):
        c, d = self.post("/api/voz/ordenar", {"texto": "pon un temporizador de cinco minutos", "hablar": False})
        self.assertIn("5 minutos", d["respuesta"])
        self.assertEqual(len(self.pedir("/api/alarmas")[1]["temporizadores"]), 1)

    def test_escuchar_valida_los_segundos(self):
        for s in (0, 99, True, "5"):
            self.assertEqual(self.post("/api/voz/escuchar", {"segundos": s})[0], 400, s)

    def test_desactivado(self):
        open(os.environ["PIKER_CONFIG"], "w").write("[voz]\nenabled = false\n")
        self.assertEqual(self.post("/api/voz/ordenar", {"texto": "hola"})[0], 403)


if __name__ == "__main__":
    unittest.main()
