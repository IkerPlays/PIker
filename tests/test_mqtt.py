"""MQTT: paquetes bien formados, publicacion contra un broker de mentira y Home Assistant."""
import json
import os
import socket
import tempfile
import threading
import time
import unittest

from piker import config, mqtt
from tests import test_api


class Broker:
    """Broker MQTT de mentira: acepta una conexion, contesta CONNACK y guarda lo que recibe."""

    def __init__(self, codigo=0):
        self.s = socket.socket()
        self.s.bind(("127.0.0.1", 0))
        self.s.listen(1)
        self.puerto = self.s.getsockname()[1]
        self.datos = b""
        self.codigo = codigo
        self.hilo = threading.Thread(target=self.run, daemon=True)
        self.hilo.start()

    def run(self):
        c, _ = self.s.accept()
        c.settimeout(3)
        c.recv(1024)
        c.sendall(bytes([0x20, 2, 0, self.codigo]))
        try:
            while True:
                d = c.recv(4096)
                if not d:
                    break
                self.datos += d
                if d.endswith(b"\xe0\x00"):
                    break
        except OSError:
            pass
        c.close()
        self.s.close()


class Paquetes(unittest.TestCase):
    def test_longitud(self):
        self.assertEqual(mqtt._longitud(0), b"\x00")
        self.assertEqual(mqtt._longitud(127), b"\x7f")
        self.assertEqual(mqtt._longitud(128), b"\x80\x01")
        self.assertEqual(mqtt._longitud(16384), b"\x80\x80\x01")

    def test_connect(self):
        p = mqtt.paquete_connect("piker", "u", "c")
        self.assertEqual(p[0], 0x10)
        self.assertIn(b"\x00\x04MQTT\x04\xc2", p)                  # nivel 4, flags usuario+clave+sesion limpia
        self.assertTrue(p.endswith(b"\x00\x01u\x00\x01c"))
        self.assertIn(b"\x04\x02", mqtt.paquete_connect("p")[7:12])  # sin usuario: solo sesion limpia

    def test_publish(self):
        p = mqtt.paquete_publish("a/b", b"21.5", True)
        self.assertEqual(p, b"\x31\x09\x00\x03a/b21.5")
        self.assertEqual(mqtt.paquete_publish("a", b"x")[0], 0x30)

    def test_temas(self):
        for ok in ("piker", "casa/salon", "a-b_c"):
            self.assertTrue(mqtt.tema_valido(ok), ok)
        for mal in ("", "#", "a/+", "a b", "../x", "a/" * 6, "x" * 40, None):
            self.assertFalse(mqtt.tema_valido(mal), mal)


class Envio(unittest.TestCase):
    def setUp(self):
        d = tempfile.mkdtemp(prefix="piker-test-")
        os.environ["PIKER_STATE_DIR"] = d
        os.environ["PIKER_CONFIG"] = os.path.join(d, "c.conf")
        self.addCleanup(os.environ.pop, "PIKER_STATE_DIR", None)
        self.addCleanup(os.environ.pop, "PIKER_CONFIG", None)
        mqtt.ULTIMO.update(ts=0.0, ok=None, mensaje="")

    def cp(self, extra=""):
        open(os.environ["PIKER_CONFIG"], "w").write("[mqtt]\nenabled = true\nhost = 127.0.0.1\n" + extra)
        return config.load()

    def sensor(self, ts=None):
        config.write_json(config.state_file("sensor.json"), {"temp_c": 21.456, "hum_pct": 40.0, "pres_hpa": 1012.0, "ts": ts or time.time()})

    def test_mensajes_con_home_assistant(self):
        self.sensor()
        m = {t: (j, r) for t, j, r in mqtt.mensajes(self.cp(), snap={"temp_c": 55.0})}
        self.assertEqual(m["piker/temperatura"], ("21.46", True))
        self.assertEqual(m["piker/cpu_temp"], ("55.0", True))
        cfg = json.loads(m["homeassistant/sensor/piker/humedad/config"][0])
        self.assertEqual((cfg["state_topic"], cfg["unit_of_measurement"], cfg["device_class"]), ("piker/humedad", "%", "humidity"))

    def test_sin_discovery_y_medida_vieja(self):
        self.sensor(ts=time.time() - 9999)
        m = mqtt.mensajes(self.cp("discovery = false\n"), snap={"temp_c": 50.0})
        self.assertEqual([t for t, _, _ in m], ["piker/cpu_temp"])                  # la medida del sensor es vieja: no se manda
        self.assertEqual(mqtt.mensajes(self.cp("prefix = a b\n"), snap={"temp_c": 1}), [])    # prefijo invalido: nada

    def test_envio_real_contra_broker_de_mentira(self):
        b = Broker()
        ok, msg = mqtt.enviar("127.0.0.1", b.puerto, [("piker/temperatura", "21.5", True)], "u", "c")
        b.hilo.join(3)
        self.assertTrue(ok, msg)
        self.assertIn(b"piker/temperatura21.5", b.datos)

    def test_clave_mala_y_servidor_que_no_es_broker(self):
        b = Broker(codigo=4)
        ok, msg = mqtt.enviar("127.0.0.1", b.puerto, [("a", "b", False)])
        self.assertFalse(ok)
        self.assertIn("contraseña", msg)
        ok, msg = mqtt.enviar("127.0.0.1", 1, [("a", "b", False)], timeout=1)       # puerto cerrado
        self.assertFalse(ok)

    def test_paso(self):
        self.sensor()
        b = Broker()
        cp = self.cp("port = %d\n" % b.puerto)
        self.assertTrue(mqtt.paso(cp, ahora=time.time(), sincrono=True))
        self.assertTrue(mqtt.ULTIMO["ok"])
        self.assertFalse(mqtt.paso(cp, ahora=time.time() + 10, sincrono=True))   # aun no toca (cada 60 s)
        open(os.environ["PIKER_CONFIG"], "w").write("[mqtt]\nenabled = false\n")
        self.assertFalse(mqtt.paso(config.load(), ahora=5000.0 + time.time()))       # apagado: no hace nada


class Api(test_api.Api):
    def test_api(self):
        c, d = self.pedir("/api/mqtt")
        self.assertEqual((c, d["activo"], d["prefijo"]), (200, False, "piker"))
        self.assertEqual(self.post("/api/mqtt/probar", {})[0], 400)                 # sin servidor configurado


if __name__ == "__main__":
    unittest.main()
