"""Asistente de Pi-hole: IP fija, servicio y bloqueo."""
import unittest

from piker import pihole
from tests import test_api


class R:
    def __init__(self, rc=0, out=""):
        self.returncode, self.stdout, self.stderr = rc, out, ""


def sistema(metodo="auto", ip="192.168.1.37 ", activo="active", dns="Server:\t127.0.0.1\nName:\tdoubleclick.net\nAddress: 0.0.0.0\n"):
    def run(cmd, **kw):
        if cmd[0] == "hostname":
            return R(0, ip)
        if cmd[0] == "nmcli" and "NAME" in cmd:
            return R(0, "MiWiFi\n")
        if cmd[0] == "nmcli":
            return R(0, metodo + "\n")
        if cmd[0] == "systemctl":
            return R(0 if activo == "active" else 3, activo + "\n")
        if cmd[0] in ("nslookup", "dig"):
            return R(0, dns)
        return R(1)
    return run


TODO = lambda n: "/usr/bin/" + n


def por_id(pasos):
    return {p["id"]: p for p in pasos}


class Asistente(unittest.TestCase):
    def test_todo_bien(self):
        p = por_id(pihole.comprobar(sistema("manual"), TODO))
        self.assertEqual([p[k]["estado"] for k in ("instalado", "ip", "servicio", "bloqueo")], ["ok"] * 4)
        self.assertEqual(p["router"]["estado"], "info")
        self.assertIn("192.168.1.37", p["router"]["ayuda"])

    def test_ip_del_router_avisa(self):
        p = por_id(pihole.comprobar(sistema("auto"), TODO))
        self.assertEqual(p["ip"]["estado"], "aviso")
        self.assertIn("reserva", p["ip"]["ayuda"])

    def test_servicio_parado(self):
        p = por_id(pihole.comprobar(sistema("manual", activo="inactive"), TODO))
        self.assertEqual(p["servicio"]["estado"], "error")
        self.assertIn("restart pihole-FTL", p["servicio"]["ayuda"])

    def test_no_bloquea(self):
        p = por_id(pihole.comprobar(sistema("manual", dns="Address: 142.250.1.1\n"), TODO))
        self.assertEqual(p["bloqueo"]["estado"], "error")

    def test_sin_pihole_ni_red(self):
        p = por_id(pihole.comprobar(sistema(ip=""), lambda n: None if n == "pihole" else "/usr/bin/" + n))
        self.assertEqual(p["instalado"]["estado"], "error")
        self.assertEqual(p["ip"]["estado"], "error")
        self.assertNotIn("servicio", p)

    def test_sin_nslookup(self):
        p = por_id(pihole.comprobar(sistema("manual"), lambda n: None if n in ("nslookup", "dig") else "/usr/bin/" + n))
        self.assertEqual(p["bloqueo"]["estado"], "info")

    def test_comandos_que_fallan_no_rompen(self):
        def run(cmd, **kw):
            raise OSError("x")
        self.assertTrue(pihole.comprobar(run, TODO))


class Api(test_api.Api):
    def test_ruta(self):
        c, d = self.pedir("/api/pihole/comprobar")
        self.assertEqual(c, 200)
        self.assertEqual(d["pasos"][0]["id"], "instalado")


if __name__ == "__main__":
    unittest.main()
