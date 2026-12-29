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

  var colaCaja = el("div", { clase: "mus-lista mus-cola", role: "list" });
  var letraCaja = el("div", { clase: "mus-letra", "aria-live": "off" });
  var letraNota = el("p", { clase: "nota" });
  raiz.appendChild(el("h2", { texto: "Cola" }));
  raiz.appendChild(colaCaja);
  raiz.appendChild(el("h2", { texto: "Letra" }));
  raiz.appendChild(letraNota); raiz.appendChild(letraCaja);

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

  function anadir(p, siguiente) {
    PIKER.api("POST", "/api/reproductor/cola/anadir", { ids: [p.id], siguiente: siguiente }).then(function () { PIKER.aviso(siguiente ? "Sonará a continuación" : "Añadida a la cola"); refrescar(); }).catch(function (e) { PIKER.aviso(e.message); });
  }
  function colaAccion(ruta, cuerpo) { PIKER.api("POST", "/api/reproductor/cola/" + ruta, cuerpo).then(refrescar).catch(function (e) { PIKER.aviso(e.message); }); }
  var firmaCola = "";
  function pintarCola(d) {
    var firma = JSON.stringify([d.activo, d.indice, d.cola]);
    if (firma === firmaCola) return;
    firmaCola = firma; colaCaja.textContent = "";
    if (!d.activo || !d.cola || !d.cola.length) { colaCaja.appendChild(el("p", { clase: "nota", texto: "La cola está vacía. Pulsa «A la cola» o «Siguiente» en una canción de la biblioteca." })); return; }
    d.cola.forEach(function (t, i) {
      var actual = i === d.indice;
      colaCaja.appendChild(el("div", { clase: "mus-fila" + (actual ? " mus-actual" : ""), role: "listitem" }, [
        el("button", { type: "button", clase: "mus-pista", onclick: function () { colaAccion("saltar", { indice: i }); } }, [el("span", { texto: (actual ? "▶ " : (i + 1) + ". ") + t })]),
        el("button", { type: "button", clase: "btn mus-mini", texto: "Subir", "aria-label": "Subir " + t, onclick: function () { colaAccion("mover", { indice: i, delta: -1 }); } }),
        el("button", { type: "button", clase: "btn mus-mini", texto: "Bajar", "aria-label": "Bajar " + t, onclick: function () { colaAccion("mover", { indice: i, delta: 1 }); } }),
        el("button", { type: "button", clase: "btn mus-mini peligro", texto: "Quitar", "aria-label": "Quitar de la cola " + t, onclick: function () { colaAccion("quitar", { indice: i }); } })]));
    });
  }

  // Letra: se pide al cambiar de canción; si es .lrc se resalta la línea que toca
  var letra = null, claveLetra = "", lineasLetra = [], lineaActual = -1;
  function pintarLetra(d) {
    if (!d.activo) { claveLetra = ""; letra = null; letraCaja.textContent = ""; letraNota.textContent = ""; return; }
    if (claveLetra !== d.ruta + "|" + d.titulo) {
      claveLetra = d.ruta + "|" + d.titulo;
      PIKER.api("GET", "/api/reproductor/letra").then(function (r) {
        if (!vivo) return;
        letra = r.letra; letraCaja.textContent = ""; lineasLetra = []; lineaActual = -1;
        if (!letra) { letraNota.textContent = "No hay letra para esta canción. Para verla, deja un archivo .lrc (sincronizada) o .txt con el mismo nombre junto a la canción, por ejemplo cancion.mp3 y cancion.lrc."; return; }
        letraNota.textContent = letra.sincronizada ? "Letra sincronizada (" + letra.archivo + ")." : "Letra (" + letra.archivo + ").";
        letra.lineas.forEach(function (l) { var e = el("div", { clase: "mus-linea", texto: l.texto || " " }); lineasLetra.push(e); letraCaja.appendChild(e); });
      }).catch(function () {});
    }
    if (letra && letra.sincronizada) {
      var k = -1;
      for (var i = 0; i < letra.lineas.length; i++) { if (letra.lineas[i].t <= d.pos) k = i; else break; }
      if (k !== lineaActual) {
        if (lineaActual >= 0 && lineasLetra[lineaActual]) lineasLetra[lineaActual].classList.remove("mus-ahora");
        lineaActual = k;
        if (k >= 0 && lineasLetra[k]) { lineasLetra[k].classList.add("mus-ahora"); letraCaja.scrollTop = Math.max(0, lineasLetra[k].offsetTop - letraCaja.clientHeight / 2); }
      }
    }
  }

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
        lista.appendChild(el("div", { clase: "mus-fila", role: "listitem" }, [
          el("button", { type: "button", clase: "mus-pista", onclick: function () { reproducirDesde(i); } }, [el("span", { texto: p.titulo }), el("small", { texto: p.carpeta })]),
          el("button", { type: "button", clase: "btn mus-mini", texto: "Siguiente", "aria-label": "Reproducir a continuación: " + p.titulo, onclick: function () { anadir(p, true); } }),
          el("button", { type: "button", clase: "btn mus-mini", texto: "A la cola", "aria-label": "Añadir a la cola: " + p.titulo, onclick: function () { anadir(p, false); } })]));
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
      pintarCola(d); pintarLetra(d);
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
