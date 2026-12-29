"""Servidor local de PIker: sirve las paginas (arranque y panel) y la API. Solo escucha en 127.0.0.1.

Seguridad: solo acepta peticiones cuyo Host sea el local (contra «DNS rebinding»), y las peticiones POST deben llevar
la cabecera X-Piker y un JSON pequeño (un sitio web cualquiera no puede enviar esa cabecera sin permiso).
"""
import json
import mimetypes
import os
import re
import sys
import tarfile
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from . import config, sucesos, sysinfo, system, welcome

WEB = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "web")
CSP = "default-src 'self'; img-src 'self' data: blob:; style-src 'self'; script-src 'self'; base-uri 'none'; form-action 'none'; frame-ancestors 'none'"
MAX_BODY = 64 * 1024
MODOS = ("arranque", "selector", "system", "dev", "kiosko", "escritorio", "gaming")
ESTADO = {"listo": False, "modo": "arranque"}   # en memoria: vale solo para este arranque del servidor
CAPTURA = {"datos": None, "tipo": None}          # captura del escritorio para la animacion de «volver al selector»
MAX_CAPTURA = 8 * 1024 * 1024
RAW = {}                                          # (metodo, ruta) -> maximo de bytes de cuerpo binario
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


def route(method, path, raw=0):
    """Registra una ruta. Con raw=N recibe el cuerpo binario (hasta N bytes) en req.raw, en vez de un JSON."""
    def deco(fn):
        ROUTES[(method, path)] = fn
        if raw:
            RAW[(method, path)] = raw
        return fn
    return deco


def archivo_web(ruta, base=WEB):
    """Ruta absoluta de un archivo dentro de web/, o None si se sale de la carpeta o no existe."""
    if ruta in ("", "/"):
        ruta = "/boot.html"
    if ruta in ("/panel", "/selector", "/kiosko"):
        ruta += ".html"
    if "\\" in ruta or "\x00" in ruta:
        return None
    real_base = os.path.realpath(base)
    p = os.path.realpath(os.path.join(real_base, ruta.lstrip("/")))
    if not (p == real_base or p.startswith(real_base + os.sep)) or not os.path.isfile(p):
        return None
    return p


class Req:
    def __init__(self, handler, body, query, raw=b""):
        self.h, self.body, self.query, self.raw = handler, body, query, raw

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
    ESTADO["listo"] = True                                  # la bienvenida ha terminado: ahora se ve el selector de modos
    if ESTADO["modo"] == "arranque":
        ESTADO["modo"] = "selector"
    return 200, {"listo": True, "modo": ESTADO["modo"]}


@route("GET", "/api/modo")
def r_modo(req):
    return 200, {"modo": ESTADO["modo"], "modos": list(MODOS[1:])}


@route("POST", "/api/modo")
def r_modo_set(req):
    m = req.body.get("modo")
    if m not in MODOS or m == "arranque":
        raise ApiError(400, "modo debe ser uno de: " + ", ".join(MODOS[1:]))
    if ESTADO["modo"] != m:
        sucesos.anadir("modo", "Modo: %s" % m)
    ESTADO["modo"] = m
    if m != "selector":
        CAPTURA["datos"] = CAPTURA["tipo"] = None            # la captura del escritorio no se guarda mas de lo necesario
    return 200, {"modo": m}


def _tipo_imagen(b):
    if b[:8] == b"\x89PNG\r\n\x1a\n":
        return "image/png"
    if b[:3] == b"\xff\xd8\xff":
        return "image/jpeg"
    return None


@route("POST", "/api/captura", raw=MAX_CAPTURA)
def r_captura_set(req):
    t = _tipo_imagen(req.raw)
    if not t:
        raise ApiError(400, "la captura debe ser PNG o JPEG")
    CAPTURA["datos"], CAPTURA["tipo"] = req.raw, t
    return 200, {"ok": True}


@route("GET", "/api/captura")
def r_captura(req):
    if not CAPTURA["datos"]:
        raise ApiError(404, "no hay captura")
    return 200, Raw(CAPTURA["datos"], CAPTURA["tipo"])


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
    sucesos.anadir("actualizacion", ("Actualizado %s -> %s" % (antes, despues)) if ok and antes != despues else "Actualización: " + msg)
    return (200 if ok else 500), {"ok": ok, "antes": antes, "despues": despues, "mensaje": msg}


@route("GET", "/api/sistema/copias")
def r_copias(req):
    return 200, {"copias": system.list_backups(req.cfg())}


@route("POST", "/api/sistema/copia")
def r_copia(req):
    try:
        r = system.make_backup(req.cfg())
        sucesos.anadir("copia", "Copia creada: %s" % r["archivo"])
        return 200, r
    except OSError as e:
        raise ApiError(500, "no se pudo crear la copia: %s" % e.strerror)


def _nombre_copia(req):
    n = req.body.get("archivo")
    if not isinstance(n, str) or not system.NOMBRE_COPIA.fullmatch(n):
        raise ApiError(400, "nombre de copia no válido")
    return n


@route("POST", "/api/sistema/copia/restaurar")
def r_copia_restaurar(req):
    _confirmado(req)
    try:
        r = system.restaurar_copia(req.cfg(), _nombre_copia(req))
        sucesos.anadir("copia", "Copia restaurada (%d archivos)" % r["restaurados"])
        return 200, r
    except ValueError as e:
        raise ApiError(400, str(e))
    except (OSError, tarfile.TarError) as e:
        raise ApiError(500, "no se pudo restaurar: %s" % (getattr(e, "strerror", None) or type(e).__name__))


@route("POST", "/api/sistema/copia/borrar")
def r_copia_borrar(req):
    _confirmado(req)
    if not system.borrar_copia(req.cfg(), _nombre_copia(req)):
        raise ApiError(404, "no existe esa copia")
    return 200, {"ok": True}


@route("GET", "/api/sistema/copia/descargar")
def r_copia_descargar(req):
    n = req.query.get("archivo", "")
    p = system.ruta_copia(req.cfg(), n)
    if not p:
        raise ApiError(404, "no existe esa copia")
    with open(p, "rb") as f:
        return 200, Raw(f.read(system.MAX_COPIA), "application/gzip")


@route("GET", "/api/sistema/novedades")
def r_novedades(req):
    return 200, system.hay_actualizacion()


@route("POST", "/api/sistema/volver")
def r_volver(req):
    _confirmado(req)
    ok, msg = system.volver_atras(req.body.get("version"))
    return (200 if ok else 400), {"ok": ok, "mensaje": msg}


@route("POST", "/api/sistema/reiniciar-piker")
def r_reiniciar_piker(req):
    return 200, {"ok": system.reiniciar_servicio()}


def cargar_modulos():
    """Modulos opcionales: cada uno registra sus rutas al importarse. Si uno falla, el resto sigue funcionando."""
    for nombre in ("display_api", "oled_api", "sensor_api", "sd_api", "audio_api", "dev_api", "wifi_api", "bluetooth_api", "alarmas_api", "salud_api", "gaming_api", "voz_api", "diagnostico_api", "camara_api", "pihole_api", "musica_api", "reproductor_api", "chat_api", "actualizador_api", "apps_api", "perfiles_api", "primeros_api", "tiempo_notas_api", "sucesos_api"):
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
        body, raw = {}, b""
        if metodo == "POST":
            if self.headers.get("X-Piker") != "1":
                return self._json(403, {"error": "falta la cabecera X-Piker"})
            try:
                n = int(self.headers.get("Content-Length") or 0)
            except ValueError:
                return self._json(400, {"error": "Content-Length no valido"})
            maximo = RAW.get((metodo, ruta))
            if n > (maximo or MAX_BODY):
                return self._json(413, {"error": "peticion demasiado grande"})
            if maximo:
                raw = self.rfile.read(n)
            elif n:
                try:
                    body = json.loads(self.rfile.read(n).decode("utf-8"))
                except (ValueError, UnicodeError):
                    return self._json(400, {"error": "JSON no valido"})
                if not isinstance(body, dict):
                    return self._json(400, {"error": "se esperaba un objeto JSON"})
        try:
            codigo, obj = fn(Req(self, body, query, raw))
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
    sucesos.anadir("arranque", "PIker arrancó")
    try:
        from . import movimiento
        movimiento.arrancar()
    except Exception as e:
        print("PIker: no se pudo iniciar la deteccion de movimiento: %r" % e, file=sys.stderr, flush=True)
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
