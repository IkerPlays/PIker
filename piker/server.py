"""Servidor local de PIker: sirve la pantalla de arranque y /api/saludo. Solo escucha en 127.0.0.1."""
import json
import mimetypes
import os
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from . import welcome

WEB = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "web")
CSP = "default-src 'self'; img-src 'self' data:; style-src 'self'; script-src 'self'; base-uri 'none'; form-action 'none'; frame-ancestors 'none'"


def archivo_web(ruta, base=WEB):
    """Ruta absoluta de un archivo dentro de web/, o None si se sale de la carpeta o no existe."""
    if ruta in ("", "/"):
        ruta = "/boot.html"
    if "\\" in ruta or "\x00" in ruta:
        return None
    real_base = os.path.realpath(base)
    p = os.path.realpath(os.path.join(real_base, ruta.lstrip("/")))
    if not (p == real_base or p.startswith(real_base + os.sep)) or not os.path.isfile(p):
        return None
    return p


ESTADO = {"listo": False}          # en memoria: vale solo para este arranque del servidor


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

    def do_GET(self):
        ruta = self.path.split("?")[0]
        if ruta == "/api/estado":
            return self._enviar(200, json.dumps(ESTADO).encode("utf-8"), "application/json; charset=utf-8")
        if ruta == "/api/saludo":
            cuerpo = json.dumps(welcome.saludo(), ensure_ascii=False).encode("utf-8")
            return self._enviar(200, cuerpo, "application/json; charset=utf-8")
        p = archivo_web(ruta)
        if not p:
            return self._enviar(404, b"No encontrado", "text/plain; charset=utf-8")
        tipo = mimetypes.guess_type(p)[0] or "application/octet-stream"
        if tipo.startswith("text/") or tipo in ("application/javascript", "image/svg+xml"):
            tipo += "; charset=utf-8" if tipo.startswith("text/") else ""
        with open(p, "rb") as f:
            self._enviar(200, f.read(), tipo)

    def do_POST(self):
        if self.path.split("?")[0] != "/api/listo":
            return self._enviar(404, b"No encontrado", "text/plain; charset=utf-8")
        ESTADO["listo"] = True                                  # la pantalla de arranque ha terminado: el lanzador cerrara Chromium
        self._enviar(200, b"{\"listo\": true}", "application/json; charset=utf-8")

    def log_message(self, *a):
        pass


def main(argv=None):
    puerto = int(os.environ.get("PIKER_PORT", "8080"))
    srv = ThreadingHTTPServer(("127.0.0.1", puerto), Handler)
    print("PIker escuchando en http://127.0.0.1:%d" % puerto, file=sys.stderr, flush=True)
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass
    return 0


if __name__ == "__main__":
    sys.exit(main())
