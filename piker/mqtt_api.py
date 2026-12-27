from . import config, mqtt
from .server import ApiError, route


@route("GET", "/api/mqtt")
def estado(req):
    cp = req.cfg()
    return 200, {"activo": config.get_bool(cp, "mqtt", "enabled"), "host": config.get(cp, "mqtt", "host"), "puerto": config.get_int(cp, "mqtt", "port", 1, 65535),
                 "prefijo": config.get(cp, "mqtt", "prefix"), "ultimo": {"ok": mqtt.ULTIMO["ok"], "mensaje": mqtt.ULTIMO["mensaje"], "ts": mqtt.ULTIMO["ts"]}}


@route("POST", "/api/mqtt/probar")
def probar(req):
    cp = req.cfg()
    host = config.get(cp, "mqtt", "host")
    if not host:
        raise ApiError(400, "pon el servidor en [mqtt] host de piker.conf")
    msgs = mqtt.mensajes(cp) or [("%s/prueba" % config.get(cp, "mqtt", "prefix"), "hola", False)]
    ok, msg = mqtt.enviar(host, config.get_int(cp, "mqtt", "port", 1, 65535), msgs, config.get(cp, "mqtt", "user"), config.get(cp, "mqtt", "password"))
    if not ok:
        raise ApiError(503, msg)
    return 200, {"ok": True, "mensaje": msg}
