"""Portada (1080×1920) del reel de testimonio de videos/paz/.

Fotograma de la paciente con el espejo (sonriendo), título en Archivo Black sobre el jersey oscuro (sin tapar
la cara) y abajo la tarjeta ANTES | DESPUÉS con sus fotos. Todo dentro del recorte central 4:5 (filas 285–1635).
Textos y segundo del fotograma en src/portada.json (fuera del repositorio, como el resto del material del caso).
Colores intactos: el fotograma se pasa a RGB con la matriz BT.709 exacta.
"""
import os, sys, json, subprocess
from PIL import Image, ImageDraw, ImageFilter, ImageFont

RAIZ = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SAL = os.path.join(RAIZ, 'videos/paz'); SRC = os.path.join(SAL, 'src')
W, H = 1080, 1920
COL = {'blanco': (255, 255, 255), 'amarillo': (0xF7, 0xC4, 0x30)}
OSC, NEG = (20, 26, 38), (17, 17, 17)
FT = lambda s: ImageFont.truetype(os.path.join(RAIZ, 'assets/fuentes/ArchivoBlack-Regular.woff'), s)
FP = lambda s: ImageFont.truetype(os.path.join(RAIZ, 'assets/fuentes/Poppins-BoldItalic.ttf'), s)
ZOOM, Y_TIT, CAJA = 1.12, 1010, (70, 1330, W - 70, 1620)

def _cubrir(img, w, h, fy=0.5):
    s = max(w / img.width, h / img.height); r = img.resize((round(img.width * s), round(img.height * s)), Image.LANCZOS)
    y0 = round((r.height - h) * fy); return r.crop(((r.width - w) // 2, y0, (r.width - w) // 2 + w, y0 + h))

def pastilla(im, cx, y, txt, fs, fondo, color):
    d = ImageDraw.Draw(im); f = FP(fs); b = d.textbbox((0, 0), txt, font=f); w, h = b[2] - b[0], b[3] - b[1]
    d.rounded_rectangle([cx - w // 2 - 22, y, cx + w // 2 + 22, y + h + 26], 16, fill=fondo)
    d.text((cx - w // 2 - b[0], y + 13 - b[1]), txt, font=f, fill=color)

def main(out):
    cfg = json.load(open(os.path.join(SRC, 'portada.json')))
    tmp = os.path.join(SRC, 'portada_fotograma.png')
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-ss', str(cfg['segundo']), '-i', os.path.join(SRC, 'testimonio.mp4'),
                    '-frames:v', '1', '-vf', f'scale={round(W * ZOOM)}:{round(H * ZOOM)}:flags=lanczos+accurate_rnd+full_chroma_int+'
                    'full_chroma_inp:in_color_matrix=bt709:in_range=tv:out_color_matrix=bt709:out_range=pc,format=rgb24', tmp], check=True)
    fr = Image.open(tmp).convert('RGB'); x0 = (fr.width - W) // 2; y0 = round((fr.height - H) * 0.0)
    im = fr.crop((x0, y0, x0 + W, y0 + H)).convert('RGBA')
    # degradado oscuro suave abajo para que respiren el título y la tarjeta
    g = Image.linear_gradient('L').resize((W, H)).point(lambda v: int(170 * max(0, (v - 110) / 145)))
    neg = Image.new('RGBA', (W, H), (0, 0, 0, 255)); neg.putalpha(g); im.alpha_composite(neg)
    # título con sombra difusa
    capa = Image.new('RGBA', (W, H), (0, 0, 0, 0)); som = Image.new('L', (W, H), 0)
    d, ds = ImageDraw.Draw(capa), ImageDraw.Draw(som); y = Y_TIT
    for txt, col in cfg['titulo']:
        alto = 100; f = FT(alto); bx = d.textbbox((0, 0), txt, font=f)
        while bx[2] - bx[0] > W - 90: alto -= 2; f = FT(alto); bx = d.textbbox((0, 0), txt, font=f)
        x = (W - (bx[2] - bx[0])) // 2 - bx[0]
        d.text((x, y - bx[1]), txt, font=f, fill=COL[col]); ds.text((x, y - bx[1]), txt, font=f, fill=255); y += bx[3] - bx[1] + 26
    som = som.filter(ImageFilter.MaxFilter(9)).filter(ImageFilter.GaussianBlur(20))
    sh = Image.new('RGBA', (W, H), (0, 0, 0, 255)); sh.putalpha(som.point(lambda v: int(v * 0.85))); im.alpha_composite(sh); im.alpha_composite(capa)
    # tarjeta ANTES | DESPUÉS
    cx0, cy0, cx1, cy1 = CAJA; w, h = cx1 - cx0, cy1 - cy0
    comp = Image.new('RGB', (w, h))
    comp.paste(_cubrir(Image.open(os.path.join(SRC, 'antes_cara.png')).convert('RGB'), w // 2, h, 0.45), (0, 0))
    comp.paste(_cubrir(Image.open(os.path.join(SRC, 'despues_cara.png')).convert('RGB'), w - w // 2, h, 0.45), (w // 2, 0))
    m = Image.new('L', (W, H), 0); ImageDraw.Draw(m).rounded_rectangle([cx0, cy0 + 12, cx1, cy1 + 12], 34, fill=170)
    s = Image.new('RGBA', (W, H), (0, 0, 0, 255)); s.putalpha(m.filter(ImageFilter.GaussianBlur(22))); im.alpha_composite(s)
    mk = Image.new('L', (w, h), 0); ImageDraw.Draw(mk).rounded_rectangle([0, 0, w - 1, h - 1], 34, fill=255); im.paste(comp, (cx0, cy0), mk)
    d = ImageDraw.Draw(im); d.rounded_rectangle(CAJA, 34, outline=(255, 255, 255), width=5)
    d.line([W // 2, cy0, W // 2, cy1], fill=COL['amarillo'], width=6)
    pastilla(im, cx0 + w // 4, cy0 + 18, 'ANTES', 36, OSC, COL['blanco'])
    pastilla(im, cx0 + 3 * w // 4, cy0 + 18, 'DESPUÉS', 36, COL['amarillo'], NEG)
    im = im.convert('RGB'); im.save(out); im.crop((0, 285, W, 1635)).save(out.replace('.png', '-4x5.png')); os.remove(tmp)
    print(out, '· título hasta y =', y)

if __name__ == '__main__':
    main(sys.argv[1] if len(sys.argv) > 1 else os.path.join(SAL, 'testimonio-paz_portada.png'))
