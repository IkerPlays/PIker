"use strict";
// Alarma o temporizador sonando: aviso a pantalla completa con sonido suave que sube poco a poco. Vigila /api/alarmas en cualquier seccion.
var PIKER_SONANDO = (function () {
  var capa = null, ctx = null, timer = null, clave = null;
  function beep() {
    try {
      ctx = ctx || new (window.AudioContext || window.webkitAudioContext)();
      var t = ctx.currentTime, o = ctx.createOscillator(), g = ctx.createGain();
      o.type = "sine"; o.frequency.value = 880; g.gain.setValueAtTime(0.0001, t); g.gain.exponentialRampToValueAtTime(0.18, t + 0.08); g.gain.exponentialRampToValueAtTime(0.0001, t + 0.5);
      o.connect(g); g.connect(ctx.destination); o.start(t); o.stop(t + 0.55);
    } catch (e) {}
  }
  function cerrar() { if (capa) { capa.remove(); capa = null; } clearInterval(timer); timer = null; clave = null; }
  function mostrar(s) {
    if (capa) return;
    clave = s.id;
    capa = PIKER.el("div", { clase: "sonando", role: "alertdialog", "aria-label": "Alarma", "data-sin-gestos": "1" }, [
      PIKER.el("div", { clase: "son-texto", texto: s.texto }),
      PIKER.el("div", { clase: "fila" }, [
        PIKER.el("button", { clase: "btn primario", type: "button", texto: "Parar", onclick: function () { PIKER.api("POST", "/api/alarmas/parar", {}).then(cerrar).catch(cerrar); } }),
        PIKER.el("button", { clase: "btn", type: "button", texto: "Posponer 5 min", onclick: function () { PIKER.api("POST", "/api/alarmas/posponer", {}).then(cerrar).catch(cerrar); } })])]);
    document.body.appendChild(capa); beep(); timer = setInterval(beep, 1200);
  }
  function vigilar() {
    PIKER.api("GET", "/api/alarmas").then(function (d) { if (d.sonando) mostrar(d.sonando); else if (capa) cerrar(); }).catch(function () {});
  }
  function iniciar() { vigilar(); setInterval(vigilar, 3000); }
  return { iniciar: iniciar, activo: function () { return !!capa; } };
})();
