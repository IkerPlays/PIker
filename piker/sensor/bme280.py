"""Driver BME280 (I2C) sin dependencias salvo smbus. Formulas de compensacion en enteros del datasheet de Bosch.

OJO: el BMP280 (sin humedad) se parece mucho y tiene id 0x58; este driver lo detecta y devuelve hum_pct = None.
"""
import time

CHIP_BME280, CHIP_BMP280 = 0x60, 0x58


def _u16(b, i):
    return b[i] | (b[i + 1] << 8)


def _s16(b, i):
    v = _u16(b, i)
    return v - 65536 if v > 32767 else v


def _s8(v):
    return v - 256 if v > 127 else v


def parse_calibration(c1, c2, h1, c3):
    """c1: 0x88..0xA1 (26 bytes), h1: byte 0xA1, c3: 0xE1..0xE7 (7 bytes). `c2` no se usa (compatibilidad)."""
    cal = {
        "T1": _u16(c1, 0), "T2": _s16(c1, 2), "T3": _s16(c1, 4),
        "P1": _u16(c1, 6), "P2": _s16(c1, 8), "P3": _s16(c1, 10), "P4": _s16(c1, 12), "P5": _s16(c1, 14),
        "P6": _s16(c1, 16), "P7": _s16(c1, 18), "P8": _s16(c1, 20), "P9": _s16(c1, 22),
        "H1": h1, "H2": _s16(c3, 0), "H3": c3[2],
        "H4": (_s8(c3[3]) << 4) | (c3[4] & 0x0F),
        "H5": (_s8(c3[5]) << 4) | (c3[4] >> 4),
        "H6": _s8(c3[6]),
    }
    return cal


def compensate_temp(cal, adc_t):
    v1 = (((adc_t >> 3) - (cal["T1"] << 1)) * cal["T2"]) >> 11
    v2 = (((((adc_t >> 4) - cal["T1"]) * ((adc_t >> 4) - cal["T1"])) >> 12) * cal["T3"]) >> 14
    t_fine = v1 + v2
    return t_fine, ((t_fine * 5 + 128) >> 8) / 100.0


def compensate_pressure(cal, adc_p, t_fine):
    """Devuelve Pa, o None si la formula daria division por cero."""
    v1 = t_fine - 128000
    v2 = v1 * v1 * cal["P6"]
    v2 = v2 + ((v1 * cal["P5"]) << 17)
    v2 = v2 + (cal["P4"] << 35)
    v1 = ((v1 * v1 * cal["P3"]) >> 8) + ((v1 * cal["P2"]) << 12)
    v1 = (((1 << 47) + v1) * cal["P1"]) >> 33
    if v1 == 0:
        return None
    p = 1048576 - adc_p
    p = (((p << 31) - v2) * 3125) // v1
    v1 = (cal["P9"] * (p >> 13) * (p >> 13)) >> 25
    v2 = (cal["P8"] * p) >> 19
    p = ((p + v1 + v2) >> 8) + (cal["P7"] << 4)
    return p / 256.0


def compensate_humidity(cal, adc_h, t_fine):
    v = t_fine - 76800
    v = (((((adc_h << 14) - (cal["H4"] << 20) - (cal["H5"] * v)) + 16384) >> 15) *
         (((((((v * cal["H6"]) >> 10) * (((v * cal["H3"]) >> 11) + 32768)) >> 10) + 2097152) * cal["H2"] + 8192) >> 14))
    v = v - (((((v >> 15) * (v >> 15)) >> 7) * cal["H1"]) >> 4)
    v = max(0, min(v, 419430400))
    return (v >> 12) / 1024.0


class BME280:
    def __init__(self, bus, address=0x76, sleep=time.sleep):
        self.bus, self.addr, self.sleep = bus, address, sleep
        self.chip, self.cal, self.has_hum = None, None, False

    def _read(self, reg, n):
        return self.bus.read_i2c_block_data(self.addr, reg, n)

    def start(self):
        ident = self._read(0xD0, 1)[0]
        if ident not in (CHIP_BME280, CHIP_BMP280):
            raise OSError("el dispositivo en 0x%02X no es un BME280 (id 0x%02X)" % (self.addr, ident))
        self.chip, self.has_hum = ident, ident == CHIP_BME280
        c1 = self._read(0x88, 24)
        h1 = self._read(0xA1, 1)[0]
        c3 = self._read(0xE1, 7) if self.has_hum else [0] * 7
        self.cal = parse_calibration(c1, None, h1, c3)
        if self.has_hum:
            self.bus.write_i2c_block_data(self.addr, 0xF2, [0x01])        # humedad x1 (debe escribirse antes de ctrl_meas)

    def read(self):
        """Una medida (modo forzado: el sensor mide y se duerme; casi no se calienta)."""
        self.bus.write_i2c_block_data(self.addr, 0xF4, [0x25])           # temp x1, presion x1, forzado
        self.sleep(0.02)
        for _ in range(10):
            if not self._read(0xF3, 1)[0] & 0x08:                         # bit "midiendo"
                break
            self.sleep(0.01)
        d = self._read(0xF7, 8 if self.has_hum else 6)
        adc_p, adc_t = (d[0] << 12) | (d[1] << 4) | (d[2] >> 4), (d[3] << 12) | (d[4] << 4) | (d[5] >> 4)
        if adc_t == 0x80000:
            raise OSError("el sensor no ha medido la temperatura")
        t_fine, t = compensate_temp(self.cal, adc_t)
        p = compensate_pressure(self.cal, adc_p, t_fine) if adc_p != 0x80000 else None
        h = compensate_humidity(self.cal, (d[6] << 8) | d[7], t_fine) if self.has_hum else None
        return {"temp_c": round(t, 2), "hum_pct": None if h is None else round(h, 1), "pres_hpa": None if p is None else round(p / 100.0, 1)}


def abrir(bus_num, address):
    try:
        import smbus2 as smbus
    except ImportError:
        import smbus
    s = BME280(smbus.SMBus(bus_num), address)
    s.start()
    return s
