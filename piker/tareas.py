"""Tareas en segundo plano del servidor: alarmas, avisos de salud, copia diaria y reconexion Bluetooth."""
import datetime
import sys
import threading
import time

from . import actualizador, alarmas, bluetooth, config, salud, sucesos, sysinfo, system

COPIA_CADA_S = 24 * 3600
AVISO_CADA_S = 1800


class Tareas:
    def __init__(self, env=None, meter=None, snapshot=None, copia=system.make_backup, bt_conectar=bluetooth.conectar):
        self.env = env
        self.meter = meter or sysinfo.CpuMeter()
        self.snapshot = snapshot or (lambda: sysinfo.snapshot(self.meter))
        self.copia, self.bt_conectar = copia, bt_conectar
        self.ultimo_aviso = {}
        self.t_salud = self.t_copia = 0
        self.bt_hecho = False
        self.arranque = time.time()
        self.stop = threading.Event()

    def _aviso_oled(self, texto, seg=8):
        config.write_json(config.state_file("oled-aviso.json", self.env), {"texto": texto, "hasta": time.time() + seg})

    def paso_alarmas(self, ahora=None):
        for texto in alarmas.tick(self.env, ahora):
            self._aviso_oled(texto, 30)
            sucesos.anadir("alarma", "Sonó: %s" % texto, self.env, ahora)

    def paso_salud(self, cp, ahora=None):
        ahora = ahora or time.time()
        alertas = salud.evaluar(self.snapshot(), cp)
        config.write_json(config.state_file("salud.json", self.env), {"nivel": salud.nivel(alertas), "alertas": alertas, "ts": ahora})
        for a in alertas:
            if a["nivel"] == "critico" and ahora - self.ultimo_aviso.get(a["id"], float("-inf")) > AVISO_CADA_S:
                self.ultimo_aviso[a["id"]] = ahora
                sucesos.anadir("salud", a["texto"], self.env, ahora)
                self._aviso_oled(a["texto"], 10)
        for k in [k for k in self.ultimo_aviso if k not in {a["id"] for a in alertas}]:
            del self.ultimo_aviso[k]                                  # el problema se arreglo: si vuelve, se avisa otra vez

    def paso_copia(self, cp, ahora=None):
        ahora = ahora or time.time()
        if not config.get_bool(cp, "backup", "auto"):
            return False
        est = config.read_json(config.state_file("tareas.json", self.env), {}) or {}
        if ahora - float(est.get("ultima_copia", 0) or 0) < COPIA_CADA_S:
            return False
        self.copia(cp, self.env)
        est["ultima_copia"] = ahora
        config.write_json(config.state_file("tareas.json", self.env), est)
        return True

    def paso_bluetooth(self, cp):
        """Una sola vez, poco despues de arrancar: reconecta el ultimo dispositivo de audio."""
        if self.bt_hecho or time.time() - self.arranque < 20 or not config.get_bool(cp, "bluetooth", "reconnect"):
            return
        self.bt_hecho = True
        mac = (config.read_json(config.state_file("bluetooth.json", self.env), {}) or {}).get("ultimo")
        if bluetooth.valida_mac(mac):
            self.bt_conectar(mac)

    def paso(self, ahora=None):
        cp = config.load()
        t = ahora or time.time()
        self.paso_alarmas(t)
        if t - self.t_salud >= 30:
            self.t_salud = t
            self.paso_salud(cp, t)
        if t - self.t_copia >= 600:
            self.t_copia = t
            self.paso_copia(cp, t)
        self.paso_bluetooth(cp)
        try:
            actualizador.programar(cp, self.env, t)
        except Exception:                                         # el actualizador nunca debe parar las alarmas
            pass

    def bucle(self):
        while not self.stop.is_set():
            try:
                self.paso()
            except Exception as e:                                    # una tarea rota no debe parar las demas
                print("PIker: error en tareas: %r" % e, file=sys.stderr, flush=True)
            self.stop.wait(3)

    def iniciar(self):
        h = threading.Thread(target=self.bucle, name="piker-tareas", daemon=True)
        h.start()
        return h
