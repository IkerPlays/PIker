"use strict";
PIKER.registrar({ id: "pantalla", titulo: "Pantalla", icono: "i-pantalla", montar: function (raiz) {
  var el = PIKER.el;
  raiz.appendChild(el("h1", { texto: "Pantalla" }));
  var cuerpo = el("div"); raiz.appendChild(cuerpo);
  function guardar(cambio) {
    return PIKER.api("POST", "/api/pantalla", cambio).then(function (d) { PIKER_PANTALLA.cargar(); if (d.nota) PIKER.aviso(d.nota); dibujar(d); }).catch(function (e) { PIKER.aviso("No se pudo: " + e.message); });
  }
  function segmentos(opciones, actual, fn) {
    var g = el("div", { clase: "segmentos", role: "group" });
    opciones.forEach(function (o) { g.appendChild(el("button", { type: "button", texto: o[1], "aria-pressed": String(o[0] === actual), onclick: function () { fn(o[0]); } })); });
    return g;
  }
  function deslizador(min, max, valor, etiqueta, fn, unidad) {
    var v = el("span", { clase: "etiqueta", texto: valor + unidad });
    var r = el("input", { type: "range", min: String(min), max: String(max), value: String(valor), clase: "deslizador", "aria-label": etiqueta });
    r.addEventListener("input", function () { v.textContent = r.value + unidad; }); r.addEventListener("change", function () { fn(Number(r.value)); });
    return el("div", { clase: "fila" }, [r, v]);
  }
  function ajuste(t, ayuda, ctl) { return el("div", { clase: "ajuste" }, [el("div", { clase: "tit", texto: t }), ayuda ? el("div", { clase: "ayuda", texto: ayuda }) : null, ctl]); }
  function dibujar(d) {
    cuerpo.textContent = "";
    cuerpo.appendChild(ajuste("Modo noche", "Colores cálidos y menos brillo. En automático va de las " + d.noche_desde + ":00 a las " + d.noche_hasta + ":00 (se cambia en piker.conf). Ahora mismo: " + (d.noche_activa ? "activado" : "desactivado") + ".",
      segmentos([["auto", "Automático"], ["on", "Siempre"], ["off", "Nunca"]], d.noche, function (v) { guardar({ noche: v }); })));
    cuerpo.appendChild(ajuste("Brillo de la noche", "Qué tan oscura queda la pantalla en modo noche.", deslizador(10, 100, d.noche_nivel, "Brillo de la noche", function (v) { guardar({ noche_nivel: v }); }, " %")));
    cuerpo.appendChild(ajuste("Brillo de la pantalla", d.brillo_real ? "Cambia la retroiluminación real de la pantalla." : "Esta pantalla no permite cambiar el brillo desde el sistema (usa sus botones).",
      d.brillo_real ? deslizador(5, 100, d.brillo, "Brillo de la pantalla", function (v) { guardar({ brillo: v }); }, " %") : null));
    cuerpo.appendChild(ajuste("Salvapantallas", "Burbujas, reloj y tus fotos (las de la carpeta de importación de tarjetas) cuando nadie toca la pantalla.",
      el("div", { clase: "fila" }, [segmentos([[true, "Activado"], [false, "Desactivado"]], d.salvapantallas, function (v) { guardar({ salvapantallas: v }); }),
        segmentos([[2, "2 min"], [5, "5 min"], [15, "15 min"], [30, "30 min"]], d.salvapantallas_min, function (v) { guardar({ salvapantallas_min: v }); }),
        el("button", { clase: "btn", type: "button", texto: "Probar ahora", onclick: function () { setTimeout(PIKER_PANTALLA.activar, 250); } })])));
    cuerpo.appendChild(ajuste("Gestos táctiles", "Desliza a izquierda o derecha para cambiar de sección, y hacia abajo desde el borde de arriba para los ajustes rápidos.",
      segmentos([[true, "Activados"], [false, "Desactivados"]], d.gestos, function (v) { guardar({ gestos: v }); })));
  }
  PIKER.api("GET", "/api/pantalla").then(dibujar).catch(function () { cuerpo.appendChild(el("p", { clase: "nota", texto: "No se pudieron leer los ajustes." })); });
} });
