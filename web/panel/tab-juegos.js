"use strict";
// Pestaña Juegos: lo que ofrece el Gaming Mode y si esta instalado. La instalacion se hace con un comando (necesita root).
PIKER.registrar({ id: "juegos", titulo: "Juegos", icono: "i-juegos", montar: function (raiz) {
  var el = PIKER.el;
  raiz.appendChild(el("h1", { texto: "Juegos" }));
  var cuerpo = el("div");
  raiz.appendChild(el("p", { clase: "nota", texto: "Aplicaciones del Gaming Mode. Sus accesos aparecen en el escritorio al entrar en ese modo." }));
  raiz.appendChild(cuerpo);
  PIKER.api("GET", "/api/gaming").then(function (e) {
    var faltan = 0;
    e.juegos.forEach(function (j) {
      if (!j.instalado) faltan++;
      cuerpo.appendChild(el("div", { clase: "tarjeta" }, [
        el("div", { clase: "val peq", texto: j.nombre }),
        el("div", { clase: "sub", texto: j.descripcion }),
        el("div", { clase: "etiqueta", texto: j.instalado ? "Instalado" : "No instalado" }),
        j.nota ? el("div", { clase: "nota", texto: j.nota }) : null
      ].filter(Boolean)));
    });
    if (faltan) {
      cuerpo.appendChild(el("h2", { texto: "Instalar lo que falta" }));
      cuerpo.appendChild(el("p", { clase: "nota", texto: "Abre un terminal en la Pi y escribe:" }));
      cuerpo.appendChild(el("pre", { clase: "codigo", texto: e.comando }));
    }
  }).catch(function () { cuerpo.appendChild(el("p", { clase: "nota", texto: "No se pudo leer la lista de juegos." })); });
  return {};
} });
