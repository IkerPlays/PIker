"""Servidor local de PIker: sirve las paginas (arranque y panel) y la API. Solo escucha en 127.0.0.1.

Seguridad: solo acepta peticiones cuyo Host sea el local (contra «DNS rebinding»), y las peticiones POST deben llevar
la cabecera X-Piker y un JSON pequeño (un sitio web cualquiera no puede enviar esa cabecera sin permiso).
"""
import json
import mimetypes
import os
import re
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from . import config, sysinfo, system, welcome

WEB = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "web")
CSP = "default-src 'self'; img-src 'self' data: blob:; style-src 'self'; script-src 'self'; base-uri 'none'; form-action 'none'; frame-ancestors 'none'"
MAX_BODY = 64 * 1024
ESTADO = {"listo": False}                 # en memoria: vale solo para este arranque del servidor
METER = sysinfo.CpuMeter()
ROUTES = {}                               # (metodo, ruta) -> funcion(req) -> (codigo, objeto)


class Raw:
    """Respuesta binaria de una ruta (por ejemplo una foto)."""

    def __init__(self, datos, tipo):
        self.datos, self.tipo = datos, tipo


class ApiError(Exception):
    def __init__(self, code, msg):
        super().__init__(msg)
        self.code, self.msg = code, msg


def route(method, path):
    def deco(fn):
        ROUTES[(method, path)] = fn
        return fn
    return deco


def archivo_web(ruta, base=WEB):
    """Ruta absoluta de un archivo dentro de web/, o None si se sale de la carpeta o no existe."""
    if ruta in ("", "/"):
        ruta = "/boot.html"
    if ruta == "/panel":
        ruta = "/panel.html"
    if "\\" in ruta or "\x00" in ruta:
        return None
    real_base = os.path.realpath(base)
    p = os.path.realpath(os.path.join(real_base, ruta.lstrip("/")))
    if not (p == real_base or p.startswith(real_base + os.sep)) or not os.path.isfile(p):
        return None
    return p


class Req:
    def __init__(self, handler, body, query):
        self.h, self.body, self.query = handler, body, query

    def cfg(self):
        return config.load()


# ---------- rutas del sistema ----------

@route("GET", "/api/estado")
def r_estado(req):
    return 200, sysinfo.snapshot(METER)


@route("GET", "/api/saludo")
def r_saludo(req):
    return 200, welcome.saludo()


@route("POST", "/api/listo")
def r_listo(req):
    ESTADO["listo"] = True                                  # la pantalla de arranque ha terminado: el lanzador cerrara Chromium
    return 200, {"listo": True}


@route("GET", "/api/arranque")
def r_arranque(req):
    return 200, dict(ESTADO)


def _confirmado(req):
    if req.body.get("confirmar") is not True:
        raise ApiError(400, "falta confirmar")


@route("POST", "/api/sistema/apagar")
def r_apagar(req):
    _confirmado(req)
    ok, msg = system.power("apagar")
    return (200 if ok else 500), {"ok": ok, "mensaje": msg}


@route("POST", "/api/sistema/reiniciar")
def r_reiniciar(req):
    _confirmado(req)
    ok, msg = system.power("reiniciar")
    return (200 if ok else 500), {"ok": ok, "mensaje": msg}


@route("GET", "/api/sistema/version")
def r_version(req):
    return 200, {"version": system.version()}


@route("POST", "/api/sistema/actualizar")
def r_actualizar(req):
    ok, antes, despues, msg = system.update()
    return (200 if ok else 500), {"ok": ok, "antes": antes, "despues": despues, "mensaje": msg}


@route("GET", "/api/sistema/copias")
def r_copias(req):
    return 200, {"copias": system.list_backups(req.cfg())}


@route("POST", "/api/sistema/copia")
def r_copia(req):
    try:
        return 200, system.make_backup(req.cfg())
    except OSError as e:
        raise ApiError(500, "no se pudo crear la copia: %s" % e.strerror)


def cargar_modulos():
    """Modulos opcionales: cada uno registra sus rutas al importarse. Si uno falla, el resto sigue funcionando."""
    for nombre in ("display_api", "oled_api", "sensor_api", "sd_api", "audio_api", "dev_api", "wifi_api", "bluetooth_api", "alarmas_api", "salud_api"):
        try:
            __import__("piker." + nombre)
        except ImportError as e:
            if nombre not in str(e):
                print("PIker: no se pudo cargar %s: %s" % (nombre, e), file=sys.stderr, flush=True)


class Handler(BaseHTTPRequestHandler):
    server_version = "PIker"
    sys_version = ""

    def _enviar(self, codigo, cuerpo, tipo):
        self.send_response(codigo)
        self.send_header("Content-Type", tipo)
        self.send_header("Content-Length", str(len(cuerpo)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Content-Security-Policy", CSP)
        self.end_headers()
        self.wfile.write(cuerpo)

    def _json(self, codigo, obj):
        self._enviar(codigo, json.dumps(obj, ensure_ascii=False).encode("utf-8"), "application/json; charset=utf-8")

    def _host_ok(self):
        host = (self.headers.get("Host") or "").split(":")[0].lower()
        return host in ("127.0.0.1", "localhost", "[::1]")

    def _api(self, metodo, ruta, query):
        fn = ROUTES.get((metodo, ruta))
        if not fn:
            return self._json(404, {"error": "no encontrado"})
        body = {}
        if metodo == "POST":
            if self.headers.get("X-Piker") != "1":
                return self._json(403, {"error": "falta la cabecera X-Piker"})
            try:
                n = int(self.headers.get("Content-Length") or 0)
            except ValueError:
                return self._json(400, {"error": "Content-Length no valido"})
            if n > MAX_BODY:
                return self._json(413, {"error": "peticion demasiado grande"})
            if n:
                try:
                    body = json.loads(self.rfile.read(n).decode("utf-8"))
                except (ValueError, UnicodeError):
                    return self._json(400, {"error": "JSON no valido"})
                if not isinstance(body, dict):
                    return self._json(400, {"error": "se esperaba un objeto JSON"})
        try:
            codigo, obj = fn(Req(self, body, query))
        except ApiError as e:
            return self._json(e.code, {"error": e.msg})
        except Exception as e:                              # un fallo de un modulo no tumba el servidor
            print("PIker: error en %s %s: %r" % (metodo, ruta, e), file=sys.stderr, flush=True)
            return self._json(500, {"error": "error interno"})
        if isinstance(obj, Raw):
            return self._enviar(codigo, obj.datos, obj.tipo)
        self._json(codigo, obj)

    def do_GET(self):
        if not self._host_ok():
            return self._enviar(403, b"Host no permitido", "text/plain; charset=utf-8")
        ruta, _, qs = self.path.partition("?")
        if ruta.startswith("/api/"):
            return self._api("GET", ruta, dict(p.split("=", 1) for p in qs.split("&") if "=" in p))
        p = archivo_web(ruta)
        if not p:
            return self._enviar(404, b"No encontrado", "text/plain; charset=utf-8")
        tipo = mimetypes.guess_type(p)[0] or "application/octet-stream"
        if tipo.startswith("text/"):
            tipo += "; charset=utf-8"
        with open(p, "rb") as f:
            self._enviar(200, f.read(), tipo)

    def do_POST(self):
        if not self._host_ok():
            return self._enviar(403, b"Host no permitido", "text/plain; charset=utf-8")
        ruta = self.path.partition("?")[0]
        if not ruta.startswith("/api/"):
            return self._enviar(404, b"No encontrado", "text/plain; charset=utf-8")
        self._api("POST", ruta, {})

    def log_message(self, *a):
        pass


def main(argv=None):
    puerto = int(os.environ.get("PIKER_PORT", "8080"))
    cargar_modulos()
    try:
        from .tareas import Tareas
        Tareas().iniciar()
    except Exception as e:
        print("PIker: no se pudieron iniciar las tareas: %r" % e, file=sys.stderr, flush=True)
    srv = ThreadingHTTPServer(("127.0.0.1", puerto), Handler)
    print("PIker escuchando en http://127.0.0.1:%d" % puerto, file=sys.stderr, flush=True)
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass
    return 0


if __name__ == "__main__":
    # Con «python -m piker.server» este archivo se carga como __main__ y los modulos de rutas importarian OTRA copia
    # (con otra tabla ROUTES). Por eso se arranca siempre la copia importada con su nombre real.
    from piker.server import main as _main
    sys.exit(_main())
