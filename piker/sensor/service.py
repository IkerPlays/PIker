"""Servicio del sensor: mide cada `interval_s`, guarda la ultima medida y el historial, y avisa en la OLED si hay alerta."""
import signal
import sys
import time

from .. import config
from . import bme280, history


def alerta(m, cp):
    """Texto de alerta si la medida sale de los limites del config, o None."""
    t, h = m.get("temp_c"), m.get("hum_pct")
    tmax, tmin = config.get_float(cp, "sensor", "alert_temp_max"), config.get_float(cp, "sensor", "alert_temp_min")
    hmax = config.get_float(cp, "sensor", "alert_hum_max")
    if t is not None and tmax > 0 and t > tmax:
        return "Hace mucho calor: %.0f C" % t
    if t is not None and tmin > 0 and t < tmin:
        return "Hace mucho frio: %.0f C" % t
    if h is not None and hmax > 0 and h > hmax:
        return "Humedad alta: %.0f%%" % h
    return None


def main(argv=None, abrir=None, dormir=time.sleep):
    cp = config.load()
    if not config.get_bool(cp, "sensor", "enabled"):
        print("El sensor esta desactivado en piker.conf ([sensor] enabled = false).", file=sys.stderr)
        return 0
    stop = []
    signal.signal(signal.SIGTERM, lambda *_: stop.append(1))
    intervalo = config.get_float(cp, "sensor", "interval_s", 5, 3600)
    ajuste = config.get_float(cp, "sensor", "temp_offset", -20, 20)
    abrir = abrir or (lambda: bme280.abrir(config.get_int(cp, "sensor", "bus"), config.get_int(cp, "sensor", "address")))
    dev, avisado, ultima_alerta = None, False, 0
    estado = config.state_file("sensor-estado.json")
    while not stop:
        try:
            if dev is None:
                dev = abrir()
                avisado = False
            m = dev.read()
            if m["temp_c"] is not None:
                m["temp_c"] = round(m["temp_c"] + ajuste, 2)
            m["ts"] = time.time()
            config.write_json(config.state_file("sensor.json"), m)
            history.add(config.state_file("sensor-historial.jsonl"), m)
            config.write_json(estado, {"ok": True, "mensaje": "midiendo", "chip": "BME280" if dev.has_hum else "BMP280 (sin humedad)", "ts": time.time()})
            a = alerta(m, cp)
            if a and time.time() - ultima_alerta > 1800:                 # como mucho una alerta cada 30 min
                config.write_json(config.state_file("oled-aviso.json"), {"texto": a, "hasta": time.time() + 10})
                ultima_alerta = time.time()
        except ImportError:
            print("Falta python3-smbus. Instala: sudo apt install python3-smbus", file=sys.stderr, flush=True)
            config.write_json(estado, {"ok": False, "mensaje": "falta python3-smbus", "ts": time.time()})
            return 3
        except OSError as e:
            dev = None
            if not avisado:
                print("Sensor sin respuesta (%s). Revisa cables, I2C y la direccion (0x76 o 0x77). Reintento." % e, flush=True)
                avisado = True
            try:
                config.write_json(estado, {"ok": False, "mensaje": "no responde: revisa cables y direccion", "ts": time.time()})
            except OSError:
                pass
            dormir(min(intervalo, 15))
            continue
        if argv and "--once" in argv:
            break
        dormir(intervalo)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
