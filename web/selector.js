"use strict";
// Selector de modos de PIker: System Zone, Modo Dev, Escritorio y Gaming Mode.
// Escritorio y Gaming: apagado suave y se avisa al servidor (el lanzador cierra Chromium y queda el escritorio).
// System Zone y Dev: se abre el panel. Si se llega «desde» el escritorio, se reproduce la distorsion y el apagado de la captura.
(function () {
  var q = new URLSearchParams(location.search);
  var rapido = q.get("rapido") === "1";                       // para pruebas: tiempos cortos
  var pasos = function (ms) { return rapido ? Math.min(ms, 120) : ms; };
  var espera = function (ms) { return new Promise(function (r) { setTimeout(r, pasos(ms)); }); };
  var cuerpo = document.body, pista = document.getElementById("pista");
  var ocupado = false;

  function api(ruta, datos) {
    var o = { cache: "no-store", headers: { "X-Piker": "1", "Content-Type": "application/json" } };
    if (datos) { o.method = "POST"; o.body = JSON.stringify(datos); }
    return fetch(ruta, o).then(function (r) { return r.json().catch(function () { return {}; }); });
  }

  fetch("/api/saludo", { cache: "no-store" }).then(function (r) { return r.json(); }).then(function (s) { if (s && s.parte) cuerpo.dataset.parte = s.parte; }).catch(function () {});

  function elegir(modo, tarjeta) {
    if (ocupado) return;
    ocupado = true;
    cuerpo.classList.add("eligiendo");
    tarjeta.classList.add("elegida");
    var fuera = modo === "escritorio" || modo === "gaming";
    var destino = modo === "kiosko" ? "/kiosko" : "/panel";
    espera(fuera ? 450 : 600).then(function () {
      if (fuera) { cuerpo.classList.add("apagando"); return espera(1000); }
    }).then(function () {
      return api("/api/modo", { modo: modo });
    }).then(function (r) {
      if (!r || r.modo !== modo) throw new Error((r && r.error) || "el servidor no acepto el modo");
      if (!fuera) { if (q.get("sin_salir") !== "1") location.href = destino; return; }
      pista.textContent = "";                                   // pantalla negra: el lanzador cierra Chromium
    }).catch(function (e) {
      ocupado = false;
      cuerpo.classList.remove("eligiendo", "apagando");
      tarjeta.classList.remove("elegida");
      pista.textContent = "No se pudo cambiar de modo: " + e.message;
    });
  }
  var tarjetas = Array.prototype.slice.call(document.querySelectorAll(".tarjeta"));
  tarjetas.forEach(function (t) {
    t.addEventListener("click", function () { elegir(t.dataset.modo, t); });
  });

  // ---- Teclado y mando: flechas / cruceta mueven el foco, Intro / A eligen, perfil con P o LB/RB ----
  var perfilBtn = document.getElementById("perfil");
  function mover(dx, dy) {
    var act = document.activeElement, i = tarjetas.indexOf(act);
    if (i < 0) { tarjetas[0].focus(); return; }
    var a = act.getBoundingClientRect(), ax = a.left + a.width / 2, ay = a.top + a.height / 2, mejor = null, mejorD = Infinity;
    tarjetas.forEach(function (t) {
      if (t === act) return;
      var r = t.getBoundingClientRect(), x = r.left + r.width / 2 - ax, y = r.top + r.height / 2 - ay;
      if (dx && Math.sign(x) !== dx) return;
      if (dy && Math.sign(y) !== dy) return;
      var d = dx ? Math.abs(x) + Math.abs(y) * 3 : Math.abs(y) + Math.abs(x) * 3;      // prefiere seguir en la misma fila o columna
      if (d < mejorD) { mejorD = d; mejor = t; }
    });
    if (mejor) mejor.focus();
  }
  document.addEventListener("keydown", function (e) {
    if (ocupado) return;
    var m = { ArrowLeft: [-1, 0], ArrowRight: [1, 0], ArrowUp: [0, -1], ArrowDown: [0, 1] }[e.key];
    if (m) { e.preventDefault(); mover(m[0], m[1]); }
    else if ((e.key === "p" || e.key === "P") && !perfilBtn.hidden) perfilBtn.click();
  });
  var previo = {};
  setInterval(function () {
    if (ocupado) return;
    var gp = (navigator.getGamepads && navigator.getGamepads()) || [];
    for (var n = 0; n < gp.length; n++) {
      var g = gp[n]; if (!g) continue;
      var p = previo[n] || (previo[n] = {});
      var ax = g.axes[0] || 0, ay = g.axes[1] || 0;
      var dir = { izq: g.buttons[14] && g.buttons[14].pressed || ax < -.6, der: g.buttons[15] && g.buttons[15].pressed || ax > .6,
                  arr: g.buttons[12] && g.buttons[12].pressed || ay < -.6, abj: g.buttons[13] && g.buttons[13].pressed || ay > .6,
                  a: g.buttons[0] && g.buttons[0].pressed, lb: g.buttons[4] && g.buttons[4].pressed, rb: g.buttons[5] && g.buttons[5].pressed };
      if (dir.izq && !p.izq) mover(-1, 0); if (dir.der && !p.der) mover(1, 0);
      if (dir.arr && !p.arr) mover(0, -1); if (dir.abj && !p.abj) mover(0, 1);
      if (dir.a && !p.a && tarjetas.indexOf(document.activeElement) >= 0) document.activeElement.click();
      if ((dir.lb && !p.lb || dir.rb && !p.rb) && !perfilBtn.hidden) perfilBtn.click();
      previo[n] = dir;
    }
  }, 90);

  // ---- Perfil activo: un toque lo cambia al siguiente ----
  var listaPerfiles = [], idActivo = null;
  function pintarPerfil(d) {
    listaPerfiles = d.perfiles; idActivo = d.activo;
    var p = d.perfiles.find(function (x) { return x.id === d.activo; });
    if (!p) return;
    perfilBtn.textContent = p.nombre; perfilBtn.style.setProperty("--punto", p.color);
    perfilBtn.hidden = d.perfiles.length < 2;                                    // con un solo perfil no hace falta el boton
    if (d.perfiles.length >= 2) perfilBtn.setAttribute("aria-label", "Perfil: " + p.nombre + ". Cambiar de perfil");
  }
  api("/api/perfiles").then(pintarPerfil).catch(function () {});
  perfilBtn.addEventListener("click", function () {
    if (listaPerfiles.length < 2) return;
    var i = listaPerfiles.findIndex(function (x) { return x.id === idActivo; });
    api("/api/perfiles/activar", { id: listaPerfiles[(i + 1) % listaPerfiles.length].id }).then(function () { return api("/api/perfiles"); }).then(pintarPerfil).catch(function () {});
  });

  // ---- Primera vez: se ofrece la guia de primeros pasos ----
  api("/api/primeros/resumen").then(function (r) {
    if (r && r.completado === false && !q.get("aviso")) { pista.textContent = "Primera vez: entra en System Zone y sigue los Primeros pasos."; }
  }).catch(function () {});

  // ---- Aviso de modo seguro ----
  var AVISOS = { arranque: "La bienvenida tardó demasiado: entraste en modo seguro. Elige a dónde ir.", choque: "La pantalla se cerró sola varias veces: entraste en modo seguro." };
  if (AVISOS[q.get("aviso")]) { pista.textContent = AVISOS[q.get("aviso")]; pista.classList.add("aviso"); }

  // Distorsion de la captura: sube el desplazamiento del filtro SVG y lo baja al apagarse.
  function distorsionar(ms) {
    var d = document.getElementById("desplaza"), r = document.getElementById("ruido");
    var t0 = performance.now();
    (function paso(t) {
      var k = Math.min(1, (t - t0) / ms);
      var fuerza = Math.sin(Math.min(1, k / .7) * Math.PI) * 70;   // sube y baja
      d.setAttribute("scale", String(fuerza.toFixed(1)));
      r.setAttribute("baseFrequency", (0.004 + k * 0.01).toFixed(4) + " " + (0.06 + k * 0.05).toFixed(3));
      if (k < 1) requestAnimationFrame(paso); else d.setAttribute("scale", "0");
    })(t0);
  }

  function entrar() { cuerpo.classList.remove("entrando"); cuerpo.classList.add("listo"); }

  var desde = q.get("desde");
  if ((desde === "escritorio" || desde === "gaming") && !rapido) {
    var cap = document.getElementById("captura"), img = document.getElementById("captura-img");
    img.onload = function () {
      cap.classList.add("activa");
      distorsionar(1700);
      setTimeout(entrar, 1100);
      setTimeout(function () { cap.classList.remove("activa"); }, 1800);
    };
    img.onerror = entrar;                                       // sin captura: solo aparece el selector
    img.src = "/api/captura?t=" + Date.now();
  } else {
    setTimeout(entrar, rapido ? 50 : 150);
  }
})();
