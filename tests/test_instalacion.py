import configparser
import os
import shutil
import subprocess
import unittest

from piker import config

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


class Instalacion(unittest.TestCase):
    def test_config_de_ejemplo_es_valida_y_conocida(self):
        cp = configparser.ConfigParser(interpolation=None, strict=True)        # strict: sin secciones ni claves repetidas
        cp.read(os.path.join(RAIZ, "config", "piker.conf.example"), encoding="utf-8")
        conocidas = {k for k in config.DEFAULTS}
        for sec in cp.sections():
            for clave in cp[sec]:
                self.assertIn((sec, clave), conocidas, "%s.%s del ejemplo no existe en config.DEFAULTS" % (sec, clave))

    def test_dev_desactivado_en_el_ejemplo(self):
        cp = config.load(os.path.join(RAIZ, "config", "piker.conf.example"))
        self.assertFalse(config.get_bool(cp, "dev", "enabled"))

    def test_unidades_systemd(self):
        for u in ("piker", "piker-oled", "piker-sensor"):
            cp = configparser.ConfigParser(interpolation=None, strict=False)
            cp.optionxform = str
            cp.read(os.path.join(RAIZ, "systemd", u + ".service"), encoding="utf-8")
            self.assertIn("-m piker.", cp["Service"]["ExecStart"])
            self.assertIn("StateDirectory", cp["Service"])
            self.assertIn("PIKER_STATE=/var/lib/piker/estado.json", cp["Service"]["Environment"])

    def test_el_servicio_puede_escribir_donde_las_funciones_lo_necesitan(self):
        txt = open(os.path.join(RAIZ, "systemd", "piker.service"), encoding="utf-8").read()
        rw = [l for l in txt.splitlines() if l.startswith("ReadWritePaths=")][0]
        for ruta in ("/opt/piker", "/etc/piker", "/etc/pihole"):           # actualizar, restaurar copias, pausar Pi-hole
            self.assertIn(ruta, rw)

    def test_scripts_con_sintaxis_valida(self):
        if not shutil.which("bash"):
            self.skipTest("sin bash")
        for f in ("install.sh", "bin/piker-pantalla", "bin/piker-panel", "bin/piker-selector", "bin/piker-modo", "bin/piker-gaming-instalar", "bin/piker-voz-instalar", "bin/piker-pihole-instalar", "bin/piker-apps-instalar", "bin/piker-pipapps-instalar", "bin/piker-trabajo", "bin/piker-hablar", "bin/piker-ssd-preparar"):
            r = subprocess.run(["bash", "-n", os.path.join(RAIZ, f)], capture_output=True, text=True)
            self.assertEqual(r.returncode, 0, "%s: %s" % (f, r.stderr))
            self.assertTrue(os.access(os.path.join(RAIZ, f), os.X_OK), f + " no es ejecutable")

    def test_instalador_copia_todo_lo_necesario(self):
        txt = open(os.path.join(RAIZ, "install.sh"), encoding="utf-8").read()
        for s in ("SERVICIOS=(piker piker-oled piker-sensor)", "python3-smbus", "python3-pil", "udisks2", "python3-tk", "mpv", "flatpak", "--rapido", "piker-apps-instalar", "for d in panel selector chat musica hablar actualizaciones", "do_i2c", "grim", "espeak-ng", "PULSE_SERVER", "XDG_RUNTIME_DIR", "DBUS_SESSION_BUS_ADDRESS", "playerctl"):
            self.assertIn(s, txt)

    def test_todos_los_lanzadores_existen(self):
        for d in ("panel", "selector", "chat", "musica", "hablar", "actualizaciones", "pantalla", "voz-boton", "actualizador"):
            t = open(os.path.join(RAIZ, "config", "piker-%s.desktop" % d), encoding="utf-8").read()
            self.assertIn("Exec=", t)
            self.assertIn("[Desktop Entry]", t)

    def test_la_musica_sobrevive_a_reiniciar_piker(self):
        self.assertIn("KillMode=process", open(os.path.join(RAIZ, "systemd", "piker.service")).read())

    def test_el_actualizador_puede_reinstalar_desde_opt_piker(self):
        txt = open(os.path.join(RAIZ, "install.sh"), encoding="utf-8").read()
        self.assertIn('[ "$AQUI" != "$DESTINO" ]', txt)                 # no se copia sobre si mismo
        self.assertIn("ls-files -d", txt)                               # no quedan archivos «borrados» que rompan git pull

    def test_el_audio_del_servicio_se_instala_y_se_quita(self):
        txt = open(os.path.join(RAIZ, "install.sh"), encoding="utf-8").read()
        self.assertIn("piker.service.d/audio.conf", txt)
        self.assertIn("ProtectHome=read-only", txt)                 # con ProtectHome=true el servicio no vería /run/user (el sonido)
        self.assertIn("rm -rf /etc/systemd/system/piker.service.d", txt)

    def test_todos_los_modulos_de_rutas_se_cargan(self):
        from piker import server
        server.cargar_modulos()
        rutas = {k[1] for k in server.ROUTES}
        for r in ("/api/estado", "/api/oled/estado", "/api/sensor", "/api/sd", "/api/audio", "/api/pantalla", "/api/dev", "/api/sistema/copia", "/api/modo", "/api/captura", "/api/gaming", "/api/voz", "/api/voz/ordenar", "/api/camara", "/api/pihole", "/api/musica", "/api/perfiles", "/api/kiosko", "/api/sistema/novedades", "/api/sistema/copia/restaurar"):
            self.assertIn(r, rutas)


if __name__ == "__main__":
    unittest.main()
