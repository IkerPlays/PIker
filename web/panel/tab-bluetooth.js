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
  function tarjeta(d) {
    var acc = [];
    if (!d.emparejado) acc.push(el("button", { clase: "btn primario", type: "button", texto: "Emparejar", onclick: function () { accion("emparejar", d.mac, "Emparejado y conectado"); } }));
    else if (d.conectado) acc.push(el("button", { clase: "btn", type: "button", texto: "Desconectar", onclick: function () { accion("desconectar", d.mac, "Desconectado"); } }));
    else acc.push(el("button", { clase: "btn primario", type: "button", texto: "Conectar", onclick: function () { accion("conectar", d.mac, "Conectado"); } }));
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
  cargar(false);
  return { parar: function () { vivo = false; } };
} });
