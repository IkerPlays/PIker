// Pruebas de las funciones puras del panel (sin navegador). Se ejecutan con: node tests/js/panel.test.js
const assert = require("assert");
const G = require("../../web/panel/gestos.js");
const T = require("../../web/panel/teclado.js");
const P = { ancho: 1024, alto: 600, borde: 40 };
const g = (x0, y0, x1, y1, ms) => ({ x0, y0, x1, y1, t0: 0, t1: ms === undefined ? 200 : ms });

// gestos
assert.deepStrictEqual(G.reconocer(g(500, 300, 300, 310), P), { tipo: "izquierda", borde: null });
assert.deepStrictEqual(G.reconocer(g(300, 300, 520, 290), P), { tipo: "derecha", borde: null });
assert.deepStrictEqual(G.reconocer(g(500, 10, 505, 200), P), { tipo: "abajo", borde: "arriba" });
assert.deepStrictEqual(G.reconocer(g(500, 300, 500, 100), P), { tipo: "arriba", borde: null });
assert.deepStrictEqual(G.reconocer(g(500, 590, 500, 300), P), { tipo: "arriba", borde: "abajo" });
assert.strictEqual(G.reconocer(g(500, 300, 520, 310), P), null, "un toque casi quieto no es un gesto");
assert.strictEqual(G.reconocer(g(500, 300, 450, 300), P), null, "muy corto");
assert.strictEqual(G.reconocer(g(500, 300, 300, 600), P), null, "diagonal ambigua");
assert.strictEqual(G.reconocer(g(500, 300, 300, 300, 2000), P), null, "demasiado lento (es un arrastre)");
assert.strictEqual(G.reconocer(g(500, 300, 300, 300, -5), P), null, "tiempo negativo");

// teclado
const a = (v, i, f, k, m) => T.aplicar(v, i, f, k, m);
assert.deepStrictEqual(a("", 0, 0, "ñ"), { valor: "ñ", cursor: 1 });
assert.deepStrictEqual(a("hola", 4, 4, "!"), { valor: "hola!", cursor: 5 });
assert.deepStrictEqual(a("hola", 2, 2, "X"), { valor: "hoXla", cursor: 3 });
assert.deepStrictEqual(a("hola", 1, 3, "e"), { valor: "heа".replace("а", "a"), cursor: 2 }, "reemplaza la seleccion");
assert.deepStrictEqual(a("hola", 4, 4, "BORRAR"), { valor: "hol", cursor: 3 });
assert.deepStrictEqual(a("hola", 1, 3, "BORRAR"), { valor: "ha", cursor: 1 });
assert.deepStrictEqual(a("", 0, 0, "BORRAR"), { valor: "", cursor: 0 });
assert.deepStrictEqual(a("abc", 3, 3, "d", 3), { valor: "abc", cursor: 3 }, "respeta maxlength");
assert.deepStrictEqual(a("abc", 99, 99, "d"), { valor: "abcd", cursor: 4 }, "cursor fuera de rango");
assert.deepStrictEqual(a("a😀", 3, 3, "BORRAR"), { valor: "a", cursor: 1 }, "no parte un emoji");
console.log("ok");
