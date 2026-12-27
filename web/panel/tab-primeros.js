"use strict";
// Pestaña Primeros pasos: lista guiada para dejar todo funcionando. Lo conseguido se marca solo.
PIKER.registrar({ id: "primeros", titulo: "Primeros pasos", icono: "i-check", montar: function (raiz) {
  var el = PIKER.el;
  raiz.appendChild(el("h1", { texto: "Primeros pasos" }));
  var barra = el("div", { clase: "barra" }, [el("i")]), resumen = el("p", { clase: "nota" }), lista = el("div", { clase: "lista-diag" });
  var bRev = el("button", { type: "button", clase: "btn primario", texto: "Volver a comprobar" });
  var bFin = el("button", { type: "button", clase: "btn", texto: "Terminar y no mostrar más" });
  raiz.appendChild(resumen); raiz.appendChild(barra); raiz.appendChild(el("div", { clase: "fila" }, [bRev, bFin])); raiz.appendChild(lista);
  var ETQ = { ok: "Hecho", apagado: "Apagado", omitido: "Omitido", aviso: "Pendiente", fallo: "Falla", desconocido: "Sin datos" };
  var CLASE = { ok: "ok", apagado: "ok", omitido: "desconocido", aviso: "aviso", fallo: "fallo", desconocido: "desconocido" };
  function ir(tab) { var b = document.querySelector('.rail button[data-id="' + tab + '"]'); if (b) b.click(); }
  function pintar(d) {
    barra.firstChild.style.width = Math.round(d.hechos / d.total * 100) + "%";
    resumen.textContent = d.hechos === d.total ? "Todo listo. Cuando quieras, pulsa «Terminar»." : d.hechos + " de " + d.total + " pasos hechos.";
    lista.textContent = "";
    d.pasos.forEach(function (p, i) {
      var acc = el("div", { clase: "fila" });
      if (p.tab) acc.appendChild(el("button", { type: "button", clase: "btn", texto: "Ir a la pestaña", onclick: function () { ir(p.tab); } }));
      if (!p.listo || p.estado === "omitido") acc.appendChild(el("button", { type: "button", clase: "btn", texto: p.estado === "omitido" ? "No omitir" : "Omitir este paso", onclick: function () {
        PIKER.api("POST", "/api/primeros/omitir", { id: p.id, omitir: p.estado !== "omitido" }).then(cargar).catch(function (e) { PIKER.aviso(e.message); });
      } }));
      var hijos = [el("div", { clase: "diag-cab" }, [el("strong", { texto: (i + 1) + ". " + p.titulo }), el("span", { clase: "etq diag-" + CLASE[p.estado], texto: ETQ[p.estado] || p.estado })]), el("div", { clase: "nota", texto: p.texto })];
      if (!p.listo) { hijos.push(el("div", { texto: p.detalle })); if (p.consejo) hijos.push(el("div", { clase: "nota", texto: "Qué hacer: " + p.consejo })); }
      if (acc.children.length) hijos.push(acc);
      lista.appendChild(el("div", { clase: "tarjeta diag" + (p.listo ? " hecho" : "") }, hijos));
    });
  }
  function cargar() {
    bRev.disabled = true; resumen.textContent = "Comprobando... (unos segundos)";
    PIKER.api("GET", "/api/primeros").then(pintar).catch(function (e) { resumen.textContent = e.message || "No se pudo comprobar."; }).then(function () { bRev.disabled = false; });
  }
  bRev.addEventListener("click", cargar);
  bFin.addEventListener("click", function () { PIKER.api("POST", "/api/primeros/terminar", {}).then(function () { PIKER.aviso("Hecho. Puedes volver aquí cuando quieras."); }).catch(function (e) { PIKER.aviso(e.message); }); });
  cargar();
  return {};
} });
