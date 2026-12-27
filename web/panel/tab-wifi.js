"use strict";
PIKER.registrar({ id: "wifi", titulo: "Wi-Fi", icono: "i-wifi", montar: function (raiz) {
  var el = PIKER.el;
  raiz.appendChild(el("h1", { texto: "Wi-Fi" }));
  var aviso = el("p", { clase: "nota" }), lista = el("div", { clase: "rejilla" });
  var btn = el("button", { clase: "btn", type: "button", texto: "Buscar redes", onclick: function () { cargar(true); } });
  raiz.appendChild(el("div", { clase: "fila" }, [btn])); raiz.appendChild(aviso); raiz.appendChild(lista);
  var vivo = true;
  function barras(n) { return n >= 75 ? "Señal excelente" : n >= 50 ? "Señal buena" : n >= 25 ? "Señal regular" : "Señal débil"; }
  function conectar(r, clave, b) {
    b.disabled = true; PIKER.aviso("Conectando a " + r.ssid + "…");
    PIKER.api("POST", "/api/wifi/conectar", { ssid: r.ssid, clave: clave || "" }).then(function (d) { PIKER.aviso(d.mensaje); cargar(false); })
      .catch(function (e) { PIKER.aviso(e.message); }).then(function () { b.disabled = false; });
  }
  function tarjeta(r) {
    var clave = r.segura && !r.guardada && !r.conectada ? el("input", { type: "password", maxlength: "63", placeholder: "Contraseña", "aria-label": "Contraseña de " + r.ssid, clase: "campo" }) : null;
    var acc = [];
    if (!r.conectada) { var b = el("button", { clase: "btn primario", type: "button", texto: "Conectar" }); b.onclick = function () { conectar(r, clave && clave.value, b); }; acc.push(b); }
    if (r.guardada) acc.push(el("button", { clase: "btn", type: "button", texto: "Olvidar", onclick: function () {
      PIKER.confirmar("Olvidar " + r.ssid, "Tendrás que volver a poner la contraseña para conectarte.", "Olvidar").then(function (ok) { if (ok) PIKER.api("POST", "/api/wifi/olvidar", { ssid: r.ssid }).then(function () { cargar(false); }).catch(function (e) { PIKER.aviso(e.message); }); });
    } }));
    return el("div", { clase: "tarjeta" }, [el("div", { clase: "val peq", texto: r.ssid }),
      el("div", { clase: "sub", texto: (r.conectada ? "Conectada · " : "") + barras(r.senal) + " (" + r.senal + " %)" + (r.segura ? " · con contraseña" : " · abierta") }),
      clave ? el("div", { clase: "fila" }, [clave]) : null, el("div", { clase: "fila" }, acc)]);
  }
  function cargar(escanear) {
    btn.disabled = true; if (escanear) aviso.textContent = "Buscando…";
    PIKER.api("GET", "/api/wifi" + (escanear ? "?escanear=1" : "")).then(function (d) {
      if (!vivo) return; lista.textContent = "";
      aviso.textContent = d.redes.length ? "" : "No veo ninguna red. Acércate al router.";
      d.redes.forEach(function (r) { lista.appendChild(tarjeta(r)); });
    }).catch(function (e) { aviso.textContent = e.message; }).then(function () { btn.disabled = false; });
  }
  cargar(false);
  return { parar: function () { vivo = false; } };
} });
