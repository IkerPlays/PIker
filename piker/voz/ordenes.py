"""Ordenes de voz en español: se entienden con reglas (sin IA), asi que son rapidas y predecibles.
`interpretar(texto)` devuelve la orden entendida; `ejecutar(orden)` la hace y devuelve lo que PIker contesta.
Por seguridad no hay ninguna orden de apagar, reiniciar ni borrar: eso se hace desde el panel."""
import datetime
import re
import unicodedata

DIAS = ("lunes", "martes", "miercoles", "jueves", "viernes", "sabado", "domingo")
MESES = ("enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre", "octubre", "noviembre", "diciembre")
UNIDADES = {"cero": 0, "un": 1, "uno": 1, "una": 1, "dos": 2, "tres": 3, "cuatro": 4, "cinco": 5, "seis": 6, "siete": 7, "ocho": 8, "nueve": 9,
            "diez": 10, "once": 11, "doce": 12, "trece": 13, "catorce": 14, "quince": 15, "dieciseis": 16, "diecisiete": 17, "dieciocho": 18,
            "diecinueve": 19, "veinte": 20, "veintiun": 21, "veintiuno": 21, "veintiuna": 21, "veintidos": 22, "veintitres": 23, "veinticuatro": 24,
            "veinticinco": 25, "veintiseis": 26, "veintisiete": 27, "veintiocho": 28, "veintinueve": 29, "treinta": 30, "cuarenta": 40,
            "cincuenta": 50, "sesenta": 60, "setenta": 70, "ochenta": 80, "noventa": 90, "cien": 100}
AYUDA = ("Puedo decirte la hora y la fecha, la temperatura y la humedad, poner temporizadores y alarmas, parar la alarma, "
         "subir o bajar el volumen y el brillo, poner música, pausarla o cambiar de canción, apuntar notas («anota comprar pan»), decirte el tiempo, darte el resumen del día, activar el modo noche y contarte el estado de la Pi. Para lo demás, se lo pregunto a la IA si está instalada.")


def normalizar(texto):
    t = unicodedata.normalize("NFKD", str(texto).lower())
    t = "".join(c for c in t if not unicodedata.combining(c))
    t = re.sub(r"[^a-z0-9: ]+", " ", t)
    return re.sub(r"\s+", " ", t).strip()


def numero(t):
    """Primer numero del texto: en cifras («15») o en palabras («quince», «treinta y cinco»). None si no hay."""
    m = re.search(r"\b\d+\b", t)
    if m:
        return int(m.group())
    pal = t.split()
    for i, p in enumerate(pal):
        if p in UNIDADES:
            v = UNIDADES[p]
            if v in (20, 30, 40, 50, 60, 70, 80, 90) and i + 2 < len(pal) + 0 and pal[i + 1] == "y" and i + 2 < len(pal) and pal[i + 2] in UNIDADES and UNIDADES[pal[i + 2]] < 10:
                v += UNIDADES[pal[i + 2]]
            return v
    return None


def duracion(t):
    """Segundos de «5 minutos», «media hora», «una hora y media», «30 segundos»... None si no hay."""
    if re.search(r"\bmedia hora\b", t) and not re.search(r"\b(una|1|dos|2|tres|3) horas? y media\b", t):
        return 1800
    if "cuarto de hora" in t:
        return 900
    total = 0
    visto = False
    for m in re.finditer(r"(\b\w+\b)(?: y (\w+))? (hora|horas|minuto|minutos|min|segundo|segundos|seg)\b", t):
        n = numero(m.group(1) + (" y " + m.group(2) if m.group(2) else ""))
        if n is None:
            continue
        unidad = m.group(3)
        total += n * (3600 if unidad.startswith("hora") else 60 if unidad.startswith("min") else 1)
        visto = True
    if visto and re.search(r"\by media\b", t) and re.search(r"horas?\b", t):
        total += 1800
    return total if visto and total > 0 else None


def hora_de(t):
    """Hora de «a las 7:30», «a las ocho y media», «a las 9 de la noche», «a las seis menos cuarto». Devuelve (h, m) o None."""
    m = re.search(r"\ba las? (\d{1,2}):(\d{2})\b", t)
    if m:
        h, mi = int(m.group(1)), int(m.group(2))
    else:
        m = re.search(r"\ba las? (\w+)(?: (y media|y cuarto|menos cuarto|y (\w+)))?", t)
        if not m:
            return None
        h = numero(m.group(1))
        if h is None:
            return None
        extra, mi = m.group(2) or "", 0
        if extra == "y media":
            mi = 30
        elif extra == "y cuarto":
            mi = 15
        elif extra == "menos cuarto":
            h, mi = h - 1, 45
        elif m.group(3):
            n = numero(m.group(3))
            mi = n if n is not None else 0
    tarde = re.search(r"\b(de la tarde|de la noche|pm)\b", t)
    if tarde and 1 <= h < 12:
        h += 12
    if re.search(r"\bde la madrugada\b", t) and h == 12:
        h = 0
    if not (0 <= h <= 23 and 0 <= mi <= 59):
        return None
    return h, mi


def interpretar(texto):
    t = normalizar(texto)
    if not t:
        return None
    if re.search(r"^(que|cual)\b.*\b(suena|cancion es|esta sonando)\b", t) or re.match(r"^como se llama (esta|la) cancion\b", t):
        return {"accion": "musica", "que": "cual"}
    m = re.match(r"^(?:pon|ponme|reproduce|reproduceme|toca|anade|agrega|mete)\s+(?:la\s+)?(?:cancion|tema)\s+(.+)$", t)
    if m:                                                     # «pon la canción X», «añade la canción X a la cola», «... a continuación»
        resto = m.group(1)
        modo = "ahora"
        if re.search(r"\b(a continuacion|despues|a seguir|la siguiente|siguiente)\s*$", resto):
            modo = "siguiente"
            resto = re.sub(r"\s*\b(a continuacion|despues|a seguir|la siguiente|siguiente)\s*$", "", resto)
        elif re.search(r"\b(a|en) la cola\s*$", resto) or t.startswith(("anade", "agrega", "mete")):
            modo = "cola"
            resto = re.sub(r"\s*\b(a|en) la cola\s*$", "", resto)
        resto = resto.strip()
        if resto:
            return {"accion": "musica", "que": "buscar", "titulo": resto[:80], "modo": modo}
    if re.search(r"\b(musica|cancion|canciones)\b", t) and not re.search(r"\b(volumen|brillo|alarma|temporizador|nota)\b", t) \
            and not re.match(r"^(anota|apunta|apuntame|anotame|recuerdame)\b", t):
        if re.search(r"\b(siguiente|salta|otra|proxima|cambia)\b", t):
            return {"accion": "musica", "que": "siguiente"}
        if re.search(r"\b(anterior|atras|previa|vuelve)\b", t):
            return {"accion": "musica", "que": "anterior"}
        if re.search(r"\b(para|parar|detener|deten|apaga|quita|termina)\b", t):
            return {"accion": "musica", "que": "parar"}
        if re.search(r"\b(pausa|pausar|pausala)\b", t):
            return {"accion": "musica", "que": "pausa"}
        if re.search(r"\baleatori\w*", t):
            return {"accion": "musica", "que": "aleatorio"}
        return {"accion": "musica", "que": "play"}
    if re.search(r"\b(para|parar|apaga|quita|silencia|cancela)\b.*\b(alarma|temporizador|timbre)\b|^(para|silencio|basta|callate)$", t) and "volumen" not in t:
        return {"accion": "parar_alarma"}
    if re.search(r"\bpospon\w*|\bdespues\b.*\balarma|cinco minutos mas", t):
        return {"accion": "posponer"}
    if re.search(r"\b(temporizador|cuenta atras|avisame en|avisame dentro de)\b", t) or re.search(r"\bpon\w* (un |una )?(\w+ )?(minutos?|segundos?|horas?)\b", t):
        d = duracion(t)
        return {"accion": "temporizador", "segundos": d} if d else {"accion": "temporizador", "segundos": None}
    if re.search(r"\b(alarma|despiert\w+|levant\w+)\b", t):
        h = hora_de(t)
        return {"accion": "alarma", "hora": h}
    if re.search(r"\bmodo noche\b|\bpantalla (de )?noche\b", t):
        quitar = re.search(r"\b(desactiva|quita|apaga|sin|fuera|no quiero|deja de)\b", t)
        return {"accion": "noche", "modo": "off" if quitar else ("auto" if "autom" in t else "on")}
    if re.search(r"\bbrillo\b", t):
        n = numero(t)
        if re.search(r"\b(al|a|en) (maximo|tope)\b|\bmaximo\b", t):
            return {"accion": "brillo", "pct": 100}
        if n is not None and re.search(r"\b(al|a|en|pon\w*)\b", t) and not re.search(r"\b(sube|baja|aumenta|reduce|disminuye)\b", t):
            return {"accion": "brillo", "pct": n}
        if re.search(r"\b(sube|aumenta|mas|mayor)\b", t):
            return {"accion": "brillo", "delta": 20}
        if re.search(r"\b(baja|reduce|disminuye|menos|menor)\b", t):
            return {"accion": "brillo", "delta": -20}
        return {"accion": "brillo", "pct": None}
    if re.search(r"\b(volumen|sonido)\b|\bmas (alto|fuerte)\b|\bmas (bajo|suave)\b|\bsilencia\w*|\bmutea\w*|\bquita el sonido", t):
        n = numero(t)
        if re.search(r"\b(silencia\w*|mutea\w*|quita el sonido)\b", t) or re.search(r"\bsin sonido\b", t):
            return {"accion": "volumen", "silencio": True}
        if re.search(r"\b(activa|quita el silencio|con sonido)\b", t) and "silencio" in t:
            return {"accion": "volumen", "silencio": False}
        if n is not None and not re.search(r"\b(sube|baja|aumenta|reduce)\b", t):
            return {"accion": "volumen", "pct": n}
        if re.search(r"\b(sube|aumenta|mas alto|mas fuerte|mayor)\b", t):
            return {"accion": "volumen", "delta": 10}
        if re.search(r"\b(baja|reduce|mas bajo|mas suave|menor|disminuye)\b", t):
            return {"accion": "volumen", "delta": -10}
        return {"accion": "volumen", "pct": None}
    m = re.match(r"^(anota|apunta|apuntame|anotame|recuerdame|nota)\b[: ]*(que )?(.+)$", t)
    if m and len(m.group(3)) > 1:
        return {"accion": "nota", "texto": m.group(3)}
    if re.search(r"\bque tiempo (hace|hara)\b|\bva a llover\b|\bllover\b|\bparaguas\b|\bprevision\b", t):
        return {"accion": "tiempo"}
    if re.search(r"\bhumedad\b", t):
        return {"accion": "ambiente", "que": "humedad"}
    if re.search(r"\bpresion\b", t):
        return {"accion": "ambiente", "que": "presion"}
    if re.search(r"\btemperatura\b|\bcuantos grados\b|\bhace (frio|calor)\b", t):
        if re.search(r"\b(cpu|procesador|raspberry|pi|placa|sistema|chip)\b", t):
            return {"accion": "temp_cpu"}
        return {"accion": "ambiente", "que": "temperatura"}
    if re.search(r"\b(estado|como (esta|va|andas)|que tal)\b.*\b(sistema|raspberry|pi|placa|todo)\b|\bsalud\b", t):
        return {"accion": "sistema"}
    if re.search(r"\bque hora\b|\bdime la hora\b|\bla hora\b|\bhora es\b", t):
        return {"accion": "hora"}
    if re.search(r"\bresumen\b.*\b(dia|hoy|manana)\b|\bque tengo (hoy|para hoy)\b|\bempieza(r)? el dia\b|\bdame el resumen\b|^resumen$", t):
        return {"accion": "resumen"}
    if re.search(r"\bque dia\b|\bla fecha\b|\ba cuantos estamos\b|\bque fecha\b", t):
        return {"accion": "fecha"}
    if re.search(r"\b(apaga|apagar|reinicia|reiniciar)\b.*\b(pi|raspberry|sistema|ordenador|todo|equipo)\b", t):
        return {"accion": "peligro"}
    if re.search(r"\bque (puedes|sabes) hacer\b|\bayuda\b|\bque ordenes\b", t):
        return {"accion": "ayuda"}
    if re.fullmatch(r"(hola|buenas|buenos dias|buenas tardes|buenas noches|hey|ey)( piker)?", t):
        return {"accion": "saludo"}
    return None


def quitar_nombre(texto):
    """Quita el nombre de la asistente al principio («PIker, pon un temporizador...»)."""
    return re.sub(r"^\s*(oye |hey |ey )?(piker|piquer|piker|piquer|paiker)[ ,.:!]*", "", str(texto), flags=re.I)


def ejecutar(orden, ctx):
    """ctx = objeto con las funciones del sistema (hora, ambiente, alarmas...). Devuelve el texto de respuesta."""
    a = orden["accion"]
    ahora = ctx.ahora()
    if a == "hora":
        return "Son las %d:%02d." % (ahora.hour, ahora.minute)
    if a == "resumen":
        return ctx.resumen_dia()
    if a == "fecha":
        return "Hoy es %s %d de %s de %d." % (DIAS[ahora.weekday()], ahora.day, MESES[ahora.month - 1], ahora.year)
    if a == "ambiente":
        m = ctx.ambiente()
        if not m:
            return "No tengo lectura del sensor ahora mismo."
        if orden["que"] == "humedad":
            return "La humedad es del %d por ciento." % round(m["hum_pct"]) if m.get("hum_pct") is not None else "No tengo la humedad."
        if orden["que"] == "presion":
            return "La presión es de %d hectopascales." % round(m["pres_hpa"]) if m.get("pres_hpa") is not None else "No tengo la presión."
        return "Hay %.1f grados." % m["temp_c"] if m.get("temp_c") is not None else "No tengo la temperatura."
    if a == "nota":
        return "Anotado." if ctx.nota(orden["texto"]) else "No pude guardar la nota."
    if a == "tiempo":
        return ctx.tiempo()
    if a == "temp_cpu":
        t = ctx.temp_cpu()
        return "La Raspberry está a %d grados." % round(t) if t is not None else "No puedo leer la temperatura de la Raspberry."
    if a == "sistema":
        return ctx.resumen_sistema()
    if a == "temporizador":
        if not orden["segundos"]:
            return "¿De cuánto tiempo? Por ejemplo: pon un temporizador de cinco minutos."
        s = orden["segundos"]
        if s > 86400:
            return "El máximo es de un día."
        ctx.temporizador(s)
        return "Temporizador de %s en marcha." % hablar_duracion(s)
    if a == "alarma":
        if not orden["hora"]:
            return "¿A qué hora? Por ejemplo: despiértame a las siete y media."
        h, m = orden["hora"]
        ctx.alarma("%02d:%02d" % (h, m))
        return "Alarma puesta a las %d:%02d." % (h, m)
    if a == "parar_alarma":
        return "Hecho." if ctx.parar() else "No hay ninguna alarma sonando."
    if a == "posponer":
        return "Pospuesta cinco minutos." if ctx.posponer() else "No hay ninguna alarma sonando."
    if a == "musica":
        if orden["que"] == "buscar":
            return ctx.musica_buscar(orden["titulo"], orden.get("modo", "ahora"))
        return ctx.musica(orden["que"])
    if a == "volumen":
        return ctx.volumen(orden)
    if a == "brillo":
        return ctx.brillo(orden)
    if a == "noche":
        ctx.noche(orden["modo"])
        return {"on": "Modo noche activado.", "off": "Modo noche desactivado.", "auto": "Modo noche automático."}[orden["modo"]]
    if a == "peligro":
        return "Por seguridad, apagar o reiniciar se hace desde la pestaña Sistema del panel."
    if a == "ayuda":
        return AYUDA
    if a == "saludo":
        return "Hola. ¿En qué te ayudo?"
    return "No lo he entendido."


def hablar_duracion(s):
    h, resto = divmod(int(s), 3600)
    m, seg = divmod(resto, 60)
    partes = []
    if h:
        partes.append("%d hora%s" % (h, "" if h == 1 else "s"))
    if m:
        partes.append("%d minuto%s" % (m, "" if m == 1 else "s"))
    if seg:
        partes.append("%d segundo%s" % (seg, "" if seg == 1 else "s"))
    return " y ".join(partes)
