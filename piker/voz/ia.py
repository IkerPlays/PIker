"""IA local con Ollama (en esta misma Pi). Solo contesta con texto: nunca ejecuta nada.
Por privacidad solo se admite una direccion local; nada sale a internet."""
import json
import urllib.error
import urllib.parse
import urllib.request

LOCALES = ("127.0.0.1", "localhost", "::1")
SISTEMA = ("Eres PIker, el asistente de una Raspberry Pi 5. Responde siempre en español, en una o dos frases cortas, "
           "sin listas ni formato, como si hablaras en voz alta. Si no sabes algo, dilo. Datos actuales: {contexto}")


def url_valida(url):
    try:
        u = urllib.parse.urlparse(url)
    except ValueError:
        return False
    return u.scheme == "http" and (u.hostname or "") in LOCALES and (u.port or 80) in range(1, 65536)


def disponible(url, abrir=urllib.request.urlopen):
    if not url_valida(url):
        return False
    try:
        with abrir(url.rstrip("/") + "/api/tags", timeout=1.5) as r:
            return r.status == 200
    except (OSError, ValueError):
        return False


def preguntar(texto, url, modelo, contexto="", abrir=urllib.request.urlopen, timeout=90):
    """Devuelve (ok, respuesta o mensaje de error)."""
    if not url_valida(url):
        return False, "La IA solo puede estar en esta misma Pi (127.0.0.1)."
    cuerpo = json.dumps({"model": modelo, "stream": False, "options": {"num_predict": 160, "temperature": 0.4},
                         "messages": [{"role": "system", "content": SISTEMA.format(contexto=contexto or "ninguno")},
                                      {"role": "user", "content": str(texto)[:500]}]}).encode()
    req = urllib.request.Request(url.rstrip("/") + "/api/chat", data=cuerpo, method="POST", headers={"Content-Type": "application/json"})
    try:
        with abrir(req, timeout=timeout) as r:
            d = json.loads(r.read().decode("utf-8", "replace"))
    except urllib.error.HTTPError as e:
        return False, "Ollama contestó con un error (%d): ¿está descargado el modelo %s?" % (e.code, modelo)
    except (OSError, ValueError):
        return False, "No puedo hablar con Ollama. ¿Está instalado y arrancado?"
    t = ((d.get("message") or {}).get("content") or "").strip() if isinstance(d, dict) else ""
    return (True, t[:800]) if t else (False, "La IA no contestó nada.")
