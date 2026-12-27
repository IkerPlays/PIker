import datetime
import os
import tempfile
import time
import unittest

from piker import alarmas, bluetooth, config, salud, tareas, wifi
from tests import test_api


class R:
    def __init__(self, rc=0, out="", err=""):
        self.returncode, self.stdout, self.stderr = rc, out, err


WIFI = "*:MiCasa:78:WPA2\n :MiCasa:40:WPA2\n :Vecino\\:5G:55:WPA2\n :Abierta:30:\n"


class Wifi(unittest.TestCase):
    def run_(self, cmd, **k):
        if "connection" in cmd:
            return R(0, "MiCasa:802-11-wireless\nEthernet:802-3-ethernet\n")
        return R(0, WIFI)

    def test_campos_con_escapes(self):
        self.assertEqual(wifi.campos("a\\:b:c:\\\\d"), ["a:b", "c", "\\d"])

    def test_lista_ordenada_y_sin_duplicados(self):
        r, _ = wifi.redes(self.run_)
        self.assertEqual([x["ssid"] for x in r], ["MiCasa", "Vecino:5G", "Abierta"])
        self.assertTrue(r[0]["conectada"] and r[0]["guardada"] and r[0]["segura"])
        self.assertFalse(r[2]["segura"])

    def test_sin_nmcli(self):
        def run(*a, **k):
            raise FileNotFoundError
        r, err = wifi.redes(run)
        self.assertIsNone(r)
        self.assertIn("nmcli", err)

    def test_actual(self):
        self.assertEqual(wifi.actual(self.run_), {"ssid": "MiCasa", "senal": 78})

    def test_conectar_manda_la_clave_por_stdin(self):
        vistos = []

        def run(cmd, **k):
            vistos.append((cmd, k.get("input")))
            return R(0)
        ok, _ = wifi.conectar("MiCasa", "secreta123", run)
        self.assertTrue(ok)
        self.assertNotIn("secreta123", " ".join(vistos[0][0]))
        self.assertEqual(vistos[0][1], "secreta123\n")

    def test_validaciones(self):
        llamado = []
        run = lambda *a, **k: llamado.append(1) or R(0)
        for ssid in ("", "-h", "x" * 40, "a\nb", None, 5):
            self.assertFalse(wifi.conectar(ssid, "secreta123", run)[0], ssid)
        for clave in ("corta", "x" * 70, "ab\x00cdefgh"):
            self.assertFalse(wifi.conectar("Red", clave, run)[0], clave)
        self.assertEqual(llamado, [])

    def test_clave_incorrecta(self):
        ok, msg = wifi.conectar("Red", "secreta123", lambda *a, **k: R(4, "", "Error: Connection activation failed: Secrets were required, but not provided."))
        self.assertEqual((ok, msg), (False, "Contraseña incorrecta"))

    def test_olvidar_solo_guardadas(self):
        vistos = []

        def run(cmd, **k):
            vistos.append(cmd)
            return R(0, "MiCasa:802-11-wireless\nEthernet:802-3-ethernet\n")
        self.assertFalse(wifi.olvidar("Ethernet", run)[0])           # una conexion que no es Wi-Fi no se toca
        self.assertFalse(wifi.olvidar("--help", run)[0])
        self.assertTrue(wifi.olvidar("MiCasa", run)[0])
        self.assertIn(["nmcli", "connection", "delete", "id", "MiCasa"], vistos)


class Bt(unittest.TestCase):
    def run_(self, cmd, **k):
        if cmd[1] == "devices":
            return R(0, "Device AA:BB:CC:DD:EE:01 Auriculares\nDevice AA:BB:CC:DD:EE:02 Altavoz\nlinea rara\n")
        if cmd[1] == "info":
            return R(0, "Name: x\n\tPaired: yes\n\tConnected: %s\n\tIcon: audio-headset\n" % ("yes" if cmd[2].endswith("01") else "no"))
        return R(0, "ok")

    def test_listar(self):
        r, _ = bluetooth.listar(self.run_)
        self.assertEqual([(d["nombre"], d["conectado"]) for d in r], [("Auriculares", True), ("Altavoz", False)])
        self.assertEqual(r[0]["tipo"], "audio-headset")

    def test_mac_valida(self):
        for m in ("AA:BB:CC:DD:EE:01",):
            self.assertTrue(bluetooth.valida_mac(m))
        for m in ("", "aa:bb:cc:dd:ee:01", "AA:BB:CC:DD:EE", "AA:BB:CC:DD:EE:01; reboot", None, "--help"):
            self.assertFalse(bluetooth.valida_mac(m), m)

    def test_acciones_rechazan_mac_mala(self):
        llamado = []
        run = lambda *a, **k: llamado.append(1) or R(0)
        for f in (bluetooth.conectar, bluetooth.desconectar, bluetooth.olvidar, bluetooth.emparejar):
            self.assertFalse(f("-x", run)[0])
        self.assertEqual(llamado, [])

    def test_emparejar_confia_y_conecta(self):
        vistos = []
        run = lambda cmd, **k: vistos.append(cmd[1]) or R(0, "Pairing successful")
        self.assertTrue(bluetooth.emparejar("AA:BB:CC:DD:EE:01", run)[0])
        self.assertEqual(vistos, ["pair", "trust", "connect"])

    def test_fallo_de_bluetoothctl(self):
        ok, msg = bluetooth.conectar("AA:BB:CC:DD:EE:01", lambda *a, **k: R(0, "Failed to connect: org.bluez.Error.Failed"))
        self.assertFalse(ok)
        self.assertIn("Failed", msg)

    def test_sin_bluez(self):
        def run(*a, **k):
            raise FileNotFoundError
        r, err = bluetooth.listar(run)
        self.assertIsNone(r)
        self.assertIn("bluez", err)


class Salud(unittest.TestCase):
    cp = config.load("/no/existe")

    def test_todo_bien(self):
        self.assertEqual(salud.evaluar({"temp_c": 50, "mem": {"pct": 30}, "disk": {"pct": 20}, "throttled": {"now": []}}, self.cp), [])

    def test_avisos(self):
        a = salud.evaluar({"temp_c": 82, "mem": {"pct": 95}, "disk": {"pct": 98}, "throttled": {"now": ["undervolt"]}}, self.cp)
        self.assertEqual({x["id"] for x in a}, {"calor", "fuente", "disco", "memoria"})
        self.assertEqual(salud.nivel(a), "critico")
        self.assertEqual(salud.nivel(salud.evaluar({"temp_c": 72}, self.cp)), "aviso")
        self.assertEqual(salud.nivel([]), "ok")

    def test_sin_datos_no_falla(self):
        self.assertEqual(salud.evaluar({}, self.cp), [])

    def test_desactivado(self):
        d = tempfile.mkdtemp(prefix="piker-test-")
        p = os.path.join(d, "c")
        open(p, "w").write("[health]\nenabled = false\n")
        self.assertEqual(salud.evaluar({"temp_c": 99}, config.load(p)), [])


class Base(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.mkdtemp(prefix="piker-test-")
        self.addCleanup(__import__("shutil").rmtree, self.d, True)
        self.env = {"PIKER_STATE_DIR": self.d}


class Alarmas(Base):
    def test_valida_entradas(self):
        for hora in ("7:30", "24:00", "07:60", "", None, 730):
            with self.assertRaises(ValueError):
                alarmas.anadir_alarma(hora, [0], "", self.env)
        for dias in ("lunes", [7], [-1], [True], None):
            with self.assertRaises(ValueError):
                alarmas.anadir_alarma("07:30", dias, "", self.env)
        for seg in (0, -5, 99999, "10", None, float("nan"), True):
            with self.assertRaises(ValueError):
                alarmas.anadir_temporizador(seg, "", self.env)

    def test_suena_una_sola_vez_por_dia(self):
        a = alarmas.anadir_alarma("07:30", [0, 1, 2, 3, 4], "Clase", self.env)
        lunes = datetime.datetime(2026, 12, 28, 7, 30, 5)
        self.assertEqual(alarmas.tick(self.env, lunes.timestamp(), lunes), ["Clase"])
        self.assertEqual(alarmas.estado(self.env)["sonando"]["texto"], "Clase")
        self.assertEqual(alarmas.tick(self.env, lunes.timestamp() + 10, lunes + datetime.timedelta(seconds=10)), [])
        alarmas.parar(self.env)
        self.assertIsNone(alarmas.estado(self.env)["sonando"])
        martes = lunes + datetime.timedelta(days=1)
        self.assertEqual(alarmas.tick(self.env, martes.timestamp(), martes), ["Clase"])

    def test_no_suena_en_dia_o_hora_distinta_ni_desactivada(self):
        a = alarmas.anadir_alarma("07:30", [0], "", self.env)
        sabado = datetime.datetime(2026, 12, 26, 7, 30)
        self.assertEqual(alarmas.tick(self.env, sabado.timestamp(), sabado), [])
        lunes_tarde = datetime.datetime(2026, 12, 28, 7, 31)
        self.assertEqual(alarmas.tick(self.env, lunes_tarde.timestamp(), lunes_tarde), [])
        alarmas.cambiar_alarma(a["id"], False, self.env)
        lunes = datetime.datetime(2026, 12, 28, 7, 30)
        self.assertEqual(alarmas.tick(self.env, lunes.timestamp(), lunes), [])

    def test_temporizador(self):
        t = alarmas.anadir_temporizador(60, "Pasta", self.env, ahora=1000)
        self.assertEqual(alarmas.tick(self.env, 1030), [])
        self.assertEqual(alarmas.tick(self.env, 1061), ["Pasta"])
        self.assertEqual(alarmas.estado(self.env)["temporizadores"], [])
        self.assertEqual(alarmas.estado(self.env)["sonando"]["tipo"], "temporizador")

    def test_posponer(self):
        alarmas.anadir_temporizador(1, "Te", self.env, ahora=1000)
        alarmas.tick(self.env, 1002)
        t = alarmas.posponer(5, self.env, ahora=1002)
        self.assertEqual(t["fin"], 1002 + 300)
        self.assertIsNone(alarmas.estado(self.env)["sonando"])
        self.assertIsNone(alarmas.posponer(5, self.env))

    def test_se_calla_sola(self):
        alarmas.anadir_temporizador(1, "x", self.env, ahora=1000)
        alarmas.tick(self.env, 1002)
        alarmas.tick(self.env, 1002 + 700)
        self.assertIsNone(alarmas.estado(self.env)["sonando"])

    def test_limite(self):
        for _ in range(alarmas.MAX_ELEMENTOS):
            alarmas.anadir_temporizador(10, "", self.env)
        with self.assertRaises(ValueError):
            alarmas.anadir_temporizador(10, "", self.env)

    def test_siguiente(self):
        dt = datetime.datetime(2026, 12, 28, 7, 0, 0)
        self.assertIsNone(alarmas.siguiente(self.env, dt.timestamp(), dt))
        alarmas.anadir_alarma("07:30", [0], "Clase", self.env)
        self.assertEqual(alarmas.siguiente(self.env, dt.timestamp(), dt), {"texto": "Clase", "faltan_s": 1800})
        alarmas.anadir_temporizador(60, "Pasta", self.env, ahora=dt.timestamp())
        self.assertEqual(alarmas.siguiente(self.env, dt.timestamp(), dt)["texto"], "Pasta")

    def test_archivo_roto(self):
        open(alarmas._ruta(self.env), "w").write("{no json")
        self.assertEqual(alarmas.estado(self.env)["alarmas"], [])
        open(alarmas._ruta(self.env), "w").write('{"alarmas": "x", "temporizadores": [1, {"id": "a"}], "sonando": 5}')
        e = alarmas.estado(self.env)
        self.assertEqual((e["alarmas"], e["sonando"]), ([], None))
        self.assertEqual(e["temporizadores"], [{"id": "a"}])

    def test_etiqueta_se_limpia(self):
        a = alarmas.anadir_alarma("07:30", [0], "Hola\x00\n" + "x" * 100, self.env)
        self.assertNotIn("\x00", a["etiqueta"])
        self.assertLessEqual(len(a["etiqueta"]), 40)


class TareasTest(Base):
    def setUp(self):
        super().setUp()
        self.old = {k: os.environ.get(k) for k in ("PIKER_CONFIG",)}
        os.environ["PIKER_CONFIG"] = os.path.join(self.d, "piker.conf")
        self.addCleanup(lambda: os.environ.pop("PIKER_CONFIG", None) if self.old["PIKER_CONFIG"] is None else os.environ.__setitem__("PIKER_CONFIG", self.old["PIKER_CONFIG"]))
        self.cp = config.load(os.environ["PIKER_CONFIG"])

    def hacer(self, snap=None, copias=None, bt=None):
        return tareas.Tareas(self.env, snapshot=lambda: snap or {}, copia=lambda cp, env: (copias if copias is not None else []).append(1), bt_conectar=lambda m: (bt if bt is not None else []).append(m))

    def test_alarma_llega_a_la_oled(self):
        t = self.hacer()
        alarmas.anadir_temporizador(1, "Pasta", self.env, ahora=1000)
        t.paso_alarmas(1005)
        self.assertEqual(config.read_json(config.state_file("oled-aviso.json", self.env))["texto"], "Pasta")

    def test_aviso_critico_sin_repetir_y_se_rearma(self):
        t = self.hacer({"temp_c": 90})
        t.paso_salud(self.cp, 1000)
        self.assertIn("alta", config.read_json(config.state_file("oled-aviso.json", self.env))["texto"])
        os.remove(config.state_file("oled-aviso.json", self.env))
        t.paso_salud(self.cp, 1100)                                       # 100 s despues: no repite
        self.assertFalse(os.path.exists(config.state_file("oled-aviso.json", self.env)))
        t.snapshot = lambda: {"temp_c": 40}
        t.paso_salud(self.cp, 1200)                                       # se arreglo
        t.snapshot = lambda: {"temp_c": 90}
        t.paso_salud(self.cp, 1300)                                       # vuelve: avisa otra vez
        self.assertTrue(os.path.exists(config.state_file("oled-aviso.json", self.env)))
        self.assertEqual(config.read_json(config.state_file("salud.json", self.env))["nivel"], "critico")

    def test_copia_diaria(self):
        copias = []
        t = self.hacer(copias=copias)
        self.assertTrue(t.paso_copia(self.cp, 1e6))
        self.assertFalse(t.paso_copia(self.cp, 1e6 + 3600))
        self.assertTrue(t.paso_copia(self.cp, 1e6 + 90000))
        self.assertEqual(len(copias), 2)

    def test_copia_desactivada(self):
        open(os.environ["PIKER_CONFIG"], "w").write("[backup]\nauto = false\n")
        copias = []
        self.assertFalse(self.hacer(copias=copias).paso_copia(config.load(os.environ["PIKER_CONFIG"]), 1e6))
        self.assertEqual(copias, [])

    def test_bluetooth_reconecta_una_vez_y_solo_mac_valida(self):
        bt = []
        t = self.hacer(bt=bt)
        t.arranque = time.time() - 60
        config.write_json(config.state_file("bluetooth.json", self.env), {"ultimo": "AA:BB:CC:DD:EE:01"})
        t.paso_bluetooth(self.cp)
        t.paso_bluetooth(self.cp)
        self.assertEqual(bt, ["AA:BB:CC:DD:EE:01"])
        t2 = self.hacer(bt=bt)
        t2.arranque = time.time() - 60
        config.write_json(config.state_file("bluetooth.json", self.env), {"ultimo": "--help"})
        t2.paso_bluetooth(self.cp)
        self.assertEqual(len(bt), 1)

    def test_bluetooth_espera_a_que_arranque(self):
        bt = []
        t = self.hacer(bt=bt)
        config.write_json(config.state_file("bluetooth.json", self.env), {"ultimo": "AA:BB:CC:DD:EE:01"})
        t.paso_bluetooth(self.cp)
        self.assertEqual(bt, [])


class Rutas(test_api.Api):
    def test_alarmas_ciclo(self):
        c, a = self.post("/api/alarmas/nueva", {"hora": "07:30", "dias": [0, 1], "etiqueta": "Clase"})
        self.assertEqual(c, 200)
        self.assertEqual(self.post("/api/alarmas/nueva", {"hora": "25:00"})[0], 400)
        self.assertEqual(self.post("/api/alarmas/activar", {"id": a["id"], "activa": False})[0], 200)
        self.assertEqual(self.pedir("/api/alarmas")[1]["alarmas"][0]["activa"], False)
        self.assertEqual(self.post("/api/alarmas/borrar", {"id": "nada"})[0], 404)
        self.assertEqual(self.post("/api/alarmas/borrar", {"id": a["id"]})[0], 200)

    def test_temporizador_y_parar(self):
        c, t = self.post("/api/temporizador/nuevo", {"segundos": 30, "etiqueta": "Te"})
        self.assertEqual(c, 200)
        self.assertEqual(self.post("/api/temporizador/nuevo", {"segundos": 0})[0], 400)
        self.assertEqual(len(self.pedir("/api/alarmas")[1]["temporizadores"]), 1)
        self.assertEqual(self.post("/api/temporizador/cancelar", {"id": t["id"]})[0], 200)
        self.assertEqual(self.post("/api/alarmas/parar", {})[1]["estaba_sonando"], False)

    def test_salud_y_wifi_bt_validan(self):
        self.assertIn(self.pedir("/api/salud")[1]["nivel"], ("ok", "aviso", "critico"))
        self.assertEqual(self.post("/api/wifi/conectar", {"ssid": "-x", "clave": "12345678"})[0], 400)
        self.assertEqual(self.post("/api/wifi/olvidar", {"ssid": "x"})[0], 400)
        for r in ("emparejar", "conectar", "desconectar", "olvidar"):
            self.assertEqual(self.post("/api/bluetooth/" + r, {"mac": "--help"})[0], 400, r)


if __name__ == "__main__":
    unittest.main()


class WifiAvanzado(unittest.TestCase):
    def setUp(self):
        self.vistos = []

    def run_(self, cmd, **k):
        self.vistos.append(cmd)
        if cmd[:3] == ["nmcli", "-t", "-f"] and "NAME,TYPE" in cmd:
            return R(0, "MiCasa:802-11-wireless\nEthernet:802-3-ethernet\n")
        if "DEVICE,TYPE" in cmd:
            return R(0, "eth0:ethernet\nwlan0:wifi\nlo:loopback\n")
        if "show" in cmd and "wlan0" in cmd:
            return R(0, "GENERAL.HWADDR:DC\\:A6\\:32\\:00\\:11\\:22\nGENERAL.CONNECTION:MiCasa\nIP4.ADDRESS[1]:192.168.1.40/24\nIP4.GATEWAY:192.168.1.1\nIP4.DNS[1]:1.1.1.1\nIP4.DNS[2]:8.8.8.8\n")
        if cmd[:3] == ["nmcli", "radio", "wifi"] and len(cmd) == 3:
            return R(0, "enabled\n")
        if cmd[0] == "iw":
            return R(0, "global\ncountry ES: DFS-ETSI\n")
        return R(0)

    def test_detalles(self):
        d = wifi.detalles(self.run_)
        self.assertEqual((d["dispositivo"], d["mac"], d["ip"], d["puerta"], d["dns"]), ("wlan0", "DC:A6:32:00:11:22", "192.168.1.40/24", "192.168.1.1", ["1.1.1.1", "8.8.8.8"]))
        self.assertTrue(wifi.radio(self.run_))
        self.assertEqual(wifi.pais(self.run_), "ES")

    def test_ip_manual_valida(self):
        ok, _ = wifi.configurar_ip("MiCasa", "manual", "192.168.1.50", 24, "192.168.1.1", ["1.1.1.1"], self.run_)
        self.assertTrue(ok)
        mod = [c for c in self.vistos if "modify" in c][0]
        self.assertIn("192.168.1.50/24", mod)
        self.assertIn("manual", mod)
        self.assertTrue(any(c[:4] == ["nmcli", "connection", "up", "id"] for c in self.vistos))

    def test_ip_rechaza_lo_raro(self):
        base = ("MiCasa", "manual")
        casos = [("999.1.1.1", 24, "192.168.1.1", []), ("192.168.1.50", 24, "10.0.0.1", []), ("192.168.1.50", 33, "192.168.1.1", []),
                 ("192.168.1.50", True, "192.168.1.1", []), ("192.168.1.50", 24, "192.168.1.1", ["no-ip"]), ("192.168.1.50", 24, "192.168.1.1", ["1.1.1.1"] * 4),
                 ("192.168.1.50; reboot", 24, "192.168.1.1", []), (None, 24, "192.168.1.1", [])]
        for ip, pre, gw, dns in casos:
            self.vistos.clear()
            self.assertFalse(wifi.configurar_ip(*base, ip, pre, gw, dns, self.run_)[0], (ip, pre, gw, dns))
            self.assertFalse([c for c in self.vistos if "modify" in c])
        self.assertFalse(wifi.configurar_ip("Ethernet", "auto", run=self.run_)[0])        # solo redes Wi-Fi guardadas
        self.assertFalse(wifi.configurar_ip("MiCasa", "raro", run=self.run_)[0])

    def test_ip_auto(self):
        self.assertTrue(wifi.configurar_ip("MiCasa", "auto", run=self.run_)[0])
        self.assertIn("auto", [c for c in self.vistos if "modify" in c][0])

    def test_autoconectar_oculta_pais_radio(self):
        self.assertTrue(wifi.autoconectar("MiCasa", False, self.run_)[0])
        self.assertIn("no", [c for c in self.vistos if "connection.autoconnect" in c][0])
        self.assertFalse(wifi.autoconectar("Otra", True, self.run_)[0])
        self.assertTrue(wifi.conectar_oculta("Secreta", "12345678", self.run_)[0])
        self.assertIn("hidden", self.vistos[-1])
        for malo in ("es", "ESP", "E1", "", None, "ES; reboot"):
            self.assertFalse(wifi.poner_pais(malo, self.run_)[0], malo)
        self.assertTrue(wifi.poner_pais("ES", self.run_)[0])
        self.assertEqual(self.vistos[-1], ["raspi-config", "nonint", "do_wifi_country", "ES"])
        self.assertTrue(wifi.poner_radio(False, self.run_)[0])
        self.assertEqual(self.vistos[-1], ["nmcli", "radio", "wifi", "off"])


class BtAvanzado(unittest.TestCase):
    def test_adaptador(self):
        run = lambda cmd, **k: R(0, "Controller AA:BB\n\tAlias: PIker\n\tPowered: yes\n\tDiscoverable: no\n\tPairable: yes\n")
        self.assertEqual(bluetooth.adaptador(run), {"nombre": "PIker", "encendido": True, "visible": False, "emparejable": True})
        self.assertIsNone(bluetooth.adaptador(lambda *a, **k: R(1)))

    def test_poner_adaptador(self):
        vistos = []
        run = lambda cmd, **k: vistos.append(cmd) or R(0)
        self.assertTrue(bluetooth.poner_adaptador("visible", True, run)[0])
        self.assertEqual(vistos[-1], ["bluetoothctl", "discoverable", "on"])
        for c, v in (("otra", True), ("visible", "si"), (None, True), ("encendido", 1)):
            self.assertFalse(bluetooth.poner_adaptador(c, v, run)[0], (c, v))

    def test_nombre(self):
        run = lambda cmd, **k: R(0)
        self.assertTrue(bluetooth.poner_nombre("PIker de Iker", run)[0])
        for n in ("", "x" * 33, "-h", "a\nb", None):
            self.assertFalse(bluetooth.poner_nombre(n, run)[0], n)

    def test_pin(self):
        vistos = []

        def run(cmd, **k):
            vistos.append(k.get("input"))
            return R(0, "Pairing successful\n")
        self.assertTrue(bluetooth.emparejar_con_pin("AA:BB:CC:DD:EE:01", "1234", run)[0])
        self.assertIn("\n1234\n", vistos[0])
        for pin in ("12", "1234567", "12a4", "", None, "1234\nquit"):
            self.assertFalse(bluetooth.emparejar_con_pin("AA:BB:CC:DD:EE:01", pin, run)[0], pin)
        self.assertFalse(bluetooth.emparejar_con_pin("--x", "1234", run)[0])
        self.assertFalse(bluetooth.emparejar_con_pin("AA:BB:CC:DD:EE:01", "1234", lambda *a, **k: R(0, "Failed to pair"))[0])

    def test_confianza(self):
        vistos = []
        run = lambda cmd, **k: vistos.append(cmd[1]) or R(0)
        bluetooth.confianza("AA:BB:CC:DD:EE:01", False, run)
        self.assertEqual(vistos, ["untrust"])


class RutasAvanzadas(test_api.Api):
    def test_validan_antes_de_ejecutar(self):
        for ruta, cuerpo in (("/api/wifi/radio", {"activo": "si"}), ("/api/wifi/ip", {"ssid": "x", "modo": "manual"}), ("/api/wifi/autoconectar", {"ssid": "x", "valor": 1}),
                             ("/api/wifi/oculta", {"ssid": "-x"}), ("/api/wifi/pais", {"pais": "espana"}), ("/api/bluetooth/adaptador", {"clave": "x", "valor": True}),
                             ("/api/bluetooth/nombre", {"nombre": ""}), ("/api/bluetooth/confianza", {"mac": "--x", "valor": True}), ("/api/bluetooth/emparejar-pin", {"mac": "--x", "pin": "1234"})):
            self.assertEqual(self.post(ruta, cuerpo)[0], 400, ruta)
