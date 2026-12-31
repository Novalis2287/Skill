"""Portada de Instagram (1080×1920) del reel «Implante inmediato» (adaptada de portada_dientes_peso.py).

Mismo estilo que las portadas de Carmen y del blanqueamiento: el Dr. Martín (fotograma del vídeo HeyGen,
src/fr/0250.png; fuera del repositorio) recortado con birefnet-portrait, nítido sobre la pared de listones
difuminada; título arriba en Archivo Black (amarillo lo clave, blanco el resto) con sombra difusa, y abajo
una pastilla de cristal oscuro con el dato del estudio japonés.
Todo lo importante queda dentro del recorte central 4:5 (filas 285–1635).
Sin conversiones de color: el fotograma ya está en sRGB/BT.709.
"""
import os, sys
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFilter, ImageFont

RAIZ = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SAL = os.path.join(RAIZ, 'videos/implante-inmediato')
SRC = os.path.join(SAL, 'src')
W, H = 1080, 1920
AMA, BLA, OSC = (247, 199, 30), (255, 255, 255), (20, 30, 50)
FT = lambda s: ImageFont.truetype(os.path.join(RAIZ, 'assets/fuentes/ArchivoBlack-Regular.woff'), s)
FA = lambda s: ImageFont.truetype(os.path.join(RAIZ, 'assets/fuentes/Anton-Regular.woff'), s)
FM = lambda s: ImageFont.truetype(os.path.join(RAIZ, 'assets/fuentes/MPLUSRounded1c-ExtraBold.woff'), s)
FOTO = 60          # fotograma del gancho (src/gfr/), sonrisa natural
DESENFOQUE = 14
ESCALA = 1.55
CABEZA_Y = 740
TITULO = [('MUELA FUERA', BLA, 120), ('E IMPLANTE', BLA, 120), ('EL MISMO DÍA', AMA, 140)]
Y_TITULO = 330
PASTILLA = (90, 1415, 900, 190)

def _mascara(foto):
    cache = os.path.join(SRC, f'portada-mascara-{FOTO}.png')
    if not os.path.exists(cache):
        from rembg import remove, new_session
        remove(foto, session=new_session('birefnet-portrait'), only_mask=True).save(cache)
    return Image.open(cache).convert('L')

def main(out):
    foto = Image.open(os.path.join(SRC, 'gfr/%04d.png' % FOTO)).convert('RGB')
    mask = _mascara(foto)
    # fondo: la pared sin el doctor (inpaint) y difuminada
    pq = (W // 4, H // 4)
    hueco = np.array(mask.resize(pq).point(lambda v: 255 if v > 20 else 0).filter(ImageFilter.MaxFilter(15)))
    rel = cv2.inpaint(np.array(foto.resize(pq, Image.LANCZOS)), hueco, 9, cv2.INPAINT_TELEA)
    lienzo = Image.fromarray(rel).resize((W, H), Image.BICUBIC).filter(ImageFilter.GaussianBlur(DESENFOQUE))
    # oscurece un poco arriba para que respire el título
    grad = Image.linear_gradient('L').resize((W, H)).point(lambda v: int(150 * max(0, 1 - v / 160)))
    negro = Image.new('RGB', (W, H), (0, 0, 0)); lienzo = Image.composite(negro, lienzo, grad)
    # doctor más cerca
    s = ESCALA; fw, fh = round(W * s), round(H * s)
    fg, mg = foto.resize((fw, fh), Image.LANCZOS), mask.resize((fw, fh), Image.LANCZOS)
    filas = np.where((np.array(mg)[:, fw // 2 - 200: fw // 2 + 200] > 128).any(1))[0]
    x0, y0 = (W - fw) // 2, CABEZA_Y - int(filas[0])
    lienzo.paste(fg, (x0, y0), mg.filter(ImageFilter.GaussianBlur(1)))
    im = lienzo.convert('RGBA')
    # título con sombra difusa
    capa = Image.new('RGBA', (W, H), (0, 0, 0, 0)); som = Image.new('L', (W, H), 0)
    d, ds = ImageDraw.Draw(capa), ImageDraw.Draw(som)
    y = Y_TITULO
    for txt, col, alto in TITULO:
        f = FT(alto); bx0, by0, bx1, by1 = d.textbbox((0, 0), txt, font=f)
        while bx1 - bx0 > W - 90: alto -= 2; f = FT(alto); bx0, by0, bx1, by1 = d.textbbox((0, 0), txt, font=f)
        x = (W - (bx1 - bx0)) // 2 - bx0
        d.text((x, y - by0), txt, font=f, fill=col); ds.text((x, y - by0), txt, font=f, fill=255)
        y += (by1 - by0) + 26
    y_fin = y
    som = som.filter(ImageFilter.MaxFilter(9)).filter(ImageFilter.GaussianBlur(22))
    sombra = Image.new('RGBA', (W, H), (0, 0, 0, 255)); sombra.putalpha(som.point(lambda v: int(v * 0.85)))
    im.alpha_composite(sombra); im.alpha_composite(capa)
    # pastilla de cristal oscuro con el dato
    px, py, pw, ph = PASTILLA
    sm_ = Image.new('L', (W, H), 0); ImageDraw.Draw(sm_).rounded_rectangle([px, py + 12, px + pw, py + ph + 12], 48, fill=170)
    sb = Image.new('RGBA', (W, H), (0, 0, 0, 255)); sb.putalpha(sm_.filter(ImageFilter.GaussianBlur(22))); im.alpha_composite(sb)
    caja = (px, py, px + pw, py + ph)
    fondo = im.crop(caja).filter(ImageFilter.GaussianBlur(24)).convert('RGB')
    fondo = Image.blend(fondo, Image.new('RGB', fondo.size, (14, 22, 38)), 0.55).convert('RGBA')
    m = Image.new('L', (pw, ph), 0); ImageDraw.Draw(m).rounded_rectangle([0, 0, pw - 1, ph - 1], 48, fill=255)
    im.paste(fondo, (px, py), m)
    hl = Image.new('RGBA', (pw, ph), (0, 0, 0, 0))
    hm = Image.linear_gradient('L').resize((pw, ph)).point(lambda v: int(60 * max(0, 1 - v / 110)))
    hl.paste((255, 255, 255, 255), (0, 0), Image.composite(hm, Image.new('L', (pw, ph), 0), m))
    im.alpha_composite(hl, (px, py))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle(caja, 48, outline=(255, 255, 255, 120), width=3)
    num = '1'; f = FA(150); nb = d.textbbox((0, 0), num, font=f)
    nx = px + 70; d.text((nx - nb[0], py + ph // 2 - (nb[1] + nb[3]) // 2), num, font=f, fill=AMA)
    tx = nx + (nb[2] - nb[0]) + 40
    d.text((tx, py + 44), 'sola cirugía', font=FM(46), fill=BLA)
    d.text((tx, py + 110), 'en lugar de dos', font=FM(36), fill=(205, 220, 240))
    im = im.convert('RGB'); im.save(out)
    im.crop((0, 285, W, 1635)).save(out.replace('.png', '-4x5.png'))      # versión para el feed (1080×1350)
    print(out, '· título hasta y =', y_fin)

if __name__ == '__main__':
    main(sys.argv[1] if len(sys.argv) > 1 else os.path.join(SAL, 'implante-inmediato_portada.png'))
