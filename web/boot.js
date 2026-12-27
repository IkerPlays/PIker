"use strict";
// Pantalla de arranque de PIker: logo + barra -> burbujas -> «Bienvenido...» -> «Buenos días/tardes/noches...» -> selector de modos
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

  // Sonido de fondo suave generado en el navegador (sin archivos): acorde con dos notas por voz, filtro y vaiven lento.
  var audio = null;
  function sonidoIniciar(vol) {
    if (audio || !vol) return;
    var AC = window.AudioContext || window.webkitAudioContext;
    if (!AC) return;
    try {
      var ctx = new AC();
      var master = ctx.createGain(); master.gain.value = 0;
      var filtro = ctx.createBiquadFilter(); filtro.type = "lowpass"; filtro.frequency.value = 900; filtro.Q.value = 0.5;
      master.connect(ctx.destination); filtro.connect(master);
      [110, 164.81, 220, 277.18, 329.63, 440].forEach(function (f, i) {            // La menor con novena, grave a agudo
        [-3, 3].forEach(function (det) {
          var o = ctx.createOscillator(), g = ctx.createGain(), lfo = ctx.createOscillator(), lg = ctx.createGain();
          o.type = "sine"; o.frequency.value = f; o.detune.value = det;
          g.gain.value = 0.11 / (1 + i * 0.5);
          lfo.frequency.value = 0.05 + i * 0.013; lg.gain.value = g.gain.value * 0.45;   // el volumen de cada voz «respira»
          lfo.connect(lg); lg.connect(g.gain); o.connect(g); g.connect(filtro);
          o.start(); lfo.start();
        });
      });
      var barrido = ctx.createOscillator(), bg = ctx.createGain();                // el filtro se abre y cierra despacio
      barrido.frequency.value = 0.07; bg.gain.value = 300; barrido.connect(bg); bg.connect(filtro.frequency); barrido.start();
      audio = { ctx: ctx, master: master, vol: vol };
      var subir = function () { master.gain.cancelScheduledValues(ctx.currentTime); master.gain.setValueAtTime(master.gain.value, ctx.currentTime); master.gain.linearRampToValueAtTime(vol, ctx.currentTime + 3.5); };
      if (ctx.state === "suspended") {
        ctx.resume().then(subir, function () {});
        var gesto = function () { ctx.resume().then(subir, function () {}); };    // si el navegador lo bloquea, suena con el primer toque
        window.addEventListener("pointerdown", gesto, { once: true });
        window.addEventListener("keydown", gesto, { once: true });
      } else subir();
    } catch (e) { audio = null; }
  }
  function sonidoApagar(seg) {
    if (!audio) return;
    var c = audio.ctx, m = audio.master;
    m.gain.cancelScheduledValues(c.currentTime); m.gain.setValueAtTime(m.gain.value, c.currentTime);
    m.gain.linearRampToValueAtTime(0, c.currentTime + seg);
    setTimeout(function () { try { c.close(); } catch (e) {} }, seg * 1000 + 200);
  }
  window.PIKER_AUDIO = function () { return audio ? { estado: audio.ctx.state, volumen: audio.master.gain.value } : null; };   // para pruebas

  function saludo() {
    return fetch("/api/saludo", { cache: "no-store" })
      .then(function (r) { if (!r.ok) throw new Error(r.status); return r.json(); })
      .catch(function () { return { linea1: "Bienvenido", linea2: "Hola", parte: "noche" }; });
  }

  // Starborn no trae tildes ni ñ: se dibuja la letra base y encima el signo de la propia fuente (' para la tilde, ~ para la ñ).
  var ACENTOS = { "á": ["A", "'"], "é": ["E", "'"], "í": ["I", "'"], "ó": ["O", "'"], "ú": ["U", "'"], "ñ": ["N", "~"],
                  "Á": ["A", "'"], "É": ["E", "'"], "Í": ["I", "'"], "Ó": ["O", "'"], "Ú": ["U", "'"], "Ñ": ["N", "~"] };
  function componer(el, linea) {
    el.textContent = "";                                       // solo nodos de texto y span: el nombre nunca se interpreta como HTML
    var tramo = "";
    Array.from(linea).forEach(function (c) {
      var a = ACENTOS[c];
      if (!a) { tramo += c; return; }
      if (tramo) { el.appendChild(document.createTextNode(tramo)); tramo = ""; }
      var sp = document.createElement("span");
      sp.className = "ac"; sp.dataset.m = a[1]; sp.textContent = a[0];
      el.appendChild(sp);
    });
    if (tramo) el.appendChild(document.createTextNode(tramo));
    el.setAttribute("aria-label", linea);                     // lectores de pantalla y pruebas leen el texto real, con tildes
  }

  function mostrar(linea) {
    componer(texto, linea);
    texto.classList.remove("sale");
    void texto.offsetWidth;
    texto.classList.add("visible");
  }
  function ocultar() { texto.classList.remove("visible"); texto.classList.add("sale"); }

  // Espera (como mucho 2 s) a que la fuente Starborn cargue, para que el texto no salte de una letra a otra.
  function fuente() {
    if (!document.fonts || !document.fonts.load) return Promise.resolve();
    return Promise.race([document.fonts.load('32px "Starborn"').catch(function () {}), espera(2000)]);
  }

  Promise.all([progreso(T.barra, 100), saludo(), fuente()]).then(function (res) {
    var s = res[1];
    document.body.dataset.parte = s.parte || "noche";
    var son = s.sonido || { activo: true, volumen: 0.22 };
    var sonar = son.activo && q.get("silencio") !== "1";
    return espera(T.pausa).then(function () {
      document.body.dataset.fase = "saludo";
      if (sonar) sonidoIniciar(son.volumen);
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
      sonidoApagar(T.fundido / 1000);
      return espera(T.fundido);
    }).then(function () {
      document.dispatchEvent(new CustomEvent("piker:listo", { detail: s }));
      if (q.get("sin_salir") === "1") return;                // pruebas: no avisar ni cambiar de pagina
      return fetch("/api/listo", { method: "POST", cache: "no-store", headers: { "X-Piker": "1" } }).catch(function () {}).then(function () {
        location.replace("/selector" + (rapido ? "?rapido=1" : ""));   // ...y avisa; despues de la bienvenida se elige el modo
      });
    });
  });
})();
