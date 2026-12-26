import json
import os
import tempfile
import time
import unittest

from piker import config
from piker.sensor import bme280, history, service

CAL = {"T1": 27504, "T2": 26435, "T3": -1000, "P1": 36477, "P2": -10685, "P3": 3024, "P4": 2855, "P5": 140, "P6": -7, "P7": 15500,
       "P8": -14600, "P9": 6000, "H1": 75, "H2": 362, "H3": 0, "H4": 314, "H5": 50, "H6": 30}


def pack_cal():
    b = bytearray()
    for k in ("T1", "T2", "T3", "P1", "P2", "P3", "P4", "P5", "P6", "P7", "P8", "P9"):
        b += (CAL[k] & 0xFFFF).to_bytes(2, "little")
    return list(b)


class BusFalso:
    """Registros de un BME280 con la calibracion del datasheet y una medida fija."""

    def __init__(self, ident=0x60, adc_t=519888, adc_p=415148, adc_h=30000):
        self.ident, self.writes = ident, []
        self.regs = {0xD0: [ident], 0x88: pack_cal(), 0xA1: [CAL["H1"]], 0xF3: [0],
                     0xE1: [CAL["H2"] & 255, CAL["H2"] >> 8, CAL["H3"], CAL["H4"] >> 4, (CAL["H5"] & 15) << 4 | (CAL["H4"] & 15), CAL["H5"] >> 4, CAL["H6"]],
                     0xF7: [adc_p >> 12, (adc_p >> 4) & 255, (adc_p & 15) << 4, adc_t >> 12, (adc_t >> 4) & 255, (adc_t & 15) << 4, adc_h >> 8, adc_h & 255]}

    def read_i2c_block_data(self, addr, reg, n):
        return list(self.regs[reg])[:n]

    def write_i2c_block_data(self, addr, reg, data):
        self.writes.append((reg, list(data)))


class Formulas(unittest.TestCase):
    def test_ejemplo_del_datasheet(self):
        tf, t = bme280.compensate_temp(CAL, 519888)
        self.assertEqual(t, 25.08)
        self.assertAlmostEqual(bme280.compensate_pressure(CAL, 415148, tf), 100653.27, delta=0.05)

    def test_presion_con_calibracion_a_cero(self):
        self.assertIsNone(bme280.compensate_pressure(dict(CAL, P1=0), 415148, 100000))

    def test_humedad_siempre_entre_0_y_100(self):
        tf, _ = bme280.compensate_temp(CAL, 519888)
        for adc in (0, 1, 30000, 50000, 65535):
            self.assertTrue(0 <= bme280.compensate_humidity(CAL, adc, tf) <= 100, adc)

    def test_parse_calibracion(self):
        c1 = pack_cal() + [0, 0]
        c3 = BusFalso().regs[0xE1]
        cal = bme280.parse_calibration(c1, None, CAL["H1"], c3)
        for k, v in CAL.items():
            self.assertEqual(cal[k], v, k)


class Dispositivo(unittest.TestCase):
    def test_lectura_completa(self):
        s = bme280.BME280(BusFalso(), sleep=lambda x: None)
        s.start()
        m = s.read()
        self.assertEqual(m["temp_c"], 25.08)
        self.assertAlmostEqual(m["pres_hpa"], 1006.5, delta=0.1)
        self.assertTrue(0 <= m["hum_pct"] <= 100)

    def test_bmp280_no_tiene_humedad(self):
        s = bme280.BME280(BusFalso(ident=0x58), sleep=lambda x: None)
        s.start()
        self.assertIsNone(s.read()["hum_pct"])

    def test_dispositivo_equivocado(self):
        with self.assertRaises(OSError):
            bme280.BME280(BusFalso(ident=0x11)).start()

    def test_sin_medida_aun(self):
        s = bme280.BME280(BusFalso(adc_t=0x80000), sleep=lambda x: None)
        s.start()
        with self.assertRaises(OSError):
            s.read()

    def test_humedad_se_configura_antes_que_ctrl_meas(self):
        b = BusFalso()
        s = bme280.BME280(b, sleep=lambda x: None)
        s.start()
        s.read()
        regs = [r for r, d in b.writes]
        self.assertLess(regs.index(0xF2), regs.index(0xF4))


class Historial(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.mkdtemp(prefix="piker-test-")
        self.addCleanup(__import__("shutil").rmtree, self.d, True)
        self.p = os.path.join(self.d, "h.jsonl")

    def test_guardar_y_leer(self):
        for i in range(5):
            history.add(self.p, {"temp_c": 20 + i, "hum_pct": 50, "pres_hpa": 1010}, now=1000 + i)
        pts = history.read(self.p)
        self.assertEqual([m["temp_c"] for m in pts], [20, 21, 22, 23, 24])
        self.assertEqual(len(history.read(self.p, desde=1003)), 2)

    def test_linea_rota_se_ignora(self):
        history.add(self.p, {"temp_c": 20}, now=1)
        with open(self.p, "a") as f:
            f.write('{"ts": 2, "temp_c"\n')
        history.add(self.p, {"temp_c": 22}, now=3)
        self.assertEqual(len(history.read(self.p)), 2)

    def test_reduce_a_max_puntos(self):
        for i in range(1000):
            history.add(self.p, {"temp_c": i % 10, "hum_pct": None}, now=i)
        pts = history.read(self.p, max_puntos=100)
        self.assertEqual(len(pts), 100)
        self.assertIsNone(pts[0]["hum_pct"])

    def test_sin_archivo(self):
        self.assertEqual(history.read(os.path.join(self.d, "no")), [])

    def test_resumen(self):
        r = history.resumen([{"temp_c": 10, "hum_pct": None}, {"temp_c": 30, "hum_pct": None}])
        self.assertEqual(r["temp_c"], {"min": 10, "max": 30})
        self.assertIsNone(r["hum_pct"])

    def test_rotacion(self):
        with open(self.p, "w") as f:
            for i in range(history.MAX_LINEAS + 10):
                f.write(json.dumps({"ts": i, "temp_c": 1}) + "\n")
        history._recortar(self.p)
        with open(self.p) as f:
            self.assertEqual(len(f.readlines()), history.KEEP)


class Servicio(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.mkdtemp(prefix="piker-test-")
        self.addCleanup(__import__("shutil").rmtree, self.d, True)
        self.old = {k: os.environ.get(k) for k in ("PIKER_CONFIG", "PIKER_STATE_DIR")}
        os.environ["PIKER_CONFIG"] = os.path.join(self.d, "piker.conf")
        os.environ["PIKER_STATE_DIR"] = self.d
        self.addCleanup(self.restaurar)

    def restaurar(self):
        for k, v in self.old.items():
            os.environ.pop(k, None) if v is None else os.environ.__setitem__(k, v)

    def conf(self, txt):
        with open(os.environ["PIKER_CONFIG"], "w") as f:
            f.write(txt)

    def test_mide_y_guarda_con_ajuste(self):
        self.conf("[sensor]\ntemp_offset = -2\n")
        s = bme280.BME280(BusFalso(), sleep=lambda x: None)
        s.start()
        self.assertEqual(service.main(["--once"], abrir=lambda: s, dormir=lambda x: None), 0)
        m = config.read_json(config.state_file("sensor.json"))
        self.assertEqual(m["temp_c"], 23.08)
        self.assertEqual(len(history.read(config.state_file("sensor-historial.jsonl"))), 1)
        self.assertTrue(config.read_json(config.state_file("sensor-estado.json"))["ok"])

    def test_alerta_calor_llega_a_la_oled(self):
        self.conf("[sensor]\nalert_temp_max = 24\n")
        s = bme280.BME280(BusFalso(), sleep=lambda x: None)
        s.start()
        service.main(["--once"], abrir=lambda: s, dormir=lambda x: None)
        a = config.read_json(config.state_file("oled-aviso.json"))
        self.assertIn("calor", a["texto"])

    def test_alerta_sin_limites_no_salta(self):
        self.assertIsNone(service.alerta({"temp_c": 99, "hum_pct": 99}, config.load("/no/existe")))

    def test_reconecta_tras_error(self):
        self.conf("")
        s = bme280.BME280(BusFalso(), sleep=lambda x: None)
        s.start()
        n = []

        def abrir():
            n.append(1)
            if len(n) == 1:
                raise OSError(121, "Remote I/O error")
            return s
        self.assertEqual(service.main(["--once"], abrir=abrir, dormir=lambda x: None), 0)
        self.assertEqual(len(n), 2)

    def test_sin_smbus(self):
        self.conf("")

        def abrir():
            raise ImportError("smbus")
        self.assertEqual(service.main(["--once"], abrir=abrir, dormir=lambda x: None), 3)
        self.assertFalse(config.read_json(config.state_file("sensor-estado.json"))["ok"])

    def test_desactivado(self):
        self.conf("[sensor]\nenabled = false\n")
        self.assertEqual(service.main(["--once"], abrir=lambda: 1 / 0, dormir=lambda x: None), 0)


if __name__ == "__main__":
    unittest.main()
