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
    espera(fuera ? 450 : 600).then(function () {
      if (fuera) { cuerpo.classList.add("apagando"); return espera(1000); }
    }).then(function () {
      return api("/api/modo", { modo: modo });
    }).then(function (r) {
      if (!r || r.modo !== modo) throw new Error((r && r.error) || "el servidor no acepto el modo");
      if (!fuera) { if (q.get("sin_salir") !== "1") location.href = "/panel"; return; }
      pista.textContent = "";                                   // pantalla negra: el lanzador cierra Chromium
    }).catch(function (e) {
      ocupado = false;
      cuerpo.classList.remove("eligiendo", "apagando");
      tarjeta.classList.remove("elegida");
      pista.textContent = "No se pudo cambiar de modo: " + e.message;
    });
  }
  Array.prototype.forEach.call(document.querySelectorAll(".tarjeta"), function (t) {
    t.addEventListener("click", function () { elegir(t.dataset.modo, t); });
  });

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
