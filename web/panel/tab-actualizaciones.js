"use strict";
// Pestaña Actualizaciones: qué hay por actualizar (PIker, Pi-hole, aplicaciones y sistema) y el progreso de la descarga e instalación.
PIKER.registrar({ id: "actualizaciones", titulo: "Actualizar", icono: "i-actualizar", montar: function (raiz) {
  var el = PIKER.el, vivo = true;
  raiz.appendChild(el("h1", { texto: "Actualizaciones" }));
  var resumen = el("div", { clase: "tarjeta" });
  var lista = el("div", { clase: "act-lista" });
  var avisos = el("div", { clase: "nota" });
  var reg = el("pre", { clase: "act-registro", "aria-label": "Registro de la actualización" });
  var bBuscar = el("button", { type: "button", clase: "btn", texto: "Buscar ahora" });
  var bAplicar = el("button", { type: "button", clase: "btn primario", texto: "Actualizar todo ahora" });
  raiz.appendChild(resumen); raiz.appendChild(el("div", { clase: "fila" }, [bBuscar, bAplicar])); raiz.appendChild(lista); raiz.appendChild(avisos);
  raiz.appendChild(el("details", {}, [el("summary", { texto: "Ver el registro técnico" }), reg]));
  raiz.appendChild(el("p", { clase: "nota", texto: "PIker mira si hay novedades al arrancar y cada pocos minutos, y las instala solo (se puede cambiar en la sección [actualizar] de piker.conf). Antes de actualizar PIker se hace una copia de seguridad." }));

  var FASES = { nunca: "Todavía no se ha comprobado nada.", revisando: "Buscando novedades…", pendiente: "Hay novedades por instalar.", aplicando: "Descargando e instalando… no apagues la Pi.",
    al_dia: "Todo está al día.", error: "Alguna actualización ha fallado. Mira el detalle de abajo." };
  var ESTADOS = { pendiente: "Pendiente", aplicando: "Instalando…", hecho: "Hecho", error: "Error" };
  function hora(ts) { if (!ts) return "nunca"; var d = new Date(ts * 1000); return ("0" + d.getHours()).slice(-2) + ":" + ("0" + d.getMinutes()).slice(-2); }
  function pintar(d) {
    if (!vivo) return;
    var trabajando = d.trabajo && d.trabajo.estado === "en_marcha";
    resumen.textContent = "";
    resumen.appendChild(el("div", { clase: "etq", texto: "Estado" }));
    resumen.appendChild(el("div", { clase: "val", texto: FASES[d.fase] || d.fase }));
    resumen.appendChild(el("div", { clase: "sub", texto: "Última comprobación: " + hora(d.ultima_revision) + (d.ajustes && !d.ajustes.automatico ? " · instalación automática desactivada" : "") }));
    if (d.reinicio_necesario) resumen.appendChild(el("div", { clase: "sub", texto: "Hace falta reiniciar la Pi para terminar de aplicar algunos cambios (pestaña Sistema)." }));
    lista.textContent = "";
    d.items.forEach(function (i) {
      lista.appendChild(el("div", { clase: "act-item act-" + i.estado }, [
        el("div", { clase: "act-cab" }, [el("strong", { texto: i.nombre }), el("span", { clase: "act-chip", texto: ESTADOS[i.estado] || i.estado })]),
        el("div", { clase: "sub", texto: i.detalle }), i.msg ? el("div", { clase: "sub", texto: i.msg }) : null]));
    });
    if (!d.items.length && d.fase === "al_dia") lista.appendChild(el("p", { clase: "nota", texto: "No hay nada que actualizar." }));
    avisos.textContent = (d.avisos || []).join(" · ");
    reg.textContent = (d.trabajo && d.trabajo.registro || []).join("\n");
    bBuscar.disabled = bAplicar.disabled = trabajando;
  }
  function cargar() { PIKER.api("GET", "/api/actualizador").then(pintar).catch(function () { resumen.textContent = "No se pudo leer el estado (¿PIker se está reiniciando?)."; }); }
  function lanzar(ruta, texto) {
    return function () { PIKER.api("POST", ruta, {}).then(function () { PIKER.aviso(texto); cargar(); }).catch(function (e) { PIKER.aviso(e.message); }); };
  }
  bBuscar.addEventListener("click", lanzar("/api/actualizador/revisar", "Buscando novedades…"));
  bAplicar.addEventListener("click", lanzar("/api/actualizador/aplicar", "Actualizando…"));
  cargar();
  var t = setInterval(cargar, 2000);
  return { parar: function () { vivo = false; clearInterval(t); } };
} });
