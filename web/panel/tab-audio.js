"use strict";
PIKER.registrar({ id: "audio", titulo: "Audio", icono: "i-audio", montar: function (raiz) {
  var el = PIKER.el;
  raiz.appendChild(el("h1", { texto: "Audio" }));
  var aviso = el("p", { clase: "nota" }), cuerpo = el("div");
  raiz.appendChild(aviso); raiz.appendChild(cuerpo);
  var ocupado = false;
  function post(ruta, datos, texto) { return PIKER.api("POST", ruta, datos).then(function (r) { if (texto) PIKER.aviso(texto); return r; }).catch(function (e) { PIKER.aviso("No se pudo: " + e.message); }); }
  function seccion(titulo, tipo, lista) {
    var s = el("div", {}, [el("h2", { texto: titulo })]);
    if (!lista.length) s.appendChild(el("p", { clase: "nota", texto: tipo === "salida" ? "No hay salidas de audio." : "No hay entradas (micrófono)." }));
    lista.forEach(function (d) {
      var vol = el("input", { type: "range", min: "0", max: "100", value: d.volumen == null ? 0 : d.volumen, "aria-label": "Volumen de " + d.descripcion, clase: "deslizador" });
      vol.addEventListener("pointerdown", function () { ocupado = true; }); 
      vol.addEventListener("change", function () { ocupado = false; post("/api/audio/volumen", { tipo: tipo, nombre: d.nombre, pct: Number(vol.value) }); });
      var pred = el("button", { clase: "btn" + (d.predeterminado ? " primario" : ""), type: "button", texto: d.predeterminado ? "En uso" : "Usar este", onclick: function () { post("/api/audio/predeterminado", { tipo: tipo, nombre: d.nombre }, "Cambiado").then(cargar); } });
      var mute = el("button", { clase: "btn", type: "button", texto: d.silencio ? "Quitar silencio" : "Silenciar", onclick: function () { post("/api/audio/silencio", { tipo: tipo, nombre: d.nombre, silencio: !d.silencio }).then(cargar); } });
      s.appendChild(el("div", { clase: "tarjeta" }, [el("div", { clase: "val peq", texto: d.descripcion }), el("div", { clase: "sub", texto: d.usb ? "Adaptador USB" : "Integrado" }), el("div", { clase: "fila" }, [vol, el("span", { clase: "etiqueta", texto: (d.volumen == null ? "--" : d.volumen) + " %" })]), el("div", { clase: "fila" }, [pred, mute])]));
    });
    return s;
  }
  function cargar() {
    if (ocupado) return;
    PIKER.api("GET", "/api/audio").then(function (e) {
      cuerpo.textContent = "";
      if (!e.disponible) { aviso.textContent = e.mensaje; return; }
      aviso.textContent = e.usb ? "Adaptador USB detectado." : "No veo ningún adaptador USB: se usan las salidas integradas.";
      cuerpo.appendChild(seccion("Salida (altavoz o auriculares)", "salida", e.salidas));
      cuerpo.appendChild(seccion("Entrada (micrófono)", "entrada", e.entradas));
      var nivel = el("div", { clase: "barra" }, [el("i")]);
      cuerpo.appendChild(el("h2", { texto: "Pruebas" }));
      cuerpo.appendChild(el("div", { clase: "fila" }, [
        el("button", { clase: "btn", type: "button", texto: "Probar altavoz", onclick: function () { post("/api/audio/probar-altavoz", {}, "Pitido enviado"); } }),
        el("button", { clase: "btn", type: "button", texto: "Probar micrófono (habla 2 s)", onclick: function (ev) {
          var b = ev.currentTarget; b.disabled = true;
          PIKER.api("POST", "/api/audio/probar-microfono", {}).then(function (r) { nivel.firstChild.style.width = r.nivel + "%"; PIKER.aviso(r.nivel < 8 ? "No oigo nada: revisa el micro" : "Se oye bien (" + r.nivel + " %)"); })
            .catch(function (e2) { PIKER.aviso("No se pudo: " + e2.message); }).then(function () { b.disabled = false; });
        } })]));
      cuerpo.appendChild(nivel);
    }).catch(function () { aviso.textContent = "No se pudo leer el audio."; });
  }
  cargar();
  var t = setInterval(cargar, 5000);
  return { parar: function () { clearInterval(t); } };
} });
