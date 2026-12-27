"use strict";
// Modo Kiosko: reloj y widgets del perfil activo. Se actualiza solo cada pocos segundos.
(function () {
  var DIAS = ["domingo", "lunes", "martes", "miércoles", "jueves", "viernes", "sábado"];
  var MESES = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre", "octubre", "noviembre", "diciembre"];
  var NS = "http://www.w3.org/2000/svg";
  var reloj = document.getElementById("reloj"), fecha = document.getElementById("fecha"), zona = document.getElementById("widgets");
  var aviso = document.getElementById("aviso"), bPerfil = document.getElementById("perfil"), bSalir = document.getElementById("salir");
  var perfiles = [], activo = null, firma = "", saliendo = false;

  function api(metodo, ruta, cuerpo) {
    var o = { method: metodo, cache: "no-store", headers: { "X-Piker": "1", "Content-Type": "application/json" } };
    if (cuerpo) o.body = JSON.stringify(cuerpo);
    return fetch(ruta, o).then(function (r) { return r.json().catch(function () { return {}; }).then(function (d) { if (!r.ok) throw new Error(d.error || "error"); return d; }); });
  }
  function el(tag, clase, texto) { var e = document.createElement(tag); if (clase) e.className = clase; if (texto != null) e.textContent = texto; return e; }
  function icono(d) {
    var s = document.createElementNS(NS, "svg"), p = document.createElementNS(NS, "path");
    s.setAttribute("viewBox", "0 0 24 24"); p.setAttribute("d", d); s.appendChild(p); return s;
  }
  function boton(ic, etiqueta, fn, principal) {
    var b = el("button"); b.type = "button"; b.setAttribute("aria-label", etiqueta); if (principal) b.className = "principal";
    b.appendChild(icono(ic)); b.addEventListener("click", fn); return b;
  }
  function tarjeta(titulo) { var w = el("div", "w"); w.appendChild(el("h3", null, titulo)); return w; }
  function dos(n) { return ("0" + n).slice(-2); }

  function tic() {
    var d = new Date();
    reloj.textContent = dos(d.getHours()) + ":" + dos(d.getMinutes());
    fecha.textContent = DIAS[d.getDay()] + ", " + d.getDate() + " de " + MESES[d.getMonth()];
  }
  setInterval(tic, 1000); tic();

  var PLAY = "M7 4l13 8-13 8z", PAUSA = "M8 4v16M16 4v16", SIG = "M5 4l10 8-10 8zM19 4v16", ANT = "M19 4L9 12l10 8zM5 4v16";
  var hacen = {
    ambiente: function (v) {
      var w = tarjeta("Ambiente");
      if (!v) { w.appendChild(el("div", "sub", "Sin lectura del sensor")); return w; }
      w.appendChild(el("div", "gran", v.temp_c.toFixed(1) + " °C"));
      w.appendChild(el("div", "sub", (v.hum_pct != null ? Math.round(v.hum_pct) + " % humedad" : "") + (v.pres_hpa != null ? " · " + Math.round(v.pres_hpa) + " hPa" : "")));
      return w;
    },
    sistema: function (v) {
      var w = tarjeta("La Pi");
      w.appendChild(el("div", "gran", v.temp_c == null ? "--" : Math.round(v.temp_c) + " °C"));
      w.appendChild(el("div", "sub", "CPU " + (v.cpu_pct == null ? "--" : Math.round(v.cpu_pct)) + " % · RAM " + (v.mem ? Math.round(v.mem.pct) : "--") + " %"));
      w.appendChild(el("div", "sub", v.ip || "sin red"));
      return w;
    },
    alarmas: function (v) {
      var w = tarjeta("Próxima alarma");
      if (!v) { w.appendChild(el("div", "sub", "Ninguna programada")); return w; }
      var s = v.faltan_s, t = s >= 3600 ? Math.floor(s / 3600) + " h " + dos(Math.floor(s % 3600 / 60)) + " min" : s >= 60 ? Math.floor(s / 60) + " min" : s + " s";
      w.appendChild(el("div", "gran", "en " + t));
      w.appendChild(el("div", "sub", v.texto));
      return w;
    },
    musica: function (v) {
      var w = tarjeta("Música");
      if (!v.disponible) { w.appendChild(el("div", "sub", "Instala playerctl para controlarla")); return w; }
      if (!v.hay_reproductor) { w.appendChild(el("div", "sub", "Abre un reproductor (Spotify, VLC...)")); return w; }
      w.appendChild(el("div", "gran", v.titulo || "Sin título"));
      w.appendChild(el("div", "sub", v.artista || v.reproductor));
      var f = el("div", "fila");
      function acc(a) { return function () { api("POST", "/api/musica/accion", { accion: a }).then(leer).catch(function (e) { aviso.textContent = e.message; }); }; }
      f.appendChild(boton(ANT, "Anterior", acc("anterior")));
      f.appendChild(boton(v.reproduciendo ? PAUSA : PLAY, v.reproduciendo ? "Pausar" : "Reproducir", acc("alternar"), true));
      f.appendChild(boton(SIG, "Siguiente", acc("siguiente")));
      w.appendChild(f);
      return w;
    },
    tiempo: function (v) {
      var w = tarjeta("El tiempo");
      if (!v.ok) { w.appendChild(el("div", "sub", v.mensaje)); return w; }
      var d = v.datos;
      w.appendChild(el("div", "gran", d.temp_c == null ? "--" : Math.round(d.temp_c) + " °C"));
      w.appendChild(el("div", "sub", d.estado + (d.viento_kmh != null ? " · viento " + Math.round(d.viento_kmh) + " km/h" : "")));
      if (d.dias && d.dias[0]) w.appendChild(el("div", "sub", "Hoy " + Math.round(d.dias[0].min) + "° / " + Math.round(d.dias[0].max) + "°" + (d.dias[0].lluvia_pct != null ? " · lluvia " + Math.round(d.dias[0].lluvia_pct) + " %" : "")));
      if (v.vieja) w.appendChild(el("div", "sub", "(sin conexión: dato anterior)"));
      return w;
    },
    notas: function (v) {
      var w = tarjeta("Notas");
      if (!v.length) { w.appendChild(el("div", "sub", "Nada pendiente")); return w; }
      v.forEach(function (n) { w.appendChild(el("div", "sub", "- " + n.texto)); });
      return w;
    },
    pihole: function (v) {
      var w = tarjeta("Pi-hole");
      if (!v.instalado) { w.appendChild(el("div", "sub", "No instalado")); return w; }
      var e = v.estadisticas;
      if (!e) { w.appendChild(el("div", "sub", "Sin estadísticas (¿contraseña en piker.conf?)")); return w; }
      w.appendChild(el("div", "gran", Math.round(e.bloqueadas || 0) + " bloqueadas"));
      w.appendChild(el("div", "sub", Math.round(e.consultas || 0) + " consultas hoy · " + (e.pct != null ? e.pct.toFixed(0) : "0") + " %"));
      var b = el("div", "barra"), i = el("i"); i.style.width = Math.min(100, e.pct || 0) + "%"; b.appendChild(i); w.appendChild(b);
      var f = el("div", "fila"), pausar = el("button", null, e.activo === false ? "Reactivar" : "Pausar 5 min"); pausar.type = "button";
      pausar.addEventListener("click", function () {
        api("POST", "/api/pihole/bloqueo", e.activo === false ? { activo: true } : { activo: false, minutos: 5 }).then(leer).catch(function (x) { aviso.textContent = x.message; });
      });
      f.appendChild(pausar); w.appendChild(f);
      return w;
    }
  };

  function pintar(d) {
    var f = JSON.stringify([d.widgets, d.datos]);
    if (f === firma) return;                              // nada cambio: no se toca la pantalla
    firma = f;
    zona.textContent = "";
    d.widgets.forEach(function (id) { if (hacen[id] && d.datos[id] !== undefined) zona.appendChild(hacen[id](d.datos[id])); });
    if (!d.widgets.length) zona.appendChild(el("p", "sub", "Este perfil no tiene widgets. Elígelos en System Zone > Perfiles."));
  }
  function leer() {
    return api("GET", "/api/kiosko").then(function (d) {
      document.documentElement.style.setProperty("--acento", d.perfil.color);
      bPerfil.textContent = d.perfil.nombre; activo = d.perfil.id;
      aviso.textContent = ""; pintar(d);
    }).catch(function () { aviso.textContent = "Sin conexión con PIker..."; });
  }
  setInterval(leer, 4000); leer();

  bPerfil.addEventListener("click", function () {
    api("GET", "/api/perfiles").then(function (d) {
      perfiles = d.perfiles;
      var i = perfiles.findIndex(function (p) { return p.id === activo; });
      var sig = perfiles[(i + 1) % perfiles.length];
      return api("POST", "/api/perfiles/activar", { id: sig.id });
    }).then(function () { firma = ""; return leer(); }).catch(function () {});
  });

  function salir() {
    if (saliendo) return;
    saliendo = true; document.body.classList.add("saliendo");
    setTimeout(function () {
      api("POST", "/api/modo", { modo: "selector" }).then(function () { location.href = "/selector"; }).catch(function () { saliendo = false; document.body.classList.remove("saliendo"); aviso.textContent = "No se pudo salir."; });
    }, 650);
  }
  bSalir.addEventListener("click", salir);
  document.addEventListener("keydown", function (e) { if (e.key === "Escape") salir(); });
  // Mando: B o Select salen.
  var previo = {};
  setInterval(function () {
    var gp = (navigator.getGamepads && navigator.getGamepads()) || [];
    for (var i = 0; i < gp.length; i++) {
      if (!gp[i]) continue;
      var b = gp[i].buttons[1] && gp[i].buttons[1].pressed;
      if (b && !previo[i]) salir();
      previo[i] = b;
    }
  }, 100);
})();
