import os
import tempfile
import unittest

from piker import sysinfo


def archivo(txt):
    d = tempfile.mkdtemp(prefix="piker-test-")
    p = os.path.join(d, "f")
    with open(p, "w") as f:
        f.write(txt)
    return p


class Lecturas(unittest.TestCase):
    def test_temperatura(self):
        self.assertEqual(sysinfo.temp_c(archivo("51234\n")), 51.2)
        self.assertIsNone(sysinfo.temp_c(archivo("basura")))
        self.assertIsNone(sysinfo.temp_c("/no/existe"))

    def test_memoria(self):
        m = sysinfo.mem(archivo("MemTotal: 8000000 kB\nMemFree: 1 kB\nMemAvailable: 6000000 kB\n"))
        self.assertEqual(m["pct"], 25.0)
        self.assertEqual(m["total_mb"], 7812)
        self.assertIsNone(sysinfo.mem(archivo("nada")))

    def test_disco(self):
        class U:
            total, used, free = 100e9, 40e9, 60e9
        d = sysinfo.disk("/", usage=lambda p: U)
        self.assertEqual(d["pct"], 40.0)
        self.assertEqual(d["free_gb"], 60.0)

        def mal(p):
            raise OSError
        self.assertIsNone(sysinfo.disk("/", usage=mal))

    def test_uptime(self):
        self.assertEqual(sysinfo.uptime_s(archivo("12345.67 999.0\n")), 12345)
        self.assertIsNone(sysinfo.uptime_s(archivo("")))

    def test_throttled(self):
        r = sysinfo.parse_throttled("throttled=0x50005\n")
        self.assertEqual(r["now"], ["undervolt", "throttled"])
        self.assertEqual(r["ever"], ["undervolt", "throttled"])
        self.assertEqual(sysinfo.parse_throttled("throttled=0x0")["now"], [])
        self.assertIsNone(sysinfo.parse_throttled("raro"))

    def test_throttled_sin_vcgencmd(self):
        def no(*a, **k):
            raise FileNotFoundError
        self.assertIsNone(sysinfo.throttled(run=no))

    def test_cpu(self):
        p = archivo("cpu  100 0 100 800 0 0 0 0\n")
        m = sysinfo.CpuMeter(p)
        self.assertIsNone(m.read())                       # la primera lectura solo es referencia
        with open(p, "w") as f:
            f.write("cpu  200 0 200 900 0 0 0 0\n")       # +200 activos, +100 en reposo
        self.assertAlmostEqual(m.read(), 66.7, places=1)
        self.assertIsNone(sysinfo.CpuMeter("/no/existe").read())

    def test_snapshot_no_falla(self):
        s = sysinfo.snapshot(sysinfo.CpuMeter())
        self.assertIn("hora", s)
        self.assertIn("host", s)


if __name__ == "__main__":
    unittest.main()
