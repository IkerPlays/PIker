"""Dibujo de las paginas de la OLED (blanco sobre negro, 1 bit). Funciona con 128x64 y 128x32.

Fuentes: DejaVu si esta (viene con Raspberry Pi OS con escritorio), si no la de Pillow, y si no es escalable
la hora grande se dibuja ampliando pixeles.
"""
import os

from PIL import Image, ImageDraw, ImageFont

W = 128
DEJAVU = ("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf")
DIAS = ("lun", "mar", "mié", "jue", "vie", "sáb", "dom")
MESES = ("ene", "feb", "mar", "abr", "may", "jun", "jul", "ago", "sep", "oct", "nov", "dic")
_cache = {}


def fuente(px):
    if px in _cache:
        return _cache[px]
    f = None
    for ruta in DEJAVU:
        if os.path.exists(ruta):
            try:
                f = ImageFont.truetype(ruta, px)
                break
            except OSError:
                pass
    if f is None:
        try:
            f = ImageFont.load_default(size=px)
        except TypeError:                                         # Pillow antiguo: solo la de 8 px
            f = ImageFont.load_default()
    _cache[px] = f
    return f


def _ancho(d, s, f):
    return d.textlength(s, font=f)


def texto(d, x, y, s, f, fill=1, derecha=False, centro=False):
    w = _ancho(d, s, f)
    if derecha:
        x = x - w
    elif centro:
        x = x - w / 2
    d.text((int(x), int(y)), s, font=f, fill=fill)


def fmt_uptime(s):
    if s is None:
        return "--"
    d, rem = divmod(int(s), 86400)
    h, rem = divmod(rem, 3600)
    return "%dd %dh" % (d, h) if d else "%dh %02dm" % (h, rem // 60)


def _pct(v):
    return "--" if v is None else "%d%%" % round(v)


def barra(d, x, y, w, h, pct):
    d.rectangle([x, y, x + w - 1, y + h - 1], outline=1)
    if pct:
        ancho = max(1, int((w - 2) * min(100, max(0, pct)) / 100))
        d.rectangle([x + 1, y + 1, x + ancho, y + h - 2], fill=1)


def _hora_grande(img, d, texto_hora, alto):
    """Hora en grande. Si la fuente no escala, se dibuja a 8 px y se amplia sin suavizar."""
    f = fuente(alto)
    h_real = d.textbbox((0, 0), "0", font=f)[3]
    if h_real >= alto * 0.6:
        return f, 1
    return fuente(8), max(2, alto // 8)


def pagina_reloj(data, now, size):
    W_, H = size
    img = Image.new("1", size, 0)
    d = ImageDraw.Draw(img)
    hhmm = now.strftime("%H:%M")
    if H >= 64:
        f, k = _hora_grande(img, d, hhmm, 30)
        if k == 1:
            texto(d, W_ // 2, 4, hhmm, f, centro=True)
        else:
            tmp = Image.new("1", (int(_ancho(d, hhmm, f)) + 2, 10), 0)
            ImageDraw.Draw(tmp).text((0, 0), hhmm, font=f, fill=1)
            big = tmp.resize((tmp.width * k, tmp.height * k), Image.NEAREST)
            img.paste(big, ((W_ - big.width) // 2, 4))
        fs = fuente(10)
        texto(d, W_ // 2, 40, "%s %d %s" % (DIAS[now.weekday()], now.day, MESES[now.month - 1]), fs, centro=True)
        texto(d, W_ // 2, 52, data.get("ip") or "sin red", fs, centro=True)
    else:
        f, k = _hora_grande(img, d, hhmm, 24)
        if k == 1:
            texto(d, 2, 3, hhmm, f)
        else:
            tmp = Image.new("1", (int(_ancho(d, hhmm, f)) + 2, 10), 0)
            ImageDraw.Draw(tmp).text((0, 0), hhmm, font=f, fill=1)
            img.paste(tmp.resize((tmp.width * 2, tmp.height * 2), Image.NEAREST), (2, 6))
        fs = fuente(10)
        texto(d, W_ - 2, 6, DIAS[now.weekday()], fs, derecha=True)
        texto(d, W_ - 2, 18, "%d %s" % (now.day, MESES[now.month - 1]), fs, derecha=True)
    return img


def _filas_sistema(data):
    t = data.get("temp_c")
    mem, dk = data.get("mem") or {}, data.get("disk") or {}
    return [("CPU", data.get("cpu_pct"), "" if t is None else "%d°C" % round(t)),
            ("RAM", mem.get("pct"), ""), ("DSK", dk.get("pct"), "")]


def pagina_sistema(data, now, size):
    W_, H = size
    img = Image.new("1", size, 0)
    d = ImageDraw.Draw(img)
    f = fuente(10)
    thr = (data.get("throttled") or {}).get("now") or []
    filas = _filas_sistema(data)
    aviso = "!FUENTE FLOJA" if "undervolt" in thr else ("!CPU LIMITADA" if "throttled" in thr or "soft_temp" in thr else "")
    if H < 64:
        filas = filas[:2]
    alto = (H - (15 if aviso and H >= 64 else 0)) // len(filas)
    for i, (n, pct, extra) in enumerate(filas):
        y = i * alto + 1
        texto(d, 0, y, n, f)
        barra(d, 28, y + 2, 52, 7, pct)
        texto(d, W_ - 1, y, extra or _pct(pct), f, derecha=True)
    if aviso and H >= 64:
        texto(d, W_ // 2, H - 14, aviso, f, centro=True)
    return img


def pagina_red(data, now, size):
    W_, H = size
    img = Image.new("1", size, 0)
    d = ImageDraw.Draw(img)
    f, fs = fuente(12), fuente(10)
    texto(d, 0, 1, data.get("ip") or "sin red", f)
    if H >= 64:
        texto(d, 0, 18, recortar(d, data.get("host") or "", fs, W_), fs)
        texto(d, 0, 32, "Encendida", fs)
        texto(d, W_ - 1, 32, fmt_uptime(data.get("uptime_s")), fs, derecha=True)
        texto(d, 0, 46, "Disco libre", fs)
        dk = data.get("disk")
        texto(d, W_ - 1, 46, "--" if not dk else "%.0f GB" % dk["free_gb"], fs, derecha=True)
    else:
        texto(d, 0, 17, "Enc. " + fmt_uptime(data.get("uptime_s")), fs)
    return img


def pagina_ambiente(data, now, size):
    W_, H = size
    img = Image.new("1", size, 0)
    d = ImageDraw.Draw(img)
    s = data.get("sensor") or {}
    f, fs = fuente(22 if H >= 64 else 16), fuente(10)
    if s.get("temp_c") is None:
        texto(d, W_ // 2, H // 2 - 6, "Sin sensor", fuente(12), centro=True)
        return img
    texto(d, 2, 2, "%.1f°C" % s["temp_c"], f)
    if H >= 64:
        texto(d, 2, 34, "Humedad", fs)
        texto(d, W_ - 2, 34, "--" if s.get("hum_pct") is None else "%.0f%%" % s["hum_pct"], fs, derecha=True)
        texto(d, 2, 48, "Presión", fs)
        texto(d, W_ - 2, 48, "--" if s.get("pres_hpa") is None else "%.0f hPa" % s["pres_hpa"], fs, derecha=True)
    else:
        texto(d, W_ - 2, 4, "--" if s.get("hum_pct") is None else "%.0f%%" % s["hum_pct"], fs, derecha=True)
        texto(d, W_ - 2, 18, "--" if s.get("pres_hpa") is None else "%.0f hPa" % s["pres_hpa"], fs, derecha=True)
    return img


def recortar(d, s, f, ancho):
    """Acorta un texto con «...» para que quepa en `ancho` px (se nota que hay mas, en vez de cortarlo a medias)."""
    s = str(s)
    if _ancho(d, s, f) <= ancho:
        return s
    while len(s) > 1 and _ancho(d, s + "...", f) > ancho:
        s = s[:-1]
    return s.rstrip() + "..."


def partir(texto_largo, d, f, ancho):
    """Reparte un texto en lineas que quepan en `ancho` px."""
    lineas, actual = [], ""
    for palabra in str(texto_largo).split():
        prueba = (actual + " " + palabra).strip()
        if _ancho(d, prueba, f) <= ancho or not actual:
            actual = prueba
        else:
            lineas.append(actual)
            actual = palabra
    if actual:
        lineas.append(actual)
    return lineas


def pagina_aviso(texto_aviso, size):
    W_, H = size
    img = Image.new("1", size, 1)                         # aviso a pantalla completa: fondo blanco, texto negro
    d = ImageDraw.Draw(img)
    f = fuente(12 if H >= 64 else 10)
    lineas = partir(texto_aviso, d, f, W_ - 8)[: max(1, H // 14)]
    y = (H - len(lineas) * 14) // 2
    for l in lineas:
        texto(d, W_ // 2, y, l, f, fill=0, centro=True)
        y += 14
    return img


def _barras_senal(d, x, y, pct):
    """Icono de cobertura: 4 barras que suben."""
    n = 0 if pct is None else (4 if pct >= 75 else 3 if pct >= 50 else 2 if pct >= 25 else 1)
    for i in range(4):
        h = 4 + i * 4
        caja = [x + i * 7, y + 16 - h, x + i * 7 + 4, y + 15]
        if i < n:
            d.rectangle(caja, fill=1)
        else:
            d.rectangle(caja, outline=1)


def pagina_wifi(data, now, size):
    W_, H = size
    img = Image.new("1", size, 0)
    d = ImageDraw.Draw(img)
    w = data.get("wifi")
    f, fs = fuente(12), fuente(10)
    if not w:
        texto(d, W_ // 2, H // 2 - 7, "Sin Wi-Fi", f, centro=True)
        return img
    _barras_senal(d, 2, 2, w.get("senal"))
    texto(d, W_ - 2, 4, "%d%%" % w.get("senal", 0), f, derecha=True)
    texto(d, 2, 24 if H >= 64 else 18, recortar(d, w.get("ssid", ""), f, W_ - 4), f)
    if H >= 64:
        texto(d, 2, 42, data.get("ip") or "sin IP", fs)
    return img


def pagina_bluetooth(data, now, size):
    """Dispositivos Bluetooth conectados (hasta 3)."""
    W_, H = size
    img = Image.new("1", size, 0)
    d = ImageDraw.Draw(img)
    f, fs = fuente(12), fuente(10)
    bt = data.get("bluetooth")
    if bt is None:
        texto(d, W_ // 2, H // 2 - 7, "Sin Bluetooth", f, centro=True)
        return img
    texto(d, 2, 0, "Bluetooth", f)
    y = 18 if H >= 64 else 14
    if not bt:
        texto(d, 2, y, "Nada conectado", fs)
        return img
    for nombre in bt[: (3 if H >= 64 else 1)]:
        texto(d, 2, y, recortar(d, nombre, fs, W_ - 4), fs)
        y += 13
    return img


def _serie(d, serie, caja):
    x0, y0, x1, y1 = caja
    lo, hi = min(serie), max(serie)
    if hi - lo < 1:
        lo, hi = lo - 0.5, hi + 0.5
    n = len(serie)
    pts = [(x0 + (x1 - x0) * i / max(1, n - 1), y1 - (y1 - y0) * (v - lo) / (hi - lo)) for i, v in enumerate(serie)]
    d.line(pts, fill=1, width=1)
    d.line([(x0, y0), (x0, y1), (x1, y1)], fill=1)
    return lo, hi


def pagina_grafica(data, now, size):
    W_, H = size
    img = Image.new("1", size, 0)
    d = ImageDraw.Draw(img)
    serie = [v for v in (data.get("serie") or []) if v is not None]
    fs = fuente(10)
    if len(serie) < 2:
        texto(d, W_ // 2, H // 2 - 6, "Sin historial", fuente(12), centro=True)
        return img
    top = 12 if H >= 64 else 0
    if H >= 64:
        texto(d, 0, 0, "Temp 24 h", fs)
    lo, hi = _serie(d, serie, [22, top + 2, W_ - 2, H - 4])
    texto(d, 20, top - 1 if H >= 64 else 0, "%.0f" % hi, fs, derecha=True)
    texto(d, 20, H - 13, "%.0f" % lo, fs, derecha=True)
    return img


def fmt_faltan(s):
    s = max(0, int(s))
    if s >= 3600:
        return "%d:%02d h" % (s // 3600, s % 3600 // 60)
    return "%d:%02d" % (s // 60, s % 60)


def pagina_alarmas(data, now, size):
    W_, H = size
    img = Image.new("1", size, 0)
    d = ImageDraw.Draw(img)
    p = data.get("proxima")
    fs = fuente(10)
    if not p:
        texto(d, W_ // 2, H // 2 - 7, "Sin alarmas", fuente(12), centro=True)
        return img
    f = fuente(26 if H >= 64 else 18)
    texto(d, W_ // 2, 2 if H >= 64 else 0, fmt_faltan(p["faltan_s"]), f, centro=True)
    texto(d, W_ // 2, H - 14, recortar(d, p.get("texto", ""), fs, W_ - 4), fs, centro=True)
    return img


def pagina_salud(data, now, size):
    W_, H = size
    img = Image.new("1", size, 0)
    d = ImageDraw.Draw(img)
    s = data.get("salud") or {}
    alertas = s.get("alertas") or []
    f, fs = fuente(12), fuente(10)
    if not alertas:
        texto(d, W_ // 2, H // 2 - 7, "Todo bien", f, centro=True)
        return img
    if H >= 64:
        texto(d, 2, 0, "ATENCION" if s.get("nivel") == "critico" else "Aviso", f)
    y = 15 if H >= 64 else 2
    cupo = max(1, (H - y) // 11)
    lineas = []
    for a in alertas:
        for i, l in enumerate(partir(a["texto"], d, fs, W_ - 10)):
            lineas.append(("- " if i == 0 else "  ") + l)
    if len(lineas) > cupo:
        lineas = lineas[:cupo]
        lineas[-1] = recortar(d, lineas[-1].rstrip() + " ...", fs, W_ - 4)
    for l in lineas:
        texto(d, 2, y, l, fs)
        y += 11
    return img


def aviso_parpadeante(texto_aviso, size, segundo):
    """Alarma sonando: la pantalla alterna entre blanco y negro cada segundo para que se note desde lejos."""
    img = pagina_aviso(texto_aviso, size)
    if segundo % 2:
        from PIL import ImageOps
        img = ImageOps.invert(img.convert("L")).convert("1")
    return img


def pagina_actualizaciones(data, now, size):
    """Que hay por actualizar (o que se esta instalando). Solo se muestra cuando hay algo."""
    W_, H = size
    img = Image.new("1", size, 0)
    d = ImageDraw.Draw(img)
    a = data.get("actualizaciones") or {}
    items = [i for i in a.get("items", []) if i.get("estado") in ("pendiente", "aplicando", "error")]
    fs = fuente(10)
    if a.get("fase") == "aplicando":
        titulo = "Instalando..."
    elif any(i.get("estado") == "error" for i in items):
        titulo = "Fallo al actualizar"
    else:
        titulo = "%d actualizacion%s" % (len(items), "" if len(items) == 1 else "es")
    texto(d, W_ // 2, 0 if H < 64 else 3, recortar(d, titulo, fuente(12), W_ - 4), fuente(12), centro=True)
    nombres = ", ".join(str(i.get("nombre", "")) for i in items) or "-"
    lineas = partir(nombres, d, fs, W_ - 8)[: max(1, (H - 18) // 11)]
    for n, l in enumerate(lineas):
        texto(d, W_ // 2, 18 + n * 11 if H >= 64 else 14 + n * 10, l, fs, centro=True)
    return img


PAGINAS = {"reloj": pagina_reloj, "sistema": pagina_sistema, "red": pagina_red, "ambiente": pagina_ambiente,
           "wifi": pagina_wifi, "bluetooth": pagina_bluetooth, "grafica": pagina_grafica, "alarmas": pagina_alarmas, "salud": pagina_salud, "actualizaciones": pagina_actualizaciones}


def render(nombre, data, now, size=(128, 64), desplazar=(0, 0)):
    img = PAGINAS[nombre](data, now, size)
    if desplazar != (0, 0):                               # pequeño movimiento para que no se queme siempre el mismo pixel
        out = Image.new("1", size, 0)
        out.paste(img, desplazar)
        return out
    return img


def preview(img, escala=4, ruta="oled.png"):
    img.convert("L").resize((img.width * escala, img.height * escala), Image.NEAREST).save(ruta)
    return ruta
