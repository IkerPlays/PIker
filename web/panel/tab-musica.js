"use strict";
// Pestaña Música: reproductor propio (suena en segundo plano aunque cambies de modo o cierres esta ventana) y mando para otros reproductores.
PIKER.registrar({ id: "musica", titulo: "Música", icono: "i-musica", montar: function (raiz) {
  var el = PIKER.el;
  var vivo = true, arrastrando = false, ultimaCola = "";
  raiz.appendChild(el("h1", { texto: "Música" }));

  var titulo = el("div", { clase: "val", texto: "Nada sonando" }), sub = el("div", { clase: "sub" });
  var progreso = el("input", { type: "range", min: "0", max: "100", value: "0", clase: "mus-barra", "aria-label": "Posición de la canción" });
  var tiempo = el("div", { clase: "sub" });
  function boton(texto, fn, clase) { return el("button", { type: "button", clase: "btn" + (clase ? " " + clase : ""), texto: texto, onclick: fn }); }
  function accion(a, valor) { return function () { PIKER.api("POST", "/api/reproductor/accion", { accion: a, valor: valor }).then(refrescar).catch(function (e) { PIKER.aviso(e.message); }); }; }
  var bAleat = boton("Aleatorio", function () { accion("aleatorio", !bAleat.classList.contains("primario"))(); });
  var bRep = boton("Repetir", function () { accion("repetir", !bRep.classList.contains("primario"))(); });
  var volumen = el("input", { type: "range", min: "0", max: "130", value: "70", clase: "mus-barra corta", "aria-label": "Volumen de la música" });
  var nota = el("p", { clase: "nota" });
  var otros = el("p", { clase: "nota" });

  raiz.appendChild(el("div", { clase: "tarjeta" }, [el("div", { clase: "etq", texto: "Sonando ahora" }), titulo, sub, progreso, tiempo]));
  raiz.appendChild(el("div", { clase: "fila" }, [boton("Anterior", accion("anterior")), boton("Reproducir / Pausa", accion("alternar"), "primario"), boton("Siguiente", accion("siguiente")),
    boton("Parar", accion("parar")), bAleat, bRep]));
  raiz.appendChild(el("div", { clase: "fila" }, [el("label", { texto: "Volumen " }, [volumen])]));
  raiz.appendChild(nota);

  var buscador = el("input", { type: "search", clase: "campo", placeholder: "Buscar canción o carpeta…", maxlength: "80", "aria-label": "Buscar en la biblioteca" });
  var lista = el("div", { clase: "mus-lista", role: "list" });
  var resumen = el("p", { clase: "nota" });
  raiz.appendChild(el("h2", { texto: "Biblioteca" }));
  raiz.appendChild(el("div", { clase: "fila" }, [buscador, boton("Reproducir todo", function () { todo(false); }, "primario"), boton("Aleatorio", function () { todo(true); }),
    boton("Actualizar lista", function () { cargarLista(true); })]));
  raiz.appendChild(resumen); raiz.appendChild(lista); raiz.appendChild(otros);

  function mmss(s) { s = Math.max(0, Math.round(s || 0)); return Math.floor(s / 60) + ":" + ("0" + (s % 60)).slice(-2); }
  function todo(aleatorio) { PIKER.api("POST", "/api/reproductor/todo", { aleatorio: aleatorio }).then(function () { PIKER.aviso("Reproduciendo"); refrescar(); }).catch(function (e) { PIKER.aviso(e.message); }); }

  progreso.addEventListener("input", function () { arrastrando = true; });
  progreso.addEventListener("change", function () { arrastrando = false; PIKER.api("POST", "/api/reproductor/buscar", { segundos: Number(progreso.value) }).catch(function (e) { PIKER.aviso(e.message); }); });
  volumen.addEventListener("change", function () { PIKER.api("POST", "/api/reproductor/volumen", { valor: Number(volumen.value) }).catch(function (e) { PIKER.aviso(e.message); }); });

  var pistas = [];
  function reproducirDesde(i) {
    var ids = pistas.map(function (p) { return p.id; });
    PIKER.api("POST", "/api/reproductor/reproducir", { ids: ids, indice: i }).then(refrescar).catch(function (e) { PIKER.aviso(e.message); });
  }
  function cargarLista(forzar) {
    PIKER.api("GET", "/api/reproductor/biblioteca?q=" + encodeURIComponent(buscador.value) + (forzar ? "&refrescar=1" : "")).then(function (d) {
      if (!vivo) return;
      pistas = d.pistas; lista.textContent = "";
      if (!d.carpetas.length) resumen.textContent = "No encuentro carpetas de música. Copia tus canciones a ~/Música (o a un disco en /mnt) o escribe la carpeta en [musica] carpetas de piker.conf.";
      else resumen.textContent = d.total + " canciones en " + d.carpetas.join(", ") + (d.total > d.pistas.length ? " (se muestran las primeras " + d.pistas.length + "; usa el buscador)" : "");
      d.pistas.forEach(function (p, i) {
        lista.appendChild(el("button", { type: "button", clase: "mus-pista", role: "listitem", onclick: function () { reproducirDesde(i); } },
          [el("span", { texto: p.titulo }), el("small", { texto: p.carpeta })]));
      });
    }).catch(function () { resumen.textContent = "No se pudo leer la biblioteca."; });
  }
  var espera = null;
  buscador.addEventListener("input", function () { clearTimeout(espera); espera = setTimeout(function () { cargarLista(false); }, 250); });

  function refrescar() {
    PIKER.api("GET", "/api/reproductor").then(function (d) {
      if (!vivo) return;
      if (!d.disponible) { nota.textContent = "Falta el reproductor: sudo apt install mpv (el instalador de PIker lo pone)."; }
      else nota.textContent = d.activo ? "Sigue sonando aunque cierres esta ventana o cambies de modo." : "";
      if (!d.activo) { titulo.textContent = "Nada sonando"; sub.textContent = "Elige una canción de la biblioteca"; tiempo.textContent = ""; progreso.value = 0; }
      else {
        titulo.textContent = d.titulo || "Sin título";
        sub.textContent = (d.pausa ? "En pausa · " : "") + "Canción " + (d.indice + 1) + " de " + d.total;
        progreso.max = String(Math.max(1, Math.round(d.dur))); if (!arrastrando) progreso.value = String(Math.round(d.pos));
        tiempo.textContent = mmss(d.pos) + " / " + mmss(d.dur);
      }
      bAleat.classList.toggle("primario", !!d.aleatorio); bRep.classList.toggle("primario", !!d.repetir);
      if (document.activeElement !== volumen) volumen.value = String(d.volumen);
    }).catch(function () {});
    PIKER.api("GET", "/api/musica").then(function (d) {
      if (!vivo) return;
      otros.textContent = d.hay_reproductor && d.reproductor !== "Música de PIker" ? "También suena en otra aplicación: " + (d.titulo || "sin título") + " (" + d.reproductor + ")" : "";
    }).catch(function () {});
  }
  refrescar(); cargarLista(false);
  var t = setInterval(refrescar, 1500);
  return { parar: function () { vivo = false; clearInterval(t); } };
} });
