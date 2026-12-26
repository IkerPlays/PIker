"use strict";
// Utilidades comunes del panel: API, creacion de elementos (siempre con textContent), avisos, confirmaciones y registro de pestañas.
var PIKER = (function () {
  var tabs = [];
  function el(tag, props, hijos) {
    var e = document.createElement(tag);
    Object.keys(props || {}).forEach(function (k) {
      if (k === "texto") e.textContent = props[k];
      else if (k === "clase") e.className = props[k];
      else if (k.indexOf("on") === 0) e.addEventListener(k.slice(2), props[k]);
      else e.setAttribute(k, props[k]);
    });
    (hijos || []).forEach(function (h) { if (h) e.appendChild(typeof h === "string" ? document.createTextNode(h) : h); });
    return e;
  }
  function api(metodo, ruta, cuerpo) {
    var o = { method: metodo, cache: "no-store", headers: {} };
    if (metodo === "POST") { o.headers["X-Piker"] = "1"; o.headers["Content-Type"] = "application/json"; o.body = JSON.stringify(cuerpo || {}); }
    return fetch(ruta, o).then(function (r) {
      return r.json().catch(function () { return {}; }).then(function (d) { if (!r.ok) { var e = new Error(d.error || d.mensaje || ("Error " + r.status)); e.datos = d; throw e; } return d; });
    });
  }
  var timerAviso = null;
  function aviso(texto) {
    var a = document.getElementById("aviso");
    a.textContent = texto; a.classList.add("visible");
    clearTimeout(timerAviso); timerAviso = setTimeout(function () { a.classList.remove("visible"); }, 3200);
  }
  function confirmar(titulo, texto, textoBoton) {
    return new Promise(function (resolve) {
      var m = document.getElementById("modal");
      document.getElementById("modal-titulo").textContent = titulo;
      document.getElementById("modal-texto").textContent = texto;
      var si = document.getElementById("modal-si"), no = document.getElementById("modal-no");
      si.textContent = textoBoton || "Confirmar";
      m.hidden = false; no.focus();
      function fin(v) { m.hidden = true; si.onclick = no.onclick = null; resolve(v); }
      si.onclick = function () { fin(true); }; no.onclick = function () { fin(false); };
    });
  }
  function icono(id) {
    var s = document.createElementNS("http://www.w3.org/2000/svg", "svg");
    var u = document.createElementNS("http://www.w3.org/2000/svg", "use");
    u.setAttribute("href", "#" + id); s.appendChild(u); return s;
  }
  function registrar(t) { tabs.push(t); }
  function fmtTiempo(s) {
    if (s == null) return "--";
    var d = Math.floor(s / 86400), h = Math.floor(s % 86400 / 3600), m = Math.floor(s % 3600 / 60);
    return d ? d + " d " + h + " h" : h ? h + " h " + m + " min" : m + " min";
  }
  return { el: el, api: api, aviso: aviso, confirmar: confirmar, icono: icono, registrar: registrar, tabs: tabs, fmtTiempo: fmtTiempo };
})();
