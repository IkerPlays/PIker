"use strict";
// Pestaña Medios: Jellyfin (películas, series y música desde tu SSD). Se enciende y se apaga desde aquí.
PIKER.registrar({ id: "medios", titulo: "Medios", icono: "i-musica", montar: function (raiz) {
  var el = PIKER.el;
  raiz.appendChild(el("h1", { texto: "Medios (Jellyfin)" }));
  var cuerpo = el("div"); raiz.appendChild(cuerpo);
  function cargar() {
    PIKER.api("GET", "/api/medios").then(function (d) {
      cuerpo.textContent = "";
      if (!d.instalado) {
        cuerpo.appendChild(el("p", { clase: "nota", texto: "Jellyfin es tu propio servidor de películas, series y música; va muy bien con el SSD. No está instalado. Para instalarlo (descarga el instalador oficial y te lo deja para que lo revises):" }));
        var c = el("pre", { clase: "codigo" }); c.textContent = "sudo /opt/piker/bin/piker-jellyfin-instalar"; cuerpo.appendChild(c);
        return;
      }
      cuerpo.appendChild(el("div", { clase: "tarjeta" }, [el("div", { clase: "etq", texto: d.activo ? "En marcha" : "Apagado" }), el("div", { clase: "val", texto: d.url || "sin red" })]));
      function accion(a) { return function () { PIKER.api("POST", "/api/medios/accion", { accion: a }).then(function () { setTimeout(cargar, 1500); }).catch(function (e) { PIKER.aviso(e.message); }); }; }
      cuerpo.appendChild(el("div", { clase: "fila" }, [d.activo ? el("button", { type: "button", clase: "btn", texto: "Apagar", onclick: accion("apagar") }) : el("button", { type: "button", clase: "btn primario", texto: "Encender", onclick: accion("encender") })]));
      cuerpo.appendChild(el("p", { clase: "nota", texto: "Abre esa dirección desde cualquier aparato de tu red. Gasta CPU y calor mientras se usa: apágalo cuando no lo necesites." }));
    }).catch(function (e) { cuerpo.textContent = e.message; });
  }
  cargar();
  return {};
} });
