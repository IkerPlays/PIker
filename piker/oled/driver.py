"""Driver minimo para OLED I2C: SSD1306 y SH1106, de 128x64 o 128x32. Solo necesita `smbus` (python3-smbus).

No usa luma.oled porque arrastra RPi.GPIO, que no funciona en la Raspberry Pi 5.
Muchos modulos «0,96 pulgadas» no dicen su chip. Si con ssd1306 la imagen sale desplazada 2 columnas o con basura en el
borde, tu pantalla lleva un SH1106: pon chip = sh1106 en /etc/piker/piker.conf.
"""
WIDTH = 128


def init_sequence(chip, height):
    if height not in (32, 64):
        raise ValueError("la altura debe ser 32 o 64")
    com = 0x12 if height == 64 else 0x02
    if chip == "sh1106":
        return [0xAE, 0xD5, 0x80, 0xA8, height - 1, 0xD3, 0x00, 0x40, 0xAD, 0x8B, 0xDA, com, 0x81, 0xCF, 0xD9, 0xF1, 0xDB, 0x35, 0xA4, 0xA6]
    return [0xAE, 0xD5, 0x80, 0xA8, height - 1, 0xD3, 0x00, 0x40, 0x8D, 0x14, 0x20, 0x00, 0xDA, com, 0x81, 0xCF, 0xD9, 0xF1, 0xDB, 0x40, 0xA4, 0xA6]


def image_to_pages(image, height=64):
    """Imagen PIL -> bytes del SSD1306: paginas de 8 filas por 128 columnas; el bit 0 es la fila de arriba."""
    img = image.convert("1")
    if img.size != (WIDTH, height):
        raise ValueError("la imagen debe ser de %dx%d" % (WIDTH, height))
    px = img.load()
    out = bytearray()
    for page in range(height // 8):
        for x in range(WIDTH):
            b = 0
            for bit in range(8):
                if px[x, page * 8 + bit]:
                    b |= 1 << bit
            out.append(b)
    return bytes(out)


class Oled:
    def __init__(self, bus, address=0x3C, chip="ssd1306", height=64, rotate=False):
        if chip not in ("ssd1306", "sh1106"):
            raise ValueError("chip debe ser ssd1306 o sh1106")
        if height not in (32, 64):
            raise ValueError("la altura debe ser 32 o 64")
        self.bus, self.addr, self.chip, self.height, self.rotate = bus, address, chip, height, rotate

    def _cmd(self, *cmds):
        self.bus.write_i2c_block_data(self.addr, 0x00, list(cmds))

    def _data(self, chunk):
        for i in range(0, len(chunk), 32):                      # SMBus admite 32 bytes por escritura
            self.bus.write_i2c_block_data(self.addr, 0x40, list(chunk[i:i + 32]))

    def start(self):
        self._cmd(*init_sequence(self.chip, self.height))
        self._cmd(*((0xC0, 0xA0) if self.rotate else (0xC8, 0xA1)))      # girar 180 grados
        self._cmd(0xAF)

    def show(self, image):
        data = image_to_pages(image, self.height)
        pages = self.height // 8
        if self.chip == "sh1106":                               # sin modo horizontal; la RAM tiene 132 columnas y las visibles empiezan en la 2
            for p in range(pages):
                self._cmd(0xB0 + p, 0x02, 0x10)
                self._data(data[p * WIDTH:(p + 1) * WIDTH])
        else:
            self._cmd(0x21, 0, WIDTH - 1, 0x22, 0, pages - 1)
            self._data(data)

    def on(self, state=True):
        self._cmd(0xAF if state else 0xAE)

    def contrast(self, level):
        self._cmd(0x81, max(0, min(255, int(level))))


def abrir(bus_num, address, chip, height, rotate, contrast=120):
    """Abre el bus I2C real. Lanza ImportError si falta smbus y OSError si la pantalla no responde."""
    try:
        import smbus2 as smbus
    except ImportError:
        import smbus
    dev = Oled(smbus.SMBus(bus_num), address, chip, height, rotate)
    dev.start()
    dev.contrast(contrast)
    return dev
