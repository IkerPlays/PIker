"use strict";
// Pestaña Registro: qué ha pasado en la Pi (arranques, cambios de modo, alarmas, avisos, movimiento, copias).
PIKER.registrar({ id: "registro", titulo: "Registro", icono: "i-registro", montar: function (raiz) {
  var el = PIKER.el;
  raiz.appendChild(el("h1", { texto: "Registro" }));
  var filtro = el("select", { clase: "campo", "aria-label": "Tipo de suceso" });
  filtro.appendChild(el("option", { value: "", texto: "Todo" }));
  var lista = el("ul", { clase: "lista" });
  var NOMBRES = { arranque: "Arranque", modo: "Modo", alarma: "Alarma", salud: "Aviso", movimiento: "Movimiento", copia: "Copia", actualizacion: "Actualización", sistema: "Sistema" };
  var lleno = false;
  raiz.appendChild(el("div", { clase: "fila" }, [filtro, el("button", { type: "button", clase: "btn", texto: "Actualizar", onclick: cargar })]));
  raiz.appendChild(lista);
  raiz.appendChild(el("p", { clase: "nota", texto: "Se guardan los últimos sucesos y se recortan solos para no llenar la tarjeta." }));
  function cargar() {
    PIKER.api("GET", "/api/sucesos?n=100" + (filtro.value ? "&tipo=" + encodeURIComponent(filtro.value) : "")).then(function (d) {
      if (!lleno) { d.tipos.forEach(function (t) { filtro.appendChild(el("option", { value: t, texto: NOMBRES[t] || t })); }); lleno = true; }
      lista.textContent = "";
      if (!d.sucesos.length) lista.appendChild(el("li", { texto: "Todavía no hay nada que contar." }));
      d.sucesos.forEach(function (s) { lista.appendChild(el("li", {}, [el("span", { texto: new Date(s.ts * 1000).toLocaleString("es-ES") + " · " + (NOMBRES[s.tipo] || s.tipo) }), el("span", { texto: s.texto })])); });
    }).catch(function (e) { lista.textContent = e.message; });
  }
  filtro.addEventListener("change", cargar);
  cargar();
  return {};
} });
