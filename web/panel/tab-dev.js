"use strict";
PIKER.registrar({ id: "dev", titulo: "Dev", icono: "i-dev", montar: function (raiz) {
  var el = PIKER.el;
  raiz.appendChild(el("h1", { texto: "Modo Dev" }));
  var cuerpo = el("div"); raiz.appendChild(cuerpo);
  function pre(txt) { var p = el("pre", { clase: "consola" }); p.textContent = txt; return p; }
  PIKER.api("GET", "/api/dev").then(function (d) {
    if (!d.activo) { cuerpo.appendChild(el("p", { clase: "nota", texto: "El modo Dev está desactivado. Para usarlo, entra desde el selector en «Modo Dev», o edita /etc/piker/piker.conf, pon enabled = true en la sección [dev] y reinicia el servicio." })); return; }
    var salida = pre("Elige un comando o un registro.");
    cuerpo.appendChild(el("h2", { texto: "Servicios" }));
    var serv = el("div", { clase: "fila" }); cuerpo.appendChild(serv);
    function cargarServ() {
      PIKER.api("GET", "/api/dev/servicios").then(function (r) {
        serv.textContent = "";
        r.servicios.forEach(function (s) {
          var ok = s.estado === "active";
          serv.appendChild(el("div", { clase: "tarjeta" }, [el("div", { clase: "val peq", texto: s.unidad }), el("span", { clase: "etiqueta " + (ok ? "ok" : "mal"), texto: s.estado }),
            el("div", { clase: "fila" }, [el("button", { clase: "btn", type: "button", texto: "Registro", onclick: function () { registro(s.unidad); } }),
              el("button", { clase: "btn", type: "button", texto: "Reiniciar", onclick: function () { PIKER.api("POST", "/api/dev/reiniciar", { unidad: s.unidad }).then(function () { PIKER.aviso("Reiniciado " + s.unidad); setTimeout(cargarServ, 1500); }).catch(function (e) { PIKER.aviso("No se pudo: " + e.message); }); } })])]));
        });
      }).catch(function () {});
    }
    function registro(u) { salida.textContent = "Cargando…"; PIKER.api("GET", "/api/dev/registro?unidad=" + u + "&lineas=150").then(function (r) { salida.textContent = r.texto || "(vacío)"; salida.scrollTop = salida.scrollHeight; }).catch(function (e) { salida.textContent = e.message; }); }
    cargarServ();
    cuerpo.appendChild(el("h2", { texto: "Comandos de diagnóstico" }));
    var fila = el("div", { clase: "fila" }); cuerpo.appendChild(fila);
    PIKER.api("GET", "/api/dev/comandos").then(function (r) {
      r.comandos.forEach(function (c) {
        fila.appendChild(el("button", { clase: "btn", type: "button", texto: c, onclick: function () {
          salida.textContent = "Ejecutando…";
          PIKER.api("POST", "/api/dev/ejecutar", { nombre: c }).then(function (x) { salida.textContent = "$ " + x.comando + "\n" + (x.salida || "(sin salida)"); }).catch(function (e) { salida.textContent = e.message; });
        } }));
      });
    });
    cuerpo.appendChild(salida);
    cuerpo.appendChild(el("h2", { texto: "API" }));
    var rutas = pre("…"); cuerpo.appendChild(rutas);
    PIKER.api("GET", "/api/dev/rutas").then(function (r) { rutas.textContent = r.rutas.join("\n"); });
  }).catch(function () { cuerpo.appendChild(el("p", { clase: "nota", texto: "No se pudo comprobar el modo Dev." })); });
} });
