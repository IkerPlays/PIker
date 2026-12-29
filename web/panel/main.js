"use strict";
// Arranque del panel: dibuja la barra de pestañas y muestra la activa. Cada pestaña = {id, titulo, icono, montar(raiz) -> {parar}}.
(function () {
  var rail = document.getElementById("rail"), cont = document.getElementById("contenido");
  var activa = null, actual = null;
  // panel?app=chat abre solo esa pestaña, a pantalla completa (las apps de escritorio usan esto)
  var app = new URLSearchParams(location.search).get("app");
  if (app && PIKER.tabs.some(function (x) { return x.id === app; })) {
    PIKER.tabs = PIKER.tabs.filter(function (x) { return x.id === app; });
    document.body.classList.add("modo-app", "app-" + app);
    document.title = "PIker · " + PIKER.tabs[0].titulo;
  } else { app = null; }
  function mostrar(id) {
    var t = PIKER.tabs.find(function (x) { return x.id === id; }) || PIKER.tabs[0];
    if (!t) return;
    if (actual && actual.parar) actual.parar();
    cont.textContent = "";
    activa = t.id;
    Array.prototype.forEach.call(rail.children, function (b) { if (b.dataset.id === activa) b.setAttribute("aria-current", "page"); else b.removeAttribute("aria-current"); });
    actual = t.montar(cont) || null;
    if (!app) { try { localStorage.setItem("piker-tab", activa); } catch (e) {} }
    cont.scrollTop = 0;
  }
  PIKER.tabs.forEach(function (t) {
    var b = PIKER.el("button", { type: "button", "data-id": t.id, "aria-label": t.titulo, onclick: function () { mostrar(t.id); } }, [PIKER.icono(t.icono), PIKER.el("span", { texto: t.titulo })]);
    rail.appendChild(b);
  });
  // «Salir»: solo en System Zone y Modo Dev (si el panel se abre suelto desde el escritorio no hace falta).
  function distorsionar(ms) {
    var d = document.getElementById("desplaza"), r = document.getElementById("ruido"), t0 = performance.now();
    (function paso(t) {
      var k = Math.min(1, (t - t0) / ms);
      d.setAttribute("scale", (Math.sin(Math.min(1, k / .7) * Math.PI) * 60).toFixed(1));
      r.setAttribute("baseFrequency", (0.004 + k * 0.01).toFixed(4) + " " + (0.06 + k * 0.05).toFixed(3));
      if (k < 1) requestAnimationFrame(paso); else d.setAttribute("scale", "0");
    })(t0);
  }
  function salir() {
    document.body.classList.add("saliendo");
    distorsionar(1100);
    setTimeout(function () {
      PIKER.api("POST", "/api/modo", { modo: "selector" }).then(function () { location.href = "/selector?desde=panel"; })
        .catch(function () { document.body.classList.remove("saliendo"); PIKER.aviso("No se pudo volver al selector"); });
    }, 1000);
  }
  if (!app) PIKER.api("GET", "/api/modo").then(function (m) {
    if (m && (m.modo === "system" || m.modo === "dev")) {
      rail.appendChild(PIKER.el("button", { type: "button", clase: "salir", "aria-label": "Salir al selector", onclick: salir }, [PIKER.icono("i-salir"), PIKER.el("span", { texto: "Salir" })]));
      if (m.modo === "dev" && !location.hash) mostrar("dev");
      else if (m.modo === "system" && !location.hash) {           // primera vez: se abre la guia de primeros pasos
        PIKER.api("GET", "/api/primeros/resumen").then(function (r) { if (!r.completado) mostrar("primeros"); }).catch(function () {});
      }
      if (m.modo === "system") {                                 // en System Zone no hay pestaña Dev
        PIKER.tabs = PIKER.tabs.filter(function (x) { return x.id !== "dev"; });
        var bd = rail.querySelector('button[data-id="dev"]'); if (bd) bd.remove();
        if (activa === "dev") mostrar("inicio");
      }
    }
  }).catch(function () {});
  var guardada = null;
  try { guardada = localStorage.getItem("piker-tab"); } catch (e) {}
  mostrar(app || location.hash.slice(1) || guardada || "inicio");
  if (!app) window.addEventListener("hashchange", function () { mostrar(location.hash.slice(1)); });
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
