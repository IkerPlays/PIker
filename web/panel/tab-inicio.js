"use strict";
PIKER.registrar({ id: "inicio", titulo: "Inicio", icono: "i-inicio", montar: function (raiz) {
  var el = PIKER.el;
  var reloj = el("div", { clase: "reloj" }), fecha = el("div", { clase: "fecha" });
  var rej = el("div", { clase: "rejilla" });
  var avisos = el("div", { clase: "fila" });
  raiz.appendChild(reloj); raiz.appendChild(fecha); raiz.appendChild(avisos); raiz.appendChild(rej);
  var t = {}, DIAS = ["domingo", "lunes", "martes", "miércoles", "jueves", "viernes", "sábado"], MESES = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre", "octubre", "noviembre", "diciembre"];
  function tarjeta(id, etq) {
    var v = el("div", { clase: "val", texto: "--" }), s = el("div", { clase: "sub" }), b = el("div", { clase: "barra" }, [el("i")]);
    rej.appendChild(el("div", { clase: "tarjeta" }, [el("div", { clase: "etq", texto: etq }), v, s, b]));
    t[id] = { v: v, s: s, b: b.firstChild, barra: b };
  }
  tarjeta("temp", "Temperatura"); tarjeta("cpu", "Procesador"); tarjeta("ram", "Memoria"); tarjeta("disco", "Almacenamiento");
  var info = el("div", { clase: "tarjeta" }, [el("div", { clase: "etq", texto: "Red y tiempo encendida" }), el("div", { clase: "val", texto: "--" }), el("div", { clase: "sub" })]);
  rej.appendChild(info);
  function poner(id, valor, sub, pct, alta) {
    t[id].v.textContent = valor; t[id].s.textContent = sub || "";
    t[id].b.style.width = (pct == null ? 0 : Math.max(0, Math.min(100, pct))) + "%";
    t[id].barra.classList.toggle("alta", !!alta);
  }
  function hora() {
    var d = new Date();
    reloj.textContent = ("0" + d.getHours()).slice(-2) + ":" + ("0" + d.getMinutes()).slice(-2);
    fecha.textContent = DIAS[d.getDay()] + ", " + d.getDate() + " de " + MESES[d.getMonth()];
  }
  function leer() {
    PIKER.api("GET", "/api/estado").then(function (s) {
      poner("temp", s.temp_c == null ? "--" : s.temp_c.toFixed(0) + " °C", s.temp_c == null ? "sin dato" : (s.temp_c >= 80 ? "Muy caliente" : s.temp_c >= 70 ? "Caliente" : "Normal"), s.temp_c, s.temp_c >= 70);
      poner("cpu", s.cpu_pct == null ? "--" : s.cpu_pct.toFixed(0) + " %", "", s.cpu_pct, s.cpu_pct >= 90);
      poner("ram", s.mem ? s.mem.pct.toFixed(0) + " %" : "--", s.mem ? s.mem.used_mb + " de " + s.mem.total_mb + " MB" : "", s.mem && s.mem.pct, s.mem && s.mem.pct >= 90);
      poner("disco", s.disk ? s.disk.pct.toFixed(0) + " %" : "--", s.disk ? s.disk.free_gb + " GB libres" : "", s.disk && s.disk.pct, s.disk && s.disk.pct >= 90);
      info.children[1].textContent = s.ip || "sin red";
      info.children[2].textContent = "Encendida " + PIKER.fmtTiempo(s.uptime_s) + " · " + s.host;
      avisos.textContent = "";
      var th = s.throttled && s.throttled.now || [];
      if (th.indexOf("undervolt") >= 0) avisos.appendChild(el("span", { clase: "etiqueta mal", texto: "Fuente floja: usa la de 27 W" }));
      if (th.indexOf("throttled") >= 0 || th.indexOf("soft_temp") >= 0) avisos.appendChild(el("span", { clase: "etiqueta aviso", texto: "CPU limitada por calor o corriente" }));
    }).catch(function () {});
  }
  hora(); leer();
  var a = setInterval(hora, 1000), b = setInterval(leer, 2000);
  return { parar: function () { clearInterval(a); clearInterval(b); } };
} });
