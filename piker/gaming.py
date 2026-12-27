"""Catalogo del Gaming Mode: que juegos y emuladores ofrece PIker y si estan instalados.
La instalacion la hace `sudo bin/piker-gaming-instalar` (necesita root); aqui solo se consulta."""
import shutil
import subprocess

# id, nombre, descripcion, paquetes apt, id flatpak, binario(s) que prueban que esta instalado, nota
CATALOGO = [
    {"id": "retroarch", "nombre": "RetroArch", "descripcion": "Emuladores de consolas clasicas en una sola aplicacion.",
     "apt": ["retroarch"], "flatpak": None, "binarios": ["retroarch"], "desktop": "retroarch.desktop",
     "nota": "Las ROMs las pones tu (solo juegos que tengas legalmente)."},
    {"id": "moonlight", "nombre": "Moonlight", "descripcion": "Juega en la Pi los juegos de tu PC o de Steam, por la red.",
     "apt": [], "flatpak": "com.moonlight_stream.Moonlight", "binarios": ["moonlight", "moonlight-qt"], "desktop": "com.moonlight_stream.Moonlight.desktop",
     "nota": "Necesita un PC con GeForce o Sunshine en la misma red."},
    {"id": "steam", "nombre": "Steam", "descripcion": "Tu biblioteca de Steam.",
     "apt": [], "flatpak": None, "binarios": ["steam", "steamlink"], "desktop": "steam.desktop",
     "nota": "La Pi 5 no corre Steam de forma nativa (es ARM). Usa Moonlight o Steam Link para jugar desde tu PC, o Pi-Apps con Box64 (lento)."},
    {"id": "supertuxkart", "nombre": "SuperTuxKart", "descripcion": "Carreras de karts libres y divertidas.",
     "apt": ["supertuxkart"], "flatpak": None, "binarios": ["supertuxkart"], "desktop": "supertuxkart.desktop", "nota": ""},
    {"id": "minetest", "nombre": "Minetest", "descripcion": "Mundo de bloques libre, parecido a Minecraft.",
     "apt": ["minetest"], "flatpak": None, "binarios": ["minetest", "luanti"], "desktop": "net.minetest.Minetest.desktop", "nota": ""},
]


def _run(cmd, run=subprocess.run, timeout=10):
    try:
        r = run(cmd, capture_output=True, text=True, timeout=timeout)
        return r.returncode == 0, (r.stdout or "")
    except (OSError, subprocess.SubprocessError):
        return False, ""


def instalado(j, run=subprocess.run, which=shutil.which):
    if any(which(b) for b in j["binarios"]):
        return True
    if j["apt"] and all(_run(["dpkg-query", "-W", "-f=${Status}", p], run)[1].startswith("install ok") for p in j["apt"]):
        return True
    if j["flatpak"] and which("flatpak"):
        ok, out = _run(["flatpak", "list", "--app", "--columns=application"], run)
        return ok and j["flatpak"] in out.split()
    return False


def estado(run=subprocess.run, which=shutil.which):
    lista = []
    for j in CATALOGO:
        lista.append({"id": j["id"], "nombre": j["nombre"], "descripcion": j["descripcion"], "nota": j["nota"],
                      "instalado": instalado(j, run, which)})
    return {"juegos": lista, "comando": "sudo /opt/piker/bin/piker-gaming-instalar"}
