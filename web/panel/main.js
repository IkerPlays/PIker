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

  function vecino(d) {
    var i = PIKER.tabs.findIndex(function (x) { return x.id === activa; }), n = PIKER.tabs.length;
    mostrar(PIKER.tabs[(i + d + n) % n].id);
  }
  PIKER_PANTALLA.iniciar();
  PIKER_SONANDO.iniciar();
  PIKER_TECLADO.iniciar();
  PIKER_GESTOS.iniciar({
    activo: function () { return PIKER_PANTALLA.ajustes().gestos !== false && !PIKER_PANTALLA.activo() && !document.body.classList.contains("con-teclado"); },
    borde: function () { return PIKER_PANTALLA.ajustes().borde_px || 40; },
    gesto: function (g) {
      if (g.tipo === "abajo" && g.borde === "arriba") PIKER_RAPIDOS.abrir();
      else if (g.tipo === "arriba") PIKER_RAPIDOS.cerrar();
      else if (g.tipo === "izquierda") vecino(1);
      else if (g.tipo === "derecha") vecino(-1);
    }
  });
})();
