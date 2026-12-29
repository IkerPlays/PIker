"""Reproductor de musica local: biblioteca segura, protocolo con mpv (simulado) y rutas."""
import configparser
import json
import os
import socket
import tempfile
import threading
import unittest

from piker import config, musica, reproductor
from tests import test_api


class MpvFalso:
    """Un mpv de mentira: habla el mismo protocolo JSON por un socket Unix."""

    def __init__(self, ruta):
        self.ruta = ruta
        self.props = {"idle-active": True, "pause": False, "volume": 70, "media-title": "", "time-pos": 0, "duration": 0, "playlist-pos": 0, "playlist": []}
        self.llamadas = []
        self.srv = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        self.srv.bind(ruta)
        self.srv.listen(5)
        self.vivo = True
        threading.Thread(target=self.servir, daemon=True).start()

    def servir(self):
        while self.vivo:
            try:
                c, _ = self.srv.accept()
            except OSError:
                return
            threading.Thread(target=self.atender, args=(c,), daemon=True).start()

    def atender(self, c):
        buf = b""
        try:
            while True:
                t = c.recv(4096)
                if not t:
                    return
                buf += t
                while b"\n" in buf:
                    linea, buf = buf.split(b"\n", 1)
                    d = json.loads(linea)
                    c.sendall((json.dumps({"event": "ruido"}) + "\n").encode())                 # mpv manda eventos sueltos
                    c.sendall((json.dumps({"request_id": d["request_id"], "error": "success", "data": self.hacer(d["command"])}) + "\n").encode())
        except OSError:
            pass
        finally:
            c.close()

    def hacer(self, cmd):
        self.llamadas.append(cmd)
        n = cmd[0]
        if n == "get_property":
            return self.props.get(cmd[1])
        if n == "set_property":
            self.props[cmd[1]] = cmd[2]
        elif n == "cycle":
            self.props["pause"] = not self.props["pause"]
        elif n == "playlist-clear":
            self.props["playlist"] = []
        elif n == "loadfile":
            self.props["playlist"].append({"filename": cmd[1]})
        elif n == "playlist-play-index":
            self.props.update({"idle-active": False, "playlist-pos": cmd[1], "media-title": os.path.basename(self.props["playlist"][cmd[1]]["filename"])})
        elif n == "stop":
            self.props["idle-active"] = True
        return None

    def cerrar(self):
        self.vivo = False
        self.srv.close()


def biblioteca_de_prueba(d):
    for rel in ("Rock/uno.mp3", "Rock/Disco 2/dos_tres.flac", "suelta.ogg", "Rock/notas.txt", ".oculta/x.mp3"):
        p = os.path.join(d, rel)
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, "wb") as f:
            f.write(b"x")


class Biblioteca(unittest.TestCase):
    def setUp(self):
        self.d = os.path.realpath(tempfile.mkdtemp(prefix="piker-mus-"))
        self.addCleanup(__import__("shutil").rmtree, self.d, True)
        biblioteca_de_prueba(self.d)
        self.cp = configparser.ConfigParser()
        self.cp.read_dict({"musica": {"carpetas": self.d}})
        reproductor.CACHE.update(clave=None, ts=0, pistas=[])

    def test_solo_audio_y_sin_ocultas(self):
        p = reproductor.biblioteca(self.cp)
        self.assertEqual(sorted(x["id"] for x in p), ["0/Rock/Disco 2/dos_tres.flac", "0/Rock/uno.mp3", "0/suelta.ogg"])
        self.assertEqual(next(x for x in p if x["id"].endswith("dos_tres.flac"))["titulo"], "dos tres")

    def test_ruta_de_rechaza_lo_peligroso(self):
        dirs = [self.d]
        self.assertTrue(reproductor.ruta_de("0/Rock/uno.mp3", dirs))
        for malo in ("0/../etc/passwd", "0//etc/passwd", "1/Rock/uno.mp3", "x/Rock/uno.mp3", "0/Rock/notas.txt", "0/Rock/no-existe.mp3", "", None, 5, "0/Rock\\uno.mp3"):
            self.assertIsNone(reproductor.ruta_de(malo, dirs), malo)

    def test_enlace_que_se_sale_de_la_carpeta(self):
        fuera = tempfile.mkdtemp(prefix="piker-fuera-")
        self.addCleanup(__import__("shutil").rmtree, fuera, True)
        with open(os.path.join(fuera, "secreto.mp3"), "wb") as f:
            f.write(b"x")
        os.symlink(os.path.join(fuera, "secreto.mp3"), os.path.join(self.d, "enlace.mp3"))
        self.assertIsNone(reproductor.ruta_de("0/enlace.mp3", [self.d]))

    def test_carpetas_por_defecto_si_no_hay_config(self):
        vacio = configparser.ConfigParser()
        r = reproductor.carpetas(vacio, expandir=lambda p: [self.d] if p == "/home/*/Música" else [])
        self.assertEqual(r, [self.d])


class ConMpv(unittest.TestCase):
    def setUp(self):
        self.d = os.path.realpath(tempfile.mkdtemp(prefix="pm-"))
        self.addCleanup(__import__("shutil").rmtree, self.d, True)
        biblioteca_de_prueba(self.d)
        self.env = {"PIKER_STATE_DIR": self.d}
        self.cp = configparser.ConfigParser()
        self.cp.read_dict({"musica": {"carpetas": self.d, "volumen": "55"}})
        self.mpv = MpvFalso(config.state_file("mpv.sock", self.env))
        self.addCleanup(self.mpv.cerrar)
        self.r = reproductor.Reproductor(self.env, which=lambda n: "/usr/bin/mpv")

    def test_estado_sin_nada_sonando(self):
        e = reproductor.estado(self.cp, self.env, self.r)
        self.assertEqual((e["disponible"], e["activo"]), (True, False))
        self.assertFalse(reproductor.activo(self.r))

    def test_reproducir_carga_la_cola_y_empieza_en_la_elegida(self):
        n = reproductor.reproducir(["0/Rock/uno.mp3", "0/suelta.ogg"], 1, self.cp, self.env, self.r)
        self.assertEqual(n, 2)
        e = reproductor.estado(self.cp, self.env, self.r)
        self.assertTrue(e["activo"])
        self.assertEqual((e["titulo"], e["indice"], e["total"]), ("suelta.ogg", 1, 2))
        self.assertEqual(e["cola"], ["uno", "suelta"])
        self.assertTrue(reproductor.activo(self.r))

    def test_ids_invalidos_no_se_reproducen(self):
        with self.assertRaises(ValueError):
            reproductor.reproducir(["0/../../etc/passwd", "9/x.mp3"], 0, self.cp, self.env, self.r)
        self.assertNotIn("loadfile", [c[0] for c in self.mpv.llamadas])

    def test_controles(self):
        reproductor.reproducir(["0/Rock/uno.mp3"], 0, self.cp, self.env, self.r)
        reproductor.alternar(self.r)
        self.assertTrue(self.mpv.props["pause"])
        reproductor.poner_pausa(False, self.r)
        self.assertFalse(self.mpv.props["pause"])
        reproductor.volumen(90, self.r)
        self.assertEqual(self.mpv.props["volume"], 90)
        reproductor.buscar(30, self.r)
        reproductor.siguiente(self.r)
        reproductor.anterior(self.r)
        reproductor.poner_aleatorio(True, self.r)
        reproductor.poner_repetir(True, self.r)
        self.assertEqual(self.mpv.props["loop-playlist"], "inf")
        nombres = [c[0] for c in self.mpv.llamadas]
        for n in ("seek", "playlist-next", "playlist-prev", "playlist-shuffle"):
            self.assertIn(n, nombres)
        reproductor.parar(self.r)
        self.assertFalse(reproductor.activo(self.r))

    def test_validaciones(self):
        for malo in (-1, 131, True, "alto", None):
            with self.assertRaises(ValueError):
                reproductor.volumen(malo, self.r)
        with self.assertRaises(ValueError):
            reproductor.buscar(-5, self.r)

    def test_reproducir_todo_aleatorio(self):
        reproductor.CACHE.update(clave=None, ts=0, pistas=[])
        self.assertEqual(reproductor.reproducir_todo(self.cp, self.env, True, self.r), 3)
        self.assertIn(["playlist-shuffle"], self.mpv.llamadas)

    def test_sin_mpv_instalado(self):
        r = reproductor.Reproductor(self.env, which=lambda n: None)
        self.assertFalse(reproductor.estado(self.cp, self.env, r)["disponible"])
        with self.assertRaises(OSError):
            r.arrancar()

    def test_sin_mpv_en_marcha(self):
        self.mpv.cerrar()
        os.remove(self.r.socket())
        self.assertFalse(self.r.vivo())
        self.assertFalse(reproductor.activo(self.r))


class IntegracionConMusica(unittest.TestCase):
    def test_si_suena_la_musica_propia_los_botones_la_controlan(self):
        llamadas = []
        antes = (reproductor.activo, reproductor.estado, reproductor.alternar, reproductor.siguiente)
        reproductor.activo = lambda r=None: True
        reproductor.estado = lambda cp, env=None, r=None: {"pausa": False, "titulo": "Mi canción"}
        reproductor.alternar = lambda r=None: llamadas.append("alternar")
        reproductor.siguiente = lambda r=None: llamadas.append("siguiente")
        try:
            e = musica.estado(which=lambda n: None)
            self.assertEqual((e["reproduciendo"], e["titulo"], e["reproductor"]), (True, "Mi canción", "Música de PIker"))
            self.assertEqual(musica.accion("alternar"), (True, ""))
            self.assertEqual(musica.accion("siguiente"), (True, ""))
            self.assertEqual(llamadas, ["alternar", "siguiente"])
        finally:
            reproductor.activo, reproductor.estado, reproductor.alternar, reproductor.siguiente = antes


class Api(test_api.Api):
    def test_rutas(self):
        d = os.path.realpath(tempfile.mkdtemp(prefix="piker-mus-"))
        self.addCleanup(__import__("shutil").rmtree, d, True)
        biblioteca_de_prueba(d)
        with open(os.environ["PIKER_CONFIG"], "w") as f:
            f.write("[musica]\ncarpetas = %s\n" % d)
        reproductor.CACHE.update(clave=None, ts=0, pistas=[])
        c, e = self.pedir("/api/reproductor")
        self.assertEqual(c, 200)
        self.assertIn("disponible", e)
        c, b = self.pedir("/api/reproductor/biblioteca")
        self.assertEqual((c, b["total"]), (200, 3))
        self.assertEqual(self.pedir("/api/reproductor/biblioteca?q=dos")[1]["total"], 1)
        self.assertEqual(self.pedir("/api/reproductor/biblioteca?q=rock")[1]["total"], 2)
        self.assertEqual(self.post("/api/reproductor/reproducir", {"ids": []})[0], 400)
        self.assertEqual(self.post("/api/reproductor/reproducir", {"ids": [5]})[0], 400)
        self.assertEqual(self.post("/api/reproductor/accion", {"accion": "x"})[0], 400)
        self.assertEqual(self.post("/api/reproductor/accion", {"accion": "alternar"})[0], 409)      # no hay mpv sonando en las pruebas
        self.assertEqual(self.post("/api/reproductor/volumen", {"valor": 50})[0], 409)


if __name__ == "__main__":
    unittest.main()


class OrdenesDeVoz(unittest.TestCase):
    def test_interpretar(self):
        from piker.voz import ordenes
        for texto, que in (("pon música", "play"), ("pon musica aleatoria", "aleatorio"), ("siguiente canción", "siguiente"), ("canción anterior", "anterior"),
                           ("para la música", "parar"), ("pausa la música", "pausa"), ("reproduce música", "play")):
            self.assertEqual(ordenes.interpretar(texto), {"accion": "musica", "que": que}, texto)

    def test_no_pisa_otras_ordenes(self):
        from piker.voz import ordenes
        self.assertEqual(ordenes.interpretar("sube el volumen de la música")["accion"], "volumen")
        self.assertEqual(ordenes.interpretar("para la alarma")["accion"], "parar_alarma")
        self.assertEqual(ordenes.interpretar("anota comprar música")["accion"], "nota")

    def test_ejecutar_sin_mpv(self):
        from piker.voz import contexto, ordenes
        ctx = contexto.Contexto(configparser.ConfigParser())
        antes = reproductor.R.which
        reproductor.R.which = lambda n: None
        try:
            self.assertIn("mpv", ordenes.ejecutar({"accion": "musica", "que": "play"}, ctx))
        finally:
            reproductor.R.which = antes
