"use strict";
PIKER.registrar({ id: "alarmas", titulo: "Alarmas", icono: "i-alarma", montar: function (raiz) {
  var el = PIKER.el, DIAS = ["L", "M", "X", "J", "V", "S", "D"];
  raiz.appendChild(el("h1", { texto: "Alarmas y temporizadores" }));
  raiz.appendChild(el("h2", { texto: "Temporizador" }));
  var fila = el("div", { clase: "fila" }), activos = el("div", { clase: "rejilla" });
  [["1 min", 60], ["5 min", 300], ["10 min", 600], ["30 min", 1800]].forEach(function (x) {
    fila.appendChild(el("button", { clase: "btn", type: "button", texto: x[0], onclick: function () { nuevoTemp(x[1]); } }));
  });
  var min = el("input", { type: "number", min: "1", max: "1440", placeholder: "min", clase: "campo corto", "aria-label": "Minutos" });
  fila.appendChild(min); fila.appendChild(el("button", { clase: "btn primario", type: "button", texto: "Iniciar", onclick: function () { var m = Number(min.value); if (m >= 1 && m <= 1440) nuevoTemp(Math.round(m * 60)); else PIKER.aviso("Pon entre 1 y 1440 minutos"); } }));
  raiz.appendChild(fila); raiz.appendChild(activos);
  raiz.appendChild(el("h2", { texto: "Alarmas" }));
  var hora = el("input", { type: "time", value: "07:30", clase: "campo", "aria-label": "Hora de la alarma", "data-sin-teclado": "1" });
  var etq = el("input", { type: "text", maxlength: "40", placeholder: "Nombre (opcional)", clase: "campo", "aria-label": "Nombre de la alarma" });
  var sel = [true, true, true, true, true, false, false];
  var dias = el("div", { clase: "segmentos" });
  function pintarDias() { dias.textContent = ""; DIAS.forEach(function (d, i) { dias.appendChild(el("button", { type: "button", texto: d, "aria-pressed": String(sel[i]), "aria-label": ["lunes", "martes", "miércoles", "jueves", "viernes", "sábado", "domingo"][i], onclick: function () { sel[i] = !sel[i]; pintarDias(); } })); }); }
  pintarDias();
  raiz.appendChild(el("div", { clase: "fila" }, [hora, etq]));
  raiz.appendChild(el("div", { clase: "fila" }, [dias, el("button", { clase: "btn primario", type: "button", texto: "Añadir alarma", onclick: function () {
    var d = []; sel.forEach(function (v, i) { if (v) d.push(i); });
    if (!d.length) { PIKER.aviso("Elige al menos un día"); return; }
    PIKER.api("POST", "/api/alarmas/nueva", { hora: hora.value, dias: d, etiqueta: etq.value }).then(function () { etq.value = ""; cargar(); }).catch(function (e) { PIKER.aviso(e.message); });
  } })]));
  var lista = el("div", { clase: "rejilla" }); raiz.appendChild(lista);
  function nuevoTemp(s) { PIKER.api("POST", "/api/temporizador/nuevo", { segundos: s }).then(cargar).catch(function (e) { PIKER.aviso(e.message); }); }
  var datos = null;
  function fmt(s) { s = Math.max(0, Math.round(s)); var h = Math.floor(s / 3600), m = Math.floor(s % 3600 / 60), x = s % 60; return (h ? h + ":" + ("0" + m).slice(-2) : m) + ":" + ("0" + x).slice(-2); }
  function pintar() {
    if (!datos) return; activos.textContent = ""; lista.textContent = "";
    var desfase = datos.ahora - Date.now() / 1000;
    datos.temporizadores.forEach(function (t) {
      activos.appendChild(el("div", { clase: "tarjeta" }, [el("div", { clase: "val", texto: fmt(t.fin - (Date.now() / 1000 + desfase)) }), el("div", { clase: "sub", texto: t.etiqueta || "Temporizador" }),
        el("div", { clase: "fila" }, [el("button", { clase: "btn", type: "button", texto: "Cancelar", onclick: function () { PIKER.api("POST", "/api/temporizador/cancelar", { id: t.id }).then(cargar); } })])]));
    });
    datos.alarmas.forEach(function (a) {
      lista.appendChild(el("div", { clase: "tarjeta" }, [el("div", { clase: "val", texto: a.hora }), el("div", { clase: "sub", texto: (a.etiqueta ? a.etiqueta + " · " : "") + (a.dias.length === 7 ? "Todos los días" : a.dias.map(function (i) { return DIAS[i]; }).join(" ")) }),
        el("div", { clase: "fila" }, [el("button", { clase: "btn" + (a.activa ? " primario" : ""), type: "button", texto: a.activa ? "Activada" : "Desactivada", onclick: function () { PIKER.api("POST", "/api/alarmas/activar", { id: a.id, activa: !a.activa }).then(cargar); } }),
          el("button", { clase: "btn", type: "button", texto: "Borrar", onclick: function () { PIKER.api("POST", "/api/alarmas/borrar", { id: a.id }).then(cargar); } })])]));
    });
  }
  function cargar() { return PIKER.api("GET", "/api/alarmas").then(function (d) { datos = d; pintar(); }).catch(function () {}); }
  cargar();
  var a = setInterval(cargar, 10000), b = setInterval(pintar, 1000);
  return { parar: function () { clearInterval(a); clearInterval(b); } };
} });
