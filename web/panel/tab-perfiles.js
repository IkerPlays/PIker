"use strict";
// Pestaña Perfiles: nombre, color y widgets de cada persona. El perfil activo manda en el Modo Kiosko.
PIKER.registrar({ id: "perfiles", titulo: "Perfiles", icono: "i-perfil", montar: function (raiz) {
  var el = PIKER.el;
  raiz.appendChild(el("h1", { texto: "Perfiles" }));
  raiz.appendChild(el("p", { clase: "nota", texto: "Cada perfil tiene su color y sus widgets. El perfil activo es el que se ve en el Modo Kiosko; también se cambia con un toque desde el selector." }));
  var lista = el("div", { clase: "lista-diag" });
  var NOMBRES = { reloj: "Reloj", ambiente: "Ambiente", musica: "Música", alarmas: "Alarmas", pihole: "Pi-hole", sistema: "La Pi", tiempo: "Tiempo", notas: "Notas" };
  raiz.appendChild(lista);

  function formulario(datos, colores, widgets, alGuardar, titulo) {
    var nombre = el("input", { type: "text", clase: "campo", maxlength: "20", value: datos.nombre || "", placeholder: "Nombre", "aria-label": "Nombre del perfil" });
    var color = el("select", { clase: "campo", "aria-label": "Color" });
    Object.keys(colores).forEach(function (c) { var o = el("option", { value: c, texto: c.charAt(0).toUpperCase() + c.slice(1) }); if (c === datos.acento) o.selected = true; color.appendChild(o); });
    var marcas = widgets.map(function (w) {
      var cb = el("input", { type: "checkbox", value: w }); cb.checked = (datos.widgets || widgets).indexOf(w) >= 0;
      return { w: w, cb: cb, fila: el("label", { clase: "marca" }, [cb, el("span", { texto: NOMBRES[w] || w })]) };
    });
    var guardar = el("button", { type: "button", clase: "btn primario", texto: titulo, onclick: function () {
      var ws = marcas.filter(function (m) { return m.cb.checked; }).map(function (m) { return m.w; });
      alGuardar({ nombre: nombre.value.trim(), acento: color.value, widgets: ws });
    } });
    return el("div", { clase: "fila" }, [nombre, color, el("div", { clase: "fila" }, marcas.map(function (m) { return m.fila; })), guardar]);
  }

  function cargar() {
    PIKER.api("GET", "/api/perfiles").then(function (d) {
      lista.textContent = "";
      d.perfiles.forEach(function (p) {
        var activo = p.id === d.activo;
        var cab = el("div", { clase: "diag-cab" }, [el("strong", { texto: p.nombre }), el("span", { clase: "etq diag-" + (activo ? "ok" : "desconocido"), texto: activo ? "Activo" : p.acento })]);
        var acciones = el("div", { clase: "fila" });
        if (!activo) acciones.appendChild(el("button", { type: "button", clase: "btn", texto: "Usar este", onclick: function () { PIKER.api("POST", "/api/perfiles/activar", { id: p.id }).then(cargar).catch(function (e) { PIKER.aviso(e.message); }); } }));
        if (d.perfiles.length > 1) acciones.appendChild(el("button", { type: "button", clase: "btn peligro", texto: "Borrar", onclick: function () {
          PIKER.confirmar("Borrar perfil", "Se borra el perfil «" + p.nombre + "».", "Borrar").then(function (ok) { if (ok) PIKER.api("POST", "/api/perfiles/borrar", { id: p.id }).then(cargar).catch(function (e) { PIKER.aviso(e.message); }); });
        } }));
        var ed = formulario(p, d.colores, d.widgets, function (v) { v.id = p.id; PIKER.api("POST", "/api/perfiles/actualizar", v).then(function () { PIKER.aviso("Guardado"); cargar(); }).catch(function (e) { PIKER.aviso(e.message); }); }, "Guardar cambios");
        lista.appendChild(el("div", { clase: "tarjeta diag" }, [cab, ed, acciones]));
      });
      if (d.perfiles.length < 8) {
        var nuevo = formulario({ widgets: d.widgets }, d.colores, d.widgets, function (v) { PIKER.api("POST", "/api/perfiles/crear", v).then(function () { PIKER.aviso("Perfil creado"); cargar(); }).catch(function (e) { PIKER.aviso(e.message); }); }, "Crear perfil");
        lista.appendChild(el("div", { clase: "tarjeta diag" }, [el("strong", { texto: "Perfil nuevo" }), nuevo]));
      }
    }).catch(function (e) { lista.textContent = e.message; });
  }
  cargar();
  return {};
} });
