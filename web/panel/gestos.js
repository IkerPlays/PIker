"use strict";
// Gestos tactiles del panel: deslizar a izquierda/derecha cambia de seccion; deslizar hacia abajo desde el borde de arriba abre los ajustes rapidos.
var PIKER_GESTOS = (function () {
  var MIN = 70, MAX_MS = 900, RATIO = 1.8;
  // Funcion pura (se prueba con node): decide que gesto es a partir del toque inicial y final.
  function reconocer(g, pantalla) {
    var dx = g.x1 - g.x0, dy = g.y1 - g.y0, ax = Math.abs(dx), ay = Math.abs(dy), ms = g.t1 - g.t0;
    if (ms > MAX_MS || ms < 0) return null;
    var borde = g.y0 <= pantalla.borde ? "arriba" : g.y0 >= pantalla.alto - pantalla.borde ? "abajo" : null;
    if (ay >= MIN && ay >= ax * RATIO) return { tipo: dy > 0 ? "abajo" : "arriba", borde: borde };
    if (ax >= MIN && ax >= ay * RATIO) return { tipo: dx > 0 ? "derecha" : "izquierda", borde: borde };
    return null;
  }
  function ignorar(el) {
    // No robar el gesto a controles que ya usan el arrastre (deslizadores, texto) ni a listas con scroll horizontal.
    while (el && el.nodeType === 1) {
      var t = el.tagName;
      if (t === "INPUT" || t === "TEXTAREA" || t === "SELECT" || el.hasAttribute("data-sin-gestos")) return true;
      el = el.parentNode;
    }
    return false;
  }
  function iniciar(opc) {
    var p = null;
    document.addEventListener("pointerdown", function (e) {
      if (!opc.activo() || e.pointerType === "mouse" || ignorar(e.target)) { p = null; return; }
      p = { x0: e.clientX, y0: e.clientY, t0: e.timeStamp, id: e.pointerId };
    }, { passive: true });
    document.addEventListener("pointerup", function (e) {
      if (!p || p.id !== e.pointerId) return;
      p.x1 = e.clientX; p.y1 = e.clientY; p.t1 = e.timeStamp;
      var r = reconocer(p, { ancho: window.innerWidth, alto: window.innerHeight, borde: opc.borde() });
      p = null;
      if (r) opc.gesto(r);
    }, { passive: true });
    document.addEventListener("pointercancel", function () { p = null; }, { passive: true });
  }
  return { reconocer: reconocer, iniciar: iniciar, MIN: MIN };
})();
if (typeof module !== "undefined") module.exports = PIKER_GESTOS;
