"use strict";
PIKER.registrar({ id: "sistema", titulo: "Sistema", icono: "i-sistema", montar: function (raiz) {
  var el = PIKER.el;
  raiz.appendChild(el("h1", { texto: "Sistema" }));
  var ver = el("span", { clase: "etiqueta", texto: "versión …" });
  PIKER.api("GET", "/api/sistema/version").then(function (d) { ver.textContent = d.version ? "versión " + d.version : "sin versión (no es una copia de git)"; }).catch(function () {});
  raiz.appendChild(el("div", { clase: "fila" }, [ver]));

  raiz.appendChild(el("h2", { texto: "Actualizar" }));
  var novedades = el("div", { clase: "nota" }), lista_cambios = el("ul", { clase: "lista" });
  var bBuscar = el("button", { clase: "btn", type: "button", texto: "Buscar novedades" });
  var bAct = el("button", { clase: "btn primario", type: "button", texto: "Actualizar ahora" });
  var bVolver = el("button", { clase: "btn", type: "button", texto: "Volver a la versión anterior" });
  var anterior = null;
  bAct.hidden = bVolver.hidden = true;
  function buscar() {
    bBuscar.disabled = true; novedades.textContent = "Buscando...";
    PIKER.api("GET", "/api/sistema/novedades").then(function (d) {
      lista_cambios.textContent = ""; bAct.hidden = true;
      if (d.error) { novedades.textContent = d.error; return; }
      if (!d.nuevas) { novedades.textContent = "Estás al día (versión " + d.version + ")."; return; }
      novedades.textContent = d.nuevas + " novedad(es) disponibles:";
      d.cambios.forEach(function (c) { lista_cambios.appendChild(el("li", { texto: c })); });
      bAct.hidden = false;
    }).catch(function (e) { novedades.textContent = "No se pudo comprobar: " + e.message; }).then(function () { bBuscar.disabled = false; });
  }
  bBuscar.addEventListener("click", buscar);
  bAct.addEventListener("click", function () {
    PIKER.confirmar("Actualizar PIker", "Se hace una copia de seguridad, se baja la versión nueva y PIker se reinicia solo (la pantalla se queda en negro unos segundos).", "Actualizar").then(function (ok) {
      if (!ok) return;
      bAct.disabled = true;
      PIKER.api("POST", "/api/sistema/copia").catch(function () {})
        .then(function () { return PIKER.api("POST", "/api/sistema/actualizar"); })
        .then(function (d) {
          PIKER.aviso(d.mensaje); ver.textContent = "versión " + d.despues; anterior = d.antes;
          bVolver.hidden = !(d.antes && d.antes !== d.despues);
          if (d.antes !== d.despues) return PIKER.api("POST", "/api/sistema/reiniciar-piker", {});
        }).catch(function (e) { PIKER.aviso("No se pudo actualizar: " + e.message); }).then(function () { bAct.disabled = false; buscar(); });
    });
  });
  bVolver.addEventListener("click", function () {
    PIKER.confirmar("Volver atrás", "Se vuelve a la versión " + anterior + " y PIker se reinicia.", "Volver").then(function (ok) {
      if (!ok) return;
      PIKER.api("POST", "/api/sistema/volver", { confirmar: true, version: anterior }).then(function (d) { PIKER.aviso(d.mensaje); bVolver.hidden = true; return PIKER.api("POST", "/api/sistema/reiniciar-piker", {}); })
        .catch(function (e) { PIKER.aviso("No se pudo: " + e.message); });
    });
  });
  raiz.appendChild(el("div", { clase: "fila" }, [bBuscar, bAct, bVolver]));
  raiz.appendChild(novedades); raiz.appendChild(lista_cambios);
  raiz.appendChild(el("p", { clase: "nota", texto: "Solo baja cambios nuevos si no pisan nada tuyo. Antes de actualizar se hace una copia de seguridad." }));

  raiz.appendChild(el("h2", { texto: "Copias de seguridad" }));
  var lista = el("ul", { clase: "lista" });
  function cargar() {
    PIKER.api("GET", "/api/sistema/copias").then(function (d) {
      lista.textContent = "";
      if (!d.copias.length) lista.appendChild(el("li", { texto: "Todavía no hay copias." }));
      d.copias.forEach(function (c) {
        var restaurar = el("button", { clase: "btn", type: "button", texto: "Restaurar", onclick: function () {
          PIKER.confirmar("Restaurar copia", "Se vuelve a la configuración y los datos de " + c.archivo + ". Antes se guarda una copia de lo actual, por si te arrepientes.", "Restaurar").then(function (ok) {
            if (ok) PIKER.api("POST", "/api/sistema/copia/restaurar", { archivo: c.archivo, confirmar: true }).then(function (r) { PIKER.aviso("Restaurado (" + r.restaurados + " archivos). Reinicia PIker para aplicar la configuración."); cargar(); })
              .catch(function (e) { PIKER.aviso("No se pudo: " + e.message); });
          });
        } });
        var borrar = el("button", { clase: "btn peligro", type: "button", texto: "Borrar", onclick: function () {
          PIKER.confirmar("Borrar copia", c.archivo + " se borrará para siempre.", "Borrar").then(function (ok) {
            if (ok) PIKER.api("POST", "/api/sistema/copia/borrar", { archivo: c.archivo, confirmar: true }).then(cargar).catch(function (e) { PIKER.aviso("No se pudo: " + e.message); });
          });
        } });
        var bajar = el("a", { clase: "btn", href: "/api/sistema/copia/descargar?archivo=" + encodeURIComponent(c.archivo), download: c.archivo, texto: "Descargar" });
        lista.appendChild(el("li", {}, [el("span", { texto: c.archivo + " · " + Math.max(1, Math.round(c.bytes / 1024)) + " KB" }), el("span", { clase: "fila" }, [bajar, restaurar, borrar])]));
      });
    }).catch(function () {});
  }
  var bCopia = el("button", { clase: "btn", type: "button", texto: "Hacer copia ahora", onclick: function () {
    bCopia.disabled = true;
    PIKER.api("POST", "/api/sistema/copia").then(function (d) { PIKER.aviso("Copia creada: " + d.archivo); cargar(); })
      .catch(function (e) { PIKER.aviso("No se pudo: " + e.message); }).then(function () { bCopia.disabled = false; });
  } });
  raiz.appendChild(el("div", { clase: "fila" }, [bCopia])); raiz.appendChild(lista); cargar();
  raiz.appendChild(el("p", { clase: "nota", texto: "Incluyen la configuración, las alarmas, los perfiles y los widgets. No incluyen fotos." }));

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
