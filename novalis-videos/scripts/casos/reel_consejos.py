"""Reel «5 consejos que doy a mis pacientes» (1080×1920, 30 fps, SDR BT.709, sin audio: la música se pone en Instagram).

Fondo: clip de HeyGen del Dr. Martín con bata escribiendo en un portapapeles (videos/consejos/src/doctor2.mov, 10 s,
fuera del repositorio). La chapa azul con su nombre se borra fotograma a fotograma (se detecta por el azul y se
rellena con inpaint) y además queda debajo del panel de cristal.
Título desde el primer fotograma; el clip va ralentizado a ~12 s; los consejos entran uno a uno cada 1,4 s (el 1 ya está en el primer fotograma) y se quedan para leerlos.
Sin cartela final para que el reel enlace en bucle.

Uso (desde novalis-videos/):
  python3 scripts/casos/reel_consejos.py --preparar    # fotogramas del clip con la chapa borrada
  python3 scripts/casos/reel_consejos.py --ver 0 1 3   # fotogramas de prueba en videos/consejos/prev/
  python3 scripts/casos/reel_consejos.py               # render + mp4
"""
import os, sys, subprocess
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFilter, ImageFont

RAIZ = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SAL = os.path.join(RAIZ, 'videos/consejos'); SRC = os.path.join(SAL, 'src'); FR_SRC = os.path.join(SRC, 'fr')
NOMBRE = 'consejos-pacientes'
W, H, FPS = 1080, 1920, 30
FU = os.path.join(RAIZ, 'assets/fuentes/')
F = lambda n, s: ImageFont.truetype(FU + n, s)
PB, PM, AN = 'Poppins-ExtraBoldItalic.woff', 'MPLUSRounded1c-Medium.woff', 'Anton-Regular.woff'
AMA, OSC, BLA, SUBC = (247, 199, 30), (20, 24, 34), (255, 255, 255), (205, 220, 240)

TITULO = [('5 CONSEJOS QUE DOY', 64, BLA), ('A MIS PACIENTES', 58, AMA)]
Y_TITULO = 110
CONSEJOS = [('1', 'Cepillo suave, no fuerte', 'Apretar más desgasta esmalte y encía.'),
            ('2', 'Zumo o refresco', 'Espera 30–60 min antes de cepillarte.'),
            ('3', 'El cepillo no llega a todo', 'Entre los dientes: hilo o interdental.'),
            ('4', '¿Te sangran las encías?', 'No es normal: suele ser inflamación.'),
            ('5', 'Pasta con 1.450 ppm de flúor', 'En adultos. Míralo en el tubo.')]
PANEL = (50, 900, W - 100, 830)        # x, y, ancho, alto: tapa la zona de la chapa (y 1010–1220)
T0, PASO, DUR_E = -0.45, 1.40, 0.45    # entrada de cada consejo

def ease(x): x = min(1, max(0, x)); return 1 - (1 - x) ** 3

def preparar():
    """Fotogramas a 1080×1920 (escala a 1920 de alto y recorte central), matriz BT.709 exacta, chapa borrada."""
    os.makedirs(FR_SRC, exist_ok=True)
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', os.path.join(SRC, 'doctor2.mov'), '-vf',
                    f'fps={FPS},scale=-2:{H}:flags=lanczos+accurate_rnd+full_chroma_int+full_chroma_inp:'
                    f'in_color_matrix=bt709:in_range=tv:out_color_matrix=bt709:out_range=pc,crop={W}:{H},format=rgb24',
                    os.path.join(FR_SRC, '%04d.png')], check=True)
    for n in sorted(os.listdir(FR_SRC)):
        p = os.path.join(FR_SRC, n); a = np.array(Image.open(p).convert('RGB')); ai = a.astype(int)
        if a.mean() < 20: os.remove(p); continue          # cartela negra de CapCut al final del clip: fuera
        m = ((ai[..., 2] - ai[..., 0] > 45) & (ai[..., 2] > 70)).astype(np.uint8)
        m[:int(H * .35)] = 0; m[int(H * .75):] = 0; m[:, int(W * .55):] = 0
        ys, xs = np.where(m)
        if len(ys) < 200: continue
        m[:] = 0; m[ys.min() - 12: ys.max() + 13, xs.min() - 12: xs.max() + 13] = 255
        Image.fromarray(cv2.inpaint(a, m, 9, cv2.INPAINT_TELEA)).save(p, compress_level=1)
    # ralentizado a ~12 s (velocidad 0,675) con interpolación de movimiento para que no dé saltos
    os.makedirs(FR_LENTO, exist_ok=True)
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-framerate', str(FPS), '-i', os.path.join(FR_SRC, '%04d.png'),
                    '-vf', f'setpts=PTS/{VELOCIDAD},minterpolate=fps={FPS}:mi_mode=mci:mc_mode=aobmc:me_mode=bidir:vsbmc=1',
                    '-start_number', '1', os.path.join(FR_LENTO, '%04d.png')], check=True)
    print(len(os.listdir(FR_LENTO)), 'fotogramas')

VELOCIDAD = 0.675
FR_LENTO = os.path.join(SRC, 'fr12')
N_SRC = len(os.listdir(FR_LENTO)) if os.path.isdir(FR_LENTO) else 0

def _bloque(im, y, txt, fs, bg, fg, pad=26):
    d = ImageDraw.Draw(im); f = F(PB, fs); x0, y0, x1, y1 = d.textbbox((0, 0), txt, font=f); w, h = x1 - x0, y1 - y0
    X = (W - w) // 2; caja = [X - pad, y, X + w + pad, y + h + 2 * pad - 10]
    sh = Image.new('L', (W, H), 0); ImageDraw.Draw(sh).rounded_rectangle([caja[0], caja[1] + 8, caja[2], caja[3] + 8], 18, fill=140)
    s = Image.new('RGBA', (W, H), (0, 0, 0, 255)); s.putalpha(sh.filter(ImageFilter.GaussianBlur(14))); im.alpha_composite(s)
    d = ImageDraw.Draw(im); d.rounded_rectangle(caja, 18, fill=bg); d.text((X - x0, y + pad - 5 - y0), txt, font=f, fill=fg)
    return caja[3]

def frame(t):
    n = min(N_SRC, int(t * FPS) + 1)
    im = Image.open(os.path.join(FR_LENTO, '%04d.png' % n)).convert('RGBA')
    y = Y_TITULO
    for i, (txt, fs, col) in enumerate(TITULO):
        y = _bloque(im, y + (10 if i else 0), txt, fs, (255, 255, 255) if i == 0 else AMA, OSC)
    # panel de cristal (desenfoque del propio fotograma + tinte oscuro + brillo arriba + borde fino)
    px, py, pw, ph = PANEL
    sh = Image.new('L', (W, H), 0); ImageDraw.Draw(sh).rounded_rectangle([px, py + 14, px + pw, py + ph + 14], 44, fill=160)
    s = Image.new('RGBA', (W, H), (0, 0, 0, 255)); s.putalpha(sh.filter(ImageFilter.GaussianBlur(24))); im.alpha_composite(s)
    fon = im.crop((px, py, px + pw, py + ph)).convert('RGB').filter(ImageFilter.GaussianBlur(24))
    fon = Image.blend(fon, Image.new('RGB', fon.size, (14, 22, 38)), 0.58)
    m = Image.new('L', (pw, ph), 0); ImageDraw.Draw(m).rounded_rectangle([0, 0, pw - 1, ph - 1], 44, fill=255); im.paste(fon, (px, py), m)
    hl = Image.linear_gradient('L').resize((pw, ph)).point(lambda v: int(55 * max(0, 1 - v / 90)))
    cap = Image.new('RGBA', (pw, ph), (255, 255, 255, 0)); cap.putalpha(Image.composite(hl, Image.new('L', (pw, ph), 0), m))
    im.alpha_composite(cap, (px, py))
    ImageDraw.Draw(im).rounded_rectangle([px, py, px + pw, py + ph], 44, outline=(255, 255, 255, 110), width=3)
    # consejos: entran uno a uno (suben 30 px y aparecen)
    yb = py + 42
    for k, (num, tit, exp) in enumerate(CONSEJOS):
        u = ease((t - T0 - k * PASO) / DUR_E)
        if u > 0:
            capa = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(capa); dy = round(30 * (1 - u))
            d.text((px + 50, yb - 8 + dy), num, font=F(AN, 108), fill=AMA)
            d.text((px + 140, yb + dy), tit, font=F(PB, 46), fill=BLA)
            d.text((px + 142, yb + 66 + dy), exp, font=F(PM, 36), fill=SUBC)
            if u < 1: capa.putalpha(capa.getchannel('A').point(lambda v: int(v * u)))
            im.alpha_composite(capa)
        yb += 154
    return im.convert('RGB')

def main():
    args = sys.argv[1:]
    if args and args[0] == '--preparar': preparar(); return
    if args and args[0] == '--ver':
        pv = os.path.join(SAL, 'prev'); os.makedirs(pv, exist_ok=True)
        for x in args[1:]: frame(float(x)).save(os.path.join(pv, f't{float(x):05.2f}.png'))
        return
    fr = os.path.join(SAL, 'fr'); os.makedirs(fr, exist_ok=True)
    for f_ in os.listdir(fr): os.remove(os.path.join(fr, f_))
    for i in range(N_SRC): frame(i / FPS).save(os.path.join(fr, f'f{i:05d}.png'), compress_level=1)
    out = os.path.join(SAL, NOMBRE + '.mp4')
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-framerate', str(FPS), '-i', os.path.join(fr, 'f%05d.png'),
                    '-vf', 'scale=in_range=pc:out_color_matrix=bt709:out_range=tv:flags=accurate_rnd+full_chroma_int,format=yuv420p',
                    '-c:v', 'libx264', '-preset', 'slow', '-crf', '16', '-profile:v', 'high', '-level', '4.1',
                    '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-color_range', 'tv',
                    '-an', '-movflags', '+faststart', out], check=True)
    print('listo', out)

if __name__ == '__main__':
    main()
