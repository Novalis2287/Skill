"""Portada de Instagram (1080×1920) del reel de blanqueamiento, solo con la foto de los dientes (sin el doctor).

Título «¿EL BLANQUEAMIENTO DESGASTA TUS DIENTES?» en Archivo Black (amarillo para lo clave, blanco para el
resto, sombra difusa) y debajo el caso real antes/después partido por la mitad (A2 → 0M2), sobre la misma
foto ampliada y difuminada. Todo lo importante dentro del recorte central 4:5 (filas 285–1635).
Fotos en videos/blanqueamiento/src/caso (fuera del repositorio), sin conversiones de color.
"""
import os, sys
from PIL import Image, ImageDraw, ImageFilter, ImageEnhance
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from portada_blanqueamiento import _caso, _f, RAIZ, SAL, W, H, AMA, BLA, OSC

TITULO = [('¿EL BLANQUEAMIENTO', BLA), ('DESGASTA', AMA), ('TUS DIENTES?', BLA)]
ALTOS = [None, None, 118]     # None: se ajusta al ancho
Y_TITULO = 300
CARTA = (40, 840, 1000, 780)

def main(out):
    a, dsp = _caso()
    cx, cy, cw, ch = CARTA
    # foto partida: antes a la izquierda, después a la derecha (encuadre de los incisivos)
    sh = 660; sw = sh * cw / ch; bx, by = 645 - sw / 2, 400 - sh / 2
    bx = min(max(0, bx), 1280 - sw); by = min(max(0, by), 820 - sh)
    ca = a.resize((cw, ch), Image.LANCZOS, box=(bx, by, bx + sw, by + sh))
    cd = dsp.resize((cw, ch), Image.LANCZOS, box=(bx, by, bx + sw, by + sh))
    comp = ca.copy(); comp.paste(cd.crop((cw // 2, 0, cw, ch)), (cw // 2, 0))
    # fondo: la misma foto ampliada, difuminada y algo oscurecida
    r = W / H; fh = 820; fw = fh * r
    fondo = comp.resize((round(ch * r), ch), Image.LANCZOS, box=((cw - ch * r) / 2, 0, (cw + ch * r) / 2, ch)) if cw >= ch * r else comp
    fondo = fondo.resize((W, H), Image.LANCZOS).filter(ImageFilter.GaussianBlur(28))
    im = ImageEnhance.Brightness(fondo).enhance(0.55).convert('RGBA')
    # título con sombra difusa
    capa = Image.new('RGBA', (W, H), (0, 0, 0, 0)); som = Image.new('L', (W, H), 0)
    d, ds = ImageDraw.Draw(capa), ImageDraw.Draw(som)
    y = Y_TITULO
    for (txt, col), alto in zip(TITULO, ALTOS):
        if alto is None:
            alto = 240
            while d.textlength(txt, font=_f(alto)) > 980: alto -= 2
        f = _f(alto); bx0, by0, bx1, by1 = d.textbbox((0, 0), txt, font=f)
        x = (W - (bx1 - bx0)) // 2 - bx0
        d.text((x, y - by0), txt, font=f, fill=col); ds.text((x, y - by0), txt, font=f, fill=255)
        y += (by1 - by0) + 26
    y_fin = y
    som = som.filter(ImageFilter.MaxFilter(9)).filter(ImageFilter.GaussianBlur(22))
    sombra = Image.new('RGBA', (W, H), (0, 0, 0, 255)); sombra.putalpha(som.point(lambda v: int(v * 0.85)))
    im.alpha_composite(sombra); im.alpha_composite(capa)
    # tarjeta con la foto
    sm_ = Image.new('L', (W, H), 0); ImageDraw.Draw(sm_).rounded_rectangle([cx, cy + 12, cx + cw, cy + ch + 12], 40, fill=210)
    sb = Image.new('RGBA', (W, H), (0, 0, 0, 255)); sb.putalpha(sm_.filter(ImageFilter.GaussianBlur(22))); im.alpha_composite(sb)
    m = Image.new('L', (cw, ch), 0); ImageDraw.Draw(m).rounded_rectangle([0, 0, cw - 1, ch - 1], 40, fill=255)
    im.paste(comp, (cx, cy), m)
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([cx, cy, cx + cw, cy + ch], 40, outline=BLA, width=6)
    d.line([cx + cw // 2, cy, cx + cw // 2, cy + ch], fill=AMA, width=7)
    for txt, xc, col, tcol in (('ANTES · A2', cx + cw // 4, OSC, BLA), ('DESPUÉS · 0M2', cx + 3 * cw // 4, AMA, OSC)):
        f = _f(34); w_ = d.textlength(txt, font=f) + 44
        d.rounded_rectangle([xc - w_ / 2, cy + ch - 90, xc + w_ / 2, cy + ch - 32], 29, fill=col)
        d.text((xc, cy + ch - 61), txt, font=f, fill=tcol, anchor='mm')
    im.convert('RGB').save(out); print(out, '· título hasta y =', y_fin)

if __name__ == '__main__':
    main(sys.argv[1] if len(sys.argv) > 1 else os.path.join(SAL, 'blanqueamiento-v2_portada-dientes.png'))
