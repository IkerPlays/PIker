"use strict";
// Pestaña Música: controla el reproductor que tengas abierto (Spotify, VLC, YouTube Music en el navegador...) y el volumen.
PIKER.registrar({ id: "musica", titulo: "Música", icono: "i-musica", montar: function (raiz) {
  var el = PIKER.el;
  raiz.appendChild(el("h1", { texto: "Música" }));
  var titulo = el("div", { clase: "val" }), sub = el("div", { clase: "sub" }), nota = el("p", { clase: "nota" });
  var fila = el("div", { clase: "fila" });
  raiz.appendChild(el("div", { clase: "tarjeta" }, [el("div", { clase: "etq", texto: "Sonando ahora" }), titulo, sub]));
  raiz.appendChild(fila); raiz.appendChild(nota);
  function acc(a, t) { return el("button", { type: "button", clase: a === "alternar" ? "btn primario" : "btn", texto: t, onclick: function () { PIKER.api("POST", "/api/musica/accion", { accion: a }).then(cargar).catch(function (e) { PIKER.aviso(e.message); }); } }); }
  fila.appendChild(acc("anterior", "Anterior")); fila.appendChild(acc("alternar", "Reproducir / Pausa")); fila.appendChild(acc("siguiente", "Siguiente"));
  function cargar() {
    PIKER.api("GET", "/api/musica").then(function (d) {
      if (!d.disponible) { titulo.textContent = "Sin controlador"; sub.textContent = ""; nota.textContent = "Instala playerctl: sudo apt install playerctl"; return; }
      if (!d.hay_reproductor) { titulo.textContent = "Nada sonando"; sub.textContent = ""; nota.textContent = "Abre Spotify, VLC o música en el navegador y aparecerá aquí. El volumen se cambia en la pestaña Audio."; return; }
      titulo.textContent = d.titulo || "Sin título"; sub.textContent = (d.artista ? d.artista + " · " : "") + d.reproductor + (d.reproduciendo ? "" : " (en pausa)"); nota.textContent = "El volumen se cambia en la pestaña Audio.";
    }).catch(function () {});
  }
  cargar();
  var t = setInterval(function () { if (document.body.contains(raiz)) cargar(); else clearInterval(t); }, 3000);
  return { parar: function () { clearInterval(t); } };
} });
