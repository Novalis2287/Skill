"""Miniatura vertical de Instagram (1080×1920 + 2160×3840 + recorte 4:5) con el ANTES y el DESPUÉS de un paciente,
la imagen dividida por la mitad con la línea cian de los vídeos. Estilo de las miniaturas Novalis: frase en Archivo
Black blanco + naranja con sombra difusa, logo azul arriba a la izquierda.

Los dos rostros se igualan por los ojos (YuNet): misma distancia entre ojos y misma altura en las dos mitades.
Configuración en videos/<caso>/src/miniatura_ad.json (fuera del repositorio: fotos y nombre del paciente):
  {"antes": "mini_antes.jpg", "despues": "mini_despues.jpg", "lineas": [["EL ANTES Y DESPUÉS", "blanco", 112], …]}

Uso (desde novalis-videos/):  YUNET=/ruta/face_detection_yunet.onnx python3 scripts/casos/miniatura_antes_despues.py maria [--diagonal | --elegante] [--var gafas  → src/miniatura_ad_gafas.json]
"""
import os, sys, json
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFilter, ImageFont

VAR = sys.argv[sys.argv.index('--var') + 1] if '--var' in sys.argv else ''
CFG = f'miniatura_ad_{VAR}.json' if VAR else 'miniatura_ad.json'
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

def pie_elegante(im, lineas, y1, y2, y_logo):
    """Pie fino: línea 1 en blanco Jost Light muy espaciada, línea 2 en amarillo, logo Novalis pequeño en blanco centrado."""
    d = ImageDraw.Draw(im)
    def espaciado(y, txt, f, col, track):
        anchos = [d.textlength(c, font=f) for c in txt]; x = (W - sum(anchos) - track * (len(txt) - 1)) / 2
        for c, a in zip(txt, anchos): d.text((x, y), c, font=f, fill=col, anchor='lm'); x += a + track
    espaciado(y1 * S, lineas[0], FJ(66 * S, 'Light'), (255, 255, 255), 20 * S)
    espaciado(y2 * S, lineas[1], FJ(34 * S, 'Regular'), COL['naranja'], 12 * S)
    lg = Image.open(os.path.join(RAIZ, 'assets/logo-azul.png')).convert('RGBA'); lw = 118 * S
    lg = lg.resize((lw, round(lw * lg.height / lg.width)), Image.LANCZOS); a = np.array(lg); a[..., :3] = 255; lg = Image.fromarray(a)
    im.alpha_composite(lg, ((W - lw) // 2, y_logo * S - lg.height // 2))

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
    cfg = json.load(open(os.path.join(src, CFG)))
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

def colocar(img, centro, dist, mascara=None):
    """Foto escalada por los ojos. Con `mascara` (silueta del paciente) se recorta sobre blanco puro y el cuerpo
    se desvanece por debajo del cuello: sirve cuando el fondo de la foto no es blanco del todo."""
    ex, ey, d = ojos(img); s = dist * S / d; cx, cy = centro[0] * S, centro[1] * S
    M = np.float32([[s, 0, cx - ex * s], [0, s, cy - ey * s]])
    fo = cv2.warpAffine(np.asarray(img), M, (W, H), flags=cv2.INTER_LANCZOS4, borderMode=cv2.BORDER_CONSTANT, borderValue=(255, 255, 255))
    m = cv2.warpAffine(np.full(np.asarray(img).shape[:2], 255, np.uint8), M, (W, H), flags=cv2.INTER_LINEAR, borderValue=0)
    if mascara is None:   # el borde de la foto se funde con el blanco (sin cortes rectos donde termina la imagen)
        m = cv2.GaussianBlur(cv2.erode(m, np.ones((3, 3), np.uint8), iterations=60 * S), (0, 0), 40 * S)[..., None] / 255.0
    else:
        m = cv2.GaussianBlur(cv2.erode(m, np.ones((3, 3), np.uint8), iterations=3 * S), (0, 0), 3 * S).astype(np.float32) / 255
        h0, w0 = np.asarray(img).shape[:2]; x0, x1 = M[0, 2], M[0, 2] + w0 * s; y1 = M[1, 2] + h0 * s; F = 0.9 * dist * S
        xx = np.arange(W, dtype=np.float32)[None, :]; yy = np.arange(H, dtype=np.float32)[:, None]
        m *= (np.clip((xx - x0) / F, 0, 1) * np.clip((x1 - xx) / F, 0, 1)) * np.clip((y1 - yy) / F, 0, 1)   # lados y pie de la foto, no arriba
        m *= cv2.warpAffine(np.asarray(mascara), M, (W, H), flags=cv2.INTER_LINEAR, borderValue=0).astype(np.float32) / 255
        y = np.arange(H, dtype=np.float32)[:, None]; dd = dist * S
        m *= np.clip(1 - (y - (cy + 1.95 * dd)) / (0.95 * dd), 0, 1) ** 1.5      # el cuerpo se desvanece bajo el cuello
        m = m[..., None]
    return Image.fromarray((fo * m + 255 * (1 - m)).astype(np.uint8))

def diagonal(caso):
    from PIL import ImageOps
    sal = os.path.join(RAIZ, 'videos', caso); src = os.path.join(sal, 'src')
    cfg = json.load(open(os.path.join(src, CFG)))
    # posiciones por paciente (src/miniatura_ad.json), calculadas para que la línea pase entre las dos cabezas sin cortarlas
    dist = cfg.get('dg_ojos_dist', DG_OJOS_DIST)
    def foto(k, centro):
        f = os.path.join(src, cfg[k]); mk = f.rsplit('.', 1)[0] + '_mascara.png'
        mk = Image.open(mk).convert('L') if cfg.get('dg_recorte') and os.path.exists(mk) else None
        return colocar(ImageOps.exif_transpose(Image.open(f)).convert('RGB'), centro, dist, mk)
    A = foto('antes', cfg.get('dg_antes', DG_ANTES)); D = foto('despues', cfg.get('dg_despues', DG_DESPUES))
    (x1, y1), (x2, y2) = [(x * S, y * S) for x, y in cfg.get('dg_linea', DG_LINEA)]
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
    # pie elegante sobre el azul: letras finas, el caso en amarillo y el logo blanco pequeño centrado abajo
    pie_elegante(im, cfg.get('el_lineas', ['ANTES Y DESPUÉS', 'CASO REAL']), 1520, 1596, 1672); yt = 1705 * S
    out = os.path.join(sal, f'antes-despues-{caso}_miniatura-diagonal' + (f'-{VAR}' if VAR else '') + '.png')
    im = im.convert('RGB'); im.save(out.replace('.png', '-2160.png'))
    # recorte 3:4 (1080×1440): lo que enseña hoy la cuadrícula del perfil de Instagram
    p1 = im.resize((1080, 1920), Image.LANCZOS); p1.save(out); p1.crop((0, 280, 1080, 1720)).save(out.replace('.png', '-3x4.png'))
    print(out, '· título hasta y =', yt // S)

# ------------------------------------------------------------------ diseño elegante (fondo oscuro)
# Los dos rostros muy de cerca, lado a lado, sobre fondo casi negro (la paciente recortada con su máscara
# src/<foto>_mascara.png); debajo, letras finas en blanco con mucho espaciado, la línea del caso en amarillo
# y el logo Novalis pequeño en blanco, centrado abajo.
EL_FONDO = (7, 10, 14)
EL_OJOS_DIST = 0.42 * MW                                # rostro grande pero entero (orejas y pelo dentro)
EL_PANEL0, EL_PANEL1 = 325, 1290                        # franja de las fotos (px a 1080×1920)
EL_OJOS_Y = 717                                         # altura de los ojos (px a 1080×1920)

def mitad_oscura(img, mask):
    ex, ey, d = ojos(img); s = EL_OJOS_DIST / d; h = (EL_PANEL1 - EL_PANEL0) * S
    M = np.float32([[s, 0, MW / 2 - ex * s], [0, s, (EL_OJOS_Y - EL_PANEL0) * S - ey * s]])
    fo = cv2.warpAffine(np.asarray(img), M, (MW, h), flags=cv2.INTER_LANCZOS4, borderMode=cv2.BORDER_REPLICATE).astype(np.float32)
    m = cv2.warpAffine(np.asarray(mask), M, (MW, h), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE).astype(np.float32)[..., None] / 255
    return Image.fromarray((fo * m + np.float32(EL_FONDO) * (1 - m)).astype(np.uint8))

def elegante(caso):
    from PIL import ImageOps
    sal = os.path.join(RAIZ, 'videos', caso); src = os.path.join(sal, 'src')
    cfg = json.load(open(os.path.join(src, CFG)))
    im = Image.new('RGBA', (W, H), EL_FONDO + (255,))
    for k, x in (('antes', 0), ('despues', MW)):
        f = os.path.join(src, cfg[k]); img = ImageOps.exif_transpose(Image.open(f)).convert('RGB')
        mk = Image.open(f.rsplit('.', 1)[0] + '_mascara.png').convert('L')
        im.paste(mitad_oscura(img, mk), (x, EL_PANEL0 * S))
    ImageDraw.Draw(im).rectangle([MW - 1 * S, EL_PANEL0 * S, MW + 1 * S, EL_PANEL1 * S], fill=EL_FONDO + (255,))   # junta fina
    pie_elegante(im, cfg.get('el_lineas', ['ANTES Y DESPUÉS', 'CASO REAL']), 1395, 1482, 1565)
    out = os.path.join(sal, f'antes-despues-{caso}_miniatura-elegante.png')
    im = im.convert('RGB'); im.save(out.replace('.png', '-2160.png'))
    p1 = im.resize((1080, 1920), Image.LANCZOS); p1.save(out); p1.crop((0, 285, 1080, 1635)).save(out.replace('.png', '-4x5.png'))
    print(out)

if __name__ == '__main__':
    if '--diagonal' in sys.argv: diagonal(sys.argv[1])
    elif '--elegante' in sys.argv: elegante(sys.argv[1])
    else: main(sys.argv[1])
