"""Une todo: texto -> orden por reglas -> (si no la entiende) IA local -> respuesta."""
from .. import config
from . import ia, ordenes


def ordenar(texto, cp, ctx, preguntar=ia.preguntar):
    """Devuelve {"entendido", "accion", "respuesta", "fuente"}. Nunca lanza: los errores van en la respuesta."""
    texto = str(texto or "").strip()[:500]
    if not texto:
        return {"entendido": False, "accion": None, "respuesta": "No he oído nada.", "fuente": "reglas"}
    o = ordenes.interpretar(ordenes.quitar_nombre(texto))
    if o:
        try:
            return {"entendido": True, "accion": o["accion"], "respuesta": ordenes.ejecutar(o, ctx), "fuente": "reglas"}
        except Exception:                                   # una orden que falla no debe romper el asistente
            return {"entendido": True, "accion": o["accion"], "respuesta": "No he podido hacerlo.", "fuente": "reglas"}
    if config.get_bool(cp, "voz", "ia"):
        t = ctx.ahora()
        contexto = "son las %d:%02d" % (t.hour, t.minute)
        m = ctx.ambiente()
        if m and m.get("temp_c") is not None:
            contexto += "; temperatura ambiente %.1f grados" % m["temp_c"]
        ok, r = preguntar(texto, config.get(cp, "voz", "ollama_url"), config.get(cp, "voz", "ollama_model"), contexto)
        return {"entendido": ok, "accion": None, "respuesta": r, "fuente": "ia"}
    return {"entendido": False, "accion": None, "respuesta": "No lo he entendido. Di «ayuda» para ver lo que sé hacer.", "fuente": "reglas"}
