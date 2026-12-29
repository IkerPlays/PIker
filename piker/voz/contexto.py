"""Lo que las ordenes de voz pueden hacer en la Pi. Cada funcion usa los mismos modulos que el panel."""
import datetime
import time

from .. import actualizador, alarmas, audio, config, display, notas, reproductor, sysinfo, tiempo
from . import ordenes


class Contexto:
    def __init__(self, cp, env=None, run=None):
        self.cp, self.env = cp, env
        self.run = run

    def ahora(self):
        return datetime.datetime.now()

    def ambiente(self):
        m = config.read_json(config.state_file("sensor.json", self.env))
        if not isinstance(m, dict) or time.time() - float(m.get("ts", 0) or 0) > 600:
            return None
        return m

    def temp_cpu(self):
        return sysinfo.temp_c()

    def resumen_sistema(self):
        t, mem, dk = sysinfo.temp_c(), sysinfo.mem() or {}, sysinfo.disk() or {}
        partes = []
        if t is not None:
            partes.append("la temperatura es de %d grados" % round(t))
        if mem.get("pct") is not None:
            partes.append("la memoria está al %d por ciento" % round(mem["pct"]))
        if dk.get("pct") is not None:
            partes.append("el disco al %d por ciento" % round(dk["pct"]))
        thr = (sysinfo.throttled() or {}).get("now") or []
        if "undervolt" in thr:
            partes.append("pero la fuente de alimentación es floja")
        return ("Todo en orden: " if not thr else "Ojo: ") + ", ".join(partes) + "." if partes else "No puedo leer el estado ahora mismo."

    def resumen_dia(self):
        """«Resumen del dia»: fecha y hora, tiempo, proxima alarma, notas pendientes, ambiente y actualizaciones. Lo que no se pueda leer se salta."""
        ahora = self.ahora()
        saludo = "Buenos días" if ahora.hour < 13 else ("Buenas tardes" if ahora.hour < 21 else "Buenas noches")
        partes = ["%s. Son las %d:%02d del %s %d de %s." % (saludo, ahora.hour, ahora.minute, ordenes.DIAS[ahora.weekday()], ahora.day, ordenes.MESES[ahora.month - 1])]
        try:
            r = tiempo.obtener(self.env)
            if r["ok"]:
                partes.append(self.tiempo())
        except Exception:
            pass
        try:
            p = alarmas.siguiente(self.env, ahora.timestamp(), ahora)
            if p:
                partes.append("Lo próximo que suena es %s, dentro de %s." % (p["texto"], ordenes.hablar_duracion(p["faltan_s"])))
            else:
                partes.append("No tienes alarmas ni temporizadores.")
        except Exception:
            pass
        try:
            pend = [n for n in notas.listar(self.env) if not n["hecha"]]
            if pend:
                partes.append("Tienes %d nota%s pendiente%s: %s." % (len(pend), "" if len(pend) == 1 else "s", "" if len(pend) == 1 else "s", "; ".join(n["texto"] for n in pend[:3])))
        except Exception:
            pass
        m = self.ambiente()
        if m and m.get("temp_c") is not None:
            partes.append("En casa hay %d grados." % round(m["temp_c"]))
        try:
            n = [i for i in actualizador.leer(self.env).get("items", []) if i.get("estado") in ("pendiente", "error")]
            if n:
                partes.append("Hay %d actualización%s pendiente%s." % (len(n), "" if len(n) == 1 else "es", "" if len(n) == 1 else "s"))
        except Exception:
            pass
        return " ".join(partes)

    def temporizador(self, segundos):
        alarmas.anadir_temporizador(segundos, "Voz", self.env)

    def alarma(self, hhmm):
        """Alarma para la proxima vez que sea esa hora (se repite cada semana ese dia)."""
        ahora = self.ahora()
        h, m = int(hhmm[:2]), int(hhmm[3:])
        c = ahora.replace(hour=h, minute=m, second=0, microsecond=0)
        if c <= ahora:
            c += datetime.timedelta(days=1)
        alarmas.anadir_alarma(hhmm, [c.weekday()], "Voz", self.env)

    def parar(self):
        return alarmas.parar(self.env)

    def posponer(self):
        return alarmas.posponer(5, self.env) is not None

    def _salida(self):
        kw = {"run": self.run} if self.run else {}
        e = audio.estado(**kw)
        if not e.get("disponible"):
            return None, e.get("mensaje") or "No hay audio."
        lista = e["salidas"]
        d = next((x for x in lista if x.get("predeterminado")), lista[0] if lista else None)
        return d, "No hay ninguna salida de audio." if d is None else ""

    def volumen(self, orden):
        d, err = self._salida()
        if d is None:
            return err
        kw = {"run": self.run} if self.run else {}
        if "silencio" in orden:
            ok, msg = audio.silenciar("salida", d["nombre"], orden["silencio"], **kw)
            return ("Silenciado." if orden["silencio"] else "Sonido activado.") if ok else "No pude cambiarlo."
        if orden.get("pct") is not None:
            pct = orden["pct"]
        elif "delta" in orden:
            pct = (d.get("volumen") or 0) + orden["delta"]
        else:
            return "¿A qué volumen? Por ejemplo: volumen al cincuenta."
        pct = max(0, min(100, pct))
        ok, msg = audio.volumen("salida", d["nombre"], pct, **kw)
        return "Volumen al %d por ciento." % pct if ok else "No pude cambiar el volumen."

    def brillo(self, orden):
        actual = display.ajustes(self.cp, self.env)["brillo"]
        if orden.get("pct") is not None:
            pct = orden["pct"]
        elif "delta" in orden:
            pct = actual + orden["delta"]
        else:
            return "¿A qué brillo? Por ejemplo: brillo al cincuenta."
        pct = max(5, min(100, pct))
        display.guardar({"brillo": pct}, self.env)
        ok, msg = display.poner_brillo(pct)
        return "Brillo al %d por ciento." % pct if ok else "Guardado, pero esta pantalla no deja cambiar el brillo desde el sistema."

    def noche(self, modo):
        display.guardar({"noche": modo}, self.env)

    def nota(self, texto):
        try:
            notas.anadir(texto, self.env)
            return True
        except ValueError:
            return False

    def tiempo(self):
        r = tiempo.obtener(self.env)
        if not r["ok"]:
            return "El tiempo no está activado: puedes hacerlo en la pestaña Tiempo." if "desactivado" in r["mensaje"] else r["mensaje"]
        d = r["datos"]
        txt = "Ahora hay %d grados y está %s." % (round(d["temp_c"]), d["estado"].lower()) if d.get("temp_c") is not None else "Está %s." % d["estado"].lower()
        hoy = (d.get("dias") or [{}])[0]
        if hoy.get("lluvia_pct") is not None and hoy["lluvia_pct"] >= 40:
            txt += " Hoy hay un %d por ciento de probabilidad de lluvia." % round(hoy["lluvia_pct"])
        return txt

    def musica_buscar(self, titulo, modo):
        """«Pon la cancion X»: busca por el titulo (todas las palabras) y la reproduce, la pone a continuacion o la anade a la cola."""
        from .ordenes import normalizar
        try:
            if not reproductor.R.disponible():
                return "Falta instalar mpv para la música: sudo apt install mpv."
            palabras = normalizar(titulo).split()
            candidatas = []
            for p in reproductor.biblioteca(self.cp, self.env):
                tx = normalizar(p["titulo"] + " " + p["carpeta"])
                if palabras and all(w in tx.split() or w in tx for w in palabras):
                    candidatas.append(p)
            if not candidatas:
                return "No encuentro ninguna canción que se llame %s." % titulo
            p = min(candidatas, key=lambda x: len(x["titulo"]))
            if modo in ("siguiente", "cola") and reproductor.activo():
                reproductor.anadir([p["id"]], modo == "siguiente", self.cp, self.env)
                return "Sonará a continuación: %s." % p["titulo"] if modo == "siguiente" else "Añadida a la cola: %s." % p["titulo"]
            reproductor.reproducir([p["id"]], 0, self.cp, self.env)
            return "Pongo %s." % p["titulo"]
        except ValueError as e:
            return str(e)
        except OSError:
            return "No pude controlar la música."

    def musica(self, que):
        """Controla el reproductor de musica de PIker (el que suena en segundo plano)."""
        try:
            if not reproductor.R.disponible():
                return "Falta instalar mpv para la música: sudo apt install mpv."
            if que in ("play", "aleatorio"):
                if reproductor.activo():
                    if que == "aleatorio":
                        reproductor.poner_aleatorio(True)
                        return "Música en orden aleatorio."
                    reproductor.poner_pausa(False)
                    return "Sigue la música."
                reproductor.reproducir_todo(self.cp, self.env, aleatorio=True)
                return "Pongo música en orden aleatorio."
            if que == "cual":
                if not reproductor.activo():
                    return "No suena nada ahora mismo."
                return "Suena %s." % (reproductor.R.prop("media-title", "") or "una canción sin título")
            if not reproductor.activo():
                return "No hay música sonando."
            {"siguiente": reproductor.siguiente, "anterior": reproductor.anterior, "parar": reproductor.parar,
             "pausa": lambda: reproductor.poner_pausa(True)}[que]()
            return {"siguiente": "Siguiente canción.", "anterior": "Canción anterior.", "parar": "Música parada.", "pausa": "Música en pausa."}[que]
        except ValueError as e:
            return str(e)
        except OSError:
            return "No pude controlar la música."
