"use strict";
// Arranque del panel: dibuja la barra de pestañas y muestra la activa. Cada pestaña = {id, titulo, icono, montar(raiz) -> {parar}}.
(function () {
  var rail = document.getElementById("rail"), cont = document.getElementById("contenido");
  var activa = null, actual = null;
  function mostrar(id) {
    var t = PIKER.tabs.find(function (x) { return x.id === id; }) || PIKER.tabs[0];
    if (!t) return;
    if (actual && actual.parar) actual.parar();
    cont.textContent = "";
    activa = t.id;
    Array.prototype.forEach.call(rail.children, function (b) { if (b.dataset.id === activa) b.setAttribute("aria-current", "page"); else b.removeAttribute("aria-current"); });
    actual = t.montar(cont) || null;
    try { localStorage.setItem("piker-tab", activa); } catch (e) {}
    cont.scrollTop = 0;
  }
  PIKER.tabs.forEach(function (t) {
    var b = PIKER.el("button", { type: "button", "data-id": t.id, "aria-label": t.titulo, onclick: function () { mostrar(t.id); } }, [PIKER.icono(t.icono), PIKER.el("span", { texto: t.titulo })]);
    rail.appendChild(b);
  });
  var guardada = null;
  try { guardada = localStorage.getItem("piker-tab"); } catch (e) {}
  mostrar(location.hash.slice(1) || guardada || "inicio");
  window.addEventListener("hashchange", function () { mostrar(location.hash.slice(1)); });
  window.PIKER_MOSTRAR = mostrar;
})();
