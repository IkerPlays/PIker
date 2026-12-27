"use strict";
// Pestaña Casa: envío de las medidas a Home Assistant / Mosquitto por MQTT. Se configura en piker.conf ([mqtt]).
PIKER.registrar({ id: "casa", titulo: "Casa", icono: "i-casa", montar: function (raiz) {
  var el = PIKER.el;
  raiz.appendChild(el("h1", { texto: "Casa (MQTT)" }));
  var estado = el("div", { clase: "tarjeta" }), nota = el("p", { clase: "nota" });
  var bProbar = el("button", { type: "button", clase: "btn primario", texto: "Enviar prueba" });
  raiz.appendChild(estado); raiz.appendChild(el("div", { clase: "fila" }, [bProbar])); raiz.appendChild(nota);
  raiz.appendChild(el("h2", { texto: "Cómo activarlo" }));
  var c = el("pre", { clase: "codigo" });
  c.textContent = "sudo nano /etc/piker/piker.conf\n\n[mqtt]\nenabled = true\nhost = 192.168.1.50   # la IP de tu Home Assistant o Mosquitto\nuser = tu_usuario\npassword = tu_clave\n\nsudo systemctl restart piker";
  raiz.appendChild(c);
  raiz.appendChild(el("p", { clase: "nota", texto: "Publica la temperatura, la humedad, la presión y la temperatura de la CPU cada minuto. Con Home Assistant, los sensores aparecen solos. Solo habla con el servidor que pongas; viene apagado." }));
  function cargar() {
    PIKER.api("GET", "/api/mqtt").then(function (d) {
      estado.textContent = "";
      estado.appendChild(el("div", { clase: "etq", texto: d.activo ? "Activado" : "Desactivado" }));
      estado.appendChild(el("div", { clase: "val", texto: d.host ? d.host + ":" + d.puerto : "Sin servidor" }));
      estado.appendChild(el("div", { clase: "sub", texto: "Temas: " + d.prefijo + "/..." + (d.ultimo.mensaje ? " · " + d.ultimo.mensaje : "") }));
      bProbar.disabled = !d.host;
    }).catch(function (e) { estado.textContent = e.message; });
  }
  bProbar.addEventListener("click", function () {
    bProbar.disabled = true;
    PIKER.api("POST", "/api/mqtt/probar", {}).then(function (d) { PIKER.aviso(d.mensaje); }).catch(function (e) { PIKER.aviso(e.message); }).then(function () { bProbar.disabled = false; cargar(); });
  });
  cargar();
  return {};
} });
