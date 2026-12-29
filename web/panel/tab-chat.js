"use strict";
// Pestaña Chat: conversaciones largas con la IA local. Se guardan en la Pi y se pueden retomar cuando quieras.
PIKER.registrar({ id: "chat", titulo: "Chat", icono: "i-chat", montar: function (raiz) {
  var el = PIKER.el;
  var actual = null, ocupado = false, vivo = true;
  var lista = el("div", { clase: "chat-lista", role: "list" });
  var hilo = el("div", { clase: "chat-hilo", "aria-live": "polite" });
  var titulo = el("h1", { texto: "Chat con la IA" });
  var estado = el("p", { clase: "nota" });
  var texto = el("textarea", { clase: "campo chat-texto", rows: "2", placeholder: "Escribe tu mensaje. Intro envía, Mayús+Intro hace salto de línea.", maxlength: "4000", "aria-label": "Mensaje" });
  var enviar = el("button", { type: "button", clase: "btn primario", texto: "Enviar" });
  var mic = el("button", { type: "button", clase: "btn", texto: "Dictar", "aria-label": "Dictar con el micrófono" });
  var nueva = el("button", { type: "button", clase: "btn", texto: "Nueva conversación" });
  var renom = el("button", { type: "button", clase: "btn", texto: "Renombrar" });
  var borrar = el("button", { type: "button", clase: "btn peligro", texto: "Borrar" });
  var exportar = el("a", { clase: "btn", texto: "Exportar", href: "#", download: "conversacion.txt" });

  raiz.appendChild(el("div", { clase: "chat-app" }, [
    el("aside", { clase: "chat-lado" }, [nueva, lista]),
    el("section", { clase: "chat-centro" }, [titulo, estado, hilo,
      el("div", { clase: "fila" }, [texto]), el("div", { clase: "fila" }, [enviar, mic, renom, exportar, borrar])])
  ]));

  function burbuja(rol, t) {
    var b = el("div", { clase: "burbuja-chat " + (rol === "user" ? "tu" : "piker"), texto: t });
    hilo.appendChild(b); hilo.scrollTop = hilo.scrollHeight; return b;
  }
  function pintarLista(items) {
    lista.textContent = "";
    if (!items.length) lista.appendChild(el("p", { clase: "nota", texto: "Aún no hay conversaciones." }));
    items.forEach(function (c) {
      lista.appendChild(el("button", { type: "button", clase: "chat-item" + (c.id === actual ? " activa" : ""), role: "listitem", onclick: function () { abrir(c.id); } },
        [el("span", { texto: c.titulo }), el("small", { texto: c.mensajes + " mensajes" })]));
    });
  }
  function refrescarLista() { return PIKER.api("GET", "/api/chat").then(function (d) { if (vivo) pintarLista(d.conversaciones); return d.conversaciones; }); }
  function abrir(id) {
    return PIKER.api("GET", "/api/chat/ver?id=" + encodeURIComponent(id)).then(function (c) {
      actual = c.id; titulo.textContent = c.titulo; hilo.textContent = "";
      c.mensajes.forEach(function (m) { burbuja(m.rol, m.texto); });
      exportar.href = "/api/chat/exportar?id=" + encodeURIComponent(c.id);
      estado.textContent = c.mensajes.length ? "" : "Conversación vacía: escribe tu primera pregunta.";
      return refrescarLista();
    }).catch(function (e) { PIKER.aviso(e.message); });
  }
  function crear() {
    return PIKER.api("POST", "/api/chat/nueva", {}).then(function (r) { return abrir(r.id); });
  }
  function mandar() {
    var t = texto.value.trim();
    if (!t || ocupado) return;
    var arrancar = actual ? Promise.resolve() : crear();
    ocupado = true; enviar.disabled = true; texto.value = "";
    arrancar.then(function () {
      burbuja("user", t);
      var espera = burbuja("assistant", "Pensando… (en la Pi puede tardar un rato)");
      espera.classList.add("pensando");
      return PIKER.api("POST", "/api/chat/enviar", { id: actual, texto: t }).then(function (r) {
        espera.classList.remove("pensando"); espera.textContent = r.respuesta; hilo.scrollTop = hilo.scrollHeight;
      }).catch(function (e) {
        espera.classList.remove("pensando"); espera.classList.add("error"); espera.textContent = e.message + " (tu mensaje se ha guardado; puedes volver a intentarlo)";
      });
    }).catch(function (e) { PIKER.aviso(e.message); }).then(function () { ocupado = false; enviar.disabled = false; refrescarLista(); });
  }
  enviar.addEventListener("click", mandar);
  texto.addEventListener("keydown", function (e) { if (e.key === "Enter" && !e.shiftKey) { e.preventDefault(); mandar(); } });
  nueva.addEventListener("click", function () { crear().then(function () { texto.focus(); }).catch(function (e) { PIKER.aviso(e.message); }); });
  renom.addEventListener("click", function () {
    if (!actual) return;
    var n = window.prompt("Nuevo nombre de la conversación:", titulo.textContent);
    if (n && n.trim()) PIKER.api("POST", "/api/chat/renombrar", { id: actual, titulo: n }).then(function () { return abrir(actual); }).catch(function (e) { PIKER.aviso(e.message); });
  });
  borrar.addEventListener("click", function () {
    if (!actual) return;
    PIKER.confirmar("Borrar conversación", "Se borrará «" + titulo.textContent + "» para siempre.", "Borrar").then(function (si) {
      if (!si) return;
      PIKER.api("POST", "/api/chat/borrar", { id: actual }).then(function () {
        actual = null; hilo.textContent = ""; titulo.textContent = "Chat con la IA"; exportar.href = "#";
        return refrescarLista().then(function (l) { if (l.length) abrir(l[0].id); });
      }).catch(function (e) { PIKER.aviso(e.message); });
    });
  });
  mic.addEventListener("click", function () {
    if (ocupado) return;
    mic.disabled = true; estado.textContent = "Escuchando… habla ahora (hasta 8 segundos).";
    PIKER.api("POST", "/api/chat/dictar", { segundos: 8 }).then(function (r) { texto.value = (texto.value + " " + r.texto).trim(); estado.textContent = "Revisa el texto y pulsa Enviar."; texto.focus(); })
      .catch(function (e) { estado.textContent = e.message; }).then(function () { mic.disabled = false; });
  });

  refrescarLista().then(function (l) { if (l.length) abrir(l[0].id); else estado.textContent = "Escribe tu primera pregunta para empezar. Todo se queda en esta Pi."; })
    .catch(function () { estado.textContent = "No se pudo leer el historial."; });
  return { parar: function () { vivo = false; } };
} });
