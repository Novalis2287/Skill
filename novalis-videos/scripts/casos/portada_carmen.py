"""Portada de Instagram (1080×1920) del reel «El caso de Carmen».

Foto del Dr. Martín (src/avatar/portada-doctor.png, fuera del repositorio) con el fondo del despacho
difuminado y el título arriba, al estilo de las miniaturas de la clínica: Archivo Black en mayúsculas,
amarillo para las palabras clave y blanco para el resto, con sombra oscura difusa.
Todo lo importante queda dentro del recorte central 4:5 (filas 285–1635).
"""
import os, sys
from PIL import Image, ImageDraw, ImageFilter, ImageFont

RAIZ = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SAL = os.path.join(RAIZ, 'videos/caso-carmen')
SRC = os.path.join(SAL, 'src/avatar')
W, H = 1080, 1920
AMA, BLA = (247, 199, 30), (255, 255, 255)
FUENTE = os.path.join(RAIZ, 'assets/fuentes/ArchivoBlack-Regular.woff')
DESENFOQUE = 14
BAJA = 120          # cuánto se baja la foto para dejar sitio al título sobre la cabeza
# (texto, color, altura de letra)
TITULO = [('CÓMO', AMA, 150), ('EVITAR QUE', BLA, 92), ('PIERDAS TU', BLA, 92), ('HUESO', AMA, 225)]
Y_TITULO = 300

def main(out):
    foto = Image.open(os.path.join(SRC, 'portada-doctor.png')).convert('RGB')
    mask = Image.open(os.path.join(SRC, 'portada-mascara.png')).convert('L')
    s = W / foto.width; fw, fh = W, round(foto.height * s)
    foto = foto.resize((fw, fh), Image.LANCZOS); mask = mask.resize((fw, fh), Image.LANCZOS)
    # fondo: la misma foto difuminada (y prolongada hacia arriba con su reflejo)
    lienzo = Image.new('RGB', (W, H))
    fondo = foto.filter(ImageFilter.GaussianBlur(DESENFOQUE))
    lienzo.paste(fondo, (0, BAJA))
    if BAJA > 0:
        lienzo.paste(fondo.crop((0, 0, W, BAJA)).transpose(Image.FLIP_TOP_BOTTOM), (0, 0))
    lienzo.paste(foto, (0, BAJA), mask.filter(ImageFilter.GaussianBlur(1)))
    im = lienzo.convert('RGBA')
    # título: cada línea ajustada al mismo ancho, con sombra difusa
    capa = Image.new('RGBA', (W, H), (0, 0, 0, 0)); som = Image.new('L', (W, H), 0)
    d, ds = ImageDraw.Draw(capa), ImageDraw.Draw(som)
    y = Y_TITULO
    for txt, col, alto in TITULO:
        f = ImageFont.truetype(FUENTE, alto)
        x0, y0, x1, y1 = d.textbbox((0, 0), txt, font=f)
        x = (W - (x1 - x0)) // 2 - x0
        d.text((x, y - y0), txt, font=f, fill=col); ds.text((x, y - y0), txt, font=f, fill=255)
        y += (y1 - y0) + 22
    som = som.filter(ImageFilter.MaxFilter(9)).filter(ImageFilter.GaussianBlur(22))
    sombra = Image.new('RGBA', (W, H), (0, 0, 0, 255)); sombra.putalpha(som.point(lambda v: int(v * 0.85)))
    im.alpha_composite(sombra); im.alpha_composite(capa)
    im.convert('RGB').save(out); print(out, 'título hasta y =', y)

if __name__ == '__main__':
    main(sys.argv[1] if len(sys.argv) > 1 else os.path.join(SAL, 'caso-carmen-portada.png'))
