"""Reel «Blanqueamiento» v2 (~45 s, estilo Visualait, Dr. Martín Aguirre).

Audio: Blanco.mp3 (ElevenLabs) de principio a fin. Avatar HeyGen en silencio, en dos tramos con los
labios llevados palabra a palabra a la voz: pantalla partida (antes/después arriba, plano medio abajo) y avatar
grande. El resto, animaciones sobre la voz. Rótulos Novalis (caja blanca, borde #0A7FD9, letra negra redondeada).
SDR BT.709 en todo el proceso (sin conversiones de color).

Material fuera del repositorio: videos/blanqueamiento/src/caso (antes.png, despues.png) y
videos/blanqueamiento/src/v2 (voz3.mp3 = Blanco.mp3, heygen.mov → fr/ a 30 fps y mask/ con rembg).

Uso (desde novalis-videos/):
  python3 scripts/casos/explicativo_blanqueamiento_v2.py --todo        # render + mp4 + srt
  python3 scripts/casos/explicativo_blanqueamiento_v2.py --ver 1 8 17  # fotogramas sueltos en <SALIDA>/prev
"""
import json, math, os, subprocess, sys
from PIL import Image, ImageDraw, ImageFont

# Esta versión de Pillow ignora la transparencia del color en el texto: el texto con alfa
# se dibuja aquí como máscara y se funde, para que los fundidos de textos funcionen.
_text_orig = ImageDraw.ImageDraw.text
def _text_alfa(self, xy, text, fill=None, font=None, anchor=None, *a, **kw):
    if fill is None or not isinstance(fill, tuple) or len(fill) != 4 or fill[3] >= 255:
        return _text_orig(self, xy, text, fill, font, anchor, *a, **kw)
    if fill[3] <= 0: return
    im = self._image
    x0, y0, x1, y1 = [int(v) for v in ImageDraw.Draw(Image.new('L', (1, 1))).textbbox(xy, text, font=font, anchor=anchor)]
    x0, y0 = max(0, x0 - 2), max(0, y0 - 2); x1, y1 = min(im.width, x1 + 2), min(im.height, y1 + 2)
    if x1 <= x0 or y1 <= y0: return
    m = Image.new('L', (x1 - x0, y1 - y0), 0)
    _text_orig(ImageDraw.Draw(m), (xy[0] - x0, xy[1] - y0), text, 255, font, anchor, *a, **kw)
    m = m.point(lambda v: v * fill[3] // 255)
    im.paste(fill[:3] + ((255,) if im.mode == 'RGBA' else ()), (x0, y0, x1, y1), m)
ImageDraw.ImageDraw.text = _text_alfa

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.normpath(os.path.join(AQUI, '../..'))
SAL = os.environ.get('SALIDA', os.path.join(RAIZ, 'videos/blanqueamiento-v2'))
FD = os.path.join(RAIZ, 'assets/fuentes/')
NOMBRE = 'blanqueamiento-v2' + ('-60fps' if os.environ.get('FPS') == '60' else '')
W, H = 1080, 1920
FPS = int(os.environ.get('FPS', '30'))   # FPS=60: versión a 60 fps (avatar extraído a 60 en fr60/ y mask60/)
WH = (255, 255, 255); AMB = (255, 193, 69); SUBC = (225, 235, 250); PILL = (40, 65, 105); BADGE = (52, 82, 128)

_fc = {}
def F(n, s):
    k = (n, s)
    if k not in _fc: _fc[k] = ImageFont.truetype(FD + n, s)
    return _fc[k]
SM = 'SpaceMono-Bold.woff'
fCap = F('MPLUSRounded1c-Medium.woff', 40)

def ease(x): x = max(0, min(1, x)); return x * x * (3 - 2 * x)
def ph(t, a, b): return ease((t - a) / (b - a)) if b > a else float(t >= a)
def lerp(a, b, u): return a + (b - a) * u

BG = Image.new('RGB', (W, H)); _d = ImageDraw.Draw(BG)
for y in range(H):
    u = y / H; _d.line([(0, y), (W, y)], fill=tuple(int(a * (1 - u) + b * u) for a, b in zip((108, 142, 180), (84, 116, 156))))

SRC0 = os.path.join(RAIZ, 'videos/blanqueamiento/src')
# ------------------------------------------------------------------ dibujo con supermuestreo
K = 2
HH = 1240   # alto de la zona del esquema (por encima de la leyenda)
def S(p): return (p[0] * K, p[1] * K)
def A(a): return int(255 * max(0, min(1, a)))

def catmull(pts, closed=False, n=8):
    P_ = list(pts)
    if closed: P_ = [P_[-1]] + P_ + [P_[0], P_[1]]
    else: P_ = [P_[0]] + P_ + [P_[-1]]
    out = []
    for i in range(1, len(P_) - 2):
        p0, p1, p2, p3 = P_[i - 1], P_[i], P_[i + 1], P_[i + 2]
        for k in range(n):
            t = k / n; t2 = t * t; t3 = t2 * t
            out.append(tuple(0.5 * ((2 * p1[j]) + (-p0[j] + p2[j]) * t + (2 * p0[j] - 5 * p1[j] + 4 * p2[j] - p3[j]) * t2
                                    + (-p0[j] + 3 * p1[j] - 3 * p2[j] + p3[j]) * t3) for j in (0, 1)))
    out.append(P_[-2])
    return out

def pline(d, pts, col, a, w=4):
    if a > 0 and len(pts) > 1: d.line([S(p) for p in pts], fill=col + (A(a),), width=int(w * K), joint='curve')

def dpath(d, pts, col, a, w=3, on=14, off=10):
    """Línea discontinua a lo largo de una polilínea (por longitud de arco)."""
    if a <= 0: return
    pos = 0.0; draw = True; left = on; cur = [pts[0]]
    for p, q in zip(pts, pts[1:]):
        L = math.dist(p, q); s = 0.0
        while L - s > 1e-6:
            step = min(left, L - s); s += step; left -= step
            pt = (p[0] + (q[0] - p[0]) * s / L, p[1] + (q[1] - p[1]) * s / L)
            if draw: cur.append(pt)
            if left <= 1e-6:
                if draw and len(cur) > 1: d.line([S(c) for c in cur], fill=col + (A(a),), width=int(w * K))
                draw = not draw; left = on if draw else off; cur = [pt]
    if draw and len(cur) > 1: d.line([S(c) for c in cur], fill=col + (A(a),), width=int(w * K))

def dring(d, c, rx, ry, col, a, w=4, seg=44):
    if a <= 0: return
    for i in range(0, seg, 2):
        a0 = 2 * math.pi * i / seg; a1 = 2 * math.pi * (i + 1) / seg
        d.line([S((c[0] + rx * math.cos(a0), c[1] + ry * math.sin(a0))), S((c[0] + rx * math.cos(a1), c[1] + ry * math.sin(a1)))],
               fill=col + (A(a),), width=int(w * K))

def badge(d, c, n, r, col, a):
    if a <= 0: return
    d.ellipse([S((c[0] - r, c[1] - r)), S((c[0] + r, c[1] + r))], fill=BADGE + (A(a * 0.95),), outline=col + (A(a),), width=int(max(2, r // 8) * K))
    d.text(S(c), str(n), font=F(SM, int(r * 1.15 * K)), fill=col + (A(a),), anchor='mm')

def arrow(d, p, q, col, a, w=5, hs=18):
    if a <= 0: return
    pline(d, [p, q], col, a, w)
    ang = math.atan2(q[1] - p[1], q[0] - p[0])
    d.polygon([S(q), S((q[0] - hs * math.cos(ang - 0.5), q[1] - hs * math.sin(ang - 0.5))),
               S((q[0] - hs * math.cos(ang + 0.5), q[1] - hs * math.sin(ang + 0.5)))], fill=col + (A(a),))

def label(d, anchor_pt, Q, title, sub, col, a):
    """Pastilla azul translúcida (TÍTULO + subtítulo) unida por una línea fina al punto."""
    if a <= 0: return
    fT, fS = F(SM, 26 * K), F(SM, 20 * K)
    Qs = S(Q); bb = d.textbbox(Qs, title, font=fT, anchor='ma'); bb2 = d.textbbox((Qs[0], Qs[1] + 36 * K), sub, font=fS, anchor='ma')
    box = [min(bb[0], bb2[0]) - 16 * K, bb[1] - 12 * K, max(bb[2], bb2[2]) + 16 * K, bb2[3] + 12 * K]
    if anchor_pt:
        ax, ay = S(anchor_pt); tx = min(max(ax, box[0] + 20 * K), box[2] - 20 * K)
        ty = box[1] if ay < box[1] else box[3]
        d.line([(ax, ay), (tx, ty)], fill=col + (A(a * 0.9),), width=3 * K)
        d.ellipse([ax - 6 * K, ay - 6 * K, ax + 6 * K, ay + 6 * K], fill=col + (A(a),))
    d.rounded_rectangle(box, radius=10 * K, fill=PILL + (A(a * 0.85),))
    d.text(Qs, title, font=fT, fill=col + (A(a),), anchor='ma')
    d.text((Qs[0], Qs[1] + 36 * K), sub, font=fS, fill=SUBC + (A(a),), anchor='ma')

def tag(d, txt, y, a, col=WH):
    if a > 0 and txt: d.text((W // 2, y), txt, font=F(SM, 30), fill=col + (A(a),), anchor='ma')

def caption(im, txt, a, y=1700):
    if a <= 0 or not txt: return
    d = ImageDraw.Draw(im, 'RGBA'); lines = []; cur = ''
    for w_ in txt.split():
        if len(cur) + len(w_) + 1 > 30 and cur: lines.append(cur); cur = w_
        else: cur = (cur + ' ' + w_).strip()
    lines.append(cur)
    for i, l in enumerate(lines):
        yy = y + i * 58; bb = d.textbbox((W // 2, yy), l, font=fCap, anchor='ma')
        d.rounded_rectangle([bb[0] - 16, bb[1] - 8, bb[2] + 16, bb[3] + 12], radius=10, fill=(30, 50, 85, int(200 * a)))
        d.text((W // 2, yy), l, font=fCap, fill=WH + (int(255 * a),), anchor='ma')

def legend(d, items, y0, t, step=82):
    """Cadena / leyenda numerada acumulativa: (título, subtítulo|None, color, instante)."""
    for i, (tt, sub, col, ts) in enumerate(items):
        aa = ph(t, ts, ts + 0.5)
        if aa <= 0: continue
        yy = y0 + i * step + int((1 - aa) * 14)
        nxt = items[i + 1][3] if i + 1 < len(items) else None
        if nxt is not None and t > nxt:
            d.line([(110, yy + 50), (110, yy + step - 4)], fill=WH + (int(150 * aa),), width=3)
        bd = ImageDraw.Draw(d._image, 'RGBA')
        bd.ellipse([84, yy, 136, yy + 52], fill=BADGE + (int(240 * aa),), outline=col + (int(255 * aa),), width=3)
        bd.text((110, yy + 26), str(i + 1), font=F(SM, 28), fill=col + (int(255 * aa),), anchor='mm')
        d.text((160, yy - 2 + (0 if sub else 8)), tt, font=F(SM, 30), fill=col + (int(255 * aa),))
        if sub: d.text((160, yy + 38), sub, font=F(SM, 23), fill=SUBC + (int(235 * aa),))

# ------------------------------------------------------------------ esquema dental

# ------------------------------------------------------------------ diente (vista frontal de un incisivo superior)
# contorno unitario: y = 0 ápice de la raíz, y = 1 borde incisal; x en fracciones de la altura
_DT = [(0.0, 0.0), (0.06, 0.03), (0.11, 0.15), (0.15, 0.32), (0.17, 0.50), (0.21, 0.58), (0.24, 0.70), (0.245, 0.82),
       (0.235, 0.93), (0.21, 0.99), (0.10, 1.005), (0.0, 1.0)]
_DT = _DT + [(-x, y) for x, y in reversed(_DT[:-1])]
_ESM = [(0.165, 0.52), (0.19, 0.60), (0.205, 0.71), (0.21, 0.82), (0.20, 0.92), (0.18, 0.96), (0.09, 0.975), (0.0, 0.97)]
_ESM = _ESM + [(-x, y) for x, y in reversed(_ESM[:-1])]
_PULPA = [(0.0, 0.04), (0.025, 0.2), (0.04, 0.45), (0.07, 0.62), (0.05, 0.70), (0.0, 0.71)]
_PULPA = _PULPA + [(-x, y) for x, y in reversed(_PULPA[:-1])]

def diente(d, cx, top, h, a, esm=0.0, col_esm=WH):
    """Incisivo de líneas blancas: contorno, límite del esmalte discontinuo y pulpa."""
    if a <= 0: return
    tr = lambda pts: [(cx + x * h, top + y * h) for x, y in pts]
    out = catmull(tr(_DT), closed=True)
    d.polygon([S(p) for p in out], fill=WH + (A(a * 0.10),))
    pline(d, out + [out[0]], WH, a, 4)
    pline(d, [(cx - 0.17 * h, top + 0.5 * h), (cx + 0.17 * h, top + 0.5 * h)], WH, a * 0.35, 2)   # cuello
    dpath(d, catmull(tr(_ESM)), col_esm if esm > 0 else WH, a * (0.55 + 0.45 * esm), 3, 12, 9)
    if esm > 0:   # el esmalte se resalta como una capa
        crown = [p for p in out if p[1] > top + 0.5 * h]
        pline(d, crown, col_esm, a * esm, 7)
    pline(d, catmull(tr(_PULPA)) + [tr(_PULPA)[0]], WH, a * 0.45, 2)

# ------------------------------------------------------------------ fotos
SRC = SRC0
_C = {}
def _foto(n):
    """antes.png tal cual; despues.png llevado a la posición y escala del antes (línea media y bordes
    incisales de los centrales alineados)."""
    if n not in _C:
        im = Image.open(os.path.join(SRC, 'caso', n + '.png')).convert('RGB')
        if n == 'despues':
            s_ = 350 / 465; sm = im.resize((round(im.width * s_), round(im.height * s_)), Image.LANCZOS)
            c = Image.new('RGB', (1280, 820)); c.paste(sm, (round(645 - 965 * s_), round(325 - 550 * s_))); im = c
        _C[n] = im
    return _C[n]

def _carta(img, cw, ch, cx, cy, zoom):
    """Recorte de img con la proporción cw:ch, centrado en (cx, cy) (fracciones) y con zoom."""
    w, h = img.size; r = cw / ch; sw = w / zoom; sh = sw / r
    if sh > h / zoom: sh = h / zoom; sw = sh * r
    x0 = min(max(0, cx * w - sw / 2), w - sw); y0 = min(max(0, cy * h - sh / 2), h - sh)
    return img.resize((cw, ch), Image.LANCZOS, box=(x0, y0, x0 + sw, y0 + sh)), (x0, y0, sw / cw)

def _pegar(im, c, x, y, rad=34, a=1.0):
    m = Image.new('L', c.size, 0); ImageDraw.Draw(m).rounded_rectangle([0, 0, c.width - 1, c.height - 1], rad, fill=int(255 * a))
    im.paste(c, (x, y), m)

def _pill(d, xy, txt, col, a, fs=26):
    if a <= 0: return
    f = F(SM, fs); w = d.textlength(txt, font=f) + 44; x, y = xy
    d.rounded_rectangle([x - w / 2, y - 26, x + w / 2, y + 26], 26, fill=PILL + (int(215 * a),), outline=col + (int(255 * a),), width=2)
    d.text((x, y), txt, font=f, fill=col + (int(255 * a),), anchor='mm')

def _sobre(im, ov):
    im = im.convert('RGBA'); im.alpha_composite(ov.resize((W, H), Image.LANCZOS)); return im.convert('RGB')
def _escala(im, t, u, a):
    """Barra de color A2 (amarillo) → 0M2 (blanco) con el marcador que se desliza, estela, contador
    de tonos y destello al llegar."""
    if a <= 0: return im
    ov = Image.new('RGBA', (W * K, H * K)); d = ImageDraw.Draw(ov)
    x0, x1, y = BAR_X0, BAR_X1, BAR_Y; hh = 26
    for i in range(x0, x1, 2):            # degradado
        v = (i - x0) / (x1 - x0); c = tuple(int(lerp(p_, q_, v)) for p_, q_ in zip(C_A2, C_0M2))
        d.line([S((i, y - hh)), S((i, y + hh))], fill=c + (A(a),), width=2 * K + 1)
    m = Image.new('L', (W * K, H * K), 0)
    ImageDraw.Draw(m).rounded_rectangle([S((x0, y - hh)), S((x1, y + hh))], hh * K, fill=255)
    ov.putalpha(Image.composite(ov.getchannel('A'), Image.new('L', ov.size, 0), m))
    d = ImageDraw.Draw(ov)
    d.rounded_rectangle([S((x0, y - hh)), S((x1, y + hh))], hh * K, outline=WH + (A(a * 0.9),), width=2 * K)
    for k_ in range(7):                   # 6 tonos = 7 marcas
        xx = lerp(x0 + 30, x1 - 30, k_ / 6); pas = u * 6 >= k_ - 0.01
        d.line([S((xx, y + hh + 10)), S((xx, y + hh + 26))], fill=(AMB if pas and u > 0 else WH) + (A(a * 0.8),), width=3 * K)
    xm = lerp(x0 + 30, x1 - 30, u)
    if 0 < u < 1:                         # estela
        for q in range(14):
            xt = xm - q * 14
            if xt < x0 + 30: break
            r = 18 - q; d.ellipse([S((xt - r, y - r)), S((xt + r, y + r))], fill=AMB + (A(a * 0.35 * (1 - q / 14)),))
    r = 30 * (1 + 0.15 * math.sin(math.pi * u))
    d.ellipse([S((xm - r - 8, y - r - 8)), S((xm + r + 8, y + r + 8))], fill=AMB + (A(a * 0.25),))
    d.ellipse([S((xm - r, y - r)), S((xm + r, y + r))], fill=tuple(int(lerp(p_, q_, u)) for p_, q_ in zip(C_A2, C_0M2)) + (A(a),),
              outline=AMB + (A(a),), width=5 * K)
    arrow(d, (x0 + 110, y - 112), (x1 - 175, y - 112), WH, a * 0.7 * ph(u, 0.0, 0.2), 3, 16)
    if u >= 1:                            # destello en 0M2
        e = (t - _escala.t_fin); sp = max(0, min(1, e / 0.7))
        for k_ in range(12):
            ang = 2 * math.pi * k_ / 12; r0, r1 = 40 + 40 * sp, 60 + 70 * sp
            pline(d, [(xm + r0 * math.cos(ang), y + r0 * math.sin(ang)), (xm + r1 * math.cos(ang), y + r1 * math.sin(ang))], WH, a * (1 - sp), 3)
    im = _sobre(im, ov); dd = ImageDraw.Draw(im, 'RGBA'); fA = F('Anton-Regular.woff', 74)
    dd.text((x0, y - 150), 'A2', font=fA, fill=C_A2 + (A(a),), anchor='la')
    dd.text((x1, y - 150), '0M2', font=fA, fill=C_0M2 + (A(a * (0.5 + 0.5 * u)),), anchor='ra')
    n = int(min(6, u * 6 + 0.01))
    if u > 0:
        sc = 1 + 0.18 * math.sin(math.pi * ((u * 6) % 1)) if u < 1 else 1.0
        fN = F('Anton-Regular.woff', int(120 * sc))
        dd.text((W // 2, y + 140), f'−{n} TONOS', font=fN, fill=AMB + (A(a),), anchor='mm')
    return im
_escala.t_fin = 0.0

# ------------------------------------------------------------------ guion (tiempos de Blanqueamiento_2.mp3)
# (sección, subtítulo, inicio, fin) — inicios de palabra de Blanco.mp3 (src/v2/voz3.mp3) transcritos con faster-whisper; la voz empieza en t = 0.
GUION = [
    ('av1', 'Seis tonos más blanco en solo un mes.', 0.00, 2.40),
    ('av1', '¿Y el esmalte?', 2.80, 3.40),
    ('av1', '¿Se ha desgastado?', 3.46, 4.60),
    ('como', 'Mira lo que pasa dentro del diente.', 5.04, 6.48),
    ('como', 'El gel entra por los poros naturales del esmalte,', 7.06, 9.60),
    ('como', 'llega a las manchas que lo oscurecen', 9.92, 11.70),
    ('como', 'y las rompe en partículas tan pequeñas que dejan de verse.', 11.78, 15.30),
    ('av2', 'Por eso no desgasta.', 15.64, 17.00),
    ('av2', 'El esmalte sigue ahí:', 17.36, 18.50),
    ('av2', 'cambia el color, no la estructura.', 18.78, 20.60),
    ('peligro', 'Lo peligroso es otra cosa:', 21.08, 22.40),
    ('peligro', 'blanquear sin una revisión.', 22.78, 24.50),
    ('peligro', 'Si hay una caries o un empaste en mal estado,', 24.96, 27.30),
    ('peligro', 'el gel puede empeorarlo.', 27.58, 28.90),
    ('pasos', 'Por eso primero revisamos,', 29.30, 30.90),
    ('pasos', 'después pautamos las férulas', 31.34, 32.80),
    ('pasos', 'y te vemos cada 15 días.', 32.86, 34.50),
    ('pasos', 'Así pasamos del A2 al 0M2.', 35.10, 37.20),
    ('cierre', 'Guarda este vídeo por si estás pensando en tener los dientes más blancos.', 37.90, 41.30),
    ('cierre', 'Y si quieres una valoración personal, llámanos o escríbenos.', 41.66, 44.84),
]
TIEMPOS = [(a, b) for _, _, a, b in GUION]
ROT = {'av1': ('6 TONOS', 'MÁS BLANCO'), 'como': ('ROMPE LA MANCHA', 'NO EL DIENTE'), 'av2': ('CAMBIA EL COLOR', 'NO LA ESTRUCTURA'),
       'peligro': ('EL RIESGO', 'NO REVISAR ANTES'), 'pasos': ('REVISIÓN · FÉRULAS', 'Y CONTROLES')}
def P(i, f=0.0):
    a, b = TIEMPOS[i]; return a + (b - a) * f
_QI = {}
def Q(k, f=0.0):
    if k not in _QI:
        idx = [i for i, g in enumerate(GUION) if k in g[1]]
        assert len(idx) == 1, f'clave de frase ambigua o inexistente: {k!r}'
        _QI[k] = idx[0]
    return P(_QI[k], f)
def SEC_INI(sec): return P([g[0] for g in GUION].index(sec))
SECS = ['av1', 'como', 'av2', 'peligro', 'pasos', 'cierre']
T_SEC = {s: (0.0 if s == 'av1' else SEC_INI(s) - 0.25) for s in SECS}
FADES = [T_SEC[s] for s in SECS[1:]]
END = TIEMPOS[-1][1] + 1.0

def rotulo(im, txt, a=1.0):
    """Rótulo (propuesta D): Poppins ExtraBold cursiva en mayúsculas; 1.ª línea oscura sobre un bloque ámbar,
    2.ª línea blanca con una sombra suave."""
    if a <= 0 or not txt: return im
    from PIL import ImageFilter
    p1, p2 = txt; fn = 'Poppins-ExtraBoldItalic.woff'; md = ImageDraw.Draw(Image.new('L', (1, 1)))
    def fit(t, s0):
        s_ = s0
        while md.textlength(t, font=F(fn, s_ * K)) > 960 * K: s_ -= 2
        return F(fn, s_ * K)
    f1, f2 = fit(p1, 70), fit(p2, 70)
    w1 = md.textlength(p1, font=f1)
    ov = Image.new('RGBA', (W * K, H * K)); d = ImageDraw.Draw(ov)
    d.rounded_rectangle([(W * K - w1) / 2 - 26 * K, 75 * K, (W * K + w1) / 2 + 26 * K, 165 * K], 14 * K, fill=AMB + (A(a),))
    sh = Image.new('L', ov.size, 0); ImageDraw.Draw(sh).text((W * K // 2, 222 * K), p2, font=f2, fill=255, anchor='mm')
    sh = sh.filter(ImageFilter.GaussianBlur(8 * K)).point(lambda x: min(255, x * 190 * a // 255))
    shl = Image.new('RGBA', ov.size, (10, 25, 50, 0)); shl.putalpha(sh); ov.alpha_composite(shl); d = ImageDraw.Draw(ov)
    d.text((W * K // 2, 120 * K), p1, font=f1, fill=(20, 30, 50, A(a)), anchor='mm')
    d.text((W * K // 2, 218 * K), p2, font=f2, fill=WH + (A(a),), anchor='mm')
    return _sobre(im, ov)

# ------------------------------------------------------------------ avatar HeyGen (src/v2/fr, 30 fps, 1080x1920; en silencio)
AV_DIR = os.path.join(SRC0, 'v2')
_AVN = None
AV_FPS, AV_FR, AV_MK = (60, 'fr60', 'mask60') if FPS == 60 else (30, 'fr', 'mask')
# (voz, avatar): cada palabra de la voz de ElevenLabs llevada a la misma palabra del avatar
SINC1 = [(0.0, 0.0), (0.38, 0.54), (0.72, 0.94), (1.00, 1.06), (1.48, 1.48), (1.64, 1.78), (1.86, 2.06), (2.10, 2.32),
         (2.80, 2.80), (2.96, 3.08), (3.06, 3.20), (3.46, 3.58), (3.90, 4.20), (4.00, 4.32), (4.70, 4.80)]
SINC2 = [(15.64, 4.95), (16.06, 5.58), (16.44, 5.72), (17.00, 6.15), (17.36, 6.45), (17.52, 6.70), (17.88, 7.08), (18.16, 7.30),
         (18.78, 7.56), (19.18, 8.36), (19.84, 8.90), (19.98, 9.30), (20.10, 9.42), (20.60, 10.0)]
def _av_t(t, sc):
    import numpy as np
    xs, ys = zip(*sc)
    if t >= xs[-1]: return min(ys[-1] + (t - xs[-1]), 10.40)
    return float(np.interp(t, xs, ys))

def _av_img(te, masc=False):
    global _AVN
    if _AVN is None: _AVN = len(os.listdir(os.path.join(AV_DIR, AV_FR)))
    i = min(max(int(te * AV_FPS) + 1, 1), _AVN)
    fr_ = Image.open(os.path.join(AV_DIR, f'{AV_FR}/{i:04d}.jpg')).convert('RGB')
    mk = Image.open(os.path.join(AV_DIR, f'{AV_MK}/{i:04d}.png')).convert('L') if masc else None
    return fr_, mk

_CAB = {}
def _cabeza(te):
    """Fila de pantalla de lo alto de la cabeza en el tramo 1 (mediana de ±3 fotogramas, sin saltos)."""
    import numpy as np
    i = min(max(int(te * AV_FPS) + 1, 1), _AVN)
    def top(j):
        if j not in _CAB:
            m = np.array(Image.open(os.path.join(AV_DIR, f'{AV_MK}/{j:04d}.png')).convert('L'))[:, 300:780] > 128
            r = np.where(m.any(1))[0]; _CAB[j] = r[0] if len(r) else 300
        return _CAB[j]
    js = [j for j in range(i - 3, i + 4) if 1 <= j <= _AVN and os.path.exists(os.path.join(AV_DIR, f'{AV_MK}/{j:04d}.png'))]
    return AV1_Y0 + float(np.median([top(j) for j in js])) * AV1_S

AV1_S, AV1_Y0, CORTE1 = 1.15, 610, 1050    # plano medio en la mitad inferior; por encima del corte solo la cabeza
def frame_av1(t):
    from PIL import ImageFilter
    im = BG.copy()
    # antes / después arriba: la cortinilla pasa una vez y se queda
    zoom = 1.08 * (1 + 0.04 * ph(t, 0, T_SEC['como']))
    ca, _ = _carta(_foto('antes'), 940, 400, 0.5, 0.45, zoom); cd, _ = _carta(_foto('despues'), 940, 400, 0.5, 0.45, zoom)
    u = ph(t, 0.25, 1.7); xs = int(940 * (1 - u)); comp = ca.copy()
    if xs < 940: comp.paste(cd.crop((xs, 0, 940, 400)), (xs, 0))
    _pegar(im, comp, 70, 270)
    d = ImageDraw.Draw(im, 'RGBA')
    if 0 < u < 1:
        x = 70 + xs; d.line([x, 270, x, 670], fill=AMB + (255,), width=4)
        d.ellipse([x - 20, 450, x + 20, 490], fill=AMB + (255,))
    _pill(d, (190, 316), 'ANTES', WH, 1 - ph(u, 0.6, 0.9))
    _pill(d, (880, 316), 'DESPUÉS', AMB, ph(u, 0.5, 0.9))
    # avatar
    te1 = _av_t(t, SINC1); fr_, mk = _av_img(te1, True)
    sw, sh_ = int(1080 * AV1_S), int(1920 * AV1_S)
    fr_ = fr_.resize((sw, sh_), Image.LANCZOS); mk = mk.resize((sw, sh_), Image.LANCZOS)
    xo = (W - sw) // 2; c = CORTE1 - AV1_Y0
    al = Image.new('L', fr_.size, 0); al.paste(255, (0, c, sw, sh_))
    al.paste(mk.filter(ImageFilter.MinFilter(3)).filter(ImageFilter.GaussianBlur(1.2)).crop((0, 0, sw, c)), (0, 0))
    fa = fr_.convert('RGBA'); fa.putalpha(al)
    im = im.convert('RGBA'); im.alpha_composite(fa.crop((-xo, 0, -xo + W, min(sh_, H - AV1_Y0))), (0, AV1_Y0)); im = im.convert('RGB')
    # escala A2 → 0M2 compacta entre la foto y el doctor
    ov = Image.new('RGBA', (W * K, H * K)); dd = ImageDraw.Draw(ov)
    y, x0, x1, hh = 730, 250, 830, 18
    for i in range(x0, x1, 2):
        v = (i - x0) / (x1 - x0); col = tuple(int(lerp(p_, q_, v)) for p_, q_ in zip(C_A2, C_0M2))
        dd.line([S((i, y - hh)), S((i, y + hh))], fill=col + (255,), width=2 * K + 1)
    m = Image.new('L', ov.size, 0); ImageDraw.Draw(m).rounded_rectangle([S((x0, y - hh)), S((x1, y + hh))], hh * K, fill=255)
    ov.putalpha(Image.composite(ov.getchannel('A'), Image.new('L', ov.size, 0), m)); dd = ImageDraw.Draw(ov)
    dd.rounded_rectangle([S((x0, y - hh)), S((x1, y + hh))], hh * K, outline=WH + (230,), width=2 * K)
    xm = lerp(x0 + 20, x1 - 20, u); r = 22
    dd.ellipse([S((xm - r, y - r)), S((xm + r, y + r))], fill=tuple(int(lerp(p_, q_, u)) for p_, q_ in zip(C_A2, C_0M2)) + (255,), outline=AMB + (255,), width=4 * K)
    im = _sobre(im, ov); d = ImageDraw.Draw(im, 'RGBA'); fA = F('Anton-Regular.woff', 58)
    d.text((x0 - 24, y), 'A2', font=fA, fill=C_A2 + (255,), anchor='rm')
    d.text((x1 + 24, y), '0M2', font=fA, fill=WH + (255,), anchor='lm')
    n = int(min(6, u * 6 + 0.01))
    if n > 0:   # el contador va justo encima de la cabeza del doctor (sin taparla) y la sigue
        yc = max(798, _cabeza(te1) - 62); fT = F('Anton-Regular.woff', 80); txt_ = f'−{n} TONO' + ('S' if n > 1 else '')
        from PIL import ImageFilter
        sm = Image.new('L', im.size, 0); ImageDraw.Draw(sm).text((W // 2, yc + 4), txt_, font=fT, fill=255, anchor='mm')
        im.paste((10, 25, 50), (0, 0), sm.filter(ImageFilter.GaussianBlur(7)).point(lambda x: x * 150 // 255))
        d = ImageDraw.Draw(im, 'RGBA'); d.text((W // 2, yc), txt_, font=fT, fill=AMB + (255,), anchor='mm')
    return im

def frame_av2(t):
    lt = t - T_SEC['av2']
    fr_, _ = _av_img(_av_t(t, SINC2))
    z = 1.06 + 0.03 * ph(lt, 0, T_SEC['peligro'] - T_SEC['av2'])
    sw, sh_ = int(W * z), int(H * z)
    fr_ = fr_.resize((sw, sh_), Image.LANCZOS)
    return fr_.crop(((sw - W) // 2, int((sh_ - H) * 0.25), (sw - W) // 2 + W, int((sh_ - H) * 0.25) + H))

# ------------------------------------------------------------------ dentro del diente: gel, poros y manchas
BX0, BX1 = 110, 970
GEL0, ESM0, DEN0, BY1 = 600, 670, 1080, 1340
PITCH, ROD = 54, 40
PORES = [BX0 + PITCH * i + ROD + (PITCH - ROD) / 2 for i in range((BX1 - BX0) // PITCH)]
PIG = [(2, 800), (4, 970), (6, 860), (8, 1030), (10, 760), (12, 920), (14, 820), (3, 1160), (9, 1210), (13, 1150)]
_OFF = [(0, 0), (11, -6), (-10, 7), (6, 12), (-7, -11)]

def frame_como(t):
    lt = t - T_SEC['como']; a0 = ph(lt, 0, 0.4)
    k1, k2, k3, k4 = 'Mira lo que pasa', 'El gel entra', 'llega a las manchas', 'y las rompe'
    im = BG.copy(); ov = Image.new('RGBA', (W * K, H * K)); d = ImageDraw.Draw(ov)
    diente(d, 540, 270, 260, a0)
    lu = ph(lt, 0.3, 1.0)
    dring(d, (540, 470), 44, 38, AMB, lu, 4, 30)
    pline(d, [(500, 496), (BX0, GEL0)], WH, lu * 0.5, 2); pline(d, [(580, 496), (BX1, GEL0)], WH, lu * 0.5, 2)
    ab = ph(lt, 0.5, 1.2)
    d.rounded_rectangle([S((BX0, ESM0)), S((BX1, BY1))], 18 * K, fill=WH + (A(ab * 0.06),), outline=WH + (A(ab * 0.8),), width=3 * K)
    dpath(d, [(BX0, DEN0), (BX1, DEN0)], WH, ab * 0.8, 3)
    for i in range((BX1 - BX0) // PITCH):
        x = BX0 + PITCH * i + 7
        d.rounded_rectangle([S((x, ESM0 + 8)), S((x + ROD - 6, DEN0 - 8))], 12 * K, fill=WH + (A(ab * 0.10),), outline=WH + (A(ab * 0.55),), width=2 * K)
    for i in range(6):
        x = BX0 + 70 + i * 150
        dpath(d, [(x, DEN0 + 14), (x + 20, BY1 - 14)], WH, ab * 0.35, 2, 8, 8)
    ga = ph(t, Q(k2, 0.0), Q(k2, 0.3))
    if ga > 0:
        gl = Image.new('RGBA', ov.size); gd = ImageDraw.Draw(gl)
        gd.rounded_rectangle([S((BX0, GEL0)), S((BX1, ESM0 + 4))], 14 * K, fill=(200, 230, 255, A(ga * 0.35)), outline=WH + (A(ga * 0.7),), width=2 * K)
        for j in range(40):
            x = BX0 + 20 + (j * 97) % (BX1 - BX0 - 40); y = GEL0 + 14 + (j * 37) % 44
            gd.ellipse([S((x - 3, y - 3)), S((x + 3, y + 3))], fill=WH + (A(ga * 0.7),))
        ov.alpha_composite(gl); d = ImageDraw.Draw(ov)
    for txt, y in (('gel', (GEL0 + ESM0) / 2), ('esmalte', (ESM0 + DEN0) / 2), ('dentina', (DEN0 + BY1) / 2)):
        aa = ga if txt == 'gel' else ab
        d.text(S((BX1 + 8, y)), txt, font=F(SM, 18 * K), fill=SUBC + (A(aa * 0.9),), anchor='lm')
    # el gel baja por los poros, llega a las manchas y las rompe en partículas que dejan de verse
    t_in, t_rot = Q(k2, 0.3), Q(k4, 0.0); fade_out = 1 - ph(t, Q(k4, 0.6), Q(k4, 1.0))
    for n, (pi, py) in enumerate(PIG):
        px = PORES[pi] if pi < len(PORES) else PORES[-1]
        tb = t_rot + 0.15 * n; b = ph(t, tb, tb + 1.3)
        ts_ = t_in + 0.22 * n; tr_ = max(1.0, (Q(k3, 0.2) + 0.1 * n) - ts_); u = (t - ts_) / tr_
        if 0 <= u <= 1.15:
            yy = lerp(GEL0 + 30, py - 14, min(u, 1)); oa = min(1, u * 5) * (1 - ph(u, 1.0, 1.15))
            d.ellipse([S((px - 7, yy - 7)), S((px + 7, yy + 7))], fill=WH + (A(oa),), outline=(150, 200, 255, A(oa)), width=2 * K)
        pa = ab * fade_out
        if pa <= 0: continue
        col = tuple(int(lerp(c1, c2, b)) for c1, c2 in zip((176, 120, 40), WH))
        for ox, oy in _OFF:
            r = 10 * (1 - 0.6 * b); sx, sy = ox * (1 + 2.6 * b), oy * (1 + 2.6 * b) - 18 * b
            d.ellipse([S((px + sx - r, py + sy - r)), S((px + sx + r, py + sy + r))], fill=col + (A(pa * (1 - 0.75 * b)),))
    pr = ph(t, Q(k2, 0.4), Q(k2, 0.7)) * (1 - ph(t, Q(k3, 0.0), Q(k3, 0.3)))
    dring(d, (PORES[6], (ESM0 + DEN0) / 2), 26, 230, AMB, pr, 4, 50)
    pg = ph(t, Q(k3, 0.2), Q(k3, 0.6)) * (1 - ph(t, Q(k4, 0.0), Q(k4, 0.3)))
    for pi, py in (PIG[2], PIG[8]): dring(d, (PORES[pi], py), 40, 40, AMB, pg, 4, 26)
    labs = [(k1, None, 'ESMALTE AMPLIADO', 'así es por dentro', WH),
            (k2, (PORES[6], DEN0 - 60), 'MICROPOROS', 'el gel entra por ellos', AMB),
            (k3, (PORES[2], 800), 'MANCHAS', 'pigmentos que oscurecen', AMB),
            (k4, (PORES[6], 860), 'SE ROMPEN', 'y dejan de verse', WH)]
    for i, (k, anc, tt, sub, col) in enumerate(labs):
        la = ph(t, Q(k, 0.1), Q(k, 0.4))
        if i + 1 < len(labs): la *= 1 - ph(t, Q(labs[i + 1][0], 0.0), Q(labs[i + 1][0], 0.15))
        if la > 0: label(d, anc, (540, 1420), tt, sub, col, la)
    return _sobre(im, ov)

# ------------------------------------------------------------------ el riesgo: blanquear sin revisión
CARIES = [(607 + (x - 607) * 1.7, 936 + (y - 866) * 1.7) for x, y in [(585, 845), (612, 832), (632, 850), (636, 880), (618, 902), (592, 898), (578, 872)]]
def frame_peligro(t):
    lt = t - T_SEC['peligro']; a0 = ph(lt, 0, 0.4)
    k1, k2, k3, k4 = 'Lo peligroso', 'blanquear sin', 'Si hay una caries', 'el gel puede'
    im = BG.copy(); ov = Image.new('RGBA', (W * K, H * K)); d = ImageDraw.Draw(ov)
    top, h = 340, 760
    diente(d, 540, top, h, a0)
    ca = ph(t, Q(k3, 0.0), Q(k3, 0.25))
    em = ph(t, Q(k3, 0.45), Q(k3, 0.7))
    ga = ph(t, Q(k4, 0.0), Q(k4, 0.25))
    cy = 976   # caries desplazada con el diente (top 340)
    car = [(x, y + 40) for x, y in CARIES]
    if ga > 0:
        crown = [p for p in catmull([(540 + x * h, top + y * h) for x, y in _DT], closed=True) if p[1] > top + 0.52 * h]
        gl = Image.new('RGBA', ov.size); ImageDraw.Draw(gl).polygon([S(p) for p in crown], fill=(200, 230, 255, A(ga * 0.22)))
        ov.alpha_composite(gl); d = ImageDraw.Draw(ov)
    if em > 0:   # empaste viejo con la junta abierta
        ep = [(430, 1010), (470, 990), (495, 1020), (480, 1060), (440, 1065), (420, 1040)]
        d.polygon([S(p) for p in catmull(ep, closed=True)], fill=(190, 200, 210, A(em * 0.85)), outline=WH + (A(em),))
        dpath(d, [(468, 990), (476, 1010), (470, 1030)], (70, 45, 25), em, 3, 6, 4)
        dring(d, (458, 1028), 70, 66, AMB, em * (1 - ga), 4, 30)
    if ca > 0:
        d.polygon([S(p) for p in catmull(car, closed=True)], fill=(70, 45, 25, A(ca * 0.9)), outline=AMB + (A(ca),))
        dring(d, (607, cy), 95, 88, AMB, ca * (1 - ga), 4, 34)
    if ga > 0:
        path = [(600, 960), (585, 890), (565, 840), (548, 810)]
        dpath(d, path, AMB, ga, 4, 10, 8)
        for q in range(4):
            uu = ((t - Q(k4, 0.0)) * 0.6 + q * 0.25) % 1
            px = path[0][0] + (path[-1][0] - path[0][0]) * uu; py = path[0][1] + (path[-1][1] - path[0][1]) * uu
            d.ellipse([S((px - 6, py - 6)), S((px + 6, py + 6))], fill=WH + (A(ga),))
        pu = ph(t, Q(k4, 0.3), Q(k4, 0.7))
        pul = catmull([(540 + x * h, top + y * h) for x, y in _PULPA])
        gl = Image.new('RGBA', ov.size); ImageDraw.Draw(gl).polygon([S(p) for p in pul], fill=AMB + (A(pu * 0.55),))
        ov.alpha_composite(gl); d = ImageDraw.Draw(ov); pline(d, pul + [pul[0]], AMB, pu, 4)
        label(d, (548, 720), (830, 600), 'EMPEORA', 'el problema que ya había', AMB, pu)
    label(d, (650, 1000), (830, 1230), 'CARIES', 'sin tratar', AMB, ca * (1 - ga))
    label(d, (440, 1060), (250, 1230), 'EMPASTE', 'en mal estado', AMB, em * (1 - ga))
    im = _sobre(im, ov); dd = ImageDraw.Draw(im, 'RGBA')
    _pill(dd, (W // 2, 300), 'SIN REVISIÓN PREVIA', AMB, ph(t, Q(k2, 0.3), Q(k2, 0.6)))
    return im

# ------------------------------------------------------------------ pasos: revisión, férulas, controles y el caso real
CX0, CY0, CW, CH = 70, 290, 940, 500
TAB_A = (636, 445); TAB_D = (576, 440)
def frame_pasos(t):
    lt = t - T_SEC['pasos']; a0 = ph(lt, 0, 0.4); kr = 'Así pasamos'
    zoom = 1.0 * (1 + 0.04 * ph(lt, 0, END - T_SEC['pasos']))
    ca, (x0, y0, k) = _carta(_foto('antes'), CW, CH, 0.5, 0.5, zoom); cd, _ = _carta(_foto('despues'), CW, CH, 0.5, 0.5, zoom)
    u = ph(t, Q(kr, 0.15), Q(kr, 0.8)); _escala.t_fin = Q(kr, 0.8)
    xs = int(CW * (1 - u)); comp = ca.copy()
    if xs < CW: comp.paste(cd.crop((xs, 0, CW, CH)), (xs, 0))
    im = BG.copy(); _pegar(im, comp, CX0, CY0)
    m = lambda ox, oy: (CX0 + (ox - x0) / k, CY0 + (oy - y0) / k)
    ov = Image.new('RGBA', (W * K, H * K)); d = ImageDraw.Draw(ov)
    dring(d, m(*TAB_A), 100, 130, C_A2, ph(t, Q(kr, 0.0), Q(kr, 0.15)) * (1 - ph(u, 0.0, 0.3)), 4, 50)
    dring(d, m(*TAB_D), 100, 130, AMB, ph(u, 0.7, 1.0), 4, 50)
    im = _sobre(im, ov); dd = ImageDraw.Draw(im, 'RGBA')
    if 0 < u < 1:
        x = CX0 + xs; dd.line([x, CY0, x, CY0 + CH], fill=AMB + (255,), width=4)
        dd.ellipse([x - 22, CY0 + CH / 2 - 22, x + 22, CY0 + CH / 2 + 22], fill=AMB + (255,))
    _pill(dd, (CX0 + 120, CY0 + 50), 'ANTES', WH, a0 * (1 - ph(u, 0.6, 0.9)))
    _pill(dd, (CX0 + CW - 150, CY0 + 50), 'DESPUÉS', AMB, ph(u, 0.5, 0.9))
    lg = 1 - ph(t, Q(kr, 0.0), Q(kr, 0.15))
    if lg > 0:
        tmp = Image.new('RGBA', (W, H)); td = ImageDraw.Draw(tmp)
        legend(td, [('REVISIÓN', 'caries, encías y empastes', AMB, Q('Por eso primero', 0.3)),
                    ('FÉRULAS', 'pautadas en consulta', WH, Q('después pautamos', 0.4)),
                    ('CONTROLES', 'cada 15 días', AMB, Q('y te vemos', 0.5))], 900, t, step=110)
        if lg < 1: tmp.putalpha(tmp.getchannel('A').point(lambda v: int(v * lg)))
        im = im.convert('RGBA'); im.alpha_composite(tmp); im = im.convert('RGB')
    im = _escala(im, t, u, ph(t, Q(kr, 0.0), Q(kr, 0.15)))
    return im

C_A2, C_0M2 = (238, 196, 92), (255, 255, 255)
BAR_X0, BAR_X1, BAR_Y = 150, 930, 1060

# ------------------------------------------------------------------ cierre
def frame_cierre(t):
    im = BG.copy(); d = ImageDraw.Draw(im, 'RGBA'); lt = t - T_SEC['cierre']
    la = ph(lt, 0.2, 1.4)
    lg = LOGO.copy(); lg.putalpha(lg.getchannel('A').point(lambda v: int(v * la)))
    im.paste(lg, ((W - LOGO.width) // 2, 400 + int(14 * (1 - la))), lg)
    _pill(d, (W // 2, 700), 'GUARDA ESTE VÍDEO', AMB, ph(t, Q('Guarda', 0.0), Q('Guarda', 0.15)), 30)
    a2 = ph(t, Q('Y si quieres', 0.0), Q('Y si quieres', 0.2)); a3 = ph(t, Q('Y si quieres', 0.55), Q('Y si quieres', 0.75))
    d.text((W // 2, 820), '¿Quieres una valoración personal?', font=fCap, fill=WH + (A(a2),), anchor='ma')
    d.text((W // 2, 900), 'LLÁMANOS O ESCRÍBENOS', font=F(SM, 28), fill=SUBC + (A(a3),), anchor='ma')
    fN = F('Anton-Regular.woff', 120); grs = ['681', '366', '800']; gap = 34
    bbs = [d.textbbox((0, 0), g, font=fN) for g in grs]; ws = [b[2] - b[0] for b in bbs]; x = (W - sum(ws) - gap * 2) / 2
    t_ph = Q('Y si quieres', 0.6)
    for i, (g, wg) in enumerate(zip(grs, ws)):
        t0 = t_ph + 0.35 * i; ag = ph(t, t0, t0 + 0.25)
        if ag <= 0: x += wg + gap; continue
        u = max(0, min(1, (t - t0) / 0.45)); sc = 1 + 0.22 * math.sin(math.pi * u)
        gi = Image.new('RGBA', (int(wg) + 40, 190)); ImageDraw.Draw(gi).text((20 - bbs[i][0], 10), g, font=fN, fill=AMB + (int(255 * ag),))
        gi = gi.resize((int(gi.width * sc), int(gi.height * sc)), Image.LANCZOS)
        im.paste(gi, (int(x + wg / 2 - gi.width / 2), int(1060 - gi.height / 2)), gi); x += wg + gap
    al = ph(lt, 0.4, 1.0); fl = F(SM, 24)
    for yy, l in ((1500, 'Contenido informativo. No sustituye la'), (1536, 'valoración de tu odontólogo. Cada caso es'), (1572, 'diferente y los resultados pueden variar.')):
        d.text((W // 2, yy), l, font=fl, fill=WH + (A(al),), anchor='ma')
    return im

LOGO = Image.open(os.path.join(RAIZ, 'assets/logo-blanco.png')).convert('RGBA')
LOGO = LOGO.resize((300, int(300 * LOGO.height / LOGO.width)), Image.LANCZOS)

FR = {'av1': frame_av1, 'como': frame_como, 'av2': frame_av2, 'peligro': frame_peligro, 'pasos': frame_pasos, 'cierre': frame_cierre}
def frame(t):
    sec = [s for s in SECS if t >= T_SEC[s]][-1]
    im = FR[sec](t)
    im = rotulo(im, ROT.get(sec), 1.0 if sec == 'av1' else ph(t, T_SEC[sec] + 0.1, T_SEC[sec] + 0.4))
    for tb in FADES:                       # fundidos cortos a azul entre bloques (nunca al arrancar)
        if tb - 0.3 <= t < tb: im = Image.blend(im, BG, ph(t, tb - 0.3, tb))
        if tb <= t < tb + 0.25: im = Image.blend(BG, im, ph(t, tb, tb + 0.25))
    for i, (a, b) in enumerate(TIEMPOS):
        nb = TIEMPOS[i + 1][0] if i + 1 < len(TIEMPOS) else END
        hold = min(nb, b + 0.35)
        if (i == 0 or a - 0.05 <= t) and t < hold:
            txt = GUION[i][1]
            if len(txt) > 56:
                ws = txt.split(); cut = min(range(1, len(ws)), key=lambda k: abs(len(' '.join(ws[:k])) - len(txt) / 2))
                p1, p2 = ' '.join(ws[:cut]), ' '.join(ws[cut:]); tm = a + (b - a) * len(p1) / len(txt)
                if t < tm: txt, hold = p1, tm
                else: txt, a = p2, tm
            fi = 1.0 if i == 0 and t < 0.5 else ph(t, a - 0.05, a + 0.15)
            caption(im, txt, min(fi, 1 - ph(t, hold - 0.15, hold) if i + 1 < len(TIEMPOS) else 1)); break
    return im

def srt(path):
    def ts(x):
        ms = int(round(x * 1000)); h, ms = divmod(ms, 3600000); m, ms = divmod(ms, 60000); s, ms = divmod(ms, 1000)
        return f'{h:02}:{m:02}:{s:02},{ms:03}'
    with open(path, 'w', encoding='utf-8') as f:
        for i, (_, c, a, b) in enumerate(GUION, 1): f.write(f'{i}\n{ts(a)} --> {ts(b + 0.3)}\n{c}\n\n')

def voz():
    """Blanqueamiento_2.mp3 desde t = 0, normalizada y rellenada hasta el final."""
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', os.path.join(AV_DIR, 'voz3.mp3'), '-af', 'loudnorm=I=-14:TP=-1.5:LRA=11,apad',
                    '-t', f'{END:.2f}', '-ar', '48000', os.path.join(SAL, 'voz.wav')], check=True)

N = int(END * FPS)
if __name__ == '__main__':
    os.makedirs(SAL, exist_ok=True); a = sys.argv[1:]
    if not a or a[0] == '--todo':
        fr = os.path.join(SAL, 'fr'); os.makedirs(fr, exist_ok=True)
        for f_ in os.listdir(fr): os.remove(os.path.join(fr, f_))
        voz()
        n = 4; step = (N + n - 1) // n
        ps = [subprocess.Popen([sys.executable, __file__, '--rango', str(i * step), str(min(N, (i + 1) * step))]) for i in range(n)]
        for p in ps: p.wait()
        out = os.path.join(SAL, NOMBRE + '.mp4')
        cmd = ['ffmpeg', '-y', '-loglevel', 'error', '-framerate', str(FPS), '-i', os.path.join(fr, 'f%05d.png'),
               '-i', os.path.join(SAL, 'voz.wav'), '-c:a', 'aac', '-b:a', '320k', '-ar', '48000', '-shortest',
               '-vf', 'scale=out_color_matrix=bt709:out_range=tv,format=yuv420p', '-c:v', 'libx264', '-preset', 'slow', '-crf', '15' if FPS == 30 else '10', '-profile:v', 'high', '-level', '4.2' if FPS == 60 else '4.1',
               '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-color_range', 'tv', '-movflags', '+faststart', out]
        subprocess.run(cmd, check=True); srt(os.path.join(SAL, NOMBRE + '.srt'))
        print('listo', out, f'{END:.1f} s')
    elif a[0] == '--rango':
        for i in range(int(a[1]), int(a[2])): frame(i / FPS).save(os.path.join(SAL, 'fr', f'f{i:05d}.png'), compress_level=1)
    elif a[0] == '--ver':
        pv = os.path.join(SAL, 'prev'); os.makedirs(pv, exist_ok=True)
        for x in a[1:]: frame(float(x)).save(os.path.join(pv, f't{float(x):06.2f}.png'))
