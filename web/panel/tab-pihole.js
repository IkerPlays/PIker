"use strict";
// Pestaña Pi-hole: estadísticas del bloqueador de anuncios y pausa/reanudar.
PIKER.registrar({ id: "pihole", titulo: "Pi-hole", icono: "i-escudo", montar: function (raiz) {
  var el = PIKER.el;
  raiz.appendChild(el("h1", { texto: "Pi-hole" }));
  var cuerpo = el("div"); raiz.appendChild(cuerpo);
  function cargar() {
    PIKER.api("GET", "/api/pihole").then(function (d) {
      cuerpo.textContent = "";
      if (!d.instalado) {
        cuerpo.appendChild(el("p", { clase: "nota", texto: "Pi-hole bloquea anuncios y rastreadores en toda tu red. No está instalado en esta Pi." }));
        cuerpo.appendChild(el("p", { clase: "nota", texto: "Para instalarlo (descarga el instalador oficial y te lo deja para que lo revises):" }));
        var c = el("pre", { clase: "codigo" }); c.textContent = "sudo /opt/piker/bin/piker-pihole-instalar"; cuerpo.appendChild(c);
        return;
      }
      var e = d.estadisticas;
      if (!e) { cuerpo.appendChild(el("p", { clase: "nota", texto: d.nota || "No puedo leer las estadísticas ahora." })); return; }
      var rej = el("div", { clase: "rejilla" });
      [["Consultas hoy", Math.round(e.consultas || 0)], ["Bloqueadas", Math.round(e.bloqueadas || 0)], ["Porcentaje", (e.pct || 0).toFixed(1) + " %"], ["Dominios en la lista", Math.round(e.dominios || 0)]].forEach(function (x) {
        rej.appendChild(el("div", { clase: "tarjeta" }, [el("div", { clase: "etq", texto: x[0] }), el("div", { clase: "val", texto: String(x[1]) })]));
      });
      cuerpo.appendChild(rej);
      var f = el("div", { clase: "fila" });
      function poner(activo, minutos) { return function () { PIKER.api("POST", "/api/pihole/bloqueo", { activo: activo, minutos: minutos || 0 }).then(function () { PIKER.aviso(activo ? "Bloqueo activado" : "Bloqueo en pausa"); cargar(); }).catch(function (x) { PIKER.aviso(x.message); }); }; }
      if (e.activo === false) f.appendChild(el("button", { type: "button", clase: "btn primario", texto: "Reactivar el bloqueo", onclick: poner(true) }));
      else { f.appendChild(el("button", { type: "button", clase: "btn", texto: "Pausar 5 minutos", onclick: poner(false, 5) })); f.appendChild(el("button", { type: "button", clase: "btn", texto: "Pausar 1 hora", onclick: poner(false, 60) })); }
      cuerpo.appendChild(f);
      cuerpo.appendChild(el("p", { clase: "nota", texto: "Para que bloquee en todos tus aparatos, pon la IP de esta Pi como DNS en tu router. Ajustes avanzados: http://" + location.hostname + "/admin" }));
    }).catch(function (x) { cuerpo.textContent = x.message; });
  }
  cargar();
  var t = setInterval(function () { if (document.body.contains(raiz)) cargar(); else clearInterval(t); }, 10000);
  return { parar: function () { clearInterval(t); } };
} });
