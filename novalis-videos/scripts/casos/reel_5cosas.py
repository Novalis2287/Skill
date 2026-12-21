"""Reel «5 cosas que haces mal al lavarte los dientes» — Clínica Novalis.

1080×1920, 30 fps, SDR BT.709, sin audio (la voz se añade después). Colores del vídeo intactos: los fotogramas
se pasan a RGB con la matriz BT.709 exacta y se vuelven a codificar con la misma matriz y etiquetas.

Material (fuera del repositorio, en videos/consejos/src/):
  toma.mov     toma continua: mira a cámara (gancho, 0–3 s) y se pone a escribir (3 s–fin, a cámara lenta)
Se escala a 1097×1920 y se recortan al centro a 1080×1920. La chapa azul con el nombre se borra
fotograma a fotograma (se detecta por el azul y se rellena con inpaint).

Estructura (25 s):
  0–3      gancho: vídeo A; pastillas «5 COSAS QUE HACES MAL» / «AL LAVARTE LOS DIENTES» hasta la cartela
  3–19     resto de la toma a cámara lenta (≈×0,36: 3–8,8 s → 16 s) con interpolación de movimiento; panel de cristal que
           crece con cada consejo (tiempos en CONSEJOS, también en tiempos_consejos.json para la voz)
  19–22,5  último fotograma de B congelado + pastilla azul «Guárdalo para no olvidarlo»
  22,5–25  cartela Novalis

Uso (desde novalis-videos/):
  python3 scripts/casos/reel_5cosas.py --preparar    # fotogramas de A y B (chapa borrada) y cámara lenta de B
  python3 scripts/casos/reel_5cosas.py --ver 0 4 19.5 23.5
  python3 scripts/casos/reel_5cosas.py               # render + mp4
"""
import os, sys, json, subprocess
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFilter, ImageFont

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import explicativo_blanqueamiento_v2 as b

RAIZ = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SAL = os.path.join(RAIZ, 'videos/consejos'); SRC = os.path.join(SAL, 'src')
NOMBRE = '5-cosas-lavarte-dientes'
W, H, FPS = 1080, 1920, 30
FU = os.path.join(RAIZ, 'assets/fuentes/')
F = lambda n, s: ImageFont.truetype(FU + n, s)
PBI, PME = 'Poppins-BoldItalic.ttf', 'Poppins-Medium.ttf'
NEGRO, BLANCO, AMARILLO, AZUL, GRIS = (17, 17, 17), (255, 255, 255), (0xF7, 0xC4, 0x30), (0x0A, 0x7F, 0xD9), (200, 208, 220)

T_B, T_CONG, T_CART, END = 3.0, 19.0, 22.5, 25.0
A_FR, B_FR, B_LENTO = os.path.join(SRC, 'frA'), os.path.join(SRC, 'frB'), os.path.join(SRC, 'frB16')
CONSEJOS = [(3.6, '1', 'Cepillar con fuerza', 'Cepillo suave: apretar daña esmalte y encía.'),
            (6.6, '2', 'Cepillarte justo tras el zumo', 'Espera 30–60 min tras zumos o refrescos.'),
            (9.6, '3', 'Usar solo el cepillo', 'Entre los dientes: hilo o cepillo interdental.'),
            (12.6, '4', 'Ignorar si sangran las encías', 'No es normal: suele ser inflamación.'),
            (15.6, '5', 'No mirar el flúor de la pasta', 'Adultos: 1.450 ppm. Míralo en el tubo.')]
PX, PY, PW = 50, 975, 980          # panel
FILA, PAD_ARR, PAD_ABA = 122, 26, 14
ENTRA, SUBE = 0.4, 20
Y_PASTILLAS = 95

def ease(x): x = min(1, max(0, x)); return 1 - (1 - x) ** 3

# ------------------------------------------------------------------ preparación
def _extraer(origen, destino, hasta, desde=0.0):
    os.makedirs(destino, exist_ok=True)
    for f_ in os.listdir(destino): os.remove(os.path.join(destino, f_))
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-ss', f'{desde:.3f}', '-i', origen, '-t', f'{hasta - desde:.3f}', '-vf',
                    f'fps={FPS},scale=1097:1920:flags=lanczos+accurate_rnd+full_chroma_int+full_chroma_inp:'
                    f'in_color_matrix=bt709:in_range=tv:out_color_matrix=bt709:out_range=pc,crop={W}:{H},format=rgb24',
                    os.path.join(destino, '%04d.png')], check=True)
    for n in sorted(os.listdir(destino)):           # chapa azul fuera
        p = os.path.join(destino, n); a = np.array(Image.open(p).convert('RGB')); ai = a.astype(int)
        m = ((ai[..., 2] - ai[..., 0] > 45) & (ai[..., 2] > 70)).astype(np.uint8)
        m[:int(H * .35)] = 0; m[int(H * .75):] = 0; m[:, int(W * .55):] = 0
        ys, xs = np.where(m)
        if len(ys) < 200: continue
        m[:] = 0; m[ys.min() - 12: ys.max() + 13, xs.min() - 12: xs.max() + 13] = 255
        Image.fromarray(cv2.inpaint(a, m, 9, cv2.INPAINT_TELEA)).save(p, compress_level=1)
    return len(os.listdir(destino))

def preparar():
    # una sola toma continua (src/toma.mov): mira a cámara y se pone a escribir; sin cortes, sin saltos de color.
    # (Antes: A.mov 0–3 s + doctor2.mov 0–8 s; B era más cálido y se notaba el cambio de color en el corte.)
    toma = os.path.join(SRC, 'toma.mov')
    dur = float(subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', toma],
                               capture_output=True, text=True).stdout)
    print('A:', _extraer(toma, A_FR, T_B))
    nb = _extraer(toma, B_FR, dur - 0.05, T_B); vel = nb / FPS / (T_CONG - T_B)
    print('B:', nb, f'velocidad {vel:.3f}')
    os.makedirs(B_LENTO, exist_ok=True)
    for f_ in os.listdir(B_LENTO): os.remove(os.path.join(B_LENTO, f_))
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-framerate', str(FPS), '-i', os.path.join(B_FR, '%04d.png'),
                    '-vf', f'setpts=PTS/{vel:.4f},minterpolate=fps={FPS}:mi_mode=mci:mc_mode=aobmc:me_mode=bidir:vsbmc=1',
                    '-start_number', '1', os.path.join(B_LENTO, '%04d.png')], check=True)
    print('B lento:', len(os.listdir(B_LENTO)))
    json.dump({'consejos': [{'n': int(n), 't': t, 'titulo': ti, 'frase': fr} for t, n, ti, fr in CONSEJOS],
               'guardalo': T_CONG, 'cartela': T_CART, 'fin': END},
              open(os.path.join(SAL, 'tiempos_consejos.json'), 'w'), ensure_ascii=False, indent=1)

# ------------------------------------------------------------------ gráficos
def _sombra(im, caja, r, fuerza=150, blur=16, dy=8):
    m = Image.new('L', (W, H), 0); ImageDraw.Draw(m).rounded_rectangle([caja[0], caja[1] + dy, caja[2], caja[3] + dy], r, fill=fuerza)
    s = Image.new('RGBA', (W, H), (0, 0, 0, 255)); s.putalpha(m.filter(ImageFilter.GaussianBlur(blur))); im.alpha_composite(s)

def pastilla(im, y, txt, fs, fondo, color, alfa=1.0, padx=28, pady=16, r=18):
    capa = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    f = F(PBI, fs); d = ImageDraw.Draw(capa); x0, y0, x1, y1 = d.textbbox((0, 0), txt, font=f)
    w, h = x1 - x0, y1 - y0; X = (W - w) // 2; caja = [X - padx, y, X + w + padx, y + h + 2 * pady]
    _sombra(capa, caja, r, 120, 14, 6)
    d = ImageDraw.Draw(capa); d.rounded_rectangle(caja, r, fill=fondo); d.text((X - x0, y + pady - y0), txt, font=f, fill=color)
    if alfa < 1: capa.putalpha(capa.getchannel('A').point(lambda v: int(v * alfa)))
    im.alpha_composite(capa); return caja[3]

def gancho(im):
    y = pastilla(im, Y_PASTILLAS, '5 COSAS QUE HACES MAL', 58, BLANCO, NEGRO)
    pastilla(im, y + 12, 'AL LAVARTE LOS DIENTES', 58, AMARILLO, NEGRO)

def panel(im, t):
    us = [ease((t - tc) / ENTRA) for tc, *_ in CONSEJOS]
    filas = sum(us)
    if filas <= 0: return
    ph = round(PAD_ARR + FILA * filas + PAD_ABA)
    caja = (PX, PY, PX + PW, PY + ph); a0 = min(1, us[0] * 1.5)
    capa = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    _sombra(capa, caja, 34, 150, 22, 12)
    fon = im.crop(caja).convert('RGB').filter(ImageFilter.GaussianBlur(22))            # cristal: lo de detrás, difuminado
    fon = Image.blend(fon, Image.new('RGB', fon.size, (20, 26, 38)), 0.73).convert('RGBA')
    m = Image.new('L', fon.size, 0); ImageDraw.Draw(m).rounded_rectangle([0, 0, fon.width - 1, fon.height - 1], 34, fill=255)
    fon.putalpha(m); capa.alpha_composite(fon, (PX, PY))
    ImageDraw.Draw(capa).rounded_rectangle(caja, 34, outline=(255, 255, 255, round(255 * 0.35)), width=3)
    if a0 < 1: capa.putalpha(capa.getchannel('A').point(lambda v: int(v * a0)))
    im.alpha_composite(capa)
    y = PY + PAD_ARR
    for (tc, n, ti, fr), u in zip(CONSEJOS, us):
        if u > 0:
            c = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(c); dy = round(SUBE * (1 - u))
            d.text((PX + 36, y - 6 + dy), n, font=F(PBI, 78), fill=AMARILLO)
            d.text((PX + 118, y + 4 + dy), ti, font=F(PBI, 44), fill=BLANCO)
            d.text((PX + 120, y + 62 + dy), fr, font=F(PME, 33), fill=GRIS)
            c.putalpha(c.getchannel('A').point(lambda v: int(v * u)))
            # recorte al panel mientras crece (nada se sale del cristal)
            mk = Image.new('L', (W, H), 0); ImageDraw.Draw(mk).rounded_rectangle(caja, 34, fill=255)
            c.putalpha(Image.fromarray(np.minimum(np.array(c.getchannel('A')), np.array(mk))))
            im.alpha_composite(c)
        y += FILA

def comprobar_textos():
    d = ImageDraw.Draw(Image.new('L', (1, 1)))
    for _, n, ti, fr in CONSEJOS:
        for txt, x, f in ((ti, PX + 118, F(PBI, 44)), (fr, PX + 120, F(PME, 33))):
            ancho = x + d.textlength(txt, font=f)
            assert ancho <= PX + PW - 30, f'«{txt}» se sale del panel ({ancho:.0f} > {PX + PW - 30})'
    print('textos dentro del panel: ok')

def cartela(t):
    lt = t - T_CART; im = b.BG.copy() if hasattr(b, 'BG') else Image.new('RGB', (W, H), (70, 100, 142))
    d = ImageDraw.Draw(im, 'RGBA'); A = b.A; ph_ = b.ph
    la = ph_(lt, 0.0, 0.5)
    lg = b.LOGO.copy(); lg.putalpha(lg.getchannel('A').point(lambda v: int(v * la)))
    im.paste(lg, ((W - lg.width) // 2, 520 + int(14 * (1 - la))), lg)
    a2 = ph_(lt, 0.2, 0.6)
    d.text((W // 2, 820), '¿Te gustaría tener', font=b.fCap, fill=BLANCO + (A(a2),), anchor='ma')
    d.text((W // 2, 880), 'la sonrisa de tus sueños?', font=b.fCap, fill=BLANCO + (A(a2),), anchor='ma')
    a3 = ph_(lt, 0.5, 0.9)
    d.text((W // 2, 1060), '681 366 800', font=F('Anton-Regular.woff', 130), fill=b.AMB + (A(a3),), anchor='mm')
    return im

# ------------------------------------------------------------------ montaje
_NL = None
def frame(t):
    global _NL
    if t >= T_CART:
        im = cartela(t)
        if t < T_CART + 0.2:                       # fundido corto desde el último plano
            prev = frame(T_CART - 1 / FPS); im = Image.blend(prev, im, b.ph(t, T_CART, T_CART + 0.2))
        return im
    if t < T_B:
        n = min(int(round(t * FPS)) + 1, len(os.listdir(A_FR))); im = Image.open(os.path.join(A_FR, '%04d.png' % n))
    else:
        if _NL is None: _NL = len(os.listdir(B_LENTO))
        n = min(int(round((t - T_B) * FPS)) + 1, _NL)          # a partir de 19 s se queda en el último (congelado)
        im = Image.open(os.path.join(B_LENTO, '%04d.png' % n))
    im = im.convert('RGBA')
    gancho(im)
    panel(im, t)
    if t >= T_CONG:
        pastilla(im, PY - 24 - 86, 'Guárdalo para no olvidarlo', 44, AZUL, BLANCO, alfa=b.ph(t, T_CONG, T_CONG + 0.4))
    return im.convert('RGB')

def main():
    args = sys.argv[1:]
    if args and args[0] == '--preparar': preparar(); return
    comprobar_textos()
    if args and args[0] == '--ver':
        pv = os.path.join(SAL, 'prev'); os.makedirs(pv, exist_ok=True)
        for x in args[1:]: frame(float(x)).save(os.path.join(pv, f'5c_{float(x):05.2f}.png'))
        return
    if args and args[0] == '--rango':
        for i in range(int(args[1]), int(args[2])): frame(i / FPS).save(os.path.join(SAL, 'fr', f'f{i:05d}.png'), compress_level=1)
        return
    fr = os.path.join(SAL, 'fr'); os.makedirs(fr, exist_ok=True)
    for f_ in os.listdir(fr): os.remove(os.path.join(fr, f_))
    N = round(END * FPS); k = 4; paso = (N + k - 1) // k
    ps = [subprocess.Popen([sys.executable, __file__, '--rango', str(i * paso), str(min(N, (i + 1) * paso))]) for i in range(k)]
    for p in ps: p.wait()
    out = os.path.join(SAL, NOMBRE + '.mp4')
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-framerate', str(FPS), '-i', os.path.join(fr, 'f%05d.png'),
                    '-vf', 'scale=in_range=pc:out_color_matrix=bt709:out_range=tv:flags=accurate_rnd+full_chroma_int,format=yuv420p',
                    '-c:v', 'libx264', '-preset', 'slow', '-crf', '16', '-profile:v', 'high', '-level', '4.1',
                    '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-color_range', 'tv',
                    '-an', out + '.tmp.mp4'], check=True)
    # BT.709 solo dentro del vídeo (VUI), sin caja «colr» en el contenedor, igual que los originales de HeyGen/CapCut:
    # con esa caja el iPhone y QuickTime aplican su gestión de color y el reel se ve distinto al original.
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', out + '.tmp.mp4', '-c', 'copy', '-color_primaries', 'unknown',
                    '-color_trc', 'unknown', '-colorspace', 'unknown', '-movflags', '+faststart', out], check=True)
    os.remove(out + '.tmp.mp4')
    print('listo', out)

if __name__ == '__main__':
    main()
