"use strict";
// Botón de voz flotante: está en el selector, en el panel (todas las pestañas) y en el Modo Kiosko.
// Pulsa, habla (unos segundos) y PIker te contesta en voz alta y aquí. En el escritorio y en Gaming Mode lo hace piker-voz-boton.
(function () {
  if (document.getElementById("voz-flotante")) return;
  var NS = "http://www.w3.org/2000/svg";
  var btn = document.createElement("button");
  btn.id = "voz-flotante"; btn.type = "button"; btn.hidden = true; btn.setAttribute("aria-label", "Hablar con PIker"); btn.tabIndex = -1;
  var svg = document.createElementNS(NS, "svg"); svg.setAttribute("viewBox", "0 0 24 24"); svg.setAttribute("width", "28"); svg.setAttribute("height", "28");
  var p = document.createElementNS(NS, "path");
  p.setAttribute("d", "M12 3a3 3 0 0 0-3 3v6a3 3 0 0 0 6 0V6a3 3 0 0 0-3-3zM5 11a7 7 0 0 0 14 0M12 18v3");
  p.setAttribute("fill", "none"); p.setAttribute("stroke", "currentColor"); p.setAttribute("stroke-width", "1.9"); p.setAttribute("stroke-linecap", "round");
  svg.appendChild(p); btn.appendChild(svg);
  var burbuja = document.createElement("div");
  burbuja.id = "voz-burbuja"; burbuja.setAttribute("role", "status"); burbuja.setAttribute("aria-live", "polite"); burbuja.hidden = true;
  var timer = null, ocupado = false;

  function decir(t) {
    burbuja.textContent = t; burbuja.hidden = false;
    clearTimeout(timer); timer = setTimeout(function () { burbuja.hidden = true; }, 7000);
  }
  function api(ruta, cuerpo) {
    var o = { method: cuerpo ? "POST" : "GET", cache: "no-store", headers: {} };
    if (cuerpo) { o.headers["X-Piker"] = "1"; o.headers["Content-Type"] = "application/json"; o.body = JSON.stringify(cuerpo); }
    return fetch(ruta, o).then(function (r) { return r.json().catch(function () { return {}; }).then(function (d) { if (!r.ok) throw new Error(d.error || ("Error " + r.status)); return d; }); });
  }
  btn.addEventListener("click", function () {
    if (ocupado) return;
    ocupado = true; btn.classList.add("escuchando"); decir("Escuchando… habla ahora.");
    api("/api/voz/escuchar", {}).then(function (r) { decir("«" + r.texto + "»  →  " + r.respuesta); })
      .catch(function (e) { decir(e.message || "No se pudo."); })
      .then(function () { ocupado = false; btn.classList.remove("escuchando"); });
  });
  api("/api/voz").then(function (e) {
    if (!e.activo) return;
    document.body.appendChild(burbuja); document.body.appendChild(btn); btn.hidden = false;
  }).catch(function () {});
})();
