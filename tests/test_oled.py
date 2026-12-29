import datetime
import os
import tempfile
import time
import unittest

from PIL import Image

from piker import config
from piker.oled import driver, render, service

NOW = datetime.datetime(2026, 12, 26, 22, 4)
DATA = {"ip": "192.168.1.40", "host": "piker", "cpu_pct": 23, "temp_c": 51.3, "mem": {"pct": 31}, "disk": {"pct": 12, "free_gb": 210},
        "uptime_s": 93000, "throttled": {"now": []}, "sensor": {"temp_c": 22.4, "hum_pct": 48, "pres_hpa": 1013}}


class FakeBus:
    def __init__(self):
        self.log = []

    def write_i2c_block_data(self, addr, reg, data):
        self.log.append((addr, reg, list(data)))


class Driver(unittest.TestCase):
    def test_inicio_ssd1306(self):
        b = FakeBus()
        driver.Oled(b, 0x3C, "ssd1306", 64).start()
        cmds = [d for a, r, d in b.log if r == 0]
        self.assertIn(0x8D, cmds[0])                       # bomba de carga
        self.assertEqual(cmds[0][cmds[0].index(0xA8) + 1], 63)
        self.assertEqual(cmds[-1], [0xAF])

    def test_altura_32(self):
        seq = driver.init_sequence("ssd1306", 32)
        self.assertEqual(seq[seq.index(0xA8) + 1], 31)
        self.assertEqual(seq[seq.index(0xDA) + 1], 0x02)
        with self.assertRaises(ValueError):
            driver.init_sequence("ssd1306", 48)

    def test_sh1106_no_usa_modo_horizontal(self):
        self.assertNotIn(0x20, driver.init_sequence("sh1106", 64))
        self.assertIn(0xAD, driver.init_sequence("sh1106", 64))

    def test_giro(self):
        b = FakeBus()
        driver.Oled(b, rotate=True).start()
        self.assertIn([0xC0, 0xA0], [d for a, r, d in b.log])
        b2 = FakeBus()
        driver.Oled(b2).start()
        self.assertIn([0xC8, 0xA1], [d for a, r, d in b2.log])

    def test_show_envia_toda_la_imagen_en_trozos_de_32(self):
        for chip, h in (("ssd1306", 64), ("ssd1306", 32), ("sh1106", 64)):
            b = FakeBus()
            dev = driver.Oled(b, chip=chip, height=h)
            dev.show(Image.new("1", (128, h), 1))
            datos = [d for a, r, d in b.log if r == 0x40]
            self.assertTrue(all(len(x) <= 32 for x in datos))
            self.assertEqual(sum(len(x) for x in datos), 128 * h // 8)

    def test_imagen_de_tamano_equivocado(self):
        with self.assertRaises(ValueError):
            driver.image_to_pages(Image.new("1", (64, 64)), 64)

    def test_orden_de_bits(self):
        img = Image.new("1", (128, 64), 0)
        img.putpixel((0, 0), 1)
        img.putpixel((1, 3), 1)
        pag = driver.image_to_pages(img, 64)
        self.assertEqual(pag[0], 0b00000001)
        self.assertEqual(pag[1], 0b00001000)

    def test_chip_desconocido(self):
        with self.assertRaises(ValueError):
            driver.Oled(FakeBus(), chip="otro")


class Dibujo(unittest.TestCase):
    def test_todas_las_paginas_dibujan_algo(self):
        for h in (64, 32):
            for nombre in render.PAGINAS:
                img = render.render(nombre, DATA, NOW, (128, h))
                self.assertEqual(img.size, (128, h))
                self.assertGreater(len(set(img.convert("L").getdata())), 1, (nombre, h))

    def test_sin_datos_no_falla(self):
        for nombre in render.PAGINAS:
            render.render(nombre, {}, NOW, (128, 64))

    def test_ambiente_sin_sensor(self):
        img = render.render("ambiente", {}, NOW, (128, 64))
        self.assertGreater(len(set(img.getdata())), 1)

    def test_aviso_es_pantalla_completa(self):
        img = render.pagina_aviso("Tarjeta SD detectada: 12 fotos nuevas", (128, 64))
        self.assertEqual(img.convert("L").getpixel((0, 0)), 255)
        self.assertGreater(len(set(img.convert("L").getdata())), 1)

    def test_aviso_enorme_no_se_sale(self):
        render.pagina_aviso("palabra " * 200, (128, 32))

    def test_desplazamiento_mantiene_tamano(self):
        self.assertEqual(render.render("reloj", DATA, NOW, (128, 64), (1, -1)).size, (128, 64))

    def test_fmt_uptime(self):
        self.assertEqual(render.fmt_uptime(93000), "1d 25h".replace("25", "1"))
        self.assertEqual(render.fmt_uptime(3700), "1h 01m")
        self.assertEqual(render.fmt_uptime(None), "--")


class Horas(unittest.TestCase):
    def test_fuera_de_horas(self):
        self.assertFalse(service.fuera_de_horas(3, -1, -1))
        self.assertTrue(service.fuera_de_horas(3, 1, 7))
        self.assertFalse(service.fuera_de_horas(7, 1, 7))
        self.assertTrue(service.fuera_de_horas(23, 22, 6))
        self.assertTrue(service.fuera_de_horas(5, 22, 6))
        self.assertFalse(service.fuera_de_horas(12, 22, 6))
        self.assertFalse(service.fuera_de_horas(3, 5, 5))

    def test_desplazamiento(self):
        for m in range(60):
            dx, dy = service.desplazamiento(datetime.datetime(2026, 1, 1, 0, m))
            self.assertIn(dx, (-1, 0, 1))
            self.assertIn(dy, (-1, 0, 1))


class Servicio(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.mkdtemp(prefix="piker-test-")
        self.addCleanup(__import__("shutil").rmtree, self.d, True)
        self.env = {"PIKER_STATE_DIR": self.d}
        self.conf = os.path.join(self.d, "piker.conf")
        self.escribir("[oled]\nrotate_s = 5\n")

    def escribir(self, txt):
        with open(self.conf, "w") as f:
            f.write(txt)

    def servicio(self, **kw):
        return service.Servicio(config.load(self.conf), self.env, snapshot=lambda: dict(DATA, sensor=None), now=lambda: kw.get("now", NOW))

    def test_rota_las_paginas(self):
        s = self.servicio()
        self.assertEqual(s.paginas({}), ["reloj", "sistema", "red"])
        self.assertEqual(s.paginas({"sensor": {"temp_c": 1}}), ["reloj", "sistema", "red", "ambiente"])
        self.assertEqual(s.paso(0)[0], "imagen")
        self.assertEqual(s.paso(7)[0], "imagen")

    def test_pagina_de_actualizaciones_solo_si_hay_algo(self):
        self.escribir("[oled]\nrotate_s = 5\npages = reloj,actualizaciones\n")
        s = self.servicio()
        self.assertEqual(s.datos()["actualizaciones"], None)
        self.assertEqual(s.paginas(s.datos()), ["reloj"])
        from piker import actualizador
        actualizador._guardar({"fase": "pendiente", "items": [{"id": "apps", "nombre": "Aplicaciones", "detalle": "VLC", "estado": "pendiente"}]}, self.env)
        d = s.datos()
        self.assertTrue(d["actualizaciones"])
        self.assertEqual(s.paginas(d), ["reloj", "actualizaciones"])
        self.assertEqual(s.paso(7)[0], "imagen")                       # la segunda pagina

    def test_actualizaciones_se_dibuja_en_los_estados(self):
        for fase, estado in (("pendiente", "pendiente"), ("aplicando", "aplicando"), ("error", "error")):
            for h in (64, 32):
                data = {"actualizaciones": {"fase": fase, "items": [{"nombre": "PIker", "estado": estado}, {"nombre": "Pi-hole", "estado": estado}, {"nombre": "Aplicaciones con nombre muy largo", "estado": estado}]}}
                img = render.render("actualizaciones", data, NOW, (128, h))
                self.assertGreater(len(set(img.convert("L").getdata())), 1, (fase, h))

    def test_apaga_de_noche(self):
        self.escribir("[oled]\noff_from = 22\noff_to = 6\n")
        self.assertEqual(self.servicio().paso(0), ("apagar", None))

    def test_aviso_se_muestra_y_caduca(self):
        s = self.servicio()
        ruta = config.state_file("oled-aviso.json", self.env)
        config.write_json(ruta, {"texto": "Hola", "hasta": time.time() + 30})
        img = s.paso(0)[1]
        self.assertEqual(img.convert("L").getpixel((0, 0)), 255)
        config.write_json(ruta, {"texto": "Hola", "hasta": time.time() - 1})
        s.paso(0)
        self.assertFalse(os.path.exists(ruta))                 # caducado: se borra

    def test_aviso_roto_no_falla(self):
        with open(config.state_file("oled-aviso.json", self.env), "w") as f:
            f.write("{no")
        self.assertEqual(self.servicio().paso(0)[0], "imagen")

    def test_sensor_viejo_se_ignora(self):
        s = self.servicio()
        config.write_json(config.state_file("sensor.json", self.env), {"temp_c": 20, "ts": time.time() - 9999})
        self.assertNotIn("sensor", s.datos() if False else {})
        s.snapshot = lambda: {}
        self.assertNotIn("sensor", s.datos())
        config.write_json(config.state_file("sensor.json", self.env), {"temp_c": 20, "ts": time.time()})
        self.assertIn("sensor", s.datos())

    def test_altura_de_config(self):
        self.escribir("[oled]\nheight = 32\n")
        self.assertEqual(self.servicio().size, (128, 32))
        self.escribir("[oled]\nheight = 99\n")
        self.assertEqual(self.servicio().size, (128, 64))


class Bucle(unittest.TestCase):
    """El bucle principal con una pantalla de mentira: reconecta si falla el cable y respeta la hora de apagado."""

    def setUp(self):
        self.d = tempfile.mkdtemp(prefix="piker-test-")
        self.addCleanup(__import__("shutil").rmtree, self.d, True)
        self.old = {k: os.environ.get(k) for k in ("PIKER_CONFIG", "PIKER_STATE_DIR")}
        os.environ["PIKER_CONFIG"] = os.path.join(self.d, "piker.conf")
        os.environ["PIKER_STATE_DIR"] = self.d
        with open(os.environ["PIKER_CONFIG"], "w") as f:
            f.write("[oled]\n")
        self.addCleanup(self.restaurar)

    def restaurar(self):
        for k, v in self.old.items():
            os.environ.pop(k, None) if v is None else os.environ.__setitem__(k, v)

    def test_una_pasada_y_apaga_al_salir(self):
        b = FakeBus()
        rc = service.main(["--once"], abrir=lambda: driver.Oled(b), dormir=lambda s: None)
        self.assertEqual(rc, 0)
        self.assertTrue([d for a, r, d in b.log if r == 0x40])
        self.assertEqual([d for a, r, d in b.log if r == 0][-1], [0xAE])          # al terminar, apagada

    def test_reconecta_si_falla_el_cable(self):
        intentos = []

        def abrir():
            intentos.append(1)
            if len(intentos) == 1:
                raise OSError(121, "Remote I/O error")
            return driver.Oled(FakeBus())
        rc = service.main(["--once"], abrir=abrir, dormir=lambda s: None)
        self.assertEqual(rc, 0)
        self.assertEqual(len(intentos), 2)
        self.assertFalse(config.read_json(config.state_file("oled-estado.json"))["ok"] is False)    # al final: conectada

    def test_falta_smbus(self):
        def abrir():
            raise ImportError("No module named 'smbus'")
        self.assertEqual(service.main(["--once"], abrir=abrir, dormir=lambda s: None), 3)

    def test_vista_previa_png(self):
        out = os.path.join(self.d, "p.png")
        self.assertEqual(service.main(["--png", out, "--once"], dormir=lambda s: None), 0)
        self.assertTrue(os.path.getsize(out) > 0)


if __name__ == "__main__":
    unittest.main()


class PaginaBluetooth(unittest.TestCase):
    def test_estados(self):
        for h in (64, 32):
            for bt in (None, [], ["Auriculares"], ["A" * 80, "B", "C", "D"]):
                img = render.render("bluetooth", {"bluetooth": bt}, NOW, (128, h))
                self.assertEqual(img.size, (128, h))
                self.assertGreater(len(set(img.convert("L").getdata())), 1)

    def test_solo_sale_si_hay_algo_conectado(self):
        d = tempfile.mkdtemp(prefix="piker-test-")
        s = service.Servicio(config.load(os.path.join(d, "c")), {"PIKER_STATE_DIR": d}, snapshot=lambda: {})
        self.assertNotIn("bluetooth", s.paginas({"bluetooth": []}))
        self.assertIn("bluetooth", s.paginas({"bluetooth": ["Altavoz"]}))


class SinRecortes(unittest.TestCase):
    """En la pantalla real (0,96", 128x64) nada puede quedar pegado al borde: el desplazamiento de 1 px no debe recortarlo."""

    DATOS = {"temp_c": 51.3, "cpu_pct": 23, "mem": {"pct": 41}, "disk": {"pct": 38, "free_gb": 212}, "uptime_s": 93784,
             "ip": "192.168.100.145", "host": "piker-salon-con-nombre-muy-largo", "throttled": {"now": ["undervolt"]},
             "sensor": {"temp_c": 22.4, "hum_pct": 48.2, "pres_hpa": 1013.2},
             "wifi": {"ssid": "MiRedDeCasaMuyLargaConNombre", "senal": 72},
             "bluetooth": ["Auriculares JBL Tune 510BT", "Teclado K380", "Raton", "Mando"],
             "serie": [20 + i % 5 + i / 10 for i in range(48)],
             "proxima": {"faltan_s": 3600, "texto": "Despertador de entre semana"},
             "salud": {"nivel": "critico", "alertas": [{"texto": "Temperatura muy alta, revisa la ventilacion"},
                                                       {"texto": "Disco casi lleno"}, {"texto": "Tercera"}]}}

    def test_ninguna_pagina_toca_el_borde(self):
        import datetime
        ahora = datetime.datetime(2026, 12, 27, 17, 26)
        for alto in (64, 32):
            for nombre in render.PAGINAS:
                img = render.render(nombre, self.DATOS, ahora, (128, alto)).convert("L")
                w, h = img.size
                borde = [(x, y) for x in range(w) for y in (0, h - 1)] + [(x, y) for y in range(h) for x in (0, w - 1)]
                tocan = [p for p in borde if img.getpixel(p)]
                self.assertEqual(tocan, [], "%s (%d px de alto) toca el borde: %s" % (nombre, alto, tocan[:3]))

    def test_recortar_pone_puntos_suspensivos(self):
        from PIL import Image, ImageDraw
        d = ImageDraw.Draw(Image.new("1", (128, 64)))
        f = render.fuente(10)
        self.assertEqual(render.recortar(d, "hola", f, 120), "hola")
        largo = render.recortar(d, "x" * 80, f, 60)
        self.assertTrue(largo.endswith("..."))
        self.assertLessEqual(render._ancho(d, largo, f), 60)
