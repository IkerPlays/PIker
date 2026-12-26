"use strict";
PIKER.registrar({ id: "sd", titulo: "Tarjeta SD", icono: "i-sd", montar: function (raiz) {
  var el = PIKER.el;
  raiz.appendChild(el("h1", { texto: "Tarjeta SD y memorias USB" }));
  var lista = el("div", { clase: "rejilla" }), vacio = el("p", { clase: "nota" });
  raiz.appendChild(vacio); raiz.appendChild(lista);
  raiz.appendChild(el("p", { clase: "nota", texto: "Al importar se copian las fotos y vídeos sin borrar nada de la tarjeta y sin sobrescribir lo que ya tengas. Después puedes expulsarla con seguridad." }));
  function accion(ruta, dev, ok, boton) {
    boton.disabled = true;
    PIKER.api("POST", ruta, { dev: dev }).then(function (d) { PIKER.aviso(ok(d)); cargar(); }).catch(function (e) { PIKER.aviso("No se pudo: " + e.message); }).then(function () { boton.disabled = false; });
  }
  function cargar() {
    PIKER.api("GET", "/api/sd").then(function (d) {
      lista.textContent = "";
      vacio.textContent = d.dispositivos.length ? "" : "No hay ninguna tarjeta ni memoria conectada. Mete una en el lector.";
      d.dispositivos.forEach(function (x) {
        var bi = el("button", { clase: "btn primario", type: "button", texto: "Importar fotos" });
        bi.onclick = function () { accion("/api/sd/importar", x.dev, function (r) { return r.copiadas + " copiadas, " + r.omitidas + " ya estaban" + (r.errores ? ", " + r.errores + " con error" : ""); }, bi); };
        var be = el("button", { clase: "btn", type: "button", texto: "Expulsar" });
        be.onclick = function () { accion("/api/sd/expulsar", x.dev, function (r) { return r.mensaje; }, be); };
        lista.appendChild(el("div", { clase: "tarjeta" }, [el("div", { clase: "val", texto: x.etiqueta || "Sin nombre" }), el("div", { clase: "sub", texto: x.tam + " · " + x.tipo + (x.montada ? " · montada" : "") }), el("div", { clase: "fila" }, [bi, be])]));
      });
    }).catch(function () { vacio.textContent = "No se pudo leer la lista de dispositivos."; });
  }
  cargar();
  var t = setInterval(cargar, 4000);
  return { parar: function () { clearInterval(t); } };
} });
