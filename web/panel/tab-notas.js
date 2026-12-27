"use strict";
// Pestaña Notas: lista corta de cosas pendientes. Las que no están hechas se ven en el Modo Kiosko.
PIKER.registrar({ id: "notas", titulo: "Notas", icono: "i-notas", montar: function (raiz) {
  var el = PIKER.el;
  raiz.appendChild(el("h1", { texto: "Notas" }));
  var texto = el("input", { type: "text", clase: "campo", maxlength: "200", placeholder: "Escribe una nota o tarea", "aria-label": "Nueva nota" });
  var bAdd = el("button", { type: "button", clase: "btn primario", texto: "Añadir" });
  var lista = el("ul", { clase: "lista" });
  raiz.appendChild(el("div", { clase: "fila" }, [texto, bAdd])); raiz.appendChild(lista);
  function cargar() {
    PIKER.api("GET", "/api/notas").then(function (d) {
      lista.textContent = "";
      if (!d.notas.length) lista.appendChild(el("li", { texto: "No hay notas." }));
      d.notas.forEach(function (n) {
        var cb = el("input", { type: "checkbox", "aria-label": "Hecha" }); cb.checked = n.hecha;
        cb.addEventListener("change", function () { PIKER.api("POST", "/api/notas/marcar", { id: n.id, hecha: cb.checked }).then(cargar).catch(function (e) { PIKER.aviso(e.message); }); });
        var t = el("span", { texto: n.texto }); if (n.hecha) t.style.textDecoration = "line-through";
        lista.appendChild(el("li", {}, [el("label", { clase: "marca" }, [cb, t]), el("button", { type: "button", clase: "btn peligro", texto: "Borrar", onclick: function () { PIKER.api("POST", "/api/notas/borrar", { id: n.id }).then(cargar).catch(function (e) { PIKER.aviso(e.message); }); } })]));
      });
    }).catch(function (e) { lista.textContent = e.message; });
  }
  function anadir() {
    var t = texto.value.trim(); if (!t) return;
    PIKER.api("POST", "/api/notas/anadir", { texto: t }).then(function () { texto.value = ""; cargar(); }).catch(function (e) { PIKER.aviso(e.message); });
  }
  bAdd.addEventListener("click", anadir);
  texto.addEventListener("keydown", function (e) { if (e.key === "Enter") anadir(); });
  cargar();
  return {};
} });
