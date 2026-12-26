"use strict";
// Teclado en pantalla en español (letras con ñ y acentos, numeros y simbolos). Aparece al tocar un campo de texto.
var PIKER_TECLADO = (function () {
  var LETRAS = [["q", "w", "e", "r", "t", "y", "u", "i", "o", "p"], ["a", "s", "d", "f", "g", "h", "j", "k", "l", "ñ"], ["z", "x", "c", "v", "b", "n", "m"]];
  var ACENTOS = ["á", "é", "í", "ó", "ú", "ü"];
  var SIMBOLOS = [["1", "2", "3", "4", "5", "6", "7", "8", "9", "0"], ["-", "/", ":", ";", "(", ")", "€", "&", "@", "\""], [".", ",", "?", "!", "'", "¿", "¡"]];
  // Funcion pura (se prueba con node): aplica una tecla al texto y devuelve el nuevo valor y la posicion del cursor.
  function aplicar(valor, ini, fin, tecla, max) {
    ini = Math.max(0, Math.min(ini, valor.length)); fin = Math.max(ini, Math.min(fin, valor.length));
    if (tecla === "BORRAR") {
      if (ini !== fin) return { valor: valor.slice(0, ini) + valor.slice(fin), cursor: ini };
      if (ini === 0) return { valor: valor, cursor: 0 };
      var n = 1, c = valor.charCodeAt(ini - 1);
      if (c >= 0xDC00 && c <= 0xDFFF && ini >= 2) n = 2;                // no partir una pareja de caracteres especiales
      return { valor: valor.slice(0, ini - n) + valor.slice(fin), cursor: ini - n };
    }
    var nuevo = valor.slice(0, ini) + tecla + valor.slice(fin);
    if (max && nuevo.length > max) return { valor: valor, cursor: ini };
    return { valor: nuevo, cursor: ini + tecla.length };
  }
  var raiz = null, campo = null, capa = "letras", mayus = 0;   // mayus: 0 minusculas, 1 una vez, 2 fija
  function el(t, c, txt) { var e = document.createElement(t); if (c) e.className = c; if (txt != null) e.textContent = txt; return e; }
  function esTexto(e) {
    if (!e || e.nodeType !== 1) return false;
    if (e.tagName === "TEXTAREA") return true;
    return e.tagName === "INPUT" && ["text", "search", "url", "email", "password", "number", "tel", ""].indexOf((e.getAttribute("type") || "").toLowerCase()) >= 0;
  }
  function tecla(txt, clase, fn, etq) {
    var b = el("button", "tk " + (clase || ""), txt); b.type = "button"; if (etq) b.setAttribute("aria-label", etq);
    b.addEventListener("pointerdown", function (ev) { ev.preventDefault(); });      // no quitar el foco al campo
    b.addEventListener("click", function (ev) { ev.preventDefault(); fn(); });
    return b;
  }
  function escribir(t) {
    if (!campo) return;
    var r = aplicar(campo.value, campo.selectionStart == null ? campo.value.length : campo.selectionStart, campo.selectionEnd == null ? campo.value.length : campo.selectionEnd, t, Number(campo.getAttribute("maxlength")) || 0);
    campo.value = r.valor;
    try { campo.setSelectionRange(r.cursor, r.cursor); } catch (e) {}
    campo.dispatchEvent(new Event("input", { bubbles: true }));
    if (mayus === 1 && t !== "BORRAR") { mayus = 0; dibujar(); }
  }
  function dibujar() {
    raiz.textContent = "";
    var filas = capa === "letras" ? LETRAS : SIMBOLOS;
    filas.forEach(function (f, i) {
      var fila = el("div", "tk-fila");
      if (capa === "letras" && i === 2) fila.appendChild(tecla(mayus ? "⇧" : "⇧", "tk-esp" + (mayus ? " tk-on" : "") + (mayus === 2 ? " tk-fija" : ""), function () { mayus = (mayus + 1) % 3; dibujar(); }, "Mayúsculas"));
      f.forEach(function (k) { var t = capa === "letras" && mayus ? k.toUpperCase() : k; fila.appendChild(tecla(t, "", function () { escribir(t); })); });
      if (i === 2) fila.appendChild(tecla("⌫", "tk-esp", function () { escribir("BORRAR"); }, "Borrar"));
      raiz.appendChild(fila);
    });
    if (capa === "letras") {
      var ac = el("div", "tk-fila");
      ACENTOS.forEach(function (k) { var t = mayus ? k.toUpperCase() : k; ac.appendChild(tecla(t, "tk-ac", function () { escribir(t); })); });
      raiz.appendChild(ac);
    }
    var ult = el("div", "tk-fila");
    ult.appendChild(tecla(capa === "letras" ? "123" : "ABC", "tk-esp", function () { capa = capa === "letras" ? "simbolos" : "letras"; dibujar(); }));
    ult.appendChild(tecla("espacio", "tk-espacio", function () { escribir(" "); }, "Espacio"));
    ult.appendChild(tecla("Listo", "tk-esp tk-listo", function () { cerrar(true); }, "Cerrar teclado"));
    raiz.appendChild(ult);
  }
  function abrir(c) {
    campo = c;
    if (!raiz) { raiz = el("div", "teclado"); raiz.setAttribute("role", "group"); raiz.setAttribute("aria-label", "Teclado en pantalla"); raiz.setAttribute("data-sin-gestos", "1"); document.body.appendChild(raiz); }
    capa = c.getAttribute("type") === "number" || c.getAttribute("type") === "tel" ? "simbolos" : "letras"; mayus = c.value ? 0 : 1; dibujar();
    raiz.classList.add("abierto"); document.body.classList.add("con-teclado");
    setTimeout(function () { try { c.scrollIntoView({ block: "center", behavior: "smooth" }); } catch (e) {} }, 50);
  }
  function cerrar(blur) {
    if (!raiz) return;
    raiz.classList.remove("abierto"); document.body.classList.remove("con-teclado");
    if (blur && campo) { campo.dispatchEvent(new Event("change", { bubbles: true })); campo.blur(); }
    campo = null;
  }
  function iniciar() {
    document.addEventListener("focusin", function (e) { if (esTexto(e.target) && !e.target.hasAttribute("data-sin-teclado")) abrir(e.target); });
    document.addEventListener("pointerdown", function (e) {
      if (!campo) return;
      if (raiz && raiz.contains(e.target)) return;
      if (e.target === campo) return;
      if (!esTexto(e.target)) cerrar(false);
    }, true);
  }
  return { aplicar: aplicar, iniciar: iniciar, abrir: abrir, cerrar: cerrar };
})();
if (typeof module !== "undefined") module.exports = PIKER_TECLADO;
