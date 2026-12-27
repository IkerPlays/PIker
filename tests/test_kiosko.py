"""Perfiles, widgets del Modo Kiosko, Pi-hole y musica."""
import json
import os
import subprocess
import tempfile
import unittest
import urllib.error

from piker import config, musica, perfiles, pihole
from tests import test_api


class Perfiles(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.mkdtemp(prefix="piker-test-")
        os.environ["PIKER_STATE_DIR"] = self.d
        os.environ["PIKER_CONFIG"] = os.path.join(self.d, "c.conf")
        open(os.environ["PIKER_CONFIG"], "w").write("")
        self.cp = config.load()
        self.addCleanup(os.environ.pop, "PIKER_STATE_DIR", None)
        self.addCleanup(os.environ.pop, "PIKER_CONFIG", None)

    def test_hay_un_perfil_por_defecto(self):
        p = perfiles.activo(self.cp)
        self.assertEqual((p["id"], p["nombre"]), ("principal", "Principal"))
        self.assertIn("reloj", p["widgets"])
        self.assertEqual(p["color"], perfiles.ACENTOS["azul"])

    def test_crear_activar_actualizar_borrar(self):
        pid = perfiles.crear(self.cp, "María José", "rosa", ["reloj", "musica"])
        self.assertEqual(pid, "maria-jose")
        self.assertEqual(perfiles.crear(self.cp, "María José", "azul", []), "maria-jose-2")        # nombre repetido: id distinto
        perfiles.activar(self.cp, pid)
        self.assertEqual(perfiles.activo(self.cp)["widgets"], ["reloj", "musica"])
        perfiles.actualizar(self.cp, pid, "Majo", "verde", ["pihole", "pihole", "reloj"])
        a = perfiles.activo(self.cp)
        self.assertEqual((a["nombre"], a["acento"], a["widgets"]), ("Majo", "verde", ["pihole", "reloj"]))   # sin repetidos
        perfiles.borrar(self.cp, pid)
        self.assertNotEqual(perfiles.activo(self.cp)["id"], pid)                                    # el activo borrado se sustituye

    def test_validaciones(self):
        for args in (("", "azul", []), ("X", "fucsia", []), ("X", "azul", ["hackear"]), ("X", "azul", "reloj"), (None, "azul", [])):
            with self.assertRaises(ValueError, msg=str(args)):
                perfiles.crear(self.cp, *args)
        with self.assertRaises(ValueError):
            perfiles.borrar(self.cp, "principal")                                                   # tiene que quedar uno
        with self.assertRaises(KeyError):
            perfiles.activar(self.cp, "nadie")

    def test_maximo(self):
        for i in range(7):
            perfiles.crear(self.cp, "P%d" % i, "azul", [])
        with self.assertRaises(ValueError):
            perfiles.crear(self.cp, "Uno más", "azul", [])

    def test_fichero_roto_o_malicioso(self):
        ruta = config.state_file("perfiles.json")
        for contenido in ("no es json", "[]", '{"perfiles": 5}', '{"perfiles": {"../x": {"nombre": "a"}}}',
                          json.dumps({"activo": "x", "perfiles": {"a": {"nombre": "<b>", "acento": "negro", "widgets": ["zzz", "reloj"]}}})):
            open(ruta, "w").write(contenido)
            p = perfiles.activo(self.cp)
            self.assertIn(p["acento"], perfiles.ACENTOS)
            self.assertTrue(all(w in perfiles.WIDGETS for w in p["widgets"]))


class Pihole(unittest.TestCase):
    class R:
        def __init__(s, d): s.d = d
        def read(s, n=-1): return s.d
        def __enter__(s): return s
        def __exit__(s, *a): return False

    def test_solo_local(self):
        self.assertTrue(pihole.url_valida("http://127.0.0.1"))
        self.assertTrue(pihole.url_valida("http://localhost:8081"))
        for u in ("http://192.168.1.2", "https://127.0.0.1", "http://evil.com", ""):
            self.assertFalse(pihole.url_valida(u), u)
        self.assertIsNone(pihole.estadisticas("http://evil.com", abrir=lambda *a, **k: self.fail("no debia conectar")))

    def test_v5(self):
        d = json.dumps({"dns_queries_today": "1,234", "ads_blocked_today": 300, "ads_percentage_today": 24.3, "domains_being_blocked": 90000, "status": "enabled"}).encode()
        e = pihole.estadisticas("http://127.0.0.1", abrir=lambda req, timeout: self.R(d))
        self.assertEqual((e["consultas"], e["bloqueadas"], e["activo"]), (1234.0, 300, True))

    def test_v6_con_contrasena(self):
        def abrir(req, timeout):
            if req.full_url.endswith("summaryRaw"):
                raise urllib.error.URLError("no")
            if req.full_url.endswith("/api/auth"):
                self.assertEqual(json.loads(req.data)["password"], "clave")
                return self.R(b'{"session": {"sid": "abc"}}')
            self.assertEqual(req.get_header("Sid"), "abc")
            return self.R(b'{"queries": {"total": 50, "blocked": 5, "percent_blocked": 10.0}, "gravity": {"domains_being_blocked": 7}}')
        e = pihole.estadisticas("http://127.0.0.1", "clave", abrir)
        self.assertEqual((e["consultas"], e["bloqueadas"], e["dominios"]), (50, 5, 7))
        self.assertIsNone(pihole.estadisticas("http://127.0.0.1", "", abrir))                       # sin clave no insiste

    def test_poner(self):
        vistos = []
        run = lambda c, **k: (vistos.append(c), subprocess.CompletedProcess(c, 0, "", ""))[1]
        which = lambda n: "/usr/bin/pihole"
        self.assertTrue(pihole.poner(False, 5, run, which)[0])
        self.assertEqual(vistos[-1], ["/usr/bin/pihole", "disable", "5m"])
        pihole.poner(True, 0, run, which)
        self.assertEqual(vistos[-1], ["/usr/bin/pihole", "enable"])
        pihole.poner(False, 99999, run, which)
        self.assertEqual(vistos[-1][-1], "1440m")
        self.assertFalse(pihole.poner(True, 0, run, lambda n: None)[0])


class Musica(unittest.TestCase):
    def test_estado(self):
        self.assertFalse(musica.estado(which=lambda n: None)["disponible"])
        run = lambda c, **k: subprocess.CompletedProcess(c, 0, "Playing\tCanción\tGrupo\tspotify\n", "")
        e = musica.estado(run, lambda n: "/x")
        self.assertEqual((e["reproduciendo"], e["titulo"], e["artista"], e["reproductor"]), (True, "Canción", "Grupo", "spotify"))
        vacio = lambda c, **k: subprocess.CompletedProcess(c, 1, "", "No players found")
        self.assertFalse(musica.estado(vacio, lambda n: "/x")["hay_reproductor"])

    def test_acciones_solo_las_conocidas(self):
        self.assertFalse(musica.accion("; rm -rf /", which=lambda n: "/x")[0])
        vistos = []
        run = lambda c, **k: (vistos.append(c), subprocess.CompletedProcess(c, 0, "", ""))[1]
        self.assertTrue(musica.accion("siguiente", run, lambda n: "/x")[0])
        self.assertEqual(vistos[0], ["/x", "next"])
        self.assertIn("playerctl", musica.accion("alternar", which=lambda n: None)[1])


class Api(test_api.Api):
    def test_perfiles(self):
        c, d = self.pedir("/api/perfiles")
        self.assertEqual((c, d["activo"]), (200, "principal"))
        c, r = self.post("/api/perfiles/crear", {"nombre": "Ana", "acento": "verde", "widgets": ["reloj"]})
        self.assertEqual((c, r["id"]), (200, "ana"))
        self.assertEqual(self.post("/api/perfiles/activar", {"id": "ana"})[0], 200)
        self.assertEqual(self.pedir("/api/perfiles")[1]["activo"], "ana")
        self.assertEqual(self.post("/api/perfiles/crear", {"nombre": "", "acento": "verde"})[0], 400)
        self.assertEqual(self.post("/api/perfiles/activar", {"id": "nadie"})[0], 404)
        self.assertEqual(self.post("/api/perfiles/borrar", {"id": 5})[0], 400)
        self.assertEqual(self.post("/api/perfiles/borrar", {"id": "ana"})[0], 200)

    def test_kiosko_solo_calcula_lo_que_el_perfil_muestra(self):
        self.post("/api/perfiles/crear", {"nombre": "Solo reloj", "acento": "azul", "widgets": ["reloj"]})
        self.post("/api/perfiles/activar", {"id": "solo-reloj"})
        c, d = self.pedir("/api/kiosko")
        self.assertEqual((c, d["widgets"], d["datos"]), (200, ["reloj"], {}))
        self.post("/api/perfiles/actualizar", {"id": "solo-reloj", "nombre": "Solo reloj", "acento": "azul", "widgets": ["sistema", "musica", "pihole", "alarmas", "ambiente"]})
        d = self.pedir("/api/kiosko")[1]["datos"]
        for k in ("sistema", "musica", "pihole", "alarmas", "ambiente"):
            self.assertIn(k, d)

    def test_pihole_y_musica(self):
        self.assertIn("instalado", self.pedir("/api/pihole")[1])
        self.assertEqual(self.post("/api/pihole/bloqueo", {"activo": "si"})[0], 400)
        self.assertEqual(self.post("/api/pihole/bloqueo", {"activo": False, "minutos": -1})[0], 400)
        self.assertIn("disponible", self.pedir("/api/musica")[1])
        self.assertEqual(self.post("/api/musica/accion", {"accion": "x"})[0], 400)

    def test_modo_kiosko(self):
        self.assertEqual(self.post("/api/modo", {"modo": "kiosko"})[1]["modo"], "kiosko")
        self.assertEqual(self.post("/api/modo", {"modo": "selector"})[0], 200)


if __name__ == "__main__":
    unittest.main()
