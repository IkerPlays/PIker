"use strict";
// Pestaña Diagnóstico: comprueba todo en un clic y explica qué arreglar.
PIKER.registrar({ id: "diagnostico", titulo: "Diagnóstico", icono: "i-sistema", montar: function (raiz) {
  var el = PIKER.el;
  raiz.appendChild(el("h1", { texto: "Diagnóstico" }));
  raiz.appendChild(el("p", { clase: "nota", texto: "Comprueba la pantalla pequeña, el sensor, el audio, la red, los servicios y la fuente. Si algo falla, te dice qué mirar." }));
  var resumen = el("p", { clase: "nota" });
  var lista = el("div", { clase: "lista-diag" });
  var boton = el("button", { type: "button", clase: "btn primario raiz-diag-boton", texto: "Comprobar todo" });
  raiz.appendChild(boton); raiz.appendChild(resumen); raiz.appendChild(lista);
  var ETQ = { ok: "Bien", aviso: "Aviso", fallo: "Fallo", apagado: "Apagado", desconocido: "Sin datos" };
  function pintar(d) {
    lista.textContent = "";
    d.resultados.forEach(function (r) {
      var hijos = [el("div", { clase: "diag-cab" }, [el("strong", { texto: r.nombre }), el("span", { clase: "etq diag-" + r.estado, texto: ETQ[r.estado] || r.estado })]),
        el("div", { texto: r.detalle })];
      if (r.consejo) hijos.push(el("div", { clase: "nota", texto: "Qué hacer: " + r.consejo }));
      lista.appendChild(el("div", { clase: "tarjeta diag" }, hijos));
    });
    var c = d.resumen;
    resumen.textContent = c.fallo ? c.fallo + " fallo(s) y " + c.aviso + " aviso(s)." : c.aviso ? c.aviso + " aviso(s), sin fallos." : "Todo en orden.";
  }
  function comprobar() {
    boton.disabled = true; resumen.textContent = "Comprobando... (unos segundos)";
    PIKER.api("GET", "/api/diagnostico").then(pintar).catch(function (e) { resumen.textContent = e.message || "No se pudo comprobar."; })
      .then(function () { boton.disabled = false; });
  }
  boton.addEventListener("click", comprobar);
  comprobar();
  return {};
} });
