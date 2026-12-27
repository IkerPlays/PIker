"use strict";
// Pestaña Tiempo: previsión de Open-Meteo. Apagada por defecto: al activarla se envían las coordenadas que pongas a open-meteo.com.
PIKER.registrar({ id: "tiempo", titulo: "Tiempo", icono: "i-tiempo", montar: function (raiz) {
  var el = PIKER.el;
  raiz.appendChild(el("h1", { texto: "El tiempo" }));
  var ahora = el("div", { clase: "tarjeta" }), nota = el("p", { clase: "nota" });
  var on = el("input", { type: "checkbox", "aria-label": "Activar el tiempo" });
  var nombre = el("input", { type: "text", clase: "campo", maxlength: "30", placeholder: "Nombre (tu ciudad)", "aria-label": "Nombre del lugar" });
  var lat = el("input", { type: "number", clase: "campo", step: "0.01", placeholder: "Latitud", "aria-label": "Latitud" });
  var lon = el("input", { type: "number", clase: "campo", step: "0.01", placeholder: "Longitud", "aria-label": "Longitud" });
  var guardar = el("button", { type: "button", clase: "btn primario", texto: "Guardar" });
  raiz.appendChild(ahora); raiz.appendChild(nota);
  raiz.appendChild(el("h2", { texto: "Ajustes" }));
  raiz.appendChild(el("div", { clase: "fila" }, [el("label", { clase: "marca" }, [on, el("span", { texto: "Activar el tiempo" })]), nombre, lat, lon, guardar]));
  raiz.appendChild(el("p", { clase: "nota", texto: "Privacidad: viene apagado. Al activarlo, PIker envía solo las coordenadas (redondeadas a 1 km) a open-meteo.com, un servicio sin cuenta ni clave. Busca las de tu ciudad en un mapa." }));
  function cargar() {
    PIKER.api("GET", "/api/tiempo").then(function (d) {
      var a = d.ajustes; on.checked = a.activo; if (a.lat != null) { lat.value = a.lat; lon.value = a.lon; } nombre.value = a.nombre || "";
      ahora.textContent = "";
      if (!d.ok) { ahora.appendChild(el("div", { clase: "sub", texto: d.mensaje })); return; }
      var t = d.datos;
      ahora.appendChild(el("div", { clase: "etq", texto: a.nombre || "Ahora" }));
      ahora.appendChild(el("div", { clase: "val", texto: (t.temp_c == null ? "--" : Math.round(t.temp_c) + " °C") + " · " + t.estado }));
      t.dias.forEach(function (x) { ahora.appendChild(el("div", { clase: "sub", texto: x.fecha + ": " + Math.round(x.min) + "° / " + Math.round(x.max) + "°" + (x.lluvia_pct != null ? " · lluvia " + Math.round(x.lluvia_pct) + " %" : "") })); });
      nota.textContent = d.vieja ? "Sin conexión: se muestra el último dato guardado." : "";
    }).catch(function (e) { ahora.textContent = e.message; });
  }
  guardar.addEventListener("click", function () {
    PIKER.api("POST", "/api/tiempo/ajustes", { activo: on.checked, lat: Number(lat.value), lon: Number(lon.value), nombre: nombre.value }).then(function () { PIKER.aviso("Guardado"); cargar(); }).catch(function (e) { PIKER.aviso(e.message); });
  });
  cargar();
  return {};
} });
