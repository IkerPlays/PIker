"use strict";
// Pestaña Voz: pulsa el micro y habla, o escribe una orden. Todo se entiende y se contesta en esta misma Pi.
PIKER.registrar({ id: "voz", titulo: "Voz", icono: "i-voz", montar: function (raiz) {
  var el = PIKER.el;
  raiz.appendChild(el("h1", { texto: "Asistente de voz" }));
  var estado = el("p", { clase: "nota" });
  var chat = el("div", { clase: "chat", "aria-live": "polite" });
  var mic = el("button", { type: "button", clase: "mic", "aria-label": "Hablar" }, [PIKER.icono("i-voz")]);
  var texto = el("input", { type: "text", clase: "campo", placeholder: "O escribe una orden: «pon un temporizador de cinco minutos»", maxlength: "300", "aria-label": "Orden escrita" });
  var enviar = el("button", { type: "button", clase: "btn primario", texto: "Enviar" });
  var ayuda = el("details", {}, [el("summary", { texto: "¿Qué puedo pedir?" }), el("ul", {}, [
    "¿Qué hora es? / ¿Qué día es hoy?", "¿Qué temperatura hace? / ¿Qué humedad hay?", "Pon un temporizador de cinco minutos",
    "Despiértame a las siete y media", "Para la alarma / Pospón la alarma", "Sube el volumen / Volumen al cuarenta",
    "Pon el brillo al cincuenta", "Activa el modo noche", "¿Cómo está el sistema?", "Cualquier otra cosa se la pregunto a la IA, si está instalada"
  ].map(function (t) { return el("li", { texto: t }); }))]);
  var ocupado = false;
  raiz.appendChild(estado); raiz.appendChild(chat);
  raiz.appendChild(el("div", { clase: "fila" }, [mic, texto, enviar]));
  raiz.appendChild(ayuda);

  function burbuja(quien, t) {
    chat.appendChild(el("div", { clase: "burbuja-chat " + quien, texto: t }));
    chat.scrollTop = chat.scrollHeight;
  }
  function mostrar(r) {
    if (r.texto) burbuja("tu", r.texto);
    burbuja("piker", r.respuesta + (r.fuente === "ia" ? "  (IA local)" : ""));
  }
  function fallo(e) { burbuja("piker", e.message || "No se pudo."); }
  function libre() { ocupado = false; mic.classList.remove("escuchando"); mic.disabled = false; enviar.disabled = false; }
  function escribir() {
    var t = texto.value.trim();
    if (!t || ocupado) return;
    ocupado = true; enviar.disabled = true; texto.value = "";
    burbuja("tu", t);
    PIKER.api("POST", "/api/voz/ordenar", { texto: t }).then(function (r) { burbuja("piker", r.respuesta + (r.fuente === "ia" ? "  (IA local)" : "")); }).catch(fallo).then(libre);
  }
  enviar.addEventListener("click", escribir);
  texto.addEventListener("keydown", function (e) { if (e.key === "Enter") escribir(); });
  mic.addEventListener("click", function () {
    if (ocupado) return;
    ocupado = true; mic.classList.add("escuchando"); mic.disabled = true; enviar.disabled = true;
    estado.textContent = "Escuchando... habla ahora.";
    PIKER.api("POST", "/api/voz/escuchar", {}).then(mostrar).catch(fallo).then(function () { libre(); cargar(); });
  });

  function cargar() {
    PIKER.api("GET", "/api/voz").then(function (e) {
      var faltan = [];
      if (!e.activo) { estado.textContent = "El asistente está desactivado (sección [voz] de piker.conf)."; mic.disabled = true; return; }
      if (!e.microfono) faltan.push("micrófono (alsa-utils)");
      if (!e.whisper) faltan.push("Whisper para entender la voz");
      if (!e.voz_salida) faltan.push("voz para contestar (espeak-ng)");
      if (e.ia_activada && !e.ia_disponible) faltan.push("IA local (Ollama)");
      estado.textContent = faltan.length ? "Sin instalar: " + faltan.join(", ") + ". Puedes escribir las órdenes mientras tanto. Para instalarlo: sudo /opt/piker/bin/piker-voz-instalar"
        : "Todo listo. Pulsa el micro y habla (escucha " + e.segundos + " s).";
      mic.disabled = !e.microfono || !e.whisper;
    }).catch(function () { estado.textContent = "No se pudo leer el estado del asistente."; });
  }
  cargar();
  return {};
} });
