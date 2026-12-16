"""Portada de Instagram (1080×1920) del reel «Blanqueamiento» v2.

Mismo estilo que la portada de Carmen: el Dr. Martín (fotograma del vídeo HeyGen, src/v2/portada-doctor.png,
con su silueta en src/v2/portada-mascara.png; fuera del repositorio) nítido sobre el pasillo difuminado,
título arriba en Archivo Black (amarillo para lo clave, blanco para el resto) con sombra difusa, y abajo
el antes/después del caso real partido por la mitad (A2 → 0M2).
Todo lo importante queda dentro del recorte central 4:5 (filas 285–1635).
Sin conversiones de color: el fotograma ya sale en sRGB/BT.709 y las fotos del caso están en sRGB.
"""
import os, sys
from PIL import Image, ImageDraw, ImageFilter, ImageFont

RAIZ = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SRC = os.path.join(RAIZ, 'videos/blanqueamiento/src')
SAL = os.path.join(RAIZ, 'videos/blanqueamiento-v2')
W, H = 1080, 1920
AMA, BLA, OSC = (247, 199, 30), (255, 255, 255), (20, 30, 50)
FUENTE = os.path.join(RAIZ, 'assets/fuentes/ArchivoBlack-Regular.woff')
DESENFOQUE = 14
ESCALA = 1.25        # plano más cerrado que el vídeo (sobre el ancho de 1080)
CABEZA_Y = 830       # dónde queda lo alto de la cabeza
TITULO = [('6 TONOS', AMA, 215), ('MÁS BLANCO', BLA, 118), ('¿Y EL ESMALTE?', AMA, 84)]
Y_TITULO = 300
CARTA = (70, 1345, 940, 290)   # x, y, ancho, alto del antes/después

def _f(s): return ImageFont.truetype(FUENTE, s)

def _caso():
    """Antes y después alineados (línea media y bordes incisales) en el lienzo de 1280×820 del antes."""
    a = Image.open(os.path.join(SRC, 'caso/antes.png')).convert('RGB')
    d = Image.open(os.path.join(SRC, 'caso/despues.png')).convert('RGB')
    s = 350 / 465; sm = d.resize((round(d.width * s), round(d.height * s)), Image.LANCZOS)
    c = Image.new('RGB', (1280, 820)); c.paste(sm, (round(645 - 965 * s), round(325 - 550 * s)))
    return a, c

def main(out):
    foto = Image.open(os.path.join(SRC, 'v2/portada-doctor.png')).convert('RGB')
    mask = Image.open(os.path.join(SRC, 'v2/portada-mascara.png')).convert('L')
    s = W / foto.width * ESCALA; fw, fh = round(foto.width * s), round(foto.height * s)
    foto = foto.resize((fw, fh), Image.LANCZOS); mask = mask.resize((fw, fh), Image.LANCZOS)
    import numpy as np
    filas = np.where((np.array(mask)[:, fw // 2 - 200: fw // 2 + 200] > 128).any(1))[0]
    x0, y0 = (W - fw) // 2, CABEZA_Y - int(filas[0])
    # fondo: el pasillo entero (sin el doctor, rellenado con inpaint) y difuminado, a pantalla completa
    import cv2
    base = Image.open(os.path.join(SRC, 'v2/portada-doctor.png')).convert('RGB').resize((W, H), Image.LANCZOS)
    bm = Image.open(os.path.join(SRC, 'v2/portada-mascara.png')).convert('L').resize((W, H), Image.LANCZOS)
    pq = (W // 4, H // 4)
    hueco = np.array(bm.resize(pq).point(lambda v: 255 if v > 20 else 0).filter(ImageFilter.MaxFilter(15)))
    rel = cv2.inpaint(np.array(base.resize(pq, Image.LANCZOS)), hueco, 9, cv2.INPAINT_TELEA)
    lienzo = Image.fromarray(rel).resize((W, H), Image.BICUBIC).filter(ImageFilter.GaussianBlur(DESENFOQUE))
    lienzo.paste(foto, (x0, y0), mask.filter(ImageFilter.GaussianBlur(1)))
    im = lienzo.convert('RGBA')
    # título con sombra difusa
    capa = Image.new('RGBA', (W, H), (0, 0, 0, 0)); som = Image.new('L', (W, H), 0)
    d, ds = ImageDraw.Draw(capa), ImageDraw.Draw(som)
    y = Y_TITULO
    for txt, col, alto in TITULO:
        f = _f(alto); bx0, by0, bx1, by1 = d.textbbox((0, 0), txt, font=f)
        x = (W - (bx1 - bx0)) // 2 - bx0
        d.text((x, y - by0), txt, font=f, fill=col); ds.text((x, y - by0), txt, font=f, fill=255)
        y += (by1 - by0) + 24
    y_fin = y
    som = som.filter(ImageFilter.MaxFilter(9)).filter(ImageFilter.GaussianBlur(22))
    sombra = Image.new('RGBA', (W, H), (0, 0, 0, 255)); sombra.putalpha(som.point(lambda v: int(v * 0.85)))
    im.alpha_composite(sombra); im.alpha_composite(capa)
    # antes / después partido por la mitad
    cx, cy, cw, ch = CARTA
    a, dsp = _caso()
    r = cw / ch; sw = 1180; sh = sw / r; bx, by = 640 - sw / 2, 330 - sh / 2   # franja de los incisivos
    ca = a.resize((cw, ch), Image.LANCZOS, box=(bx, by, bx + sw, by + sh))
    cd = dsp.resize((cw, ch), Image.LANCZOS, box=(bx, by, bx + sw, by + sh))
    comp = ca.copy(); comp.paste(cd.crop((cw // 2, 0, cw, ch)), (cw // 2, 0))
    sm_ = Image.new('L', (W, H), 0); ImageDraw.Draw(sm_).rounded_rectangle([cx, cy + 10, cx + cw, cy + ch + 10], 34, fill=200)
    sb = Image.new('RGBA', (W, H), (0, 0, 0, 255)); sb.putalpha(sm_.filter(ImageFilter.GaussianBlur(18)))
    im.alpha_composite(sb)
    m = Image.new('L', (cw, ch), 0); ImageDraw.Draw(m).rounded_rectangle([0, 0, cw - 1, ch - 1], 34, fill=255)
    im.paste(comp, (cx, cy), m)
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([cx, cy, cx + cw, cy + ch], 34, outline=BLA, width=5)
    d.line([cx + cw // 2, cy, cx + cw // 2, cy + ch], fill=AMA, width=6)
    d.ellipse([cx + cw // 2 - 26, cy + ch // 2 - 26, cx + cw // 2 + 26, cy + ch // 2 + 26], fill=AMA)
    d.text((cx + cw // 2, cy + ch // 2), '→', font=ImageFont.truetype(os.path.join(RAIZ, 'assets/fuentes/MPLUSRounded1c-ExtraBold.woff'), 40), fill=OSC, anchor='mm')
    for txt, xc, col, tcol in (('ANTES · A2', cx + cw // 4, OSC, BLA), ('DESPUÉS · 0M2', cx + 3 * cw // 4, AMA, OSC)):
        f = _f(30); w_ = d.textlength(txt, font=f) + 40
        d.rounded_rectangle([xc - w_ / 2, cy + 22, xc + w_ / 2, cy + 74], 26, fill=col + (235,))
        d.text((xc, cy + 48), txt, font=f, fill=tcol, anchor='mm')
    im.convert('RGB').save(out); print(out, '· título hasta y =', y_fin, '· cabeza en', CABEZA_Y)

if __name__ == '__main__':
    main(sys.argv[1] if len(sys.argv) > 1 else os.path.join(SAL, 'blanqueamiento-v2_portada.png'))
