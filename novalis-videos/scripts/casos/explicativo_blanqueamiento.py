"""Reel «¿El blanqueamiento desgasta tu esmalte?» (estilo Visualait, Dr. Martín Aguirre).

Rompe el mito de que el blanqueamiento desgasta los dientes: qué es y cómo actúa (el gel entra
por los microporos del esmalte, oxida los pigmentos y los rompe), aviso de que siempre debe
indicarlo y controlarlo un odontólogo o higienista, y un caso real antes/después paso a paso.

Fotos del caso en <SALIDA>/src/caso/ (antes.png, despues.png; P3 ya convertido a sRGB, sin
retoques) y el doctor en <SALIDA>/src/doctor.png: todo fuera del repositorio.

Uso (desde novalis-videos/):
  python3 scripts/casos/explicativo_blanqueamiento.py --todo           # render completo + mp4 + srt
  python3 scripts/casos/explicativo_blanqueamiento.py --ver 3 20 40    # fotogramas sueltos en <SALIDA>/prev
  python3 scripts/casos/explicativo_blanqueamiento.py --texto-voz      # texto para ElevenLabs
  python3 scripts/casos/explicativo_blanqueamiento.py --voz-externa voz.mp3   # sincroniza con el audio
  python3 scripts/casos/explicativo_blanqueamiento.py --tiempos        # tiempos de cada frase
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
SAL = os.environ.get('SALIDA', os.path.join(RAIZ, 'videos/blanqueamiento'))
FD = os.path.join(RAIZ, 'assets/fuentes/')
NOMBRE = 'blanqueamiento-desgasta-esmalte'
W, H, FPS = 1080, 1920, 30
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


# ------------------------------------------------------------------ guion
# (sección, subtítulo, texto para la voz). Una frase = un subtítulo.
SECC = {'gancho': 'BLANQUEAMIENTO DENTAL', 'mito': '¿MITO O REALIDAD?', 'como': 'CÓMO ACTÚA EL BLANQUEAMIENTO',
        'peligro': 'CUIDADO SIN SUPERVISIÓN', 'control': 'SIEMPRE CON CONTROL PROFESIONAL', 'caso': 'ANTES Y DESPUÉS · CASO REAL', 'cierre': ''}
GUION = [
    ('gancho', '¿El blanqueamiento desgasta tu esmalte?', None),
    ('gancho', 'Es una de las dudas que más me preguntan en consulta.', None),
    ('gancho', 'Soy el Dr. Martín Aguirre y hoy te cuento todos los detalles sobre el blanqueamiento dental.',
     'Soy el doctor Martín Aguirre y hoy te cuento todos los detalles sobre el blanqueamiento dental.'),
    ('mito', 'La respuesta corta es no.', None),
    ('mito', 'Un blanqueamiento bien indicado no lima ni pule el diente:', None),
    ('mito', 'no le quita esmalte.', None),
    ('como', 'El blanqueamiento es un gel que se aplica sobre el diente.', None),
    ('como', 'Penetra por los microporos naturales del esmalte', None),
    ('como', 'y llega a los pigmentos que oscurecen el diente.', None),
    ('como', 'Allí los oxida y los rompe en partículas más pequeñas,', None),
    ('como', 'que se eliminan y dejan de verse.', None),
    ('como', 'El esmalte sigue ahí: cambia el color, no la estructura.', None),
    ('peligro', 'Ahora, algo muy importante: blanquear sin supervisión puede ser peligroso.', None),
    ('peligro', 'Si hay caries, encías inflamadas o empastes en mal estado,', None),
    ('peligro', 'el gel puede empeorar mucho el problema que ya existe.', None),
    ('peligro', 'Por eso, NO te hagas blanqueamientos caseros por tu cuenta.', 'Por eso, no te hagas blanqueamientos caseros por tu cuenta.'),
    ('control', 'Siempre debe indicarlo y controlarlo un odontólogo o higienista.', None),
    ('control', 'Antes hay que revisar caries, encías y empastes,', None),
    ('control', 'y durante el tratamiento hay que hacer controles cada 15 días.', 'y durante el tratamiento hay que hacer controles cada quince días.'),
    ('control', 'Puede aparecer algo de sensibilidad, normalmente pasajera.', None),
    ('control', 'Por eso yo recomiendo blanquear en días alternos, un día sí y otro no,', None),
    ('control', 'y usar una pasta de dientes con nitrato potásico.', None),
    ('caso', 'Mira este caso real.', None),
    ('caso', 'Partimos de un color A2.', 'Partimos de un color A dos.'),
    ('caso', 'Con férulas en casa, pautadas y controladas en consulta,', None),
    ('caso', 'y en apenas un mes de tratamiento,', None),
    ('caso', 'bajamos seis tonos: del A2 al 0M2.', 'bajamos seis tonos: del A dos al cero M dos.'),
    ('caso', 'Sin tocar la forma ni la superficie del diente.', None),
    ('cierre', '¿Te gustaría tener la sonrisa de tus sueños?', None),
    ('cierre', 'Llámanos o escríbenos al 681 366 800.', 'Llámanos o escríbenos al seis, ocho, uno, tres, seis, seis, ocho, cero, cero.'),
]
VOZ = [v or c for _, c, v in GUION]
TEXTO_VOZ = ' '.join(VOZ)

# Avatar en vídeo para el gancho (src/avatar/avatar.mp4, 25 fps, con su voz): dice las 3 frases del gancho;
# el resto va con la voz de ElevenLabs. fr/ = fotogramas recortados (filas 150–1080 del original), mask/ = silueta.
AV_DIR = os.path.join(SAL, 'src/avatar'); AV_MP4 = os.path.join(AV_DIR, 'avatar.mp4')
AV = os.path.exists(os.path.join(AV_DIR, 'fr/0001.jpg'))
DOC_T = [(0.80, 2.98), (3.52, 6.40), (6.70, 11.60)]; DOC_DUR = 12.2; DOC_OFF = 0.3
# Por defecto todo el audio es el de ElevenLabs (el avatar va en silencio y sus labios se reajustan palabra a
# palabra a esa voz). AVATAR_VOZ=1 usa la voz propia del avatar en el gancho.
AV_EL = AV and os.environ.get('AVATAR_VOZ') != '1'
N_AV = len(DOC_T) if (AV and not AV_EL) else 0

def estimar():
    t = 0.6; out = []; prev = None
    for i, ((sec, cap, _), v) in enumerate(zip(GUION, VOZ)):
        if i < N_AV:
            a_, b_ = DOC_T[i]; out.append((a_ + DOC_OFF, b_ + DOC_OFF)); t = DOC_DUR + DOC_OFF; prev = sec; continue
        if prev and sec != prev: t += 0.45
        d = len(v) / 14.0
        out.append((t, t + d)); t += d + (0.25 if v.rstrip()[-1] in ',:' else 0.45)
        prev = sec
    return out

TJ = os.path.join(SAL, 'tiempos.json')
TIEMPOS = json.load(open(TJ)) if os.path.exists(TJ) else estimar()
def P(i, f=0.0):
    a, b = TIEMPOS[i]; return a + (b - a) * f
_QI = {}
def Q(k, f=0.0):
    """Tiempo de la frase cuyo subtítulo contiene k (f = fracción de la frase)."""
    if k not in _QI:
        idx = [i for i, g in enumerate(GUION) if k in g[1]]
        assert len(idx) == 1, f'clave de frase ambigua o inexistente: {k!r}'
        _QI[k] = idx[0]
    return P(_QI[k], f)
def SEC_INI(sec): return P([g[0] for g in GUION].index(sec))

T_MITO = SEC_INI('mito') - 0.25
T_COMO = SEC_INI('como') - 0.25
T_PELI = SEC_INI('peligro') - 0.25
T_CTRL = SEC_INI('control') - 0.25
T_CASO = SEC_INI('caso') - 0.25
T_CIERRE = SEC_INI('cierre') - 0.25
END = TIEMPOS[-1][1] + 3.5
FADES = [T_MITO, T_COMO, T_PELI, T_CTRL, T_CASO, T_CIERRE]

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
SRC = os.path.join(SAL, 'src')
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

# ------------------------------------------------------------------ gancho: la pregunta, la sonrisa y el doctor
CORTE_Y = 1190
_G = {}
def _gancho_init():
    if not _G:
        fb = Image.open(os.path.join(RAIZ, 'fondos-croma', 'fondo-4-despacho-desenfocado.png')).convert('RGB')
        _G['fondo'] = fb.crop((0, 560, W, 560 + H - CORTE_Y))
        dp = os.path.join(SRC, 'doctor.png')
        _G['doc'] = Image.open(dp if os.path.exists(dp) else os.path.join(RAIZ, 'assets/presentador-silueta.png')).convert('RGBA')
    return _G

AV_Y0, AV_BLUR = 1030, 2.5     # fila 0 de los fotogramas recortados en pantalla; desenfoque sutil del pasillo
def _av_t(t):
    """Tiempo del vídeo del avatar para el instante t del montaje: cada palabra del gancho en la voz de
    ElevenLabs se lleva a la misma palabra en el avatar (src/avatar/sincro.json:
    [inicio voz, inicio avatar, fin voz, fin avatar]) para que cuadren los labios."""
    import numpy as np
    if 'sincro' not in _G:
        pr = json.load(open(os.path.join(AV_DIR, 'sincro.json'))); off = TIEMPOS[0][0] - pr[0][0]
        xs, ys = [0.0], [0.0]
        for q, (e0, a0, e1, a1) in enumerate(pr):
            for x_, y_ in ([(e0 + off, a0)] if q else []) + [(e1 + off, a1)]:
                if x_ > xs[-1] + 0.02 and y_ > ys[-1] + 0.02: xs.append(x_); ys.append(y_)
        _G['sincro'] = (xs, ys)
    xs, ys = _G['sincro']
    if t >= xs[-1]: return ys[-1] + (t - xs[-1])
    return float(np.interp(t, xs, ys))

def _av_frame(te):
    """Avatar: por debajo de CORTE_Y, el vídeo con su fondo ligeramente desenfocado y el doctor nítido;
    por encima, solo la silueta de la cabeza sobre el azul."""
    from PIL import ImageFilter
    i = min(max(int(te * 25) + 1, 1), len(os.listdir(os.path.join(AV_DIR, 'fr'))))
    fr_ = Image.open(os.path.join(AV_DIR, f'fr/{i:04d}.jpg')).convert('RGB')
    mk = Image.open(os.path.join(AV_DIR, f'mask/{i:04d}.png')).convert('L')
    bl = fr_.filter(ImageFilter.GaussianBlur(AV_BLUR)); bl.paste(fr_, (0, 0), mk.filter(ImageFilter.GaussianBlur(1.5)))
    fr_ = bl.convert('RGBA'); c = CORTE_Y - AV_Y0
    a = Image.new('L', fr_.size, 0); a.paste(255, (0, c, fr_.width, fr_.height))
    a.paste(mk.filter(ImageFilter.MinFilter(3)).filter(ImageFilter.GaussianBlur(1.2)).crop((0, 0, fr_.width, c)), (0, 0))
    fr_.putalpha(a)
    return fr_

def frame_gancho(t):
    g = _gancho_init(); a0 = ph(t, 0, 0.4)
    im = BG.copy()
    c, _ = _carta(_foto('antes'), 940, 470, 0.5, 0.42, 1.12 * (1 + 0.04 * ph(t, 0, T_MITO)))
    _pegar(im, c, 70, 220)
    da = 1 - ph(t, T_MITO - 0.6, T_MITO)
    im = im.convert('RGBA')
    fo = g['fondo'].convert('RGBA'); fo.putalpha(int(255 * da)); im.alpha_composite(fo, (0, CORTE_Y))
    if AV:
        doc = _av_frame(_av_t(t) if AV_EL else t - DOC_OFF)
        if da < 1: doc.putalpha(doc.getchannel('A').point(lambda v: int(v * da)))
        im.alpha_composite(doc, (0, AV_Y0 + int((1 - da) * 40)))
    else:
        doc = g['doc'].copy()
        if da < 1: doc.putalpha(doc.getchannel('A').point(lambda v: int(v * da)))
        im.alpha_composite(doc, ((W - doc.width) // 2, 1030 + int((1 - da) * 40)))
    im = im.convert('RGB'); d = ImageDraw.Draw(im, 'RGBA')
    tag(d, SECC['gancho'], 150, a0)
    qa = ph(t, Q('¿El blanq', 0.0), Q('¿El blanq', 0.25)); fA = F('Anton-Regular.woff', 92)
    d.text((W // 2, 725 + int(16 * (1 - qa))), '¿EL BLANQUEAMIENTO', font=fA, fill=WH + (A(qa),), anchor='ma')
    qb = ph(t, Q('¿El blanq', 0.35), Q('¿El blanq', 0.6))
    d.text((W // 2, 830 + int(16 * (1 - qb))), 'DESGASTA TU ESMALTE?', font=fA, fill=AMB + (A(qb),), anchor='ma')
    _pill(d, (W // 2, 280), 'CASO REAL AL FINAL', AMB, ph(t, Q('Soy el Dr', 0.5), Q('Soy el Dr', 0.8)))
    return im

# ------------------------------------------------------------------ mito: «la respuesta corta es no»
def frame_mito(t):
    lt = t - T_MITO; a0 = ph(lt, 0, 0.4)
    im = BG.copy(); ov = Image.new('RGBA', (W * K, H * K)); d = ImageDraw.Draw(ov)
    esm = ph(t, Q('no le quita', 0.0), Q('no le quita', 0.5))
    diente(d, 360, 300, 820, a0, esm, AMB)
    dring(d, (360, 1010), 230, 140, AMB, esm, 5, 56)
    la = ph(t, Q('Un blanqueamiento bien', 0.2), Q('Un blanqueamiento bien', 0.5))
    label(d, (520, 1000), (790, 1180), 'ESMALTE', 'no se lima ni se pule', AMB if esm > 0.5 else WH, la)
    im = _sobre(im, ov); dd = ImageDraw.Draw(im, 'RGBA')
    tag(dd, SECC['mito'], 150, a0)
    na = ph(t, Q('La respuesta corta', 0.5), Q('La respuesta corta', 0.8))
    if na > 0:
        sc = 1 + 0.25 * math.sin(math.pi * max(0, min(1, (t - Q('La respuesta corta', 0.5)) / 0.5)))
        fN = F('Anton-Regular.woff', int(230 * sc))
        dd.text((790, 640), 'NO', font=fN, fill=AMB + (A(na),), anchor='mm')
        dd.text((790, 800), 'DESGASTA', font=F(SM, 40), fill=WH + (A(na),), anchor='mm')
    return im

# ------------------------------------------------------------------ cómo actúa: esmalte ampliado
BX0, BX1 = 110, 970
GEL0, ESM0, DEN0, BY1 = 560, 630, 1040, 1300
PITCH, ROD = 54, 40
PORES = [BX0 + PITCH * i + ROD + (PITCH - ROD) / 2 for i in range((BX1 - BX0) // PITCH)]
PIG = [(2, 760), (4, 930), (6, 820), (8, 990), (10, 720), (12, 880), (14, 780), (3, 1120), (9, 1170), (13, 1110)]
_OFF = [(0, 0), (11, -6), (-10, 7), (6, 12), (-7, -11)]

def frame_como(t):
    lt = t - T_COMO; a0 = ph(lt, 0, 0.4)
    k7, k8, k9, k10, k11, k12 = 'El blanqueamiento es un gel', 'Penetra por', 'y llega a los pigm', 'Allí los oxida', 'que se eliminan', 'El esmalte sigue'
    im = BG.copy(); ov = Image.new('RGBA', (W * K, H * K)); d = ImageDraw.Draw(ov)
    # diente pequeño arriba y lupa hacia el bloque
    diente(d, 540, 200, 290, a0)
    lu = ph(lt, 0.3, 1.0)
    dring(d, (540, 420), 46, 40, AMB, lu, 4, 30)
    pline(d, [(500, 448), (BX0, GEL0)], WH, lu * 0.5, 2); pline(d, [(580, 448), (BX1, GEL0)], WH, lu * 0.5, 2)
    ab = ph(lt, 0.5, 1.2)
    # bloque: dentina, esmalte (prismas y microporos) y gel
    d.rounded_rectangle([S((BX0, ESM0)), S((BX1, BY1))], 18 * K, fill=WH + (A(ab * 0.06),), outline=WH + (A(ab * 0.8),), width=3 * K)
    dpath(d, [(BX0, DEN0), (BX1, DEN0)], WH, ab * 0.8, 3)
    est = ph(t, Q(k12, 0.0), Q(k12, 0.4))
    for i in range((BX1 - BX0) // PITCH):
        x = BX0 + PITCH * i + 7
        d.rounded_rectangle([S((x, ESM0 + 8)), S((x + ROD - 6, DEN0 - 8))], 12 * K, fill=WH + (A(ab * (0.10 + 0.12 * est)),),
                            outline=(AMB if est > 0 else WH) + (A(ab * (0.55 + 0.4 * est)),), width=2 * K)
    for i in range(6):                     # túbulos de la dentina
        x = BX0 + 70 + i * 150
        dpath(d, [(x, DEN0 + 14), (x + 20, BY1 - 14)], WH, ab * 0.35, 2, 8, 8)
    ga = ph(t, Q(k7, 0.1), Q(k7, 0.5))
    if ga > 0:
        d.rounded_rectangle([S((BX0, GEL0)), S((BX1, ESM0 + 4))], 14 * K, fill=(200, 230, 255, A(ga * 0.35)), outline=WH + (A(ga * 0.7),), width=2 * K)
        for j in range(40):
            x = BX0 + 20 + (j * 97) % (BX1 - BX0 - 40); y = GEL0 + 14 + (j * 37) % 44
            d.ellipse([S((x - 3, y - 3)), S((x + 3, y + 3))], fill=WH + (A(ga * 0.7),))
    for txt, y in (('gel', (GEL0 + ESM0) / 2), ('esmalte', (ESM0 + DEN0) / 2), ('dentina', (DEN0 + BY1) / 2)):
        aa = ga if txt == 'gel' else ab
        d.text(S((BX1 + 8, y)), txt, font=F(SM, 18 * K), fill=SUBC + (A(aa * 0.9),), anchor='lm')
    # pigmentos y oxígeno
    t8, t10 = Q(k8, 0.0), Q(k10, 0.0); fade_out = 1 - ph(t, Q(k11, 0.2), Q(k11, 1.0))
    for n, (pi, py) in enumerate(PIG):
        px = PORES[pi] if pi < len(PORES) else PORES[-1]
        tb = t10 + 0.12 * n; b = ph(t, tb, tb + 1.2)
        # partícula de oxígeno que baja por el microporo
        ts_ = t8 + 0.25 * n; tr_ = max(1.2, (tb - 0.1) - ts_); u = (t - ts_) / tr_
        if 0 <= u <= 1.15:
            yy = lerp(GEL0 + 30, py - 14, min(u, 1)); oa = min(1, u * 5) * (1 - ph(u, 1.0, 1.15))
            d.ellipse([S((px - 7, yy - 7)), S((px + 7, yy + 7))], fill=WH + (A(oa),), outline=(150, 200, 255, A(oa)), width=2 * K)
        pa = ab * fade_out
        if pa <= 0: continue
        col = tuple(int(lerp(c1, c2, b)) for c1, c2 in zip((176, 120, 40), WH))
        for ox, oy in _OFF:
            r = 10 * (1 - 0.6 * b); sx, sy = ox * (1 + 2.6 * b), oy * (1 + 2.6 * b) - 18 * b
            d.ellipse([S((px + sx - r, py + sy - r)), S((px + sx + r, py + sy + r))], fill=col + (A(pa * (1 - 0.75 * b)),))
    # zonas señaladas
    pr = ph(t, Q(k8, 0.2), Q(k8, 0.6)) * (1 - ph(t, Q(k9, 0.0), Q(k9, 0.3)))
    dring(d, (PORES[6], (ESM0 + DEN0) / 2), 26, 230, AMB, pr, 4, 50)
    pg = ph(t, Q(k9, 0.2), Q(k9, 0.6)) * (1 - ph(t, Q(k10, 0.0), Q(k10, 0.3)))
    for pi, py in (PIG[2], PIG[8]): dring(d, (PORES[pi], py), 40, 40, AMB, pg, 4, 26)
    # una etiqueta cada vez, abajo
    labs = [(k7, (300, GEL0 + 35), 'GEL BLANQUEADOR', 'se aplica sobre el diente', WH),
            (k8, (PORES[6], DEN0 - 60), 'MICROPOROS', 'canales naturales del esmalte', AMB),
            (k9, (PORES[2], 760), 'PIGMENTOS', 'oscurecen el diente', AMB),
            (k10, (PORES[6], 820), 'OXIDACIÓN', 'el pigmento se rompe', WH),
            (k12, (540, ESM0 + 200), 'ESMALTE INTACTO', 'cambia el color, no la estructura', AMB)]
    for i, (k, anc, tt, sub, col) in enumerate(labs):
        la = ph(t, Q(k, 0.1), Q(k, 0.4))
        if i + 1 < len(labs): la *= 1 - ph(t, Q(labs[i + 1][0], 0.0), Q(labs[i + 1][0], 0.15))
        if la > 0: label(d, anc, (540, 1380), tt, sub, col, la)
    im = _sobre(im, ov); dd = ImageDraw.Draw(im, 'RGBA')
    tag(dd, SECC['como'], 150, a0)
    return im

# ------------------------------------------------------------------ peligro: blanquear sin supervisión
CARIES = [(607 + (x - 607) * 1.7, 936 + (y - 866) * 1.7) for x, y in [(585, 845), (612, 832), (632, 850), (636, 880), (618, 902), (592, 898), (578, 872)]]
def frame_peligro(t):
    lt = t - T_PELI; a0 = ph(lt, 0, 0.4)
    k1, k2, k3, k4 = 'Ahora, algo muy', 'Si hay caries', 'el gel puede empeorar', 'NO te hagas'
    fin = ph(t, Q(k4, 0.0), Q(k4, 0.3))
    im = BG.copy(); ov = Image.new('RGBA', (W * K, H * K)); d = ImageDraw.Draw(ov)
    ad = a0 * (1 - 0.75 * fin); top, h = 300, 760
    diente(d, 540, top, h, ad)
    ca = ph(t, Q(k2, 0.0), Q(k2, 0.3)) * ad          # caries en la corona
    ga = ph(t, Q(k3, 0.0), Q(k3, 0.25)) * ad         # el gel entra por la caries hasta la pulpa
    if ga > 0:
        crown = [p for p in catmull([(540 + x * h, top + y * h) for x, y in _DT], closed=True) if p[1] > top + 0.52 * h]
        gl = Image.new('RGBA', ov.size); ImageDraw.Draw(gl).polygon([S(p) for p in crown], fill=(200, 230, 255, A(ga * 0.22)))
        ov.alpha_composite(gl)
    if ca > 0:   # (después del gel: ImageDraw no mezcla, sobrescribe)
        pts = catmull(CARIES, closed=True)
        d.polygon([S(p) for p in pts], fill=(70, 45, 25, A(ca * 0.9)), outline=AMB + (A(ca),))
        dring(d, (607, 936), 95, 88, AMB, ca * (1 - ph(t, Q(k3, 0.0), Q(k3, 0.3))), 4, 34)
    if ga > 0:
        path = [(600, 920), (585, 850), (565, 800), (548, 770)]
        dpath(d, path, AMB, ga, 4, 10, 8)
        for q in range(4):
            uu = ((t - Q(k3, 0.0)) * 0.6 + q * 0.25) % 1
            px = path[0][0] + (path[-1][0] - path[0][0]) * uu; py = path[0][1] + (path[-1][1] - path[0][1]) * uu
            d.ellipse([S((px - 6, py - 6)), S((px + 6, py + 6))], fill=WH + (A(ga),))
        pu = ph(t, Q(k3, 0.3), Q(k3, 0.6)) * ad
        pul = catmull([(540 + x * h, top + y * h) for x, y in _PULPA])
        gl = Image.new('RGBA', ov.size); ImageDraw.Draw(gl).polygon([S(p) for p in pul], fill=AMB + (A(pu * 0.55),))
        ov.alpha_composite(gl); pline(d, pul + [pul[0]], AMB, pu, 4)
        label(d, (548, 680), (830, 560), 'NERVIO IRRITADO', 'dolor e inflamación', AMB, pu * (1 - fin))
    label(d, (650, 960), (830, 1180), 'CARIES', 'el gel entra por la lesión', AMB, ca * (1 - fin))
    if fin > 0:                                       # señal de prohibido sobre un kit casero
        cx, cy, r = 540, 600, 230
        d.rounded_rectangle([S((cx - 70, cy - 150)), S((cx + 70, cy + 110))], 26 * K, outline=WH + (A(fin),), width=5 * K)
        d.rectangle([S((cx - 40, cy + 110)), S((cx + 40, cy + 150))], outline=WH + (A(fin),), width=5 * K)
        d.text(S((cx, cy - 30)), 'GEL', font=F(SM, 34 * K), fill=WH + (A(fin),), anchor='mm')
        sc = 1 + 0.15 * math.sin(math.pi * min(1, max(0, (t - Q(k4, 0.0)) / 0.5))); rr = r * sc
        d.ellipse([S((cx - rr, cy - rr)), S((cx + rr, cy + rr))], outline=AMB + (A(fin),), width=int(22 * K))
        dx = rr * 0.707
        d.line([S((cx - dx, cy - dx)), S((cx + dx, cy + dx))], fill=AMB + (A(fin),), width=int(22 * K))
    im = _sobre(im, ov); dd = ImageDraw.Draw(im, 'RGBA')
    tag(dd, SECC['peligro'], 150, a0)
    _pill(dd, (W // 2, 230), 'SIN SUPERVISIÓN PROFESIONAL', AMB, ph(t, Q(k1, 0.4), Q(k1, 0.7)) * (1 - fin))
    if fin > 0:
        fA = F('Anton-Regular.woff', 96)
        dd.text((W // 2, 900), 'NO A LOS', font=fA, fill=WH + (A(fin),), anchor='ma')
        dd.text((W // 2, 1010), 'BLANQUEAMIENTOS', font=fA, fill=AMB + (A(fin),), anchor='ma')
        dd.text((W // 2, 1120), 'CASEROS', font=fA, fill=AMB + (A(fin),), anchor='ma')
    return im

# ------------------------------------------------------------------ control profesional
def frame_control(t):
    lt = t - T_CTRL; a0 = ph(lt, 0, 0.4)
    im = BG.copy(); ov = Image.new('RGBA', (W * K, H * K)); d = ImageDraw.Draw(ov)
    diente(d, 540, 220, 400, a0)
    dring(d, (540, 530), 140, 140, AMB, ph(lt, 0.4, 1.0), 5, 56)
    im = _sobre(im, ov); dd = ImageDraw.Draw(im, 'RGBA')
    tag(dd, SECC['control'], 150, a0)
    legend(dd, [('ODONTÓLOGO O HIGIENISTA', 'lo indica y lo controla', AMB, Q('Siempre debe indicarlo', 0.3)),
                ('REVISIÓN PREVIA', 'caries, encías y empastes', WH, Q('Antes hay que', 0.1)),
                ('CONTROLES CADA 15 DÍAS', 'para seguir el caso', AMB, Q('y durante el trat', 0.3)),
                ('SENSIBILIDAD', 'normalmente pasajera', WH, Q('Puede aparecer', 0.2)),
                ('DÍAS ALTERNOS', 'un día sí y otro no', AMB, Q('Por eso yo recomiendo', 0.3)),
                ('PASTA CON NITRATO POTÁSICO', 'ayuda con la sensibilidad', AMB, Q('y usar una pasta', 0.3))], 730, t, step=100)
    return im

# ------------------------------------------------------------------ caso real: antes / después paso a paso
CX0, CY0, CW, CH = 70, 220, 940, 620
TAB_A = (636, 445)                      # tablilla de color en la foto del antes (coordenadas del antes)
TAB_D = (576, 440)                      # tablilla 0M2 del después, ya llevado a las coordenadas del antes
C_A2, C_0M2 = (238, 196, 92), (255, 255, 255)
BAR_X0, BAR_X1, BAR_Y = 150, 930, 1010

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

def frame_caso(t):
    lt = t - T_CASO; a0 = ph(lt, 0, 0.4); kr = 'bajamos seis tonos'
    zoom = 1.0 * (1 + 0.04 * ph(lt, 0, END - T_CASO))
    ca, (x0, y0, k) = _carta(_foto('antes'), CW, CH, 0.5, 0.5, zoom); cd, _ = _carta(_foto('despues'), CW, CH, 0.5, 0.5, zoom)
    u = ph(t, Q(kr, 0.0), Q(kr, 0.75)); _escala.t_fin = Q(kr, 0.75)
    us = u   # la foto y la barra de color avanzan a la vez
    xs = int(CW * (1 - u))
    comp = ca.copy()
    if xs < CW: comp.paste(cd.crop((xs, 0, CW, CH)), (xs, 0))
    im = BG.copy(); _pegar(im, comp, CX0, CY0)
    m = lambda ox, oy: (CX0 + (ox - x0) / k, CY0 + (oy - y0) / k)
    ov = Image.new('RGBA', (W * K, H * K)); d = ImageDraw.Draw(ov)
    ra = ph(t, Q('Partimos de', 0.2), Q('Partimos de', 0.6))
    tab, tabd = m(*TAB_A), m(*TAB_D)
    dring(d, tab, 110, 150, C_A2, ra * (1 - ph(u, 0.0, 0.3)), 4, 50)
    dring(d, tabd, 110, 150, AMB, ph(u, 0.7, 1.0), 4, 50)
    if u < 0.6: label(d, (tab[0] - 70, tab[1] + 60), (260, CY0 + CH - 60), 'COLOR A2', 'color de partida', C_A2, ra * (1 - ph(u, 0.2, 0.5)))
    label(d, (tabd[0] + 75, tabd[1] + 60), (830, CY0 + CH - 60), 'COLOR 0M2', 'tras el blanqueamiento', WH, ph(u, 0.6, 1.0))
    im = _sobre(im, ov); dd = ImageDraw.Draw(im, 'RGBA')
    if 0 < u < 1:
        x = CX0 + xs; dd.line([x, CY0, x, CY0 + CH], fill=AMB + (255,), width=4)
        dd.ellipse([x - 22, CY0 + CH / 2 - 22, x + 22, CY0 + CH / 2 + 22], fill=AMB + (255,))
    _pill(dd, (CX0 + 120, CY0 + 50), 'ANTES', WH, a0 * (1 - ph(u, 0.6, 0.9)))
    _pill(dd, (CX0 + CW - 150, CY0 + 50), 'DESPUÉS', AMB, ph(u, 0.5, 0.9))
    tag(dd, SECC['caso'], 150, a0)
    im = _escala(im, t, us, ph(t, Q('Partimos de', 0.0), Q('Partimos de', 0.4)))
    dd = ImageDraw.Draw(im, 'RGBA')
    pa = ph(t, Q('Con férulas', 0.05), Q('Con férulas', 0.3)); pb = ph(t, Q('Con férulas', 0.5), Q('Con férulas', 0.75))
    pb = ph(t, Q('y en apenas un mes', 0.2), Q('y en apenas un mes', 0.5))
    _pill(dd, (300, 1290), 'FÉRULAS EN CASA · CONTROLADAS', WH, pa)
    _pill(dd, (840, 1290), '1 MES', AMB, pb, 30)
    _pill(dd, (W // 2, 1380), 'SIN TOCAR LA FORMA DEL DIENTE', WH, ph(t, Q('Sin tocar la forma', 0.1), Q('Sin tocar la forma', 0.4)))
    return im

# ------------------------------------------------------------------ cierre
def frame_cierre(t):
    """Fondo azul: logo de Novalis que aparece poco a poco, eslogan y el teléfono debajo."""
    im = BG.copy(); d = ImageDraw.Draw(im, 'RGBA'); lt = t - T_CIERRE
    la = ph(lt, 0.2, 1.8)
    lg = LOGO.copy(); lg.putalpha(lg.getchannel('A').point(lambda v: int(v * la)))
    im.paste(lg, ((W - LOGO.width) // 2, 560 + int(14 * (1 - la))), lg)
    a2 = ph(t, Q('¿Te gustaría', 0.0), Q('¿Te gustaría', 0.3)); a3 = ph(t, Q('Llámanos o', 0.0), Q('Llámanos o', 0.25))
    d.text((W // 2, 830), '¿Te gustaría tener', font=fCap, fill=WH + (int(255 * a2),), anchor='ma')
    d.text((W // 2, 890), 'la sonrisa de tus sueños?', font=fCap, fill=WH + (int(255 * a2),), anchor='ma')
    d.text((W // 2, 960), 'LLÁMANOS O ESCRÍBENOS', font=F(SM, 26), fill=SUBC + (int(255 * a3),), anchor='ma')
    fN = F('Anton-Regular.woff', 120); grs = ['681', '366', '800']; gap = 34
    bbs = [d.textbbox((0, 0), g, font=fN) for g in grs]; ws = [b[2] - b[0] for b in bbs]; x = (W - sum(ws) - gap * 2) / 2
    t_ph = Q('Llámanos o', 0.45)   # las cifras entran cuando la voz dice el teléfono
    for i, (g, wg) in enumerate(zip(grs, ws)):
        t0 = t_ph + 0.2 + 0.9 * i; ag = ph(t, t0, t0 + 0.25)
        if ag <= 0: x += wg + gap; continue
        u = max(0, min(1, (t - t0) / 0.45)); sc = 1 + 0.22 * math.sin(math.pi * u)
        p2 = max(0, min(1, (t - (t_ph + 3.4 + 0.45 * i)) / 0.45)); sc += 0.10 * math.sin(math.pi * p2)
        gi = Image.new('RGBA', (int(wg) + 40, 190)); ImageDraw.Draw(gi).text((20 - bbs[i][0], 10), g, font=fN, fill=AMB + (int(255 * ag),))
        gi = gi.resize((int(gi.width * sc), int(gi.height * sc)), Image.LANCZOS)
        im.paste(gi, (int(x + wg / 2 - gi.width / 2), int(1100 - gi.height / 2)), gi); x += wg + gap
    al = ph(lt, 0.6, 1.4)
    d.text((W // 2, 1740), 'Contenido informativo. No sustituye la valoración de tu odontólogo.', font=F(SM, 18), fill=SUBC + (int(220 * al),), anchor='ma')
    d.text((W // 2, 1772), 'Cada caso es diferente y los resultados pueden variar.', font=F(SM, 18), fill=SUBC + (int(220 * al),), anchor='ma')
    return im

LOGO = Image.open(os.path.join(RAIZ, 'assets/logo-blanco.png')).convert('RGBA')
LOGO = LOGO.resize((300, int(300 * LOGO.height / LOGO.width)), Image.LANCZOS)

def frame(t):
    if t < T_MITO: im = frame_gancho(t)
    elif t < T_COMO: im = frame_mito(t)
    elif t < T_PELI: im = frame_como(t)
    elif t < T_CTRL: im = frame_peligro(t)
    elif t < T_CASO: im = frame_control(t)
    elif t < T_CIERRE: im = frame_caso(t)
    else: im = frame_cierre(t)
    for tb in FADES:                       # fundidos cortos a azul
        if tb - 0.35 <= t < tb: im = Image.blend(im, BG, ph(t, tb - 0.35, tb))
        if tb <= t < tb + 0.3: im = Image.blend(BG, im, ph(t, tb, tb + 0.3))
    if t < 0.3: im = Image.blend(BG, im, ph(t, 0, 0.3))
    if t < T_CIERRE:
        for i, (a, b) in enumerate(TIEMPOS):
            if GUION[i][0] == 'cierre': break
            nb = TIEMPOS[i + 1][0] if i + 1 < len(TIEMPOS) else b + 0.4
            hold = min(nb, b + 0.35)
            if a - 0.05 <= t < hold:
                txt = GUION[i][1]
                if len(txt) > 56:   # frase larga: dos subtítulos seguidos, repartidos por caracteres
                    ws = txt.split(); cut = min(range(1, len(ws)), key=lambda k: abs(len(' '.join(ws[:k])) - len(txt) / 2))
                    p1, p2 = ' '.join(ws[:cut]), ' '.join(ws[cut:]); tm = a + (b - a) * len(p1) / len(txt)
                    if t < tm: txt, hold = p1, tm
                    else: txt, a = p2, tm
                caption(im, txt, min(ph(t, a - 0.05, a + 0.2), 1 - ph(t, hold - 0.2, hold))); break
    return im

def voz_externa(mp3):
    """Voz generada fuera (web de ElevenLabs) con el texto completo: se transcribe con faster-whisper
    para saber cuándo empieza cada frase y se escriben tiempos.json y voz.wav."""
    import numpy as np, unicodedata, re, wave
    from faster_whisper import WhisperModel
    tmp = os.path.join(SAL, 'voz-cache'); os.makedirs(tmp, exist_ok=True); wav = os.path.join(tmp, 'externa16k.wav')
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', mp3, '-ac', '1', '-ar', '16000', wav], check=True)
    w_ = wave.open(wav); au = np.frombuffer(w_.readframes(w_.getnframes()), np.int16).astype(np.float32) / 32768
    os.environ.setdefault('HF_HUB_DISABLE_XET', '1')
    segs, _ = WhisperModel('small', device='cpu', compute_type='int8').transcribe(au, language='es', word_timestamps=True)
    norm = lambda x: re.sub(r'[^a-zñ0-9]', '', unicodedata.normalize('NFD', x.lower()).encode('ascii', 'ignore').decode()) if x else ''
    ws = [(norm(x.word), x.start, x.end) for sg in segs for x in sg.words]
    starts, pos = [], 0
    for i in range(N_AV, len(GUION)):
        k = [norm(x) for x in VOZ[i].split()[:2]]
        j = next(j for j in range(pos, len(ws) - 1) if ws[j][0] == k[0] and (ws[j + 1][0].startswith(k[1][:4]) or not ws[j + 1][0].isalpha()))
        starts.append(j); pos = j + 1
    ini = ws[starts[0]][1] - 0.15; off = (DOC_DUR + DOC_OFF + 0.7 if N_AV else 0.5) - ini
    tiempos = [[a_ + DOC_OFF, b_ + DOC_OFF] for a_, b_ in DOC_T[:N_AV]]
    for q, j in enumerate(starts):
        jn = starts[q + 1] - 1 if q + 1 < len(starts) else len(ws) - 1
        tiempos.append([round(ws[j][1] + off, 3), round(ws[jn][2] + off, 3)])
    json.dump(tiempos, open(TJ, 'w'))
    dur = tiempos[-1][1] + 3.5
    ini = max(ini, 0)
    flt = f'[0:a]atrim=start={ini:.3f},asetpts=PTS-STARTPTS,afade=t=in:d=0.05,adelay={int((ini + off) * 1000)}:all=1,loudnorm=I=-14:TP=-1.5:LRA=11[e]'
    ins = ['-i', mp3]
    if AV and not AV_EL:
        ins += ['-i', AV_MP4]
        flt += f';[1:a]adelay={int(DOC_OFF * 1000)}:all=1,loudnorm=I=-14:TP=-1.5:LRA=11[d];[d][e]amix=inputs=2:normalize=0:duration=longest,apad[o]'
    else: flt += ';[e]apad[o]'
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error'] + ins + ['-filter_complex', flt, '-map', '[o]', '-t', f'{dur:.2f}', '-ar', '48000',
                    os.path.join(SAL, 'voz.wav')], check=True)
    print('voz lista:', round(tiempos[-1][1], 1), 's')

def srt(path):
    def ts(x):
        ms = int(round(x * 1000)); h, ms = divmod(ms, 3600000); m, ms = divmod(ms, 60000); s, ms = divmod(ms, 1000)
        return f'{h:02}:{m:02}:{s:02},{ms:03}'
    with open(path, 'w', encoding='utf-8') as f:
        for i, ((a, b), (_, c, _v)) in enumerate(zip(TIEMPOS, GUION), 1):
            f.write(f'{i}\n{ts(a)} --> {ts(b + 0.3)}\n{c}\n\n')

N = int(END * FPS)
if __name__ == '__main__':
    os.makedirs(SAL, exist_ok=True); a = sys.argv[1:]
    if not a or a[0] == '--todo':
        fr = os.path.join(SAL, 'fr'); os.makedirs(fr, exist_ok=True)
        for f_ in os.listdir(fr): os.remove(os.path.join(fr, f_))
        n = 4; step = (N + n - 1) // n
        ps = [subprocess.Popen([sys.executable, __file__, '--rango', str(i * step), str(min(N, (i + 1) * step))]) for i in range(n)]
        for p in ps: p.wait()
        out = os.path.join(SAL, NOMBRE + '.mp4'); voz = os.path.join(SAL, 'voz.wav'); con_voz = os.path.exists(voz) and os.path.exists(TJ)
        cmd = ['ffmpeg', '-y', '-loglevel', 'error', '-framerate', str(FPS), '-i', os.path.join(fr, 'f%05d.png')]
        if con_voz: cmd += ['-i', voz, '-c:a', 'aac', '-b:a', '192k', '-ar', '48000', '-shortest']
        elif AV and not AV_EL:   # sin la voz de ElevenLabs todavía: solo la voz del avatar en el gancho
            dw_ = os.path.join(SAL, 'voz-cache', 'audio-avatar.wav'); os.makedirs(os.path.dirname(dw_), exist_ok=True)
            subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', AV_MP4, '-vn', '-af',
                            f'adelay={int(DOC_OFF * 1000)}:all=1,loudnorm=I=-14:TP=-1.5:LRA=11,apad', '-t', f'{END:.2f}', '-ar', '48000', dw_], check=True)
            cmd += ['-i', dw_, '-c:a', 'aac', '-b:a', '192k', '-ar', '48000', '-shortest']
        cmd += ['-vf', 'scale=out_color_matrix=bt709:out_range=tv,format=yuv420p', '-c:v', 'libx264', '-preset', 'slow', '-crf', '15',
                '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-color_range', 'tv', '-movflags', '+faststart', out]
        subprocess.run(cmd, check=True); srt(os.path.join(SAL, NOMBRE + '.srt'))
        print('listo', out, f'{END:.1f} s', 'con voz' if con_voz else '(tiempos estimados, sin voz)')
    elif a[0] == '--rango':
        for i in range(int(a[1]), int(a[2])): frame(i / FPS).save(os.path.join(SAL, 'fr', f'f{i:05d}.png'))
    elif a[0] == '--ver':
        pv = os.path.join(SAL, 'prev'); os.makedirs(pv, exist_ok=True)
        for x in a[1:]: frame(float(x)).save(os.path.join(pv, f't{float(x):06.2f}.png'))
    elif a[0] == '--texto-voz':
        tv = ' '.join(VOZ[N_AV:])   # con avatar, el gancho ya lo dice él
        open(os.path.join(SAL, 'texto-elevenlabs.txt'), 'w', encoding='utf-8').write(tv + '\n'); print(tv)
    elif a[0] == '--voz-externa': voz_externa(a[1])
    elif a[0] == '--tiempos':
        for (s, c, _), (x, y) in zip(GUION, TIEMPOS): print(f'{x:6.2f} {y:6.2f}  {s:13s} {c}')
        print('fin', round(END, 2))
