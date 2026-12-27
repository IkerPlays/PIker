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

  // ---------- ajustes avanzados ----------
  var det = el("details", { clase: "avanzado" }, [el("summary", { texto: "Ajustes avanzados" })]);
  var cuerpoAv = el("div"); det.appendChild(cuerpoAv); raiz.appendChild(det);
  function ok(msg) { PIKER.aviso(msg || "Hecho"); avanzado(); }
  function mal(e) { PIKER.aviso("No se pudo: " + e.message); }
  function campo(ph, tipo, valor) { var i = el("input", { type: tipo || "text", placeholder: ph, "aria-label": ph, clase: "campo", value: valor || "" }); return i; }
  function fila(t, ctl) { return el("div", { clase: "ajuste" }, [el("div", { clase: "tit", texto: t }), ctl]); }
  function avanzado() {
    PIKER.api("GET", "/api/wifi/avanzado").then(function (d) {
      cuerpoAv.textContent = "";
      if (d.radio === null) cuerpoAv.appendChild(fila("Wi-Fi encendido", el("span", { clase: "etiqueta aviso", texto: "No disponible: NetworkManager no responde" })));
      else cuerpoAv.appendChild(fila("Wi-Fi encendido", el("div", { clase: "fila" }, [
        el("span", { clase: "etiqueta " + (d.radio ? "ok" : "aviso"), texto: d.radio ? "Encendido" : "Apagado" }),
        el("button", { clase: "btn", type: "button", texto: d.radio ? "Apagar Wi-Fi" : "Encender Wi-Fi", onclick: function () { PIKER.api("POST", "/api/wifi/radio", { activo: !d.radio }).then(function () { ok("Hecho"); }).catch(mal); } })])));
      if (d.detalles) {
        var x = d.detalles;
        cuerpoAv.appendChild(fila("Conexión actual", el("ul", { clase: "lista" }, [
          el("li", {}, [el("span", { texto: "Red" }), el("span", { texto: x.conexion || "—" })]), el("li", {}, [el("span", { texto: "IP" }), el("span", { texto: x.ip || "—" })]),
          el("li", {}, [el("span", { texto: "Puerta de enlace" }), el("span", { texto: x.puerta || "—" })]), el("li", {}, [el("span", { texto: "DNS" }), el("span", { texto: x.dns.join(", ") || "—" })]),
          el("li", {}, [el("span", { texto: "Dirección MAC" }), el("span", { texto: x.mac || "—" })])])));
      }
      if (d.guardadas.length) {
        var sel = el("select", { clase: "campo", "aria-label": "Red guardada" }); d.guardadas.forEach(function (g) { sel.appendChild(el("option", { value: g, texto: g })); });
        var modo = el("select", { clase: "campo", "aria-label": "Tipo de IP" }, [el("option", { value: "auto", texto: "Automática (DHCP)" }), el("option", { value: "manual", texto: "Fija" })]);
        var ip = campo("IP, ej. 192.168.1.50"), pre = campo("Máscara /24", "number", "24"), gw = campo("Puerta de enlace"), dns = campo("DNS separados por coma");
        var fijos = el("div", { clase: "fila" }, [ip, pre, gw, dns]); fijos.hidden = true;
        modo.onchange = function () { fijos.hidden = modo.value !== "manual"; };
        cuerpoAv.appendChild(fila("IP de una red guardada", el("div", {}, [el("div", { clase: "fila" }, [sel, modo]), fijos,
          el("div", { clase: "fila" }, [el("button", { clase: "btn primario", type: "button", texto: "Guardar IP", onclick: function () {
            PIKER.api("POST", "/api/wifi/ip", { ssid: sel.value, modo: modo.value, ip: ip.value.trim(), prefijo: Number(pre.value), puerta: gw.value.trim(), dns: dns.value.split(",").map(function (v) { return v.trim(); }).filter(Boolean) }).then(function () { ok("IP guardada"); }).catch(mal); } })]),
          el("p", { clase: "nota", texto: "Con IP fija, usa una dirección libre de tu red. Si te equivocas y pierdes la conexión, vuelve a «Automática» con un cable Ethernet." })])));
        var auto = el("div", { clase: "fila" }, [el("button", { clase: "btn", type: "button", texto: "Conectar sola", onclick: function () { PIKER.api("POST", "/api/wifi/autoconectar", { ssid: sel.value, valor: true }).then(function () { ok("Se conectará sola"); }).catch(mal); } }),
          el("button", { clase: "btn", type: "button", texto: "No conectar sola", onclick: function () { PIKER.api("POST", "/api/wifi/autoconectar", { ssid: sel.value, valor: false }).then(function () { ok("Ya no se conectará sola"); }).catch(mal); } })]);
        cuerpoAv.appendChild(fila("Conexión automática (de la red elegida arriba)", auto));
      }
      var os = campo("Nombre de la red oculta"), oc = campo("Contraseña (si tiene)", "password");
      cuerpoAv.appendChild(fila("Red oculta", el("div", { clase: "fila" }, [os, oc, el("button", { clase: "btn", type: "button", texto: "Conectar", onclick: function () { PIKER.api("POST", "/api/wifi/oculta", { ssid: os.value, clave: oc.value }).then(function (r) { ok(r.mensaje); }).catch(mal); } })])));
      var pais = campo("País (2 letras, ej. ES)", "text", d.pais && d.pais !== "00" ? d.pais : ""); pais.maxLength = 2;
      cuerpoAv.appendChild(fila("País del Wi-Fi", el("div", {}, [el("div", { clase: "fila" }, [pais, el("button", { clase: "btn", type: "button", texto: "Guardar país", onclick: function () { PIKER.api("POST", "/api/wifi/pais", { pais: pais.value.toUpperCase() }).then(function () { ok("País guardado"); }).catch(mal); } })]),
        el("p", { clase: "nota", texto: "Decide qué canales Wi-Fi se pueden usar. Si no ves tu red de 5 GHz, prueba a poner tu país." })])));
    }).catch(function () { cuerpoAv.textContent = "No se pudieron leer los ajustes."; });
  }
  det.addEventListener("toggle", function () { if (det.open) avanzado(); });
  cargar(false);
  return { parar: function () { vivo = false; } };
} });
