import glob, os, re, unittest

RAIZ = os.path.join(os.path.dirname(__file__), "..", "docs", "wiki")
PAGINAS = ["Home", "00-Antes-de-empezar", "01-Preparar-la-microSD", "02-Montar-la-Pi", "Conectar-desde-Windows", "03-Conectar-la-pantalla-pequena",
           "04-Conectar-el-sensor-BME280", "05-Instalar-PIker", "06-Primer-arranque", "07-Los-modos", "08-Funciones-extra", "Pi-hole", "Disco-SSD",
           "Solucion-de-problemas", "10-Mantenimiento", "Glosario"]


class TestWiki(unittest.TestCase):
    def test_paginas_existen(self):
        for p in PAGINAS:
            self.assertTrue(os.path.exists(os.path.join(RAIZ, p + ".md")), p)

    def test_enlaces_no_rotos(self):
        nombres = {os.path.basename(f)[:-3] for f in glob.glob(os.path.join(RAIZ, "*.md"))}
        for f in glob.glob(os.path.join(RAIZ, "*.md")):
            for destino in re.findall(r"\]\(([^)]+)\)", open(f, encoding="utf-8").read()):
                if destino.startswith("#"):
                    continue
                if destino.startswith("img/"):
                    self.assertTrue(os.path.exists(os.path.join(RAIZ, destino)), (f, destino))
                else:
                    self.assertIn(destino, nombres, (f, destino))

    def test_cableado_coincide_con_el_codigo(self):
        t = open(os.path.join(RAIZ, "03-Conectar-la-pantalla-pequena.md"), encoding="utf-8").read()
        for fila in ("`VCC` | Rojo | **Pin 1**", "`SDA` | Verde | **Pin 3**", "`SCL` | Amarillo | **Pin 5**", "`GND` | Marrón o negro | **Pin 6**"):
            self.assertIn(fila, t)

    def test_diagrama(self):
        s = open(os.path.join(RAIZ, "img", "cableado-oled.svg"), encoding="utf-8").read()
        for x in ("Pin 1 3V3", "Pin 3 SDA", "Pin 5 SCL", "Pin 6 GND"):
            self.assertIn(x, s)


if __name__ == "__main__":
    unittest.main()
