"""Deteccion de movimiento con la camara: compara fotos seguidas y, si cambian mucho, guarda una foto y avisa en la OLED.
Es opcional (apagada por defecto) y todo queda en esta Pi."""
import io
import threading
import time

from . import camara, config, sucesos

CADA_S = 4                      # una comparacion cada pocos segundos (la camara no necesita mas)
ENFRIAMIENTO_S = 30             # tras un aviso no vuelve a avisar hasta pasado este tiempo
MAX_EVENTOS = 50
SENSIBILIDADES = {"baja": 18.0, "media": 9.0, "alta": 4.0}      # % de pixeles distintos que cuenta como movimiento
HILO = {"stop": threading.Event(), "hilo": None}


def diferencia(a, b):
    """Porcentaje (0-100) de pixeles que han cambiado de forma notable entre dos JPEG. None si no se pueden leer."""
    try:
        from PIL import Image, ImageChops
        ia = Image.open(io.BytesIO(a)).convert("L").resize((64, 48))
        ib = Image.open(io.BytesIO(b)).convert("L").resize((64, 48))
    except Exception:
        return None
    d = ImageChops.difference(ia, ib).point(lambda v: 255 if v > 28 else 0)       # ignora el ruido suave del sensor
    return 100.0 * sum(1 for v in d.getdata() if v) / (64 * 48)


def _ruta(env=None):
    return config.state_file("movimiento.json", env)


def ajustes(env=None):
    d = config.read_json(_ruta(env), {}) or {}
    return {"activo": d.get("activo") is True, "sensibilidad": d.get("sensibilidad") if d.get("sensibilidad") in SENSIBILIDADES else "media",
            "eventos": [e for e in d.get("eventos", []) if isinstance(e, dict)][-MAX_EVENTOS:]}


def guardar(activo=None, sensibilidad=None, env=None):
    a = ajustes(env)
    if activo is not None:
        a["activo"] = bool(activo)
    if sensibilidad is not None:
        if sensibilidad not in SENSIBILIDADES:
            raise ValueError("sensibilidad debe ser baja, media o alta")
        a["sensibilidad"] = sensibilidad
    config.write_json(_ruta(env), a)
    return a


def registrar_evento(foto, pct, env=None, ahora=None):
    a = ajustes(env)
    a["eventos"].append({"ts": round(ahora or time.time()), "foto": foto, "pct": round(pct, 1)})
    a["eventos"] = a["eventos"][-MAX_EVENTOS:]
    config.write_json(_ruta(env), a)
    sucesos.anadir("movimiento", "Movimiento detectado (%d %% de la imagen)" % round(pct), env, ahora)


def paso(previa, env=None, ahora=None, foto_ahora=camara.foto_al_momento, guardar_foto=camara.guardar_foto, ultimo_aviso=0.0):
    """Una comparacion. Devuelve (frame_nuevo, hubo_aviso). `previa` es el JPEG anterior (o None la primera vez)."""
    ahora = ahora or time.time()
    ok, frame = foto_ahora()
    if not ok:
        return previa, False
    if previa is None:
        return frame, False
    pct = diferencia(previa, frame)
    umbral = SENSIBILIDADES[ajustes(env)["sensibilidad"]]
    if pct is None or pct < umbral or ahora - ultimo_aviso < ENFRIAMIENTO_S:
        return frame, False
    ok, nombre = guardar_foto(env)
    registrar_evento(nombre if ok else None, pct, env, ahora)
    config.write_json(config.state_file("oled-aviso.json", env), {"texto": "Movimiento detectado", "hasta": ahora + 8})
    return frame, True


def _bucle(env):
    previa, ultimo = None, 0.0
    while not HILO["stop"].is_set():
        if not ajustes(env)["activo"]:
            previa = None
            HILO["stop"].wait(CADA_S)
            continue
        try:
            previa, aviso = paso(previa, env, ultimo_aviso=ultimo)
            if aviso:
                ultimo = time.time()
        except Exception:                                  # una camara que falla no debe tumbar el servidor
            previa = None
        HILO["stop"].wait(CADA_S)


def arrancar(env=None):
    """Hilo en segundo plano: no hace nada hasta que se activa desde el panel."""
    if HILO["hilo"] and HILO["hilo"].is_alive():
        return
    HILO["stop"].clear()
    HILO["hilo"] = threading.Thread(target=_bucle, args=(env,), daemon=True)
    HILO["hilo"].start()
