"""Miniatura vertical de Instagram (1080×1920 + 2160×3840 + recorte 4:5) con el ANTES y el DESPUÉS de un paciente,
la imagen dividida por la mitad con la línea cian de los vídeos. Estilo de las miniaturas Novalis: frase en Archivo
Black blanco + naranja con sombra difusa, logo azul arriba a la izquierda.

Los dos rostros se igualan por los ojos (YuNet): misma distancia entre ojos y misma altura en las dos mitades.
Configuración en videos/<caso>/src/miniatura_ad.json (fuera del repositorio: fotos y nombre del paciente):
  {"antes": "mini_antes.jpg", "despues": "mini_despues.jpg", "lineas": [["EL ANTES Y DESPUÉS", "blanco", 112], …]}

Uso (desde novalis-videos/):  YUNET=/ruta/face_detection_yunet.onnx python3 scripts/casos/miniatura_antes_despues.py maria [--diagonal]
"""
import os, sys, json
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFilter, ImageFont

RAIZ = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
S = 2; W, H = 1080 * S, 1920 * S; MW = W // 2
COL = {'blanco': (255, 255, 255), 'naranja': (247, 196, 48)}
CIAN, AZUL_OSC = (168, 230, 255), (6, 50, 74)
FT = lambda s: ImageFont.truetype(os.path.join(RAIZ, 'assets/fuentes/ArchivoBlack-Regular.woff'), s)
def FJ(s, v='Medium'):
    f = ImageFont.truetype(os.path.join(RAIZ, 'assets/fuentes/Jost.ttf'), s); f.set_variation_by_name(v); return f
OJOS_DIST = 0.36 * MW                                  # distancia entre ojos (px de salida, S=2)
OJOS_Y = 1150                                          # a S=2 (≈ 575 en 1080×1920): la cara dentro del recorte 4:5
Y_BANDA0, Y_BANDA1, Y_TIT = 1830, 2140, 2420           # degradado al azul oscuro y comienzo del título (S=2)

def ojos(img):
    """Ojos con YuNet sobre una copia de 640 px (en fotos grandes el detector falla a tamaño completo)."""
    a = cv2.cvtColor(np.asarray(img), cv2.COLOR_RGB2BGR); h, w = a.shape[:2]; k = 640 / max(h, w)
    a = cv2.resize(a, (round(w * k), round(h * k)), interpolation=cv2.INTER_AREA)
    det = cv2.FaceDetectorYN_create(os.environ['YUNET'], '', (a.shape[1], a.shape[0]), 0.6); _, r = det.detect(a)
    x1, y1, x2, y2 = r[0][4:8] / k; return (x1 + x2) / 2, (y1 + y2) / 2, float(np.hypot(x2 - x1, y2 - y1))

def mitad(img):
    """La foto escalada para que la distancia entre ojos sea OJOS_DIST, con los ojos centrados en la mitad."""
    ex, ey, d = ojos(img); s = OJOS_DIST / d
    M = np.float32([[s, 0, MW / 2 - ex * s], [0, s, OJOS_Y - ey * s]])
    return Image.fromarray(cv2.warpAffine(np.asarray(img), M, (MW, H), flags=cv2.INTER_LANCZOS4,
                                          borderMode=cv2.BORDER_CONSTANT, borderValue=(255, 255, 255)))

def texto_con_sombra(im, items, fuerza=0.85):
    capa = Image.new('RGBA', (W, H), (0, 0, 0, 0)); som = Image.new('L', (W, H), 0)
    d, ds = ImageDraw.Draw(capa), ImageDraw.Draw(som)
    for xy, txt, f, col, anchor in items:
        d.text(xy, txt, font=f, fill=col, anchor=anchor); ds.text(xy, txt, font=f, fill=255, anchor=anchor)
    som = som.filter(ImageFilter.MaxFilter(9 * S - 1)).filter(ImageFilter.GaussianBlur(22 * S))
    sh = Image.new('RGBA', (W, H), (0, 0, 0, 255)); sh.putalpha(som.point(lambda x: int(x * fuerza)))
    im.alpha_composite(sh); im.alpha_composite(capa)

def main(caso):
    sal = os.path.join(RAIZ, 'videos', caso); src = os.path.join(sal, 'src')
    cfg = json.load(open(os.path.join(src, 'miniatura_ad.json')))
    from PIL import ImageOps
    A = mitad(ImageOps.exif_transpose(Image.open(os.path.join(src, cfg['antes']))).convert('RGB'))
    D = mitad(ImageOps.exif_transpose(Image.open(os.path.join(src, cfg['despues']))).convert('RGB'))
    im = Image.new('RGBA', (W, H)); im.paste(A, (0, 0)); im.paste(D, (MW, 0))
    # banda inferior: degradado al azul oscuro de la marca para el título
    y = np.arange(H)[:, None]; al = np.clip((y - Y_BANDA0) / (Y_BANDA1 - Y_BANDA0), 0, 1) ** 1.3
    banda = Image.new('RGBA', (W, H), AZUL_OSC + (255,)); banda.putalpha(Image.fromarray(np.repeat((al * 255).astype(np.uint8), W, 1)))
    im.alpha_composite(banda)
    # línea cian que divide: brillo suave + trazo fino, de arriba hasta la banda
    g = Image.new('L', (W, H), 0); ImageDraw.Draw(g).rectangle([MW - 14 * S, 0, MW + 14 * S, Y_BANDA1], fill=150)
    g = g.filter(ImageFilter.GaussianBlur(12 * S)); im.paste(Image.new('RGBA', (W, H), CIAN + (255,)), (0, 0), g)
    ImageDraw.Draw(im).rectangle([MW - 2 * S, 0, MW + 2 * S, Y_BANDA1], fill=(235, 250, 255, 255))
    # etiquetas ANTES / DESPUÉS (Jost, con tracking) sobre el arranque de la banda
    items = []; f = FJ(34 * S, 'Medium'); yl = Y_BANDA1 - 90
    for cx, t in ((MW // 2, 'A N T E S'), (MW + MW // 2, 'D E S P U É S')): items.append(((cx, yl), t, f, (255, 255, 255), 'mm'))
    texto_con_sombra(im, items, 0.6)
    dd = ImageDraw.Draw(im); dd.rectangle([MW + MW // 2 - 28 * S, yl + 30 * S, MW + MW // 2 + 28 * S, yl + 33 * S], fill=CIAN)
    # título
    items = []; yt = Y_TIT
    for txt, col, alto in cfg['lineas']:
        alto *= S; f = FT(alto); bx = dd.textbbox((0, 0), txt, font=f)
        while bx[2] - bx[0] > W - 110 * S: alto -= 2; f = FT(alto); bx = dd.textbbox((0, 0), txt, font=f)
        items.append(((W // 2, yt - bx[1] + (bx[3] - bx[1]) / 2), txt, f, COL[col], 'mm')); yt += bx[3] - bx[1] + 26 * S
    texto_con_sombra(im, items, 0.85)
    if cfg.get('sub'):
        f = FJ(40 * S, 'Medium'); texto_con_sombra(im, [((W // 2, yt + 40 * S), cfg['sub'], f, (255, 255, 255), 'mm')], 0.7); yt += 80 * S
    # logo Novalis nítido arriba a la izquierda
    lg = Image.open(os.path.join(RAIZ, 'assets/logo-azul.png')).convert('RGBA'); lw = 150 * S
    lg = lg.resize((lw, round(lw * lg.height / lg.width)), Image.LANCZOS); a = np.array(lg); a[..., :3] = (4, 98, 150); lg = Image.fromarray(a)
    sl = Image.new('RGBA', (W, H), (0, 0, 0, 0)); sl.paste(lg, (46 * S, 66 * S)); im.alpha_composite(sl)
    out = os.path.join(sal, f'antes-despues-{caso}_miniatura.png')
    im = im.convert('RGB'); im.save(out.replace('.png', '-2160.png'))
    p1 = im.resize((1080, 1920), Image.LANCZOS); p1.save(out); p1.crop((0, 285, 1080, 1635)).save(out.replace('.png', '-4x5.png'))
    print(out, '· título hasta y =', yt // S)

# ------------------------------------------------------------------ diseño en diagonal
# El ANTES arriba a la izquierda y el DESPUÉS abajo a la derecha, separados por la línea cian en diagonal:
# caras más grandes (≈ +50 %) y franja del título más estrecha (≈ 25 % de la altura).
DG_LINEA = ((1080, 250), (0, 1380))                     # de arriba a la derecha a abajo a la izquierda (px a 1080×1920)
DG_OJOS_DIST = 240                                      # distancia entre ojos (px a 1080×1920)
DG_ANTES, DG_DESPUES = (400, 470), (680, 1020)         # centro de los ojos de cada foto
DG_BANDA0, DG_BANDA1, DG_TIT = 1350, 1415, 1432         # franja del título (px a 1080×1920)

def colocar(img, centro):
    ex, ey, d = ojos(img); s = DG_OJOS_DIST * S / d; cx, cy = centro[0] * S, centro[1] * S
    M = np.float32([[s, 0, cx - ex * s], [0, s, cy - ey * s]])
    return Image.fromarray(cv2.warpAffine(np.asarray(img), M, (W, H), flags=cv2.INTER_LANCZOS4,
                                          borderMode=cv2.BORDER_CONSTANT, borderValue=(255, 255, 255)))

def diagonal(caso):
    from PIL import ImageOps
    sal = os.path.join(RAIZ, 'videos', caso); src = os.path.join(sal, 'src')
    cfg = json.load(open(os.path.join(src, 'miniatura_ad.json')))
    A = colocar(ImageOps.exif_transpose(Image.open(os.path.join(src, cfg['antes']))).convert('RGB'), DG_ANTES)
    D = colocar(ImageOps.exif_transpose(Image.open(os.path.join(src, cfg['despues']))).convert('RGB'), DG_DESPUES)
    (x1, y1), (x2, y2) = [(x * S, y * S) for x, y in DG_LINEA]
    m = Image.new('L', (W, H), 0)                          # máscara del DESPUÉS: todo lo que queda bajo la línea
    k = (y2 - y1) / (x2 - x1); ImageDraw.Draw(m).polygon([(0, y1 - k * x1), (W, y1 + k * (W - x1)), (W, H), (0, H)], fill=255)
    im = A.copy(); im.paste(D, (0, 0), m); im = im.convert('RGBA')
    # línea cian: brillo suave + trazo fino
    g = Image.new('L', (W, H), 0); ImageDraw.Draw(g).line([(0, y1 - k * x1), (W, y1 + k * (W - x1))], fill=170, width=30 * S)
    g = g.filter(ImageFilter.GaussianBlur(12 * S)); im.paste(Image.new('RGBA', (W, H), CIAN + (255,)), (0, 0), g)
    ImageDraw.Draw(im).line([(0, y1 - k * x1), (W, y1 + k * (W - x1))], fill=(235, 250, 255, 255), width=4 * S)
    # franja del título
    y = np.arange(H)[:, None]; al = np.clip((y - DG_BANDA0 * S) / ((DG_BANDA1 - DG_BANDA0) * S), 0, 1)
    banda = Image.new('RGBA', (W, H), AZUL_OSC + (255,)); banda.putalpha(Image.fromarray(np.repeat((al * 255).astype(np.uint8), W, 1)))
    im.alpha_composite(banda)
    # etiquetas: en azul Novalis sobre el fondo blanco de cada foto
    f = FJ(40 * S, 'SemiBold'); d = ImageDraw.Draw(im)
    for (cx, cy), t in ((cfg.get('dg_et_antes', (870, 390)), 'A N T E S'), (cfg.get('dg_et_despues', (195, 1275)), 'D E S P U É S')):
        d.text((cx * S, cy * S), t, font=f, fill=(4, 98, 150), anchor='mm')
        d.rectangle([cx * S - 26 * S, cy * S + 34 * S, cx * S + 26 * S, cy * S + 37 * S], fill=(5, 139, 192))
    # título (2 líneas) con sombra
    items = []; yt = DG_TIT * S; dd = ImageDraw.Draw(im)
    for txt, col, alto in cfg.get('dg_lineas', cfg['lineas']):
        alto *= S; f = FT(alto); bx = dd.textbbox((0, 0), txt, font=f)
        while bx[2] - bx[0] > W - 110 * S: alto -= 2; f = FT(alto); bx = dd.textbbox((0, 0), txt, font=f)
        items.append(((W // 2, yt - bx[1] + (bx[3] - bx[1]) / 2), txt, f, COL[col], 'mm')); yt += bx[3] - bx[1] + 22 * S
    texto_con_sombra(im, items, 0.85)
    lg = Image.open(os.path.join(RAIZ, 'assets/logo-azul.png')).convert('RGBA'); lw = 150 * S
    lg = lg.resize((lw, round(lw * lg.height / lg.width)), Image.LANCZOS); a = np.array(lg); a[..., :3] = (4, 98, 150); lg = Image.fromarray(a)
    sl = Image.new('RGBA', (W, H), (0, 0, 0, 0)); sl.paste(lg, (W - lw - 46 * S, 66 * S)); im.alpha_composite(sl)   # arriba a la derecha: no tapa el pelo
    out = os.path.join(sal, f'antes-despues-{caso}_miniatura-diagonal.png')
    im = im.convert('RGB'); im.save(out.replace('.png', '-2160.png'))
    p1 = im.resize((1080, 1920), Image.LANCZOS); p1.save(out); p1.crop((0, 285, 1080, 1635)).save(out.replace('.png', '-4x5.png'))
    print(out, '· título hasta y =', yt // S)

if __name__ == '__main__':
    diagonal(sys.argv[1]) if '--diagonal' in sys.argv else main(sys.argv[1])
