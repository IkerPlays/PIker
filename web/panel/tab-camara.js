"use strict";
// Pestaña Cámara: vista en vivo (una foto cada par de segundos), fotos guardadas y timelapse.
PIKER.registrar({ id: "camara", titulo: "Cámara", icono: "i-camara", montar: function (raiz) {
  var el = PIKER.el;
  raiz.appendChild(el("h1", { texto: "Cámara" }));
  var estado = el("p", { clase: "nota" });
  var visor = el("img", { clase: "visor-camara", alt: "Vista de la cámara" });
  var vivo = false, temporizador = null;
  var bVer = el("button", { type: "button", clase: "btn primario", texto: "Ver en directo" });
  var bFoto = el("button", { type: "button", clase: "btn", texto: "Hacer foto" });
  var galeria = el("div", { clase: "galeria" });
  var tl = el("p", { clase: "nota" });
  raiz.appendChild(estado);
  raiz.appendChild(el("div", { clase: "fila" }, [bVer, bFoto]));
  raiz.appendChild(visor);

  function siguiente() {
    if (!vivo) return;
    visor.src = "/api/camara/ahora?t=" + Date.now();
  }
  visor.addEventListener("load", function () { visor.hidden = false; temporizador = setTimeout(siguiente, 1500); });
  visor.addEventListener("error", function () { vivo = false; bVer.textContent = "Ver en directo"; estado.textContent = "La cámara no responde. Revisa la conexión."; });
  visor.hidden = true;
  bVer.addEventListener("click", function () {
    vivo = !vivo;
    bVer.textContent = vivo ? "Parar" : "Ver en directo";
    if (vivo) { estado.textContent = "En directo (una imagen cada par de segundos)."; siguiente(); }
    else { clearTimeout(temporizador); visor.hidden = true; }
  });
  bFoto.addEventListener("click", function () {
    bFoto.disabled = true;
    PIKER.api("POST", "/api/camara/capturar", {}).then(function (d) { PIKER.aviso("Foto guardada: " + d.archivo); cargar(); })
      .catch(function (e) { PIKER.aviso(e.message); }).then(function () { bFoto.disabled = false; });
  });

  raiz.appendChild(el("h2", { texto: "Timelapse" }));
  var cada = el("input", { type: "number", clase: "campo", min: "5", max: "3600", value: "60", "aria-label": "Segundos entre fotos" });
  var total = el("input", { type: "number", clase: "campo", min: "2", max: "300", value: "60", "aria-label": "Número de fotos" });
  var bTl = el("button", { type: "button", clase: "btn", texto: "Empezar" });
  var bParar = el("button", { type: "button", clase: "btn peligro", texto: "Parar" });
  raiz.appendChild(el("div", { clase: "fila" }, [el("span", { texto: "Una foto cada" }), cada, el("span", { texto: "s, " }), total, el("span", { texto: "fotos" }), bTl, bParar]));
  raiz.appendChild(tl);
  bTl.addEventListener("click", function () {
    PIKER.api("POST", "/api/camara/timelapse", { cada: Number(cada.value), total: Number(total.value) }).then(cargar).catch(function (e) { PIKER.aviso(e.message); });
  });
  bParar.addEventListener("click", function () { PIKER.api("POST", "/api/camara/timelapse", { parar: true }).then(cargar).catch(function () {}); });

  raiz.appendChild(el("h2", { texto: "Detección de movimiento" }));
  var movOn = el("input", { type: "checkbox", "aria-label": "Activar la detección de movimiento" });
  var sens = el("select", { clase: "campo", "aria-label": "Sensibilidad" });
  [["baja", "Baja"], ["media", "Media"], ["alta", "Alta"]].forEach(function (o) { sens.appendChild(el("option", { value: o[0], texto: o[1] })); });
  var eventos = el("ul", { clase: "lista" });
  raiz.appendChild(el("div", { clase: "fila" }, [el("label", { clase: "marca" }, [movOn, el("span", { texto: "Avisar si hay movimiento" })]), el("span", { texto: "Sensibilidad" }), sens]));
  raiz.appendChild(el("p", { clase: "nota", texto: "Compara la imagen cada pocos segundos; si algo se mueve, guarda una foto y avisa en la pantalla pequeña. Todo se queda en la Pi." }));
  raiz.appendChild(eventos);
  function guardarMov() { PIKER.api("POST", "/api/movimiento", { activo: movOn.checked, sensibilidad: sens.value }).catch(function (e) { PIKER.aviso(e.message); }); }
  movOn.addEventListener("change", guardarMov); sens.addEventListener("change", guardarMov);
  function cargarMov() {
    PIKER.api("GET", "/api/movimiento").then(function (m) {
      movOn.checked = m.activo; sens.value = m.sensibilidad; eventos.textContent = "";
      m.eventos.slice(-8).reverse().forEach(function (e) { eventos.appendChild(el("li", {}, [el("span", { texto: new Date(e.ts * 1000).toLocaleString("es-ES") }), el("span", { texto: e.foto || "sin foto" })])); });
    }).catch(function () {});
  }
  raiz.appendChild(el("h2", { texto: "Fotos guardadas" }));
  raiz.appendChild(galeria);
  raiz.appendChild(el("p", { clase: "nota", texto: "Se guardan las últimas 300; las más antiguas se borran solas para no llenar la tarjeta." }));

  function cargar() {
    PIKER.api("GET", "/api/camara").then(function (e) {
      estado.textContent = e.disponible ? (vivo ? estado.textContent : "Cámara detectada.") : "No encuentro la cámara. Conéctala (para una de la Pi, rpicam-apps; para una USB, fswebcam).";
      bVer.disabled = bFoto.disabled = bTl.disabled = !e.disponible;
      tl.textContent = e.timelapse.activo ? "Timelapse en marcha: " + e.timelapse.hechas + " de " + e.timelapse.total + " fotos." : "";
      bParar.hidden = !e.timelapse.activo;
    }).catch(function () {});
    PIKER.api("GET", "/api/camara/fotos").then(function (d) {
      galeria.textContent = "";
      if (!d.fotos.length) galeria.appendChild(el("p", { clase: "nota", texto: "Todavía no hay fotos." }));
      d.fotos.slice(0, 24).forEach(function (f) {
        var url = "/api/camara/foto?archivo=" + encodeURIComponent(f.archivo);
        var borrar = el("button", { type: "button", clase: "btn peligro", texto: "Borrar", onclick: function () {
          PIKER.confirmar("Borrar foto", f.archivo + " se borrará para siempre.", "Borrar").then(function (ok) {
            if (ok) PIKER.api("POST", "/api/camara/borrar", { archivo: f.archivo }).then(cargar).catch(function (e) { PIKER.aviso(e.message); });
          });
        } });
        galeria.appendChild(el("div", { clase: "miniatura" }, [el("a", { href: url, target: "_blank" }, [el("img", { src: url, alt: f.archivo, loading: "lazy" })]), el("span", { texto: f.archivo.slice(5, 20) }), borrar]));
      });
    }).catch(function () {});
  }
  cargar(); cargarMov();
  var refresco = setInterval(function () { if (document.body.contains(raiz)) { cargar(); cargarMov(); } else clearInterval(refresco); }, 5000);
  return { parar: function () { vivo = false; clearTimeout(temporizador); clearInterval(refresco); } };
} });
