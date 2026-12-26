"use strict";
PIKER.registrar({ id: "oled", titulo: "Mini pantalla", icono: "i-oled", montar: function (raiz) {
  var el = PIKER.el;
  raiz.appendChild(el("h1", { texto: "Pantalla pequeña" }));
  var estado = el("span", { clase: "etiqueta", texto: "comprobando…" }), detalle = el("p", { clase: "nota" });
  raiz.appendChild(el("div", { clase: "fila" }, [estado])); raiz.appendChild(detalle);
  PIKER.api("GET", "/api/oled/estado").then(function (d) {
    if (!d.activada) { estado.textContent = "desactivada"; detalle.textContent = "Actívala en /etc/piker/piker.conf con enabled = true."; return; }
    estado.textContent = d.ok ? "conectada" : d.ok === false ? "sin conexión" : "sin datos";
    estado.className = "etiqueta " + (d.ok ? "ok" : d.ok === false ? "mal" : "aviso");
    detalle.textContent = d.mensaje + " · chip " + d.chip + " · dirección " + d.direccion + " · " + d.altura + " filas";
  }).catch(function () { estado.textContent = "error"; });
  raiz.appendChild(el("h2", { texto: "Probar con un aviso" }));
  var campo = el("input", { type: "text", maxlength: "120", placeholder: "Escribe un aviso corto", "aria-label": "Texto del aviso", clase: "campo", "data-teclado": "1" });
  var b = el("button", { clase: "btn primario", type: "button", texto: "Mostrar 5 segundos", onclick: function () {
    PIKER.api("POST", "/api/oled/aviso", { texto: campo.value || "Hola desde PIker", segundos: 5 }).then(function () { PIKER.aviso("Aviso enviado a la pantalla"); }).catch(function (e) { PIKER.aviso("No se pudo: " + e.message); });
  } });
  raiz.appendChild(el("div", { clase: "fila" }, [campo, b]));
  raiz.appendChild(el("p", { clase: "nota", texto: "Si la imagen sale corrida o con basura en el borde, tu pantalla lleva un chip SH1106: pon chip = sh1106 en la configuración." }));
} });
