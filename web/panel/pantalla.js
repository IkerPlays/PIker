"use strict";
// Modo noche + salvapantallas. Los ajustes vienen de /api/pantalla; aqui solo se aplican.
var PIKER_PANTALLA = (function () {
  var aj = { noche_activa: false, noche_nivel: 40, salvapantallas: true, salvapantallas_min: 5, gestos: true, borde_px: 40 };
  var inactivo = null, saver = null, reloj = null, fotos = [], idxFoto = 0, timerFoto = null, timerReloj = null, ultimo = Date.now();
  function aplicarNoche() {
    document.body.classList.toggle("noche", !!aj.noche_activa);
    document.documentElement.style.setProperty("--noche-brillo", String(Math.max(0.1, Math.min(1, aj.noche_nivel / 100))));
  }
  function cargar() {
    return PIKER.api("GET", "/api/pantalla").then(function (d) { aj = d; aplicarNoche(); programar(); return d; }).catch(function () {});
  }
  function programar() {
    clearTimeout(inactivo);
    if (!aj.salvapantallas || saver) return;
    inactivo = setTimeout(activar, Math.max(1, aj.salvapantallas_min) * 60000);
  }
  function hora() {
    var d = new Date(), h = ("0" + d.getHours()).slice(-2) + ":" + ("0" + d.getMinutes()).slice(-2);
    if (reloj) reloj.textContent = h;
    // El reloj se desplaza un poco cada minuto para no quemar siempre los mismos pixeles.
    if (saver) saver.style.setProperty("--ox", (Math.sin(d.getMinutes()) * 8).toFixed(1) + "vw"), saver.style.setProperty("--oy", (Math.cos(d.getMinutes() * 1.7) * 8).toFixed(1) + "vh");
  }
  function mostrarFoto() {
    if (!saver || !fotos.length) return;
    var f = saver.querySelector(".ss-foto"); idxFoto = (idxFoto + 1) % fotos.length;
    var nueva = new Image();
    nueva.onload = function () { if (!saver) return; f.style.opacity = "0"; setTimeout(function () { if (!saver) return; f.src = nueva.src; f.style.opacity = "1"; }, 700); };
    nueva.onerror = function () {};
    nueva.src = "/api/foto?n=" + encodeURIComponent(fotos[idxFoto]);
  }
  function activar() {
    if (saver) return;
    document.body.classList.add("con-saver");
    saver = PIKER.el("div", { clase: "saver", role: "dialog", "aria-label": "Salvapantallas. Toca para volver", "data-sin-gestos": "1" });
    for (var i = 0; i < 6; i++) { var b = PIKER.el("i", { clase: "ss-burbuja" }); b.style.setProperty("--i", i); saver.appendChild(b); }
    saver.appendChild(PIKER.el("img", { clase: "ss-foto", alt: "" }));
    reloj = PIKER.el("div", { clase: "ss-reloj" }); saver.appendChild(PIKER.el("div", { clase: "ss-centro" }, [reloj]));
    document.body.appendChild(saver); hora(); timerReloj = setInterval(hora, 10000);
    PIKER.api("GET", "/api/fotos").then(function (d) {
      fotos = d.fotos || []; if (!fotos.length || !saver) return;
      var f = saver.querySelector(".ss-foto"); f.src = "/api/foto?n=" + encodeURIComponent(fotos[0]); f.classList.add("ver"); saver.classList.add("con-foto");
      timerFoto = setInterval(mostrarFoto, 14000);
    }).catch(function () {});
    var despertar = function (e) { e.preventDefault(); e.stopPropagation(); desactivar(); };    // el primer toque solo despierta: no pulsa nada debajo
    saver.addEventListener("pointerdown", despertar); saver.addEventListener("keydown", despertar);
  }
  function desactivar() {
    if (!saver) return;
    clearInterval(timerFoto); clearInterval(timerReloj);
    var s = saver; saver = null; reloj = null; s.classList.add("saliendo");
    setTimeout(function () { s.remove(); document.body.classList.remove("con-saver"); }, 350);
    ultimo = Date.now(); programar();
  }
  function actividad() { if (saver) return; ultimo = Date.now(); programar(); }
  function iniciar() {
    ["pointerdown", "keydown", "touchstart"].forEach(function (ev) { document.addEventListener(ev, actividad, { passive: true, capture: true }); });
    cargar(); setInterval(cargar, 60000);
  }
  return { iniciar: iniciar, cargar: cargar, activar: activar, desactivar: desactivar, ajustes: function () { return aj; }, activo: function () { return !!saver; } };
})();
