"""Genera web/assets/gaming-fondo.png (fondo del Gaming Mode): degradado oscuro, cuadricula de neon en perspectiva y el titulo.
Uso:  python3 tools/gen_fondo_gaming.py   (necesita python3-pil)"""
import os
import random

from PIL import Image, ImageDraw, ImageFilter, ImageFont

AQUI = os.path.dirname(os.path.abspath(__file__))
WEB = os.path.join(os.path.dirname(AQUI), "web", "assets")
W, H = 1920, 1080


def degradado():
    img = Image.new("RGB", (W, H))
    px = img.load()
    for y in range(H):
        k = y / H
        c = (int(10 + 40 * k), int(8 + 6 * k), int(30 + 70 * k))
        for x in range(W):
            px[x, y] = c
    return img


def cuadricula(color):
    capa = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(capa)
    horizonte = int(H * 0.58)
    for i in range(-30, 31):                              # lineas que salen del punto de fuga
        d.line([(W / 2 + i * 38, horizonte), (W / 2 + i * 230, H)], fill=color, width=2)
    y, paso = horizonte, 6
    while y < H:                                          # lineas horizontales que se separan hacia abajo
        d.line([(0, y), (W, y)], fill=color, width=2)
        paso *= 1.28
        y += paso
    return capa


def main():
    random.seed(7)
    img = degradado().convert("RGBA")
    sol = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(sol).ellipse([W / 2 - 260, H * 0.58 - 260, W / 2 + 260, H * 0.58 + 260], fill=(255, 90, 170, 200))
    img.alpha_composite(sol.filter(ImageFilter.GaussianBlur(40)))
    brillo = cuadricula((120, 90, 255, 150)).filter(ImageFilter.GaussianBlur(5))
    img.alpha_composite(brillo)
    img.alpha_composite(cuadricula((190, 170, 255, 235)))
    estrellas = ImageDraw.Draw(img)
    for _ in range(140):
        x, y = random.randint(0, W), random.randint(0, int(H * 0.55))
        r = random.choice((1, 1, 2))
        estrellas.ellipse([x, y, x + r, y + r], fill=(255, 255, 255, random.randint(120, 255)))
    ruta_fuente = os.path.join(WEB, "Starborn.ttf")
    try:
        f = ImageFont.truetype(ruta_fuente, 96)
    except OSError:
        f = ImageFont.load_default()
    titulo = "GAMING MODE"
    anchura = estrellas.textlength(titulo, font=f)
    glow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(glow).text(((W - anchura) / 2, 150), titulo, font=f, fill=(150, 120, 255, 255))
    img.alpha_composite(glow.filter(ImageFilter.GaussianBlur(18)))
    estrellas.text(((W - anchura) / 2, 150), titulo, font=f, fill=(255, 255, 255, 255))
    destino = os.path.join(WEB, "gaming-fondo.png")
    img.convert("RGB").save(destino, optimize=True)
    print("Escrito", destino)


if __name__ == "__main__":
    main()
