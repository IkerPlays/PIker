"use strict";
PIKER.registrar({ id: "sistema", titulo: "Sistema", icono: "i-sistema", montar: function (raiz) {
  var el = PIKER.el;
  raiz.appendChild(el("h1", { texto: "Sistema" }));
  var ver = el("span", { clase: "etiqueta", texto: "versión …" });
  PIKER.api("GET", "/api/sistema/version").then(function (d) { ver.textContent = d.version ? "versión " + d.version : "sin versión (no es una copia de git)"; }).catch(function () {});
  raiz.appendChild(el("div", { clase: "fila" }, [ver]));

  raiz.appendChild(el("h2", { texto: "Actualizar" }));
  var bAct = el("button", { clase: "btn primario", type: "button", texto: "Buscar y aplicar actualización", onclick: function () {
    bAct.disabled = true;
    PIKER.api("POST", "/api/sistema/actualizar").then(function (d) { PIKER.aviso(d.mensaje); ver.textContent = "versión " + d.despues; })
      .catch(function (e) { PIKER.aviso("No se pudo actualizar: " + e.message); }).then(function () { bAct.disabled = false; });
  } });
  raiz.appendChild(el("div", { clase: "fila" }, [bAct]));
  raiz.appendChild(el("p", { clase: "nota", texto: "Solo baja cambios nuevos si no pisan nada tuyo. Después de actualizar hay que reiniciar PIker." }));

  raiz.appendChild(el("h2", { texto: "Copias de seguridad" }));
  var lista = el("ul", { clase: "lista" });
  function cargar() {
    PIKER.api("GET", "/api/sistema/copias").then(function (d) {
      lista.textContent = "";
      if (!d.copias.length) lista.appendChild(el("li", { texto: "Todavía no hay copias." }));
      d.copias.forEach(function (c) { lista.appendChild(el("li", {}, [el("span", { texto: c.archivo }), el("span", { texto: Math.max(1, Math.round(c.bytes / 1024)) + " KB" })])); });
    }).catch(function () {});
  }
  var bCopia = el("button", { clase: "btn", type: "button", texto: "Hacer copia ahora", onclick: function () {
    bCopia.disabled = true;
    PIKER.api("POST", "/api/sistema/copia").then(function (d) { PIKER.aviso("Copia creada: " + d.archivo); cargar(); })
      .catch(function (e) { PIKER.aviso("No se pudo: " + e.message); }).then(function () { bCopia.disabled = false; });
  } });
  raiz.appendChild(el("div", { clase: "fila" }, [bCopia])); raiz.appendChild(lista); cargar();

  raiz.appendChild(el("h2", { texto: "Energía" }));
  function accion(ruta, titulo, texto, boton) {
    return el("button", { clase: "btn peligro", type: "button", texto: titulo, onclick: function () {
      PIKER.confirmar(titulo, texto, boton).then(function (ok) { if (ok) PIKER.api("POST", ruta, { confirmar: true }).then(function () { PIKER.aviso(titulo + "…"); }).catch(function (e) { PIKER.aviso("No se pudo: " + e.message); }); });
    } });
  }
  raiz.appendChild(el("div", { clase: "fila" }, [
    accion("/api/sistema/reiniciar", "Reiniciar", "La Pi se reiniciará. Guarda lo que tengas abierto.", "Reiniciar"),
    accion("/api/sistema/apagar", "Apagar", "La Pi se apagará del todo. Para encenderla, pulsa su botón.", "Apagar")]));
} });
