"""Reel testimonio de paciente (videos/paz) — Clínica Novalis.

1080×1920, 30 fps, SDR BT.709. Colores del vídeo intactos (matriz BT.709 exacta al pasar a RGB y al volver;
sin caja «colr», igual que los originales). Material fuera del repositorio, en videos/paz/src/:
  testimonio.mp4   entrevista (720×1280, 141 s)
  antes.mov        fotos del antes (cara, sonrisa, intraoral; cartela de CapCut al final: no se usa)
  despues.mov      fotos del después (mismas vistas)
  palabras.json    transcripción palabra a palabra (faster-whisper)

Corte (en src/corte.json): gancho con el espejo · el doctor propone ver el antes · reacción con la tablet y
ANTES en ventana · cómo estaba · caso complejo · agradecimiento al doctor · trato y recomendación · cierre con
el espejo y ANTES | DESPUÉS · cartela.
Cortes en las pausas (márgenes sobre los tiempos de palabra), zoom alterno 1,00 / 1,07 para disimular los
saltos, fundidos de audio de 30 ms.

Uso (desde novalis-videos/):
  python3 scripts/casos/reel_paz.py --preparar     # tramos del vídeo, fotos y audio montado
  python3 scripts/casos/reel_paz.py --ver 1 6 20   # fotogramas de prueba (tiempo del montaje)
  python3 scripts/casos/reel_paz.py                # render + mp4 + srt
"""
import os, sys, json, subprocess
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageOps, ImageEnhance, ImageChops

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import explicativo_blanqueamiento_v2 as b

RAIZ = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SAL = os.path.join(RAIZ, 'videos/paz'); SRC = os.path.join(SAL, 'src'); SEG_DIR = os.path.join(SRC, 'seg')
NOMBRE = 'testimonio-paz'
W, H, FPS = 1080, 1920, 30
FU = os.path.join(RAIZ, 'assets/fuentes/')
F = lambda n, s: ImageFont.truetype(FU + n, s)
PBI = 'Poppins-BoldItalic.ttf'
NEGRO, BLANCO, AMARILLO, OSCURO = (17, 17, 17), (255, 255, 255), (0xF7, 0xC4, 0x30), (20, 26, 38)
AZUL, AZUL_OSC, AZUL_CLARO = (23, 134, 215), (6, 69, 107), (166, 219, 244)      # azules Novalis (logo, paleta)
def F_SUB(s):
    f = ImageFont.truetype(FU + 'OpenSans.ttf', s); f.set_variation_by_name('SemiBold'); return f
RGB = ('scale=flags=lanczos+accurate_rnd+full_chroma_int+full_chroma_inp:in_color_matrix=bt709:in_range=tv:'
       'out_color_matrix=bt709:out_range=pc,format=rgb24')

# corte y subtítulos del testimonio: fuera del repositorio (src/corte.json), porque son palabras de una paciente.
#   {"tramos": [[inicio, fin], …] (1.ª y última palabra, tiempos del original),
#    "subs": [[inicio, fin, texto] o [inicio, fin, texto, "D"] si habla el doctor (amarillo), …]}
_CJ = os.path.join(SRC, 'corte.json')
_C = json.load(open(_CJ)) if os.path.exists(_CJ) else {'tramos': [], 'subs': []}
TRAMOS = [tuple(x) for x in _C['tramos']]
SUBS = [tuple(x) for x in _C['subs']]
CART_DUR = 5.6     # final de marca «Esencia» (final_novalis_esencia.py)
ZOOM = (1.0, 1.035)      # zoom alterno suave en los cortes (más zoom = más pérdida de nitidez: el original es 720p)

def _palabras(): return json.load(open(os.path.join(SRC, 'palabras.json')))

def cortes():
    """[(in, out)] en el original: un poco antes de la 1.ª palabra y un poco después de la última, sin pisar
    la palabra de al lado (corte en la pausa)."""
    ws = _palabras(); res = []
    for a, e in TRAMOS:
        prev = max([w[2] for w in ws if w[2] <= a + 0.01] + [0])
        nxt = min([w[1] for w in ws if w[1] >= e - 0.01] + [1e9])
        res.append((max(a - 0.15, (prev + a) / 2), min(e + 0.25, (e + nxt) / 2)))
    return res

CORTES = cortes() if os.path.exists(os.path.join(SRC, 'palabras.json')) else []
INI = np.cumsum([0] + [o - i for i, o in CORTES]).tolist()        # inicio de cada tramo en el montaje
T_CART = INI[-1] if INI else 0
END = T_CART + CART_DUR

def o2t(k, x):  # tiempo del original (en el tramo k) -> tiempo del montaje
    return INI[k] + x - CORTES[k][0]

def tramo_de(t):
    for k in range(len(CORTES)):
        if INI[k] <= t < INI[k + 1]: return k
    return None

# ------------------------------------------------------------------ preparación
def preparar():
    for k, (i, o) in enumerate(CORTES):
        d = os.path.join(SEG_DIR, '%02d' % k); os.makedirs(d, exist_ok=True)
        for f_ in os.listdir(d): os.remove(os.path.join(d, f_))
        subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-ss', f'{i:.3f}', '-i', os.path.join(SRC, 'testimonio.mp4'),
                        '-t', f'{o - i:.3f}', '-vf', f'fps={FPS},{RGB}', os.path.join(d, '%04d.png')], check=True)
    for nom, src, t in (('antes_cara', 'antes.mov', 1.2), ('antes_sonrisa', 'antes.mov', 3.6),
                        ('despues_cara', 'despues.mov', 1.2), ('despues_sonrisa', 'despues.mov', 3.6)):
        subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-ss', str(t), '-i', os.path.join(SRC, src), '-frames:v', '1',
                        '-vf', RGB, os.path.join(SRC, nom + '.png')], check=True)
    # audio: tramos con fundidos de 30 ms, normalizado, y silencio en la cartela
    fl = []; n = len(CORTES)
    for k, (i, o) in enumerate(CORTES):
        fl.append(f'[0:a]atrim={i:.3f}:{o:.3f},asetpts=PTS-STARTPTS,afade=t=in:d=0.03,afade=t=out:st={o - i - 0.03:.3f}:d=0.03[s{k}]')
    fl.append(''.join(f'[s{k}]' for k in range(n)) + f'concat=n={n}:v=0:a=1,loudnorm=I=-14:TP=-1.5:LRA=11,aresample=48000,apad[o]')
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', os.path.join(SRC, 'testimonio.mp4'), '-filter_complex', ';'.join(fl),
                    '-map', '[o]', '-t', f'{END:.3f}', '-ac', '2', '-ar', '48000', os.path.join(SAL, 'audio.wav')], check=True)
    srt(os.path.join(SRC, NOMBRE + '.srt'))
    print('tramos:', [(round(i, 2), round(o, 2)) for i, o in CORTES]); print('montaje', round(T_CART, 2), '+ cartela =', round(END, 2), 's')

def srt(path):
    def ts(x): h, r = divmod(x, 3600); m, s = divmod(r, 60); return f'{int(h):02d}:{int(m):02d}:{int(s):02d},{int(round((s % 1) * 1000)):03d}'
    out = []
    for n, (a, e, txt, *_) in enumerate(sorted(_subs_montaje(), key=lambda x: x[0]), 1): out += [str(n), f'{ts(a)} --> {ts(e)}', txt, '']
    open(path, 'w').write('\n'.join(out))

def _subs_montaje():
    res = []
    for s in SUBS:
        a, e = s[0], s[1]
        for k, (i, o) in enumerate(CORTES):
            if i - 0.01 <= a and e <= o + 0.01: res.append((o2t(k, a), o2t(k, e) + 0.15, s[2], s[3] if len(s) > 3 else 'P')); break
    for j in range(len(res) - 1):                       # que no se solapen
        if res[j][1] > res[j + 1][0]: res[j] = (res[j][0], res[j + 1][0], res[j][2], res[j][3])
    return res

# ------------------------------------------------------------------ gráficos
def _sombra(capa, caja, r, fuerza=150, blur=16, dy=8):
    m = Image.new('L', (W, H), 0); ImageDraw.Draw(m).rounded_rectangle([caja[0], caja[1] + dy, caja[2], caja[3] + dy], r, fill=fuerza)
    s = Image.new('RGBA', (W, H), (0, 0, 0, 255)); s.putalpha(m.filter(ImageFilter.GaussianBlur(blur))); capa.alpha_composite(s)

def _alfa(capa, a):
    if a < 1: capa.putalpha(capa.getchannel('A').point(lambda v: int(v * a)))
    return capa

def pastilla(im, cx, y, txt, fs, fondo, color, alfa=1.0, padx=28, pady=16, r=18):
    capa = Image.new('RGBA', (W, H), (0, 0, 0, 0)); f = F(PBI, fs); d = ImageDraw.Draw(capa)
    x0, y0, x1, y1 = d.textbbox((0, 0), txt, font=f); w, h = x1 - x0, y1 - y0
    caja = [cx - w // 2 - padx, y, cx + w // 2 + padx, y + h + 2 * pady]
    _sombra(capa, caja, r, 120, 14, 6); d = ImageDraw.Draw(capa)
    d.rounded_rectangle(caja, r, fill=fondo); d.text((cx - w // 2 - x0, y + pady - y0), txt, font=f, fill=color)
    im.alpha_composite(_alfa(capa, alfa)); return caja[3]

def _cubrir(img, w, h):
    s = max(w / img.width, h / img.height); r = img.resize((round(img.width * s), round(img.height * s)), Image.LANCZOS)
    return r.crop(((r.width - w) // 2, (r.height - h) // 2, (r.width - w) // 2 + w, (r.height - h) // 2 + h))

def tarjeta(im, contenido, caja, alfa, r=34):
    x0, y0, x1, y1 = caja; w, h = x1 - x0, y1 - y0; esc = 0.94 + 0.06 * alfa
    capa = Image.new('RGBA', (W, H), (0, 0, 0, 0)); _sombra(capa, caja, r, 170, 24, 14)
    m = Image.new('L', (w, h), 0); ImageDraw.Draw(m).rounded_rectangle([0, 0, w - 1, h - 1], r, fill=255)
    capa.paste(contenido, (x0, y0), m)
    ImageDraw.Draw(capa).rounded_rectangle(caja, r, outline=(255, 255, 255, 230), width=5)
    if esc < 1:
        cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
        capa = capa.transform((W, H), Image.AFFINE, (1 / esc, 0, cx - cx / esc, 0, 1 / esc, cy - cy / esc), Image.BICUBIC)
    im.alpha_composite(_alfa(capa, alfa))

FOTOS = {}
def mejora(img):
    """Mejora sutil de las fotos clínicas (salían grisáceas): niveles automáticos al 50 %, +5 % contraste, +8 % color."""
    img = Image.blend(img, ImageOps.autocontrast(img, cutoff=0.5), 0.5)
    return ImageEnhance.Color(ImageEnhance.Contrast(img).enhance(1.05)).enhance(1.08)
def foto(n):
    if n not in FOTOS: FOTOS[n] = mejora(Image.open(os.path.join(SRC, n + '.png')).convert('RGB'))
    return FOTOS[n]

CAJA = (70, 900, W - 70, 1440)
def ventana_antes(im, t):
    k3, k5 = 2, 4                                   # «No veas…» y «Estaba así de mal»
    a0, a1 = o2t(k3, 42.3), INI[k5 + 1]
    if not (a0 <= t < a1): return
    al = min(b.ph(t, a0, a0 + 0.3), 1 - b.ph(t, a1 - 0.25, a1))
    w, h = CAJA[2] - CAJA[0], CAJA[3] - CAJA[1]
    cara, son = _cubrir(foto('antes_cara'), w, h), _cubrir(foto('antes_sonrisa'), w, h)
    tc = o2t(3, 62.0); mz = b.ph(t, tc, tc + 0.35)    # cambia a la sonrisa en «a lavarme los dientes»
    tarjeta(im, Image.blend(cara, son, mz) if mz > 0 else cara, CAJA, al)
    pastilla(im, W // 2, CAJA[1] - 30, 'ANTES', 44, AZUL_OSC, BLANCO, alfa=al)

def antes_despues(im, t):
    k = len(CORTES) - 1; a0 = INI[k] + 0.2
    if t < a0: return
    al = b.ph(t, a0, a0 + 0.35); w, h = CAJA[2] - CAJA[0], CAJA[3] - CAJA[1]
    comp = Image.new('RGB', (w, h)); comp.paste(_cubrir(foto('antes_cara'), w // 2, h), (0, 0))
    comp.paste(_cubrir(foto('despues_cara'), w - w // 2, h), (w // 2, 0))
    ImageDraw.Draw(comp).rectangle([w // 2 - 3, 0, w // 2 + 3, h], fill=BLANCO)
    tarjeta(im, comp, CAJA, al)
    pastilla(im, CAJA[0] + w // 4, CAJA[1] + 22, 'ANTES', 38, AZUL_OSC, BLANCO, alfa=al)
    pastilla(im, CAJA[0] + 3 * w // 4, CAJA[1] + 22, 'DESPUÉS', 38, AZUL, BLANCO, alfa=al)

def _hay_fotos(t):
    k = len(CORTES) - 1
    return (o2t(2, 42.3) <= t < INI[5]) or t >= INI[k] + 0.2

def grupos():
    """Subtítulos en grupos cortos (2–3 palabras, ≤ 17 letras, cortando en la puntuación), con el inicio de cada
    palabra de la transcripción (si el recuento cuadra; si no, repartidos por letras)."""
    ws = _palabras(); res = []
    for a, e, txt, quien in SUBS_M:
        ps = txt.split(); oa = None
        for k, (i, o) in enumerate(CORTES):
            if INI[k] - 0.01 <= a < INI[k + 1]: oa = (k, i)
        k, i = oa; ao, eo = a - INI[k] + i, e - 0.15 - INI[k] + i
        cand = [w[1] for w in ws if ao - 0.08 <= w[1] < eo + 0.02]
        if len(cand) == len(ps): ts = [INI[k] + x - i for x in cand]
        else:
            tot = len(txt); ts = []; pos = 0
            for w_ in ps: ts.append(a + (e - 0.15 - a) * pos / tot); pos += len(w_) + 1
        g, cur = [], []
        for j, w_ in enumerate(ps):
            if cur and (len(' '.join([ps[c] for c in cur] + [w_])) > 17 or len(cur) >= 3): g.append(cur); cur = []
            cur.append(j)
            if w_[-1] in '.,!?…:;' and len(' '.join(ps[c] for c in cur)) >= 6: g.append(cur); cur = []
        if cur: g.append(cur)
        # no cerrar un grupo en palabra corta de enlace (de, la, los…): pasa al grupo siguiente
        CORTAS = {'de', 'la', 'el', 'los', 'las', 'a', 'en', 'y', 'que', 'con', 'mi', 'no', 'un', 'una', 'te', 'me', 'se', 'lo', 'al', 'del', 'para', 'por'}
        for n_ in range(len(g) - 1):
            while len(g[n_]) > 1 and ps[g[n_][-1]].lower().strip('¡¿') in CORTAS: g[n_ + 1].insert(0, g[n_].pop())
        g = [x for x in g if x]
        # una palabra corta sola (Es, Así, los, No…) se une al grupo siguiente
        n_ = 0
        while n_ < len(g) - 1:
            if len(g[n_]) == 1 and len(ps[g[n_][0]]) <= 5 and ps[g[n_][0]][-1] not in '.,!?…': g[n_ + 1] = g[n_] + g[n_ + 1]; del g[n_]
            else: n_ += 1
        for n_, gg in enumerate(g):
            fin = ts[g[n_ + 1][0]] if n_ + 1 < len(g) else e
            res.append((ts[gg[0]], fin, ' '.join(ps[j] for j in gg), quien))
    return res

def subtitulo(im, t):
    for a, e, txt, quien in GRUPOS:
        if a <= t < e:
            al = min(b.ph(t, a, a + 0.08), 1 - b.ph(t, e - 0.05, e))
            fotos = _hay_fotos(t); tam = 84 if fotos else 104; f = F_SUB(tam)
            while ImageDraw.Draw(Image.new('L', (1, 1))).textlength(txt, font=f) > 980: tam -= 4; f = F_SUB(tam)
            yc = 1530 if fotos else 1170                 # centro del texto: en el pecho; bajo la tarjeta si hay fotos
            capa = Image.new('RGBA', (W, H), (0, 0, 0, 0)); sh = Image.new('L', (W, H), 0)
            col = AZUL if quien == 'D' else BLANCO      # el doctor, en azul Novalis
            ImageDraw.Draw(capa).text((W // 2, yc), txt, font=f, fill=col, anchor='mm')
            # sombra como el ejemplo: halo oscuro amplio y suave + sombra corta debajo para que la letra se despegue
            ImageDraw.Draw(sh).text((W // 2, yc + 5), txt, font=f, fill=255, anchor='mm')
            halo = sh.filter(ImageFilter.MaxFilter(11)).filter(ImageFilter.GaussianBlur(18)).point(lambda v: min(255, int(v * 1.05)))
            corta = sh.filter(ImageFilter.MaxFilter(3)).filter(ImageFilter.GaussianBlur(5)).point(lambda v: int(v * 0.70))
            s_ = Image.new('RGBA', (W, H), (0, 0, 0, 255)); s_.putalpha(ImageChops.lighter(halo, corta))
            im.alpha_composite(_alfa(s_, al)); im.alpha_composite(_alfa(capa, al)); return

SUBS_M = _subs_montaje() if CORTES else []
GRUPOS = grupos() if CORTES else []
Y_ROT = 66           # rótulos arriba, a la altura del logo y por encima de la cabeza
_lg = Image.open(os.path.join(RAIZ, 'assets/logo-azul.png')).convert('RGBA')
_lg = _lg.resize((120, round(120 * _lg.height / _lg.width)), Image.LANCZOS)
LOGO_PEQ = Image.new('RGBA', _lg.size, AZUL + (0,)); LOGO_PEQ.putalpha(_lg.getchannel('A'))   # logo en el azul del ejemplo

def cartela(t):
    lt = t - T_CART; im = b.BG.copy(); d = ImageDraw.Draw(im, 'RGBA'); A = b.A
    la = b.ph(lt, 0.0, 0.5); lg = b.LOGO.copy(); lg.putalpha(lg.getchannel('A').point(lambda v: int(v * la)))
    im.paste(lg, ((W - lg.width) // 2, 520 + int(14 * (1 - la))), lg)
    a2 = b.ph(lt, 0.2, 0.6)
    d.text((W // 2, 820), '¿Te gustaría tener', font=b.fCap, fill=BLANCO + (A(a2),), anchor='ma')
    d.text((W // 2, 880), 'la sonrisa de tus sueños?', font=b.fCap, fill=BLANCO + (A(a2),), anchor='ma')
    d.text((W // 2, 1060), '681 366 800', font=F('Anton-Regular.woff', 130), fill=b.AMB + (A(b.ph(lt, 0.5, 0.9)),), anchor='mm')
    return im

# ------------------------------------------------------------------ montaje
def video(t):
    k = tramo_de(t); d = os.path.join(SEG_DIR, '%02d' % k); n = len(os.listdir(d))
    fr = Image.open(os.path.join(d, '%04d.png' % min(n, int(round((t - INI[k]) * FPS)) + 1))).convert('RGB')
    z = ZOOM[k % 2]; fw, fh = round(W * z), round(H * z)
    im = fr.resize((fw, fh), Image.LANCZOS)
    x0 = (fw - W) // 2; y0 = round((fh - H) * 0.30)              # el zoom se centra en la cara (tercio superior)
    im = im.crop((x0, y0, x0 + W, y0 + H)).filter(ImageFilter.UnsharpMask(radius=1.6, percent=50, threshold=2))  # recupera el detalle perdido al ampliar 720p→1080p
    return im.convert('RGBA')

FIN_DIR = os.path.join(RAIZ, 'videos/final/fr')        # fotogramas del final «Esencia»
def final_marca(t):
    i = min(int(round((t - T_CART) * FPS)), len(os.listdir(FIN_DIR)) - 1)
    return Image.open(os.path.join(FIN_DIR, 'f%03d.png' % i)).convert('RGB')

def frame(t):
    if t >= T_CART:
        im = final_marca(t)
        if t < T_CART + 0.25: im = Image.blend(frame(T_CART - 1 / FPS), im, b.ph(t, T_CART, T_CART + 0.25))
        return im
    im = video(t)
    if t < INI[2]:                                    # gancho: hasta que llega la tablet
        al = 1 - b.ph(t, INI[2] - 0.25, INI[2])
        y = pastilla(im, W // 2 + 40, Y_ROT, 'LA REACCIÓN DE PAZ', 54, AZUL, BLANCO, alfa=al)
        pastilla(im, W // 2 + 40, y + 10, 'AL VER SU ANTES', 54, BLANCO, AZUL, alfa=al)
    k5 = 5
    if INI[k5] <= t < o2t(k5, 80.6):                  # caso complejo
        al = min(b.ph(t, INI[k5], INI[k5] + 0.3), 1 - b.ph(t, o2t(k5, 80.3), o2t(k5, 80.6)))
        pastilla(im, W // 2 + 40, Y_ROT, 'CASO DE ALTA COMPLEJIDAD', 46, AZUL, BLANCO, alfa=al)   # arriba, sin tapar la cara
    im.alpha_composite(LOGO_PEQ, (48, 70))
    ventana_antes(im, t)
    antes_despues(im, t)
    subtitulo(im, t)
    return im.convert('RGB')

def main():
    args = sys.argv[1:]
    if args and args[0] == '--preparar': preparar(); return
    if args and args[0] == '--ver':
        pv = os.path.join(SAL, 'prev'); os.makedirs(pv, exist_ok=True)
        for x in args[1:]: frame(float(x)).save(os.path.join(pv, f'p_{float(x):05.2f}.png'))
        return
    if args and args[0] == '--rango':
        for i in range(int(args[1]), int(args[2])): frame(i / FPS).save(os.path.join(SAL, 'fr', f'f{i:05d}.png'), compress_level=1)
        return
    if not os.path.isdir(FIN_DIR) or len(os.listdir(FIN_DIR)) < int(round(CART_DUR * FPS)):
        subprocess.run([sys.executable, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'final_novalis_esencia.py')], check=True)
    # audio: testimonio + sonido del final de marca a partir de T_CART
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import sonido_final
    from scipy.io import wavfile
    sr, a = wavfile.read(os.path.join(SAL, 'audio.wav')); a = a.astype(np.float32) / 32768
    n = int(round(END * sr)); a = np.vstack([a[:int(round(T_CART * sr))], np.zeros((max(0, n - int(round(T_CART * sr))), 2), np.float32)])[:n]
    fm = sonido_final.mezcla(CART_DUR).astype(np.float32); i0 = int(round(T_CART * sr)); m = min(len(fm), n - i0)
    a[i0:i0 + m] += fm[:m]
    wavfile.write(os.path.join(SAL, 'audio_final.wav'), sr, (np.clip(a, -1, 1) * 32767).astype(np.int16))
    fr = os.path.join(SAL, 'fr'); os.makedirs(fr, exist_ok=True)
    for f_ in os.listdir(fr): os.remove(os.path.join(fr, f_))
    N = int(round(END * FPS)); k = 4; paso = (N + k - 1) // k
    ps = [subprocess.Popen([sys.executable, __file__, '--rango', str(i * paso), str(min(N, (i + 1) * paso))]) for i in range(k)]
    for p in ps: p.wait()
    out = os.path.join(SAL, NOMBRE + '.mp4'); tmp = out + '.tmp.mp4'
    # dos pasadas a 2500 + 160 kb/s: ~18,8 MB para 56,6 s (límite de 20 MB)
    base = ['ffmpeg', '-y', '-loglevel', 'error', '-framerate', str(FPS), '-i', os.path.join(fr, 'f%05d.png')]
    vid = ['-vf', 'scale=in_range=pc:out_color_matrix=bt709:out_range=tv:flags=accurate_rnd+full_chroma_int,format=yuv420p',
           '-c:v', 'libx264', '-preset', 'veryslow', '-b:v', '2500k', '-maxrate', '5000k', '-bufsize', '5000k',
           '-profile:v', 'high', '-level', '4.1', '-passlogfile', os.path.join(SAL, 'pase'),
           '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-color_range', 'tv']
    subprocess.run(base + vid + ['-pass', '1', '-an', '-f', 'mp4', os.devnull], check=True)
    subprocess.run(base + ['-i', os.path.join(SAL, 'audio_final.wav')] + vid + ['-pass', '2', '-c:a', 'aac', '-b:a', '160k',
                   '-ar', '48000', '-shortest', tmp], check=True)
    for f_ in os.listdir(SAL):
        if f_.startswith('pase'): os.remove(os.path.join(SAL, f_))
    # BT.709 solo dentro del vídeo, sin caja «colr» (igual que los originales: el iPhone no le aplica gestión de color)
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', tmp, '-c', 'copy', '-color_primaries', 'unknown',
                    '-color_trc', 'unknown', '-colorspace', 'unknown', '-movflags', '+faststart', out], check=True)
    os.remove(tmp); print('listo', out, f'{END:.1f} s')

if __name__ == '__main__':
    main()
