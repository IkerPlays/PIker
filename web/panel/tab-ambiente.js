"use strict";
PIKER.registrar({ id: "ambiente", titulo: "Ambiente", icono: "i-ambiente", montar: function (raiz) {
  var el = PIKER.el, NS = "http://www.w3.org/2000/svg";
  raiz.appendChild(el("h1", { texto: "Ambiente" }));
  var aviso = el("p", { clase: "nota" }), rej = el("div", { clase: "rejilla" });
  raiz.appendChild(aviso); raiz.appendChild(rej);
  var vals = {};
  [["temp", "Temperatura"], ["hum", "Humedad"], ["pres", "Presión"]].forEach(function (x) {
    var v = el("div", { clase: "val", texto: "--" }), s = el("div", { clase: "sub" });
    rej.appendChild(el("div", { clase: "tarjeta" }, [el("div", { clase: "etq", texto: x[1] }), v, s])); vals[x[0]] = { v: v, s: s };
  });
  var rango = "24h", fila = el("div", { clase: "fila" }), graf = el("div", { clase: "tarjeta grafica" });
  ["1h", "24h", "7d"].forEach(function (r) {
    fila.appendChild(el("button", { clase: "btn", type: "button", texto: r === "1h" ? "1 hora" : r === "24h" ? "24 horas" : "7 días", "data-r": r, onclick: function () { rango = r; cargarHist(); } }));
  });
  fila.appendChild(el("a", { clase: "btn", href: "/api/sensor/csv?rango=7d", download: "ambiente.csv", texto: "Descargar CSV (7 días)" }));
  raiz.appendChild(el("h2", { texto: "Temperatura" })); raiz.appendChild(fila); raiz.appendChild(graf);

  function dibujar(pts) {
    graf.textContent = "";
    var datos = pts.filter(function (p) { return p.temp_c != null; });
    if (datos.length < 2) { graf.appendChild(el("p", { clase: "nota", texto: "Todavía no hay suficientes medidas." })); return; }
    var W = 640, H = 200, P = 34, t0 = datos[0].ts, t1 = datos[datos.length - 1].ts || t0 + 1;
    var min = Math.min.apply(null, datos.map(function (p) { return p.temp_c; })), max = Math.max.apply(null, datos.map(function (p) { return p.temp_c; }));
    if (max - min < 2) { min -= 1; max += 1; }
    function X(t) { return P + (t - t0) / Math.max(1, t1 - t0) * (W - P - 8); }
    function Y(v) { return H - 22 - (v - min) / (max - min) * (H - 40); }
    var svg = document.createElementNS(NS, "svg"); svg.setAttribute("viewBox", "0 0 " + W + " " + H); svg.setAttribute("class", "svg-grafica"); svg.setAttribute("role", "img");
    svg.setAttribute("aria-label", "Gráfica de temperatura entre " + min.toFixed(1) + " y " + max.toFixed(1) + " grados");
    function t(x, y, txt, anc) { var e = document.createElementNS(NS, "text"); e.setAttribute("x", x); e.setAttribute("y", y); e.setAttribute("class", "eje"); if (anc) e.setAttribute("text-anchor", anc); e.textContent = txt; svg.appendChild(e); }
    [min, (min + max) / 2, max].forEach(function (v) {
      var l = document.createElementNS(NS, "line"); l.setAttribute("x1", P); l.setAttribute("x2", W - 8); l.setAttribute("y1", Y(v)); l.setAttribute("y2", Y(v)); l.setAttribute("class", "rejilla-g"); svg.appendChild(l);
      t(P - 6, Y(v) + 4, v.toFixed(0) + "°", "end");
    });
    var d = datos.map(function (p, i) { return (i ? "L" : "M") + X(p.ts).toFixed(1) + " " + Y(p.temp_c).toFixed(1); }).join(" ");
    var area = document.createElementNS(NS, "path"); area.setAttribute("d", d + " L" + X(t1).toFixed(1) + " " + (H - 22) + " L" + P + " " + (H - 22) + " Z"); area.setAttribute("class", "area"); svg.appendChild(area);
    var lin = document.createElementNS(NS, "path"); lin.setAttribute("d", d); lin.setAttribute("class", "linea"); svg.appendChild(lin);
    function hora(ts) { var f = new Date(ts * 1000); return ("0" + f.getHours()).slice(-2) + ":" + ("0" + f.getMinutes()).slice(-2); }
    t(P, H - 4, hora(t0)); t(W - 8, H - 4, hora(t1), "end");
    graf.appendChild(svg);
  }
  function cargarHist() {
    Array.prototype.forEach.call(fila.children, function (b) { b.classList.toggle("primario", b.dataset.r === rango); });
    PIKER.api("GET", "/api/sensor/historial?rango=" + rango).then(function (d) {
      dibujar(d.puntos);
      var r = d.resumen.temp_c; if (r) vals.temp.s.textContent = "mín " + r.min.toFixed(1) + " · máx " + r.max.toFixed(1) + " (" + rango + ")";
    }).catch(function () {});
  }
  function leer() {
    PIKER.api("GET", "/api/sensor").then(function (d) {
      var m = d.medida;
      if (!d.activado) aviso.textContent = "El sensor está desactivado en la configuración.";
      else if (!m) aviso.textContent = d.ok === false ? "Sin datos: " + d.mensaje + ". Comprueba los cables y que la dirección sea 0x76 o 0x77." : "Esperando la primera medida…";
      else aviso.textContent = "Sensor " + (d.chip || "") + " · " + d.mensaje;
      vals.temp.v.textContent = m && m.temp_c != null ? m.temp_c.toFixed(1) + " °C" : "--";
      vals.hum.v.textContent = m && m.hum_pct != null ? m.hum_pct.toFixed(0) + " %" : "--";
      vals.pres.v.textContent = m && m.pres_hpa != null ? m.pres_hpa.toFixed(0) + " hPa" : "--";
      if (m && m.hum_pct == null) vals.hum.s.textContent = "Este sensor no mide humedad (¿es un BMP280?)";
    }).catch(function () {});
  }
  leer(); cargarHist();
  var a = setInterval(leer, 5000), b = setInterval(cargarHist, 60000);
  return { parar: function () { clearInterval(a); clearInterval(b); } };
} });
