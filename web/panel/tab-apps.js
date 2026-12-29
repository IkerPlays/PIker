"use strict";
// Pestaña Apps: aplicaciones extra (Discord con Legcord, VLC, Telegram...). Se instalan desde Flathub y salen en el menú de aplicaciones.
PIKER.registrar({ id: "apps", titulo: "Apps", icono: "i-apps", montar: function (raiz) {
  var el = PIKER.el, vivo = true;
  raiz.appendChild(el("h1", { texto: "Aplicaciones" }));
  var nota = el("p", { clase: "nota" });
  var lista = el("div", { clase: "act-lista" });
  var reg = el("pre", { clase: "act-registro", "aria-label": "Registro de la instalación" });
  raiz.appendChild(nota); raiz.appendChild(lista);
  raiz.appendChild(el("details", {}, [el("summary", { texto: "Ver el registro técnico" }), reg]));
  raiz.appendChild(el("p", { clase: "nota", texto: "Se instalan desde Flathub (hace falta internet) y aparecen en el menú de aplicaciones. La primera vez puede hacer falta cerrar sesión y volver a entrar para verlas. Las actualizaciones las gestiona la pestaña Actualizar." }));

  function accion(ruta, a, texto) {
    PIKER.api("POST", ruta, { ids: [a.id] }).then(function () { PIKER.aviso(texto); cargar(); }).catch(function (e) { PIKER.aviso(e.message); });
  }
  function pintar(d) {
    if (!vivo) return;
    var ocupado = d.trabajo.estado === "en_marcha";
    nota.textContent = !d.flatpak ? "Flatpak no está instalado: se instalará solo al pulsar Instalar (o con sudo apt install flatpak)." :
      ocupado ? "Instalando… esto puede tardar varios minutos. No apagues la Pi." :
      d.trabajo.estado === "error" ? "La última instalación falló: mira el registro técnico." : "";
    lista.textContent = "";
    d.apps.forEach(function (a) {
      var boton = a.instalada
        ? el("button", { type: "button", clase: "btn peligro", texto: "Quitar", disabled: ocupado ? "disabled" : null, onclick: function () {
            PIKER.confirmar("Quitar " + a.nombre, "Se desinstalará la aplicación (sus datos pueden conservarse).", "Quitar").then(function (si) { if (si) accion("/api/apps/quitar", a, "Quitando " + a.nombre + "…"); });
          } })
        : el("button", { type: "button", clase: "btn primario", texto: "Instalar", disabled: ocupado ? "disabled" : null, onclick: function () { accion("/api/apps/instalar", a, "Instalando " + a.nombre + "…"); } });
      lista.appendChild(el("div", { clase: "act-item" + (a.instalada ? " act-hecho" : "") }, [
        el("div", { clase: "act-cab" }, [el("strong", { texto: a.nombre }), el("span", { clase: "act-chip", texto: a.instalada ? "Instalada" : (a.basica ? "Básica" : "Opcional") })]),
        el("div", { clase: "sub", texto: a.texto }), el("div", { clase: "fila" }, [boton])]));
    });
    reg.textContent = d.trabajo.registro.join("\n");
  }
  function cargar() { PIKER.api("GET", "/api/apps").then(pintar).catch(function () { nota.textContent = "No se pudo leer la lista."; }); }
  cargar();
  var t = setInterval(cargar, 3000);
  return { parar: function () { vivo = false; clearInterval(t); } };
} });
