"""Reel testimonio de paciente (videos/julio) — Clínica Novalis. Estilo «Testimonio editorial»
(references/estilo-testimonios.md), igual que el testimonio de Paz (reel_paz.py).

1080×1920, 30 fps, SDR BT.709, colores intactos. Material fuera del repositorio, en videos/julio/src/:
  testimonio.mov   entrevista, original del iPhone (1080×1920 HEVC, 128 s, ya recortada)
  fotos.mov        sonrisa ANTES (0–3 s) y DESPUÉS (3–6 s)
  palabras.json    transcripción palabra a palabra (faster-whisper medium)
  corte.json       tramos y subtítulos (palabras del paciente)
  musica.m4a       piano de fondo (aportado por la clínica)

Corte (en src/corte.json): hook · espejo · tablet con el ANTES y la línea cian que descubre el DESPUÉS ·
comentario del antes · la cirugía · pregunta sobre el miedo · puntuación final con ANTES | DESPUÉS y una cola
en silencio mirando la tablet · sonrisa final · final de marca «Esencia».

Uso (desde novalis-videos/):
  python3 scripts/casos/reel_julio.py --preparar     # tramos del vídeo, fotos y audio montado
  python3 scripts/casos/reel_julio.py --superres modelo.onnx   # ampliación IA de los fotogramas (~2 h, reanudable)
  python3 scripts/casos/reel_julio.py --cara modelo.onnx yunet.onnx   # mejora IA solo del rostro (~40 min, reanudable)
  python3 scripts/casos/reel_julio.py --ver 1 6 20   # fotogramas de prueba (tiempo del montaje)
  python3 scripts/casos/reel_julio.py                # render + mp4 + srt
"""
import os, sys, json, subprocess
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageOps, ImageEnhance, ImageChops

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import explicativo_blanqueamiento_v2 as b

RAIZ = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SAL = os.path.join(RAIZ, 'videos/julio'); SRC = os.path.join(SAL, 'src'); SEG_DIR = os.path.join(SRC, 'seg')
NOMBRE = 'testimonio-julio'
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
VIDEO = 'testimonio.mov'   # original del iPhone: 1080×1920 HEVC (antes, una copia comprimida de 540×960)
CART_DUR = 5.6     # final de marca «Esencia» (final_novalis_esencia.py)
ZOOM = (1.0, 1.0)       # sin zoom: cada plano tal cual el original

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

COLA_T = (36.76, 39.96)       # original: el paciente mira la tablet en silencio -> cola bajo el ANTES | DESPUÉS
SONRISA = (124.44, 125.84)   # original: el paciente sonríe a cámara en silencio -> cierre del testimonio
K_TAB, K_DIF, K_TAB_FIN = 2, 2, 3                     # tablet: aparece el ANTES · la línea descubre el DESPUÉS · vuelve al ANTES
T_DIF = 9.26                                          # original: la línea descubre el DESPUÉS (pausa antes de la reacción)
CORTES = cortes() if os.path.exists(os.path.join(SRC, 'palabras.json')) else []
K_FIN = len(CORTES) - 2                               # los dos últimos tramos de corte.json: empieza el cierre
if CORTES: CORTES += [COLA_T, SONRISA]
K_SON = len(CORTES) - 1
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
        subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-ss', f'{i:.3f}', '-i', os.path.join(SRC, VIDEO),
                        '-t', f'{o - i:.3f}', '-vf', f'fps={FPS},{RGB}', os.path.join(d, '%04d.png')], check=True)
    for nom, src, t in (('antes_sonrisa', 'fotos.mov', 1.5), ('despues_sonrisa', 'fotos.mov', 4.5)):
        subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-ss', str(t), '-i', os.path.join(SRC, src), '-frames:v', '1',
                        '-vf', RGB, os.path.join(SRC, nom + '.png')], check=True)
    # audio: tramos con fundidos de 30 ms, normalizado, y silencio en la cartela
    fl = []; n = len(CORTES)
    for k, (i, o) in enumerate(CORTES):
        fo = o - i - 0.03
        fl.append(f'[0:a]atrim={i:.3f}:{o:.3f},asetpts=PTS-STARTPTS,afade=t=in:d=0.03,afade=t=out:st={fo:.3f}:d=0.03[s{k}]')
    fl.append(''.join(f'[s{k}]' for k in range(n)) + f'concat=n={n}:v=0:a=1,loudnorm=I=-14:TP=-1.5:LRA=11,aresample=48000,apad[o]')
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', os.path.join(SRC, VIDEO), '-filter_complex', ';'.join(fl),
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
            if i - 0.01 <= a and e <= o + 0.01: res.append((o2t(k, a), o2t(k, e) + 0.15, s[2], s[3] if len(s) > 3 else 'P'))   # puede repetirse (hook)
    res.sort(key=lambda x: x[0])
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
    k3, k5 = 2, 4
    a0, a1 = o2t(k3, 42.3), INI[k5 + 1]
    if not (a0 <= t < a1): return
    al = min(b.ph(t, a0, a0 + 0.3), 1 - b.ph(t, a1 - 0.25, a1))
    w, h = CAJA[2] - CAJA[0], CAJA[3] - CAJA[1]
    cara, son = _cubrir(foto('antes_cara'), w, h), _cubrir(foto('antes_sonrisa'), w, h)
    tc = o2t(3, 62.0); mz = b.ph(t, tc, tc + 0.35)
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


# ================================================================== estilo editorial (propuesta A)
# Jost, líneas finas, acento cian, mucho aire. Subtítulos pequeños bajo la cara; el doctor en cápsula azul.
from scipy import ndimage as _ndi
def J(s, v='Medium'):
    f = ImageFont.truetype(FU + 'Jost.ttf', s); f.set_variation_by_name(v); return f
AZ_N = (5, 139, 192); CIAN = (168, 230, 255); TINTA = (8, 28, 48)
Y_SUB = 1010                      # centro de los subtítulos: bajo la cara, sobre el jersey oscuro (no sobre el cuello de rayas)
Y_TIT = 1165                      # títulos sobre el jersey oscuro, cerca de la cara (se leen y están en el foco)
CAJA_A = (90, 1095, W - 90, 1695)              # tablet: foto de la sonrisa 3:2 (900×600)
P_IZQ, P_DER = (40, 1090, 527, 1530), (553, 1090, 1040, 1530)   # cierre: ANTES | DESPUÉS, sonrisas
def eo(x, n=3): x = min(max(x, 0), 1); return 1 - (1 - x) ** n
def _tracking(d, xy, txt, f, fill, tr, anchor='mm'):
    ws = [d.textlength(c, font=f) for c in txt]; tot = sum(ws) + tr * (len(txt) - 1)
    x = xy[0] - tot / 2 if anchor[0] == 'm' else xy[0]
    for c, w in zip(txt, ws): d.text((x, xy[1]), c, font=f, fill=fill, anchor='l' + anchor[1]); x += w + tr
    return tot
def _con_sombra(im, capa, blur=9, fuerza=0.7, dy=3, al=1.0):
    s = Image.new('RGBA', (W, H), TINTA + (255,))
    s.putalpha(capa.getchannel('A').filter(ImageFilter.GaussianBlur(blur)).point(lambda v: int(v * fuerza * al)))
    im.alpha_composite(s, (0, dy)); im.alpha_composite(_alfa(capa, al))
_TOP = None
def _degradado_sup(im, al):
    global _TOP
    if _TOP is None:
        a = np.zeros((H, W)); a[:460] = (np.linspace(1, 0, 460) ** 1.6)[:, None]
        _TOP = Image.new('RGBA', (W, H), TINTA + (255,)); _TOP.putalpha(Image.fromarray((a * 255 * 0.42).astype(np.uint8)))
    im.alpha_composite(_alfa(_TOP.copy(), al) if al < 1 else _TOP)

def gancho(im, t):
    """Título (src/corte.json): línea cian que se abre y el título sube por una ranura con el tracking cerrándose."""
    a1 = 3.2; sal = 1 - b.ph(t, a1 - 0.35, a1)
    if t >= a1: return
    y = Y_TIT; capa = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(capa)
    l = eo((t - 0.2) / 0.5); d.rectangle([W / 2 - 30 * l, y - 50, W / 2 + 30 * l, y - 47], fill=CIAN + (255,))
    e = eo((t - 0.3) / 0.7, 4)
    if e > 0:
        c = Image.new('RGBA', (W, 140), (0, 0, 0, 0)); dc = ImageDraw.Draw(c)
        _tracking(dc, (W / 2, 70 + 40 * (1 - e)), _C.get('titulo', ''), J(70, 'Medium'), BLANCO + (255,), 2 + 10 * (1 - e))
        m = Image.new('L', (W, 140), 0); ImageDraw.Draw(m).rectangle([0, 0, W, 112], fill=255)
        c.putalpha(ImageChops.multiply(c.getchannel('A'), m)); capa.alpha_composite(c, (0, round(y + 10 - 70)))
    _con_sombra(im, capa, 14, 0.7, 3, sal)

def caso(im, t):
    k5 = 5; a0, a1 = INI[k5], o2t(k5, 80.6)
    if not (a0 <= t < a1): return
    al = 1 - b.ph(t, a1 - 0.3, a1)
    capa = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(capa); y = Y_TIT + 20; f = J(32, 'Regular'); txt = 'CASO DE ALTA COMPLEJIDAD'
    tw = sum(d.textlength(c, font=f) for c in txt) + 8 * (len(txt) - 1)
    e = eo((t - a0 - 0.1) / 0.5, 3); d.ellipse([W / 2 - tw / 2 - 38, y - 8, W / 2 - tw / 2 - 22, y + 8], fill=CIAN + (int(255 * e),))
    bx = [W / 2 - tw / 2 - 62, y - 36, W / 2 + tw / 2 + 44, y + 36]; ex = eo((t - a0) / 0.5, 3)
    if ex > 0:                                           # cápsula de vidrio oscuro: se lee sobre la manga blanca o el jersey
        cx_ = (bx[0] + bx[2]) / 2; hw = (bx[2] - bx[0]) / 2 * (0.6 + 0.4 * ex); bb = [round(cx_ - hw), bx[1], round(cx_ + hw), bx[3]]
        fondo = im.crop(bb).filter(ImageFilter.GaussianBlur(18)); fondo = Image.blend(fondo, Image.new('RGBA', fondo.size, TINTA + (255,)), 0.55)
        mk = Image.new('L', fondo.size, 0); ImageDraw.Draw(mk).rounded_rectangle([0, 0, fondo.width - 1, fondo.height - 1], 36, fill=int(255 * ex * al))
        im.paste(fondo, (bb[0], bb[1]), mk)
        ImageDraw.Draw(capa).rounded_rectangle(bb, 36, outline=(255, 255, 255, int(70 * ex)), width=2)
    _tracking(d, (W / 2 + 4, y), txt, f, BLANCO + (255,), 8)
    x = np.arange(W)[None, :]; ed = (W / 2 - tw / 2 - 40) + (tw + 80) * eo((t - a0 - 0.15) / 0.6, 2)   # máscara de izquierda a derecha
    m = np.clip((ed - x) / 60, 0, 1); m = np.repeat(m, H, 0)
    capa.putalpha(Image.fromarray((np.array(capa.getchannel('A'), float) * m).astype(np.uint8)))
    _con_sombra(im, capa, 10, 0.6, 3, al)

def _panel(im, cont, caja, al, etiqueta=None, acento=False, la=1.0, R=24, borde=True):
    """Panel de foto: sombra amplia, borde fino, degradado inferior con la etiqueta en mayúsculas espaciadas."""
    x0, y0, x1, y1 = caja; w, h = x1 - x0, y1 - y0
    capa = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    sh = Image.new('RGBA', (W, H), (0, 0, 0, 0)); ImageDraw.Draw(sh).rounded_rectangle([x0, y0 + 18, x1, y1 + 18], R, fill=TINTA + (150,))
    capa.alpha_composite(sh.filter(ImageFilter.GaussianBlur(26)))
    c = cont.convert('RGBA').resize((w, h), Image.LANCZOS) if cont.size != (w, h) else cont.convert('RGBA')
    if etiqueta:
        g = np.zeros((h, w)); g[int(h * 0.76):] = (np.linspace(0, 1, h - int(h * 0.76)) ** 1.4)[:, None]
        gl = Image.new('RGBA', (w, h), (0, 0, 0, 0)); gl.putalpha(Image.fromarray((g * 140 * la).astype(np.uint8))); c.alpha_composite(gl)
    m = Image.new('L', (w, h), 0); ImageDraw.Draw(m).rounded_rectangle([0, 0, w - 1, h - 1], R, fill=255); capa.paste(c, (x0, y0), m)
    d = ImageDraw.Draw(capa)
    if borde: d.rounded_rectangle(caja, R, outline=(255, 255, 255, 210), width=2)
    if etiqueta and la > 0:
        _tracking(d, ((x0 + x1) / 2, y1 - 40), etiqueta, J(30, 'Regular'), BLANCO + (int(255 * la),), 9)
        if acento: d.rectangle([(x0 + x1) / 2 - 22, y1 - 18, (x0 + x1) / 2 + 22, y1 - 16], fill=CIAN + (int(255 * la),))
    esc = 0.965 + 0.035 * al
    if esc < 1:
        cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
        capa = capa.transform((W, H), Image.AFFINE, (1 / esc, 0, cx - cx / esc, 0, 1 / esc, cy - cy / esc), Image.BICUBIC)
        capa = capa.filter(ImageFilter.GaussianBlur(4 * (1 - al)))
    im.alpha_composite(_alfa(capa, al))

def _foto_caja(n, w, h):
    """Foto de la sonrisa recortada (sin bordes) para llenar w×h."""
    return _cubrir(foto(n), w, h)

def _cuadro(n, lado, zoom=1.0):
    """Foto cuadrada completa (ligero zoom opcional al centro)."""
    f = foto(n)
    if 'sonrisa' in n:                                   # recorta las bandas blancas de las fotos intraorales
        a = np.asarray(f.convert('L'), float); filas = np.where((a < 235).mean(1) > 0.5)[0]
        f = f.crop((0, filas[0] + 4, f.width, filas[-1] - 4)); return _cubrir(f, lado, lado)
    c = f.width / zoom; x0 = (f.width - c) / 2
    return f.crop((round(x0), round(x0), round(x0 + c), round(x0 + c))).resize((lado, lado), Image.LANCZOS)

def ventana_antes(im, t):
    """Tablet: ANTES a tarjeta completa; al pedir ver la diferencia, una línea cian descubre el DESPUÉS."""
    a0, a1 = INI[K_TAB] + 0.1, INI[K_TAB_FIN + 1]
    if not (a0 <= t < a1): return
    al = min(eo((t - a0) / 0.4), 1 - b.ph(t, a1 - 0.3, a1))
    x0, y0, x1, y1 = CAJA_A; w, h = x1 - x0, y1 - y0
    A_, D_ = _foto_caja('antes_sonrisa', w, h), _foto_caja('despues_sonrisa', w, h)
    ts = o2t(K_DIF, T_DIF); u = b.ph(t, ts, ts + 0.9)
    tv = INI[K_TAB_FIN] + 0.15; v = b.ph(t, tv, tv + 0.8)            # al comentar cómo estaba: la línea vuelve y muestra el ANTES
    u = u * (1 - v); xl = round(w * u); comp = A_.copy()
    if xl > 0: comp.paste(D_.crop((0, 0, xl, h)), (0, 0))
    _panel(im, comp, CAJA_A, al, 'ANTES', False, la=1 - b.ph(u, 0.3, 0.55))
    if u > 0.45:
        ImageDraw.Draw(im)                                            # etiqueta DESPUÉS con su acento
        c = Image.new('RGBA', (W, H), (0, 0, 0, 0)); dc = ImageDraw.Draw(c); la = b.ph(u, 0.45, 0.8) * al
        _tracking(dc, ((x0 + x1) / 2, y1 - 40), 'DESPUÉS', J(30, 'Regular'), BLANCO + (int(255 * la),), 9)
        dc.rectangle([(x0 + x1) / 2 - 22, y1 - 18, (x0 + x1) / 2 + 22, y1 - 16], fill=CIAN + (int(255 * la),)); im.alpha_composite(c)
    if 0 < u < 1 and (b.ph(t, ts, ts + 0.9) < 1 or 0 < v < 1): _linea(im, CAJA_A, x0 + xl)

def _linea(im, caja, x):
    x0, y0, x1, y1 = caja; ln = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(ln).rectangle([x - 6, y0, x + 6, y1], fill=CIAN + (120,)); g = ln.filter(ImageFilter.GaussianBlur(10))
    ImageDraw.Draw(g).rectangle([x - 1, y0 + 2, x + 1, y1 - 2], fill=(235, 250, 255, 255))
    m = Image.new('L', (W, H), 0); ImageDraw.Draw(m).rounded_rectangle(caja, 24, fill=255)
    g.putalpha(ImageChops.multiply(g.getchannel('A'), m)); im.alpha_composite(g)

_OSC = None
def antes_despues(im, t):
    """Cierre: ANTES y DESPUÉS de la sonrisa, lado a lado. Una línea cian descubre el DESPUÉS."""
    a0 = INI[K_FIN] + 0.2; a1 = INI[K_SON]
    if not (a0 <= t < a1): return
    al = min(eo((t - a0) / 0.4), 1 - b.ph(t, a1 - 0.4, a1))
    w, h = P_IZQ[2] - P_IZQ[0], P_IZQ[3] - P_IZQ[1]; ts = a0 + 1.0; u = b.ph(t, ts, ts + 0.9)
    A_, D_ = _foto_caja('antes_sonrisa', w, h), _foto_caja('despues_sonrisa', w, h)
    _panel(im, A_, P_IZQ, al, 'ANTES', False)
    xl = round(w * u); comp = Image.new('RGB', (w, h), (246, 248, 250))   # tarjeta limpia hasta que la línea descubre el DESPUÉS
    if xl > 0: comp.paste(D_.crop((0, 0, xl, h)), (0, 0))
    _panel(im, comp, P_DER, al, 'DESPUÉS', True, la=b.ph(u, 0.5, 0.9))
    if 0 < u < 1: _linea(im, P_DER, P_DER[0] + xl)

GANCHO_FIN = INI[1] if INI else 0      # el hook: la frase inicial del paciente, con más impacto
CLAVE = set(_C.get('clave', []))       # palabras clave en cian (src/corte.json)
def frase_gancho(im, t, a, e, txt):
    """Palabra a palabra: cada una sube y pasa de desenfocada a nítida; la palabra clave en cian."""
    f = J(86, 'SemiBold'); pal = txt.split(); d0 = ImageDraw.Draw(im)
    esp = d0.textlength(' ', font=f); ws = [d0.textlength(w, font=f) for w in pal]
    while sum(ws) + esp * (len(pal) - 1) > 960: f = J(f.size - 4, 'SemiBold'); esp = d0.textlength(' ', font=f); ws = [d0.textlength(w, font=f) for w in pal]
    x = W / 2 - (sum(ws) + esp * (len(pal) - 1)) / 2; sal = 1 - b.ph(t, e - 0.06, e)
    capa = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    for j, (w, ww) in enumerate(zip(pal, ws)):
        ej = eo((t - a - 0.09 * j) / 0.22, 3)
        if ej > 0:
            c = Image.new('RGBA', (W, H), (0, 0, 0, 0))
            ImageDraw.Draw(c).text((x, Y_SUB + round(16 * (1 - ej))), w, font=f, fill=(CIAN if w.lower() in CLAVE else BLANCO) + (255,), anchor='lm')
            if ej < 1: c = c.filter(ImageFilter.GaussianBlur(4 * (1 - ej)))
            capa.alpha_composite(_alfa(c, ej))
        x += ww + esp
    _con_sombra(im, capa, 11, 0.85, 4, sal)

def subtitulo(im, t):
    for a, e, txt, quien in GRUPOS:
        if a <= t < e:
            if quien == 'P' and a < GANCHO_FIN: frase_gancho(im, t, a, e, txt); return
            ein = eo((t - a) / 0.18, 3); al = min(ein, 1 - b.ph(t, e - 0.06, e)); dy = round(10 * (1 - ein))
            capa = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(capa)
            if quien == 'D':                                  # doctor: blanco sobre cápsula azul Novalis
                f = J(54, 'Medium'); tw = d.textlength(txt, font=f); ph = 86; px = 34 * (0.85 + 0.15 * ein)
                caja = [W / 2 - tw / 2 - px, Y_SUB - ph / 2 + dy, W / 2 + tw / 2 + px, Y_SUB + ph / 2 + dy]
                sh = Image.new('RGBA', (W, H), (0, 0, 0, 0)); ImageDraw.Draw(sh).rectangle([caja[0], caja[1] + 8, caja[2], caja[3] + 8], fill=TINTA + (110,))
                im.alpha_composite(_alfa(sh.filter(ImageFilter.GaussianBlur(14)), al))
                d.rectangle(caja, fill=AZ_N + (240,)); d.text((W / 2, Y_SUB + 2 + dy), txt, font=f, fill=BLANCO, anchor='mm')
                if ein < 1: capa = capa.filter(ImageFilter.GaussianBlur(3 * (1 - ein)))
                im.alpha_composite(_alfa(capa, al))
            else:
                f = J(68, 'Medium'); d.text((W / 2, Y_SUB + dy), txt, font=f, fill=BLANCO, anchor='mm')
                if ein < 1: capa = capa.filter(ImageFilter.GaussianBlur(3 * (1 - ein)))
                _con_sombra(im, capa, 9, 0.75, 3, al)
            return

# logo: más contraste (azul profundo + sombra suave); cada 8 s las letras se borran y vuelven, los corchetes quedan
_LA = np.array(Image.open(os.path.join(RAIZ, 'assets/logo-azul.png')).convert('RGBA'))
_lab, _ = _ndi.label(_LA[..., 3] > 40); _labd = _ndi.grey_dilation(_lab, size=5)
_tam = {i: (_lab == i).sum() for i in range(1, _lab.max() + 1)}
_bb = {i: _ndi.find_objects(_lab)[i - 1] for i in _tam}
_corch = [i for i in _tam if _bb[i][1].start > 380 and (_bb[i][0].stop < 100 or _bb[i][0].start > 250)]
def _pieza(ids, ancho=150, col=(4, 98, 150)):
    a = _LA[..., 3] * np.isin(_labd, ids); im = Image.new('RGBA', (_LA.shape[1], _LA.shape[0]), col + (0,))
    im.putalpha(Image.fromarray(a.astype(np.uint8))); return im.resize((ancho, round(ancho * im.height / im.width)), Image.LANCZOS)
LOGO_CORCH = _pieza(_corch); LOGO_LETRAS = _pieza([i for i in _tam if i not in _corch])
LOGO_POS = (46, 64)
def logo(im, t):
    u = (t - 8.0) % 8.0 if t >= 8.0 else 99
    # borrado de derecha a izquierda (0–0,5 s), oculto hasta 1,3 s, vuelve de izquierda a derecha (1,3–1,9 s)
    if u < 0.5: v = 1 - eo(u / 0.5, 2); sentido = -1
    elif u < 1.3: v = 0; sentido = 1
    elif u < 1.9: v = eo((u - 1.3) / 0.6, 3); sentido = 1
    else: v = 1; sentido = 1
    capa = Image.new('RGBA', (W, H), (0, 0, 0, 0)); capa.alpha_composite(LOGO_CORCH, LOGO_POS)
    if v > 0:
        L_ = LOGO_LETRAS.copy()
        if v < 1:
            lw = L_.width; x = np.arange(L_.width)[None, :]; su = 26
            ed = (-su + (lw + su) * v) if sentido > 0 else (lw + su - (lw + su) * (1 - v))
            m = np.clip((ed - x) / su, 0, 1) if sentido > 0 else np.clip((ed - x) / su, 0, 1)
            L_.putalpha(Image.fromarray((np.array(L_.getchannel('A'), float) * np.repeat(m, L_.height, 0)).astype(np.uint8)))
        capa.alpha_composite(L_, LOGO_POS)
    s = Image.new('RGBA', (W, H), TINTA + (255,)); s.putalpha(capa.getchannel('A').filter(ImageFilter.GaussianBlur(6)).point(lambda v_: int(v_ * 0.28)))
    im.alpha_composite(s, (0, 2)); im.alpha_composite(capa)

def sfx_testimonio(n):
    """Efectos muy sutiles bajo la voz (sintetizados, sonido_final.py): entrada del título, etiqueta del caso,
    tarjetas de fotos y barrido del antes al después. Nada en los subtítulos ni en el logo."""
    import sonido_final as sf
    L = np.zeros(n, np.float32); R = np.zeros(n, np.float32)
    def pon(x, t0, g):
        xl, xr = x if isinstance(x, tuple) else (x, x)
        i = int(t0 * sf.SR); m = min(len(xl), n - i)
        if m > 0: L[i:i + m] += xl[:m] * g; R[i:i + m] += xr[:m] * g
    pon(sf.whoosh(0.8, 400, 1800, 0.6, 1), 0.05, 0.07); pon(sf.tono(493.88, 1.4, 0.25, 0.5), 0.4, 0.035)
    t1 = INI[K_TAB] + 0.2; pon(sf.whoosh(0.5, 600, 2000, 0.55, 5), t1 - 0.1, 0.05); pon(sf.tono(587.33, 1.3, 0.25, 0.5), t1 + 0.05, 0.03)
    pon(sf.whoosh(0.5, 1600, 700, 0.5, 4), INI[K_TAB_FIN] + 0.1, 0.035)              # vuelta al ANTES
    td = o2t(K_DIF, T_DIF); pon(sf.destello(1.0, 8), td - 0.05, 0.08); pon(sf.tono(739.99, 1.6, 0.3, 0.6), td + 0.85, 0.03)
    pon(sf.whoosh(0.45, 1800, 600, 0.5, 6), INI[K_TAB_FIN + 1] - 0.35, 0.03)
    t2 = INI[K_FIN] + 0.2; pon(sf.whoosh(0.5, 600, 2000, 0.55, 7), t2 - 0.1, 0.05)
    pon(sf.destello(1.0, 8), t2 + 0.95, 0.09); pon(sf.tono(830.61, 1.8, 0.3, 0.7), t2 + 1.85, 0.035)
    pon(sf.whoosh(0.45, 1500, 700, 0.5, 9), INI[K_SON] - 0.4, 0.03)
    pon(sf.acorde([164.81, 246.94, 329.63, 415.30, 493.88], INI[K_SON + 1] - INI[K_SON - 1] + 1.0, 1.2, 1.6), INI[K_SON - 1] - 0.2, 0.05)
    pon(sf.tono(659.25, 1.6, 0.2, 0.6), INI[K_SON] + 0.05, 0.025)                  # la sonrisa final
    L = sf.reverb(L, 1.4, 0.25, 3); R = sf.reverb(R, 1.4, 0.25, 4)
    return np.stack([L, R], 1).astype(np.float32)

MUSICA = 'musica.m4a'          # piano de fondo (src/, aportado por la clínica); se usa 0–52,5 s (al final hay un ruido)
def musica_fondo(voz, sr, nivel=-31.0, lazo=10.0, xf=3.0):
    """Música muy por debajo de la voz: normalizada a ~ −31 LUFS, alargada con un fundido cruzado (vuelve a `lazo` s),
    se aparta unos dB cuando se habla (envolvente de la voz) y se apaga al entrar el final de marca."""
    from scipy.io import wavfile
    tmp = os.path.join(SAL, 'musica_tmp.wav')
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', os.path.join(SRC, MUSICA), '-t', '52.5',
                    '-af', f'loudnorm=I={nivel}:TP=-9:LRA=7,aresample={sr}', '-ac', '2', tmp], check=True)
    _, m = wavfile.read(tmp); os.remove(tmp); m = m.astype(np.float32) / 32768
    n = len(voz); out = m.copy()
    while len(out) < n + sr:                                       # alargar: fundido cruzado hacia `lazo`
        k = int(xf * sr); seg = m[int(lazo * sr):]; r = np.linspace(0, 1, k)[:, None]
        out = np.vstack([out[:-k], out[-k:] * (1 - r) + seg[:k] * r, seg[k:]])
    out = out[:n]
    # ducking: −4 dB extra mientras hay voz
    env = np.abs(voz[:, 0]); w = int(0.05 * sr); env = np.convolve(env, np.ones(w) / w, 'same')
    from scipy.ndimage import maximum_filter1d, uniform_filter1d
    hay = uniform_filter1d(maximum_filter1d((env > 0.02).astype(np.float32), int(0.4 * sr)), int(0.3 * sr))
    g = 1 - 0.37 * hay
    t = np.arange(n) / sr; g *= np.clip(t / 1.0, 0, 1) * np.clip((T_CART + 0.6 - t) / 1.6, 0, 1)   # entrada y salida
    return out * g[:, None]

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
SR_DIR = os.path.join(SRC, 'seg_sr')                     # fotogramas ampliados con IA (--superres), si existen
def superres(modelo, mezcla=0.8):
    """Amplía cada fotograma de los tramos 540×960 → 1080×1920 con Real-ESRGAN general x4v3 (ONNX, BSD-3) y lo mezcla
    al 80 % con un Lanczos para que la piel no quede «pintada». Reanudable: salta los que ya existen."""
    import onnxruntime as ort
    ses = ort.InferenceSession(modelo); nom = ses.get_inputs()[0].name
    for k in range(len(CORTES)):
        d, o = os.path.join(SEG_DIR, '%02d' % k), os.path.join(SR_DIR, '%02d' % k); os.makedirs(o, exist_ok=True)
        for f_ in sorted(os.listdir(d)):
            dst = os.path.join(o, f_)
            if os.path.exists(dst): continue
            fr = Image.open(os.path.join(d, f_)).convert('RGB')
            y = ses.run(None, {nom: (np.asarray(fr, np.float32) / 255).transpose(2, 0, 1)[None]})[0][0]
            sr = Image.fromarray((np.clip(y.transpose(1, 2, 0), 0, 1) * 255 + 0.5).astype(np.uint8)).resize((W, H), Image.LANCZOS)
            Image.blend(fr.resize((W, H), Image.LANCZOS), sr, mezcla).save(dst + '.tmp.png', compress_level=1); os.replace(dst + '.tmp.png', dst)
        print('tramo', k, 'listo', flush=True)

def superres_cara(modelo, detector, mezcla=0.85, marco=1.6):
    """Mejora solo el rostro: Real-ESRGAN general x4v3 (ONNX, BSD-3) sobre un recorte que sigue la cara (YuNet, suavizado
    por tramo), mezclado al 85 % con bordes difuminados sobre el fotograma ampliado con Lanczos. El resto, intacto.
    Reanudable: salta los fotogramas que ya existen en src/seg_sr/."""
    import cv2, onnxruntime as ort
    from scipy.ndimage import uniform_filter1d
    ses = ort.InferenceSession(modelo); nom = ses.get_inputs()[0].name
    for k in range(len(CORTES)):
        d, o = os.path.join(SEG_DIR, '%02d' % k), os.path.join(SR_DIR, '%02d' % k); os.makedirs(o, exist_ok=True)
        fs = sorted(os.listdir(d)); im0 = cv2.imread(os.path.join(d, fs[0])); h, w = im0.shape[:2]
        det = cv2.FaceDetectorYN_create(detector, '', (w, h), 0.6); cajas = []
        for f_ in fs:
            _, r = det.detect(cv2.imread(os.path.join(d, f_)))
            cajas.append(r[0][:4] if r is not None else (cajas[-1] if cajas else (w * 0.3, h * 0.1, w * 0.4, h * 0.25)))
        c = np.array(cajas, float); cx = uniform_filter1d(c[:, 0] + c[:, 2] / 2, 9, mode='nearest')
        cy = uniform_filter1d(c[:, 1] + c[:, 3] / 2, 9, mode='nearest'); lado = np.percentile(np.maximum(c[:, 2], c[:, 3]), 90) * marco
        e = 36; m = np.zeros((int(lado * 2.3), int(lado * 2)), np.float32)
        for j, f_ in enumerate(fs):
            dst = os.path.join(o, f_)
            if os.path.exists(dst): continue
            src = cv2.imread(os.path.join(d, f_)); up = cv2.resize(src, (W, H), interpolation=cv2.INTER_LANCZOS4)
            x0, y0 = int(max(0, cx[j] - lado / 2)), int(max(0, cy[j] - lado * 0.55)); x1, y1 = int(min(w, x0 + lado)), int(min(h, y0 + lado * 1.15))
            cr = src[y0:y1, x0:x1][:, :, ::-1].astype(np.float32) / 255
            y = ses.run(None, {nom: cr.transpose(2, 0, 1)[None]})[0][0].transpose(1, 2, 0)
            sr = cv2.resize((np.clip(y, 0, 1) * 255)[:, :, ::-1], ((x1 - x0) * 2, (y1 - y0) * 2), interpolation=cv2.INTER_AREA)
            mk = np.zeros(sr.shape[:2], np.float32); mk[e:-e, e:-e] = 1; mk = cv2.GaussianBlur(mk, (0, 0), 16)[:, :, None] * mezcla
            base = up[y0 * 2:y1 * 2, x0 * 2:x1 * 2].astype(np.float32)
            up[y0 * 2:y1 * 2, x0 * 2:x1 * 2] = (base * (1 - mk) + sr * mk).clip(0, 255).round().astype(np.uint8)
            cv2.imwrite(dst + '.tmp.png', up, [cv2.IMWRITE_PNG_COMPRESSION, 1]); os.replace(dst + '.tmp.png', dst)
        print('tramo', k, 'listo', flush=True)

def video(t):
    k = tramo_de(t); d = os.path.join(SEG_DIR, '%02d' % k); n = len(os.listdir(d))
    i = min(n, int(round((t - INI[k]) * FPS)) + 1); dsr = os.path.join(SR_DIR, '%02d' % k, '%04d.png' % i)
    con_sr = os.path.exists(dsr)
    fr = Image.open(dsr if con_sr else os.path.join(d, '%04d.png' % i)).convert('RGB')
    z = ZOOM[k % 2]; fw, fh = round(W * z), round(H * z)
    im = fr.resize((fw, fh), Image.LANCZOS)
    x0 = (fw - W) // 2; y0 = round((fh - H) * 0.30)              # el zoom se centra en la cara (tercio superior)
    im = im.crop((x0, y0, x0 + W, y0 + H))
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
    gancho(im, t)
    logo(im, t)
    ventana_antes(im, t)
    antes_despues(im, t)
    subtitulo(im, t)
    return im.convert('RGB')

def main():
    args = sys.argv[1:]
    if args and args[0] == '--preparar': preparar(); return
    if args and args[0] == '--superres': superres(args[1]); return
    if args and args[0] == '--cara': superres_cara(args[1], args[2]); return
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
    a += sfx_testimonio(len(a))
    a += musica_fondo(a, sr)
    wavfile.write(os.path.join(SAL, 'audio_final.wav'), sr, (np.clip(a, -1, 1) * 32767).astype(np.int16))
    fr = os.path.join(SAL, 'fr'); os.makedirs(fr, exist_ok=True)
    for f_ in os.listdir(fr): os.remove(os.path.join(fr, f_))
    N = int(round(END * FPS)); k = 4; paso = (N + k - 1) // k
    ps = [subprocess.Popen([sys.executable, __file__, '--rango', str(i * paso), str(min(N, (i + 1) * paso))]) for i in range(k)]
    for p in ps: p.wait()
    out = os.path.join(SAL, NOMBRE + '.mp4'); tmp = out + '.tmp.mp4'
    # máxima calidad, sin tope de bitrate ni de tamaño (CRF 8: sin pérdida visible; cabe en el límite de envío de 400 MB); la imagen del original tal cual
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-framerate', str(FPS), '-i', os.path.join(fr, 'f%05d.png'),
                    '-i', os.path.join(SAL, 'audio_final.wav'),
                    '-vf', 'scale=in_range=pc:out_color_matrix=bt709:out_range=tv:flags=accurate_rnd+full_chroma_int,format=yuv420p',
                    '-c:v', 'libx264', '-preset', 'slower', '-crf', '8', '-tune', 'film', '-profile:v', 'high', '-level', '5.1',
                    '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-color_range', 'tv',
                    '-c:a', 'aac', '-b:a', '320k', '-ar', '48000', '-shortest', tmp], check=True)
    for f_ in os.listdir(SAL):
        if f_.startswith('pase'): os.remove(os.path.join(SAL, f_))
    # BT.709 solo dentro del vídeo, sin caja «colr» (igual que los originales: el iPhone no le aplica gestión de color)
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', tmp, '-c', 'copy', '-color_primaries', 'unknown',
                    '-color_trc', 'unknown', '-colorspace', 'unknown', '-movflags', '+faststart', out], check=True)
    os.remove(tmp); print('listo', out, f'{END:.1f} s')

if __name__ == '__main__':
    main()
