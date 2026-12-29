"""Reproductor de musica local. mpv corre en segundo plano (sin ventana) y se controla por su socket: la musica sigue sonando
aunque cambies de modo, cierres el panel o abras el escritorio. Solo se reproducen archivos de las carpetas de musica;
las rutas que llegan de la web se validan para no salirse de ellas."""
import glob
import json
import os
import re
import shutil
import socket
import subprocess
import threading
import time

from . import config

EXT = (".mp3", ".flac", ".ogg", ".opus", ".m4a", ".wav", ".aac", ".wma")
MAX_PISTAS = 20000
MAX_COLA = 500
MAX_PROFUNDIDAD = 8
CARPETAS_POR_DEFECTO = ("/var/lib/piker/musica", "/home/*/Music", "/home/*/Música", "/home/*/Musica", "/mnt/*/Music", "/mnt/*/Música", "/mnt/*/Musica",
                        "/media/*/*/Music", "/media/*/*/Música")
CACHE = {"clave": None, "ts": 0, "pistas": []}
CERROJO = threading.RLock()


# ---------- biblioteca ----------

def carpetas(cp, env=None, expandir=glob.glob, es_dir=os.path.isdir):
    """Carpetas de musica: las de [musica] carpetas (separadas por comas) o, si esta vacio, las habituales que existan."""
    crudas = [x.strip() for x in config.get(cp, "musica", "carpetas").split(",") if x.strip()]
    candidatas = crudas or list(CARPETAS_POR_DEFECTO)
    salida = []
    for c in candidatas:
        for r in (expandir(c) if any(ch in c for ch in "*?[") else [c]):
            r = os.path.realpath(r)
            if es_dir(r) and r not in salida:
                salida.append(r)
    return salida


def _titulo(nombre):
    return os.path.splitext(nombre)[0].replace("_", " ").strip()


def escanear(dirs):
    pistas = []
    for ci, base in enumerate(dirs):
        for raiz, subdirs, archivos in os.walk(base):
            prof = raiz[len(base):].count(os.sep)
            subdirs[:] = sorted(d for d in subdirs if not d.startswith(".")) if prof < MAX_PROFUNDIDAD else []
            for a in sorted(archivos):
                if a.lower().endswith(EXT) and not a.startswith("."):
                    rel = os.path.relpath(os.path.join(raiz, a), base)
                    pistas.append({"id": "%d/%s" % (ci, rel), "titulo": _titulo(a), "carpeta": os.path.dirname(rel)})
                    if len(pistas) >= MAX_PISTAS:
                        return pistas
    return pistas


def biblioteca(cp, env=None, refrescar=False, ahora=time.time):
    dirs = carpetas(cp, env)
    clave = tuple(dirs)
    with CERROJO:
        if refrescar or CACHE["clave"] != clave or ahora() - CACHE["ts"] > 60:
            CACHE.update(clave=clave, ts=ahora(), pistas=escanear(dirs))
        return list(CACHE["pistas"])


def ruta_de(id_, dirs):
    """Ruta absoluta de una pista a partir de su id, o None si no es valida (fuera de las carpetas, enlace raro, no es audio)."""
    if not isinstance(id_, str) or "/" not in id_ or "\x00" in id_ or len(id_) > 600:
        return None
    n, rel = id_.split("/", 1)
    if not n.isdigit() or int(n) >= len(dirs) or os.path.isabs(rel) or ".." in rel.split("/") or "\\" in rel:
        return None
    base = dirs[int(n)]
    p = os.path.realpath(os.path.join(base, rel))
    if not p.startswith(base + os.sep) or not os.path.isfile(p) or not p.lower().endswith(EXT):
        return None
    return p


# ---------- mpv ----------

class Reproductor:
    def __init__(self, env=None, which=shutil.which, popen=subprocess.Popen):
        self.env, self.which, self.popen = env, which, popen
        self.proc = None
        self.aleatorio = False
        self.repetir = False

    def socket(self):
        return config.state_file("mpv.sock", self.env)

    def disponible(self):
        return bool(self.which("mpv"))

    def _enviar(self, comando, espera=2.0):
        """Manda un comando JSON a mpv y devuelve su dato. Lanza OSError si mpv no esta."""
        s = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        s.settimeout(espera)
        try:
            s.connect(self.socket())
            rid = int(time.time() * 1000) % 1000000000
            s.sendall((json.dumps({"command": comando, "request_id": rid}) + "\n").encode())
            buf = b""
            fin = time.time() + espera
            while time.time() < fin:
                trozo = s.recv(65536)
                if not trozo:
                    break
                buf += trozo
                for linea in buf.split(b"\n")[:-1]:
                    try:
                        d = json.loads(linea)
                    except ValueError:
                        continue
                    if d.get("request_id") == rid:
                        if d.get("error") not in (None, "success"):
                            raise OSError(d["error"])
                        return d.get("data")
                buf = buf.split(b"\n")[-1]
        except socket.timeout:
            raise OSError("mpv no contesta")
        finally:
            s.close()
        raise OSError("mpv cerró la conexión")

    def vivo(self):
        try:
            self._enviar(["get_property", "idle-active"], 1.0)
            return True
        except OSError:
            return False

    def arrancar(self, volumen=70):
        if not self.disponible():
            raise OSError("Falta mpv: sudo apt install mpv")
        if self.vivo():
            return
        try:
            os.remove(self.socket())
        except OSError:
            pass
        self.proc = self.popen(["mpv", "--no-video", "--idle=yes", "--no-terminal", "--force-window=no", "--audio-display=no", "--really-quiet",
                                "--volume=%d" % volumen, "--input-ipc-server=" + self.socket()],
                               stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
        for _ in range(40):                                        # hasta 4 s a que abra el socket
            if self.vivo():
                return
            time.sleep(0.1)
        raise OSError("mpv no arrancó")

    def cmd(self, *args):
        return self._enviar(list(args))

    def prop(self, nombre, defecto=None):
        try:
            return self._enviar(["get_property", nombre])
        except OSError:
            return defecto


R = Reproductor()


def _volumen_inicial(cp):
    return config.get_int(cp, "musica", "volumen", 0, 130)


def reproducir(ids, indice, cp, env=None, r=None):
    r = r or R
    dirs = carpetas(cp, env)
    rutas = [p for p in (ruta_de(i, dirs) for i in (ids or [])[:MAX_COLA]) if p]
    if not rutas:
        raise ValueError("no hay ninguna canción válida")
    indice = indice if isinstance(indice, int) and not isinstance(indice, bool) and 0 <= indice < len(rutas) else 0
    r.arrancar(_volumen_inicial(cp))
    r.cmd("playlist-clear")
    for p in rutas:
        r.cmd("loadfile", p, "append")
    r.cmd("set_property", "pause", False)
    r.cmd("playlist-play-index", indice)
    r.aleatorio = False
    return len(rutas)


def reproducir_todo(cp, env=None, aleatorio=False, r=None):
    r = r or R
    ids = [p["id"] for p in biblioteca(cp, env)][:MAX_COLA]
    if not ids:
        raise ValueError("No hay música: copia tus canciones a una carpeta de música (por ejemplo ~/Música).")
    n = reproducir(ids, 0, cp, env, r)
    if aleatorio:
        r.cmd("playlist-shuffle")
        r.cmd("playlist-play-index", 0)
        r.aleatorio = True
    return n


def activo(r=None):
    r = r or R
    if not r.disponible() or not r.vivo():
        return False
    return not r.prop("idle-active", True)


def estado(cp, env=None, r=None):
    r = r or R
    d = {"disponible": r.disponible(), "activo": False, "carpetas": carpetas(cp, env), "volumen": _volumen_inicial(cp)}
    if not d["disponible"] or not r.vivo():
        return d
    idle = r.prop("idle-active", True)
    d.update(activo=not idle, pausa=bool(r.prop("pause", False)), volumen=int(r.prop("volume", d["volumen"]) or 0),
             aleatorio=r.aleatorio, repetir=r.repetir)
    if not idle:
        pl = r.prop("playlist", []) or []
        d.update(titulo=(r.prop("media-title", "") or "")[:140], pos=r.prop("time-pos", 0) or 0, dur=r.prop("duration", 0) or 0,
                 indice=r.prop("playlist-pos", 0) or 0, total=len(pl),
                 cola=[_titulo(os.path.basename(x.get("filename", ""))) for x in pl[:MAX_COLA] if isinstance(x, dict)],
                 ruta=r.prop("path", "") or "")
    return d


def alternar(r=None):
    (r or R).cmd("cycle", "pause")


def poner_pausa(valor, r=None):
    (r or R).cmd("set_property", "pause", bool(valor))


def siguiente(r=None):
    (r or R).cmd("playlist-next", "weak")


def anterior(r=None):
    (r or R).cmd("playlist-prev", "weak")


def parar(r=None):
    r = r or R
    r.cmd("stop")
    r.cmd("playlist-clear")


def volumen(n, r=None):
    if isinstance(n, bool) or not isinstance(n, (int, float)) or not 0 <= n <= 130:
        raise ValueError("el volumen va de 0 a 130")
    (r or R).cmd("set_property", "volume", n)


def buscar(seg, r=None):
    if isinstance(seg, bool) or not isinstance(seg, (int, float)) or seg < 0 or seg > 86400:
        raise ValueError("posición no válida")
    (r or R).cmd("seek", seg, "absolute")


def poner_aleatorio(valor, r=None):
    r = r or R
    r.cmd("playlist-shuffle" if valor else "playlist-unshuffle")
    r.aleatorio = bool(valor)


def poner_repetir(valor, r=None):
    r = r or R
    r.cmd("set_property", "loop-playlist", "inf" if valor else "no")
    r.repetir = bool(valor)


# ---------- cola ----------

def cola(r=None):
    """La lista de reproduccion de mpv: [{indice, titulo, actual}]."""
    r = r or R
    if not r.disponible() or not r.vivo():
        return []
    pl = r.prop("playlist", []) or []
    return [{"indice": i, "titulo": _titulo(os.path.basename(x.get("filename", ""))), "actual": bool(x.get("current") or x.get("playing"))}
            for i, x in enumerate(pl[:MAX_COLA]) if isinstance(x, dict)]


def _indice(i, r):
    n = len(r.prop("playlist", []) or [])
    if isinstance(i, bool) or not isinstance(i, int) or not 0 <= i < n:
        raise ValueError("esa canción ya no está en la cola")
    return i


def anadir(ids, siguiente, cp, env=None, r=None):
    """Mete canciones en la cola. Con `siguiente` van justo despues de la que suena; si no suena nada, empieza a reproducir."""
    r = r or R
    dirs = carpetas(cp, env)
    rutas = [p for p in (ruta_de(i, dirs) for i in (ids or [])[:MAX_COLA]) if p]
    if not rutas:
        raise ValueError("no hay ninguna canción válida")
    if not activo(r):
        return reproducir(ids, 0, cp, env, r)
    hueco = MAX_COLA - len(r.prop("playlist", []) or [])
    if hueco <= 0:
        raise ValueError("la cola está llena")
    rutas = rutas[:hueco]
    if siguiente:
        for p in reversed(rutas):                                  # de atras adelante, para que queden en el orden pedido
            try:
                r.cmd("loadfile", p, "insert-next")
            except OSError:                                        # mpv antiguo sin insert-next
                r.cmd("loadfile", p, "append")
    else:
        for p in rutas:
            r.cmd("loadfile", p, "append")
    return len(rutas)


def quitar(i, r=None):
    r = r or R
    r.cmd("playlist-remove", _indice(i, r))


def saltar(i, r=None):
    r = r or R
    r.cmd("playlist-play-index", _indice(i, r))


def mover(i, delta, r=None):
    """Sube (delta=-1) o baja (delta=1) una canción de la cola."""
    r = r or R
    i = _indice(i, r)
    if delta not in (-1, 1):
        raise ValueError("movimiento no válido")
    n = len(r.prop("playlist", []) or [])
    destino = i + delta
    if not 0 <= destino < n:
        return
    r.cmd("playlist-move", i, destino + 1 if delta > 0 else destino)       # mpv inserta ANTES de la posicion indicada


# ---------- letras ----------

MAX_LETRA = 200 * 1024
_TIEMPO = re.compile(r"\[(\d{1,3}):(\d{2})(?:[.:](\d{1,3}))?\]")
_ETIQUETA = re.compile(r"^\[(ar|ti|al|by|re|ve|length|offset):.*\]$", re.I)


def parsear_letra(texto):
    """Devuelve {sincronizada, lineas:[{t, texto}]}. Con marcas [mm:ss.xx] (formato .lrc) cada linea lleva su segundo; si no, t es None."""
    desfase = 0.0
    m = re.search(r"^\[offset:\s*(-?\d+)\]", texto, re.I | re.M)
    if m:
        desfase = int(m.group(1)) / 1000.0
    sinc, plano = [], []
    for linea in texto.replace("\r\n", "\n").replace("\r", "\n").split("\n"):
        linea = linea.strip()
        if _ETIQUETA.match(linea):
            continue
        marcas = list(_TIEMPO.finditer(linea))
        if marcas:
            resto = _TIEMPO.sub("", linea).strip()
            for mk in marcas:
                frac = mk.group(3) or "0"
                t = int(mk.group(1)) * 60 + int(mk.group(2)) + int(frac) / (10 ** len(frac)) + desfase
                sinc.append({"t": round(max(0.0, t), 2), "texto": resto[:300]})
        else:
            plano.append({"t": None, "texto": linea[:300]})
    if sinc:
        return {"sincronizada": True, "lineas": sorted(sinc, key=lambda x: x["t"])[:2000]}
    while plano and not plano[0]["texto"]:
        plano.pop(0)
    while plano and not plano[-1]["texto"]:
        plano.pop()
    return {"sincronizada": False, "lineas": plano[:2000]}


def letra_de(ruta):
    """Letra de una cancion: el .lrc (sincronizada) o .txt que tenga al lado con el mismo nombre. None si no hay."""
    base = os.path.splitext(ruta)[0]
    for ext in (".lrc", ".LRC", ".txt", ".TXT"):
        c = base + ext
        if not os.path.isfile(c) or os.path.realpath(c) != os.path.join(os.path.realpath(os.path.dirname(ruta)), os.path.basename(c)):
            continue                                                # un enlace que apunta a otro sitio no se lee
        try:
            with open(c, "rb") as f:
                datos = f.read(MAX_LETRA + 1)
        except OSError:
            continue
        if len(datos) > MAX_LETRA:
            continue
        d = parsear_letra(datos.decode("utf-8", "replace").lstrip("\ufeff"))
        if d["lineas"]:
            return dict(d, archivo=os.path.basename(c))
    return None


def letra_actual(cp, env=None, r=None):
    """Letra de la cancion que suena ahora: {titulo, letra|None}. Solo lee canciones que esten dentro de las carpetas de musica."""
    r = r or R
    if not activo(r):
        return {"titulo": "", "letra": None}
    ruta = r.prop("path", "") or ""
    real = os.path.realpath(ruta) if isinstance(ruta, str) and ruta else ""
    dirs = carpetas(cp, env)
    if not real or not any(real.startswith(d + os.sep) for d in dirs) or not real.lower().endswith(EXT):
        return {"titulo": (r.prop("media-title", "") or "")[:140], "letra": None}
    return {"titulo": (r.prop("media-title", "") or "")[:140], "letra": letra_de(real)}
