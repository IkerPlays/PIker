"""Servicio de la OLED: rota las paginas, muestra avisos y se apaga por la noche.

  python3 -m piker.oled.service            # servicio normal (systemd)
  python3 -m piker.oled.service --png a.png --once   # guarda una imagen para ver el diseño sin hardware
"""
import argparse
import datetime
import os
import signal
import sys
import time

from .. import actualizador, alarmas, bluetooth, config, sysinfo, wifi
from ..sensor import history
from . import driver, render


def fuera_de_horas(hora, desde, hasta):
    """Las OLED se desgastan: se apagan entre `desde` y `hasta` (p. ej. 1 y 7). -1 = nunca."""
    if desde < 0 or hasta < 0 or desde == hasta:
        return False
    return desde <= hora < hasta if desde < hasta else (hora >= desde or hora < hasta)


def desplazamiento(now):
    """±1 pixel que cambia cada minuto."""
    return (now.minute % 3 - 1, (now.minute // 3) % 3 - 1)


class Servicio:
    def __init__(self, cp, env=None, snapshot=None, now=None):
        self.cp, self.env = cp, env
        self.size = (driver.WIDTH, config.get_int(cp, "oled", "height") if config.get_int(cp, "oled", "height") in (32, 64) else 64)
        self.rotate_s = config.get_float(cp, "oled", "rotate_s", 2, 120)
        self.off = (config.get_int(cp, "oled", "off_from", -1, 23), config.get_int(cp, "oled", "off_to", -1, 23))
        self.meter = sysinfo.CpuMeter()
        self.snapshot = snapshot or (lambda: sysinfo.snapshot(self.meter))
        self.now = now or datetime.datetime.now
        self.t0 = time.monotonic()
        self.apagada = False
        self.cache = {}
        self.leer_wifi = wifi.actual
        self.leer_bt = self._bt

    def _cacheado(self, clave, seg, fn):
        t, v = self.cache.get(clave, (0, None))
        if time.monotonic() - t > seg or clave not in self.cache:
            try:
                v = fn()
            except Exception:                                     # un dato que falla solo quita su pagina
                v = None
            self.cache[clave] = (time.monotonic(), v)
        return v

    def _bt(self):
        r, _ = bluetooth.listar()
        return None if r is None else [x["nombre"] for x in r if x["conectado"]]

    def _serie(self):
        pts = history.read(config.state_file("sensor-historial.jsonl", self.env), time.time() - 86400, 100)
        return [p["temp_c"] for p in pts]

    def datos(self):
        d = self.snapshot()
        s = config.read_json(config.state_file("sensor.json", self.env))
        if isinstance(s, dict) and time.time() - float(s.get("ts", 0) or 0) < 600:
            d["sensor"] = s
        d["wifi"] = self._cacheado("wifi", 30, self.leer_wifi)
        d["bluetooth"] = self._cacheado("bt", 30, self.leer_bt)
        d["serie"] = self._cacheado("serie", 120, self._serie) if d.get("sensor") else None
        d["proxima"] = alarmas.siguiente(self.env)
        sa = config.read_json(config.state_file("salud.json", self.env))
        try:
            act = actualizador.leer(self.env)
            d["actualizaciones"] = act if any(i.get("estado") in ("pendiente", "aplicando", "error") for i in act.get("items", [])) else None
        except Exception:
            d["actualizaciones"] = None
        d["salud"] = sa if isinstance(sa, dict) and time.time() - float(sa.get("ts", 0) or 0) < 180 else None
        return d

    def paginas(self, d):
        """Las paginas elegidas en [oled] pages, saltando las que ahora no tienen nada que enseñar."""
        quiere = [x.strip() for x in config.get(self.cp, "oled", "pages").split(",") if x.strip() in render.PAGINAS] or ["reloj"]
        tiene = {"ambiente": bool(d.get("sensor")), "grafica": bool(d.get("serie")) and len(d.get("serie") or []) >= 2, "wifi": bool(d.get("wifi")), "bluetooth": bool(d.get("bluetooth")),
                 "alarmas": bool(d.get("proxima")), "salud": bool((d.get("salud") or {}).get("alertas")), "actualizaciones": bool(d.get("actualizaciones"))}
        return [p for p in quiere if tiene.get(p, True)] or ["reloj"]

    def aviso_activo(self):
        ruta = config.state_file("oled-aviso.json", self.env)
        a = config.read_json(ruta)
        if not isinstance(a, dict):
            return None
        if float(a.get("hasta", 0) or 0) <= time.time():
            try:
                os.remove(ruta)
            except OSError:
                pass
            return None
        return str(a.get("texto", ""))[:120] or None

    def paso(self, transcurrido=None):
        """Una pasada: devuelve ('apagar', None) o ('imagen', Image)."""
        now = self.now()
        if fuera_de_horas(now.hour, *self.off):
            return "apagar", None
        sonando = alarmas.estado(self.env).get("sonando")
        if sonando:                                               # alarma sonando: manda sobre todo lo demas
            return "imagen", render.aviso_parpadeante(str(sonando.get("texto", "Alarma"))[:60], self.size, int(time.time()))
        aviso = self.aviso_activo()
        if aviso:
            return "imagen", render.pagina_aviso(aviso, self.size)
        d = self.datos()
        pags = self.paginas(d)
        t = (time.monotonic() - self.t0 if transcurrido is None else transcurrido)
        nombre = pags[int(t // self.rotate_s) % len(pags)]
        return "imagen", render.render(nombre, d, now, self.size, desplazamiento(now))

    def estado(self, ok, mensaje):
        try:
            config.write_json(config.state_file("oled-estado.json", self.env), {"ok": ok, "mensaje": mensaje, "ts": time.time()})
        except OSError:
            pass


def main(argv=None, abrir=None, dormir=time.sleep):
    ap = argparse.ArgumentParser()
    ap.add_argument("--png")
    ap.add_argument("--once", action="store_true")
    a = ap.parse_args(argv)
    cp = config.load()
    if not config.get_bool(cp, "oled", "enabled") and not a.png:
        print("La OLED esta desactivada en piker.conf ([oled] enabled = false).", file=sys.stderr)
        return 0
    srv = Servicio(cp)
    stop = []
    signal.signal(signal.SIGTERM, lambda *_: stop.append(1))
    srv.snapshot()
    dev, avisado = None, False
    abrir = abrir or (lambda: driver.abrir(config.get_int(cp, "oled", "bus"), config.get_int(cp, "oled", "address"), config.get(cp, "oled", "chip"),
                                            srv.size[1], config.get_bool(cp, "oled", "rotate"), config.get_int(cp, "oled", "contrast", 0, 255)))
    try:
        while not stop:
            if not a.png and dev is None:
                try:
                    dev, avisado = abrir(), False
                    srv.apagada = False
                    srv.estado(True, "conectada")
                except ImportError as e:
                    print("Falta python3-smbus (%s). Instala: sudo apt install python3-smbus" % e, file=sys.stderr, flush=True)
                    srv.estado(False, "falta python3-smbus")
                    return 3                                   # reintentar no ayudaria
                except OSError as e:
                    if not avisado:
                        print("No encuentro la OLED (%r). Reintento cada 10 s. Revisa los cables y el I2C." % e, flush=True)
                        srv.estado(False, "no responde: revisa cables e I2C")
                        avisado = True
                    dormir(10)
                    continue
            try:
                que, img = srv.paso()
                if a.png:
                    if img is not None:
                        render.preview(img, 4, a.png)
                elif que == "apagar":
                    if not srv.apagada:
                        dev.on(False)
                        srv.apagada = True
                else:
                    if srv.apagada:
                        dev.on(True)
                        srv.apagada = False
                    dev.show(img)
            except OSError as e:                              # cable suelto a mitad: reconecta en la proxima vuelta
                print("Error I2C (%r): reconecto." % e, flush=True)
                dev = None
                dormir(2)
                continue
            if a.once:
                break
            dormir(1)
    except KeyboardInterrupt:
        pass
    finally:
        if dev is not None:
            try:
                dev.on(False)
            except OSError:
                pass
    return 0


if __name__ == "__main__":
    sys.exit(main())
