"use strict";
// Ajustes rapidos: se abren deslizando hacia abajo desde el borde de arriba.
var PIKER_RAPIDOS = (function () {
  var hoja = null;
  function cerrar() { if (hoja) hoja.classList.remove("abierto"); }
  function abrir() {
    if (!hoja) {
      hoja = PIKER.el("div", { clase: "rapidos", role: "dialog", "aria-label": "Ajustes rápidos", "data-sin-gestos": "1" });
      document.body.appendChild(hoja);
      document.addEventListener("pointerdown", function (e) { if (hoja.classList.contains("abierto") && !hoja.contains(e.target)) cerrar(); }, true);
      hoja.addEventListener("pointerup", function () {});
    }
    var a = PIKER_PANTALLA.ajustes();
    hoja.textContent = "";
    var noche = PIKER.el("button", { clase: "btn", type: "button", texto: a.noche_activa ? "Apagar modo noche" : "Modo noche", onclick: function () {
      PIKER.api("POST", "/api/pantalla", { noche: a.noche_activa ? "off" : "on" }).then(function () { return PIKER_PANTALLA.cargar(); }).then(abrir).catch(function () {});
    } });
    var saver = PIKER.el("button", { clase: "btn", type: "button", texto: "Salvapantallas", onclick: function () { cerrar(); setTimeout(PIKER_PANTALLA.activar, 300); } });
    var teclado = PIKER.el("button", { clase: "btn", type: "button", texto: "Teclado", onclick: function () { cerrar(); var c = document.querySelector("input[type=text]"); if (c) c.focus(); else PIKER.aviso("Toca un campo de texto para escribir"); } });
    var cerrarB = PIKER.el("button", { clase: "btn", type: "button", texto: "Cerrar", onclick: cerrar });
    hoja.appendChild(PIKER.el("div", { clase: "fila" }, [noche, saver, teclado, cerrarB]));
    requestAnimationFrame(function () { hoja.classList.add("abierto"); });
  }
  return { abrir: abrir, cerrar: cerrar };
})();
