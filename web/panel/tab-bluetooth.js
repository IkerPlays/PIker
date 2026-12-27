"use strict";
PIKER.registrar({ id: "bluetooth", titulo: "Bluetooth", icono: "i-bluetooth", montar: function (raiz) {
  var el = PIKER.el;
  raiz.appendChild(el("h1", { texto: "Bluetooth" }));
  var aviso = el("p", { clase: "nota" }), lista = el("div", { clase: "rejilla" });
  var btn = el("button", { clase: "btn primario", type: "button", texto: "Buscar dispositivos (8 s)", onclick: function () { cargar(true); } });
  raiz.appendChild(el("div", { clase: "fila" }, [btn])); raiz.appendChild(aviso); raiz.appendChild(lista);
  raiz.appendChild(el("p", { clase: "nota", texto: "Pon tus auriculares o altavoz en modo emparejamiento antes de buscar. El último dispositivo que conectes se reconecta solo al encender la Pi. Para elegirlo como salida de sonido, ve a Audio." }));
  var vivo = true;
  function accion(ruta, mac, ok) { PIKER.aviso("Un momento…"); PIKER.api("POST", "/api/bluetooth/" + ruta, { mac: mac }).then(function () { PIKER.aviso(ok); cargar(false); }).catch(function (e) { PIKER.aviso("No se pudo: " + e.message); }); }
  function pedirPin(d) {
    var pin = el("input", { type: "number", placeholder: "PIN (4-6 cifras)", "aria-label": "PIN", clase: "campo", "data-sin-teclado": "" });
    var caja = el("div", { clase: "ajuste" }, [el("div", { clase: "tit", texto: "PIN para " + d.nombre }), el("p", { clase: "nota", texto: "Teclados, ratones y algunos altavoces piden un PIN. Si no lo sabes, prueba 0000 o 1234. Algunos teclados muestran un número que hay que escribir en el propio teclado." }),
      el("div", { clase: "fila" }, [pin, el("button", { clase: "btn primario", type: "button", texto: "Emparejar", onclick: function () { caja.remove(); PIKER.aviso("Emparejando…"); PIKER.api("POST", "/api/bluetooth/emparejar-pin", { mac: d.mac, pin: String(pin.value) }).then(function () { PIKER.aviso("Emparejado"); cargar(false); }).catch(function (e) { PIKER.aviso(e.message); }); } }),
        el("button", { clase: "btn", type: "button", texto: "Cancelar", onclick: function () { caja.remove(); } })])]);
    raiz.insertBefore(caja, lista); pin.focus();
  }
  function tarjeta(d) {
    var acc = [];
    if (!d.emparejado) {
      acc.push(el("button", { clase: "btn primario", type: "button", texto: "Emparejar", onclick: function () { accion("emparejar", d.mac, "Emparejado y conectado"); } }));
      acc.push(el("button", { clase: "btn", type: "button", texto: "Con PIN…", onclick: function () { pedirPin(d); } }));
    }
    else if (d.conectado) acc.push(el("button", { clase: "btn", type: "button", texto: "Desconectar", onclick: function () { accion("desconectar", d.mac, "Desconectado"); } }));
    else acc.push(el("button", { clase: "btn primario", type: "button", texto: "Conectar", onclick: function () { accion("conectar", d.mac, "Conectado"); } }));
    if (d.emparejado) acc.push(el("button", { clase: "btn", type: "button", texto: "Reconectar solo", "aria-label": "Reconectar solo a " + d.nombre, onclick: function () { PIKER.api("POST", "/api/bluetooth/confianza", { mac: d.mac, valor: true }).then(function () { PIKER.aviso("Se reconectará solo"); }).catch(function (e) { PIKER.aviso(e.message); }); } }));
    if (d.emparejado) acc.push(el("button", { clase: "btn", type: "button", texto: "Olvidar", onclick: function () { PIKER.confirmar("Olvidar " + d.nombre, "Tendrás que volver a emparejarlo.", "Olvidar").then(function (ok) { if (ok) accion("olvidar", d.mac, "Olvidado"); }); } }));
    return el("div", { clase: "tarjeta" }, [el("div", { clase: "val peq", texto: d.nombre }), el("span", { clase: "etiqueta " + (d.conectado ? "ok" : ""), texto: d.conectado ? "conectado" : d.emparejado ? "emparejado" : "nuevo" }), el("div", { clase: "fila" }, acc)]);
  }
  function cargar(buscar) {
    btn.disabled = true; if (buscar) aviso.textContent = "Buscando…";
    PIKER.api(buscar ? "POST" : "GET", buscar ? "/api/bluetooth/buscar" : "/api/bluetooth", {}).then(function (d) {
      if (!vivo) return; lista.textContent = ""; aviso.textContent = d.dispositivos.length ? "" : "No hay dispositivos. Pulsa «Buscar dispositivos».";
      d.dispositivos.forEach(function (x) { lista.appendChild(tarjeta(x)); });
    }).catch(function (e) { aviso.textContent = e.message; }).then(function () { btn.disabled = false; });
  }

  var det = el("details", { clase: "avanzado" }, [el("summary", { texto: "Ajustes avanzados" })]), cuerpoAv = el("div"); det.appendChild(cuerpoAv); raiz.appendChild(det);
  function ajuste(t, ctl) { return el("div", { clase: "ajuste" }, [el("div", { clase: "tit", texto: t }), ctl]); }
  function seg(actual, fn) { return el("div", { clase: "segmentos", role: "group" }, [[true, "Sí"], [false, "No"]].map(function (o) { return el("button", { type: "button", texto: o[1], "aria-pressed": String(o[0] === actual), onclick: function () { fn(o[0]); } }); })); }
  function avanzado() {
    PIKER.api("GET", "/api/bluetooth/adaptador").then(function (a) {
      cuerpoAv.textContent = "";
      function poner(clave, v) { PIKER.api("POST", "/api/bluetooth/adaptador", { clave: clave, valor: v }).then(avanzado).catch(function (e) { PIKER.aviso("No se pudo: " + e.message); }); }
      cuerpoAv.appendChild(ajuste("Bluetooth encendido", seg(a.encendido, function (v) { poner("encendido", v); })));
      cuerpoAv.appendChild(ajuste("Visible para otros aparatos", el("div", {}, [seg(a.visible, function (v) { poner("visible", v); }), el("p", { clase: "nota", texto: "Actívalo solo cuando quieras emparejar un móvil o un ordenador con la Pi; luego apágalo." })])));
      cuerpoAv.appendChild(ajuste("Acepta emparejamientos", seg(a.emparejable, function (v) { poner("emparejable", v); })));
      var n = el("input", { type: "text", maxlength: "32", value: a.nombre, "aria-label": "Nombre de la Pi", clase: "campo" });
      cuerpoAv.appendChild(ajuste("Nombre de la Pi", el("div", { clase: "fila" }, [n, el("button", { clase: "btn", type: "button", texto: "Guardar nombre", onclick: function () { PIKER.api("POST", "/api/bluetooth/nombre", { nombre: n.value }).then(function () { PIKER.aviso("Nombre guardado"); }).catch(function (e) { PIKER.aviso(e.message); }); } })])));
    }).catch(function (e) { cuerpoAv.textContent = e.message; });
  }
  det.addEventListener("toggle", function () { if (det.open) avanzado(); });
  cargar(false);
  return { parar: function () { vivo = false; } };
} });
