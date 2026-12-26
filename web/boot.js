"use strict";
// Pantalla de arranque de PIker: logo + barra -> burbujas -> «Bienvenido...» -> «Buenos días/tardes/noches...» -> escritorio
(function () {
  var q = new URLSearchParams(location.search);
  var rapido = q.get("rapido") === "1";                       // para pruebas: tiempos cortos
  var T = rapido
    ? { barra: 600, pausa: 300, bienvenida: 800, cambio: 400, entre: 100, final: 700, fundido: 300 }
    : { barra: 3400, pausa: 700, bienvenida: 3200, cambio: 1100, entre: 300, final: 2600, fundido: 1000 };
  var texto = document.getElementById("texto");
  var relleno = document.getElementById("relleno");
  var barra = relleno.parentNode;
  var espera = function (ms) { return new Promise(function (r) { setTimeout(r, ms); }); };

  function progreso(ms, hasta) {
    return new Promise(function (resolve) {
      var t0 = performance.now();
      (function paso(t) {
        var k = Math.min(1, (t - t0) / ms);
        var v = (1 - Math.pow(1 - k, 2.2)) * hasta;           // frena al final
        relleno.style.width = v.toFixed(1) + "%";
        barra.setAttribute("aria-valuenow", String(Math.round(v)));
        if (k < 1) requestAnimationFrame(paso); else resolve();
      })(t0);
    });
  }

  function saludo() {
    return fetch("/api/saludo", { cache: "no-store" })
      .then(function (r) { if (!r.ok) throw new Error(r.status); return r.json(); })
      .catch(function () { return { linea1: "Bienvenido", linea2: "Hola", parte: "noche" }; });
  }

  function mostrar(linea) {
    texto.textContent = linea;                                // textContent: el nombre nunca se interpreta como HTML
    texto.classList.remove("sale");
    void texto.offsetWidth;
    texto.classList.add("visible");
  }
  function ocultar() { texto.classList.remove("visible"); texto.classList.add("sale"); }

  Promise.all([progreso(T.barra, 100), saludo()]).then(function (res) {
    var s = res[1];
    document.body.dataset.parte = s.parte || "noche";
    return espera(T.pausa).then(function () {
      document.body.dataset.fase = "saludo";
      return espera(T.pausa + 500);
    }).then(function () {
      mostrar(s.linea1);
      return espera(T.bienvenida);
    }).then(function () {
      ocultar();
      return espera(T.cambio + T.entre);
    }).then(function () {
      mostrar(s.linea2);
      document.body.dataset.fase = "fin";
      return espera(T.final);
    }).then(function () {
      document.body.dataset.fase = "salida";                 // se funde a negro...
      return espera(T.fundido);
    }).then(function () {
      document.dispatchEvent(new CustomEvent("piker:listo", { detail: s }));
      if (q.get("sin_salir") === "1") return;                // pruebas: no avisar
      return fetch("/api/listo", { method: "POST", cache: "no-store" }).catch(function () {});   // ...y avisa: el lanzador cierra la pantalla y queda el escritorio
    });
  });
})();
