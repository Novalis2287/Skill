"""Vídeo explicativo «Pérdida de hueso tras extraer una pieza» (estilo Visualait).

Esquema animado de líneas blancas sobre azul (hueso, encía, dientes y raíces), cadena de
consecuencias numerada, perfil facial, solución con implante y cierre con teléfono.

Uso (desde novalis-videos/):
  python3 scripts/casos/explicativo_perdida_hueso.py --todo            # render completo (4 procesos) + mp4 + srt
  python3 scripts/casos/explicativo_perdida_hueso.py --ver 3 20.5 60    # fotogramas sueltos (segundos) en <SALIDA>/prev
  python3 scripts/casos/explicativo_perdida_hueso.py --rango 0 600      # rango de fotogramas en <SALIDA>/fr
  python3 scripts/casos/explicativo_perdida_hueso.py --portada          # portada de Instagram
  python3 scripts/casos/explicativo_perdida_hueso.py --texto-voz        # escribe el texto para ElevenLabs
  python3 scripts/casos/explicativo_perdida_hueso.py --voz              # genera UN audio con ElevenLabs (gasta saldo)

Tiempos: sin voz se estiman a partir del texto (~14 caracteres/s). Con --voz se piden a
ElevenLabs las marcas por carácter y se guardan en <SALIDA>/tiempos.json; desde ese momento
cada sección, anotación y subtítulo sigue a la voz.
"""
import json, math, os, subprocess, sys
from PIL import Image, ImageDraw, ImageFont

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.normpath(os.path.join(AQUI, '../..'))
SAL = os.environ.get('SALIDA', os.path.join(RAIZ, 'videos/perdida-hueso'))
FD = os.path.join(RAIZ, 'assets/fuentes/')
NOMBRE = 'perdida-de-hueso-tras-una-extraccion'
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
SECC = {
    'gancho': 'PÉRDIDA DE HUESO', 'diente': 'EL DIENTE Y SU HUESO', 'extraccion': 'LA EXTRACCIÓN',
    'reabsorcion': 'EL HUESO SE REABSORBE', 'mueven': 'LOS DIENTES SE MUEVEN', 'consecuencias': 'LAS CONSECUENCIAS',
    'varias': 'CUANDO FALTAN VARIAS PIEZAS', 'solucion': '¿QUÉ PODEMOS HACER?', 'cierre': '',
}
GUION = [
    ('gancho', '¿Te han sacado una muela y no la has repuesto?', None),
    ('gancho', 'Esto es lo que suele pasarle a tu hueso.', None),
    ('gancho', 'Soy el Dr. Martín Aguirre y te lo explico paso a paso.', 'Soy el doctor Martín Aguirre y te lo explico paso a paso.'),
    ('diente', 'Cada diente está sujeto al hueso por su raíz.', None),
    ('diente', 'Al masticar, la raíz transmite fuerza al hueso,', None),
    ('diente', 'y ese estímulo es lo que lo mantiene.', None),
    ('extraccion', 'Cuando se extrae una pieza y no se repone,', None),
    ('extraccion', 'ese hueso deja de recibir estímulo.', None),
    ('reabsorcion', 'Y poco a poco se reabsorbe:', None),
    ('reabsorcion', 'pierde altura y anchura.', None),
    ('reabsorcion', 'Los cambios suelen ser más rápidos en los primeros meses.', None),
    ('mueven', 'Además, los dientes vecinos se inclinan hacia el hueco,', None),
    ('mueven', 'y el de enfrente puede ir bajando.', None),
    ('consecuencias', 'Con el tiempo, la mordida se desajusta.', None),
    ('consecuencias', 'Y si más adelante quieres un implante,', None),
    ('consecuencias', 'puede faltar hueso y hacer falta un injerto.', None),
    ('varias', 'Cuando faltan varias piezas, la cara pierde soporte:', None),
    ('varias', 'los labios se hunden y el tercio inferior se acorta.', None),
    ('solucion', 'Reponer la pieza a tiempo ayuda a que los dientes no se muevan.', None),
    ('solucion', 'Y un implante, además, ayuda a conservar el hueso,', None),
    ('solucion', 'porque vuelve a transmitirle la fuerza, como la raíz.', None),
    ('solucion', 'Cada caso es diferente: lo valoramos contigo.', None),
    ('cierre', '¿Te gustaría ver cómo podría cambiar tu sonrisa?', None),
    ('cierre', 'Llámanos al 681 366 800.', 'Llámanos al seis, ocho, uno, tres, seis, seis, ocho, cero, cero.'),
]
VOZ = [v or c for _, c, v in GUION]
TEXTO_VOZ = ' '.join(VOZ)

def estimar():
    t = 0.6; out = []; prev = None
    for (sec, cap, _), v in zip(GUION, VOZ):
        if prev and sec != prev: t += 0.45
        d = len(v) / 14.0
        out.append((t, t + d)); t += d + (0.25 if v.rstrip()[-1] in ',:' else 0.45)
        prev = sec
    return out

TJ = os.path.join(SAL, 'tiempos.json')
TIEMPOS = json.load(open(TJ)) if os.path.exists(TJ) else estimar()
def P(i, f=0.0):
    a, b = TIEMPOS[i]; return a + (b - a) * f
def SEC_INI(sec): return P([g[0] for g in GUION].index(sec))

T_DIENTE = SEC_INI('diente') - 0.25
T_VARIAS = SEC_INI('varias') - 0.25
T_SOL = SEC_INI('solucion') - 0.25
T_CIERRE = SEC_INI('cierre') - 0.3
END = TIEMPOS[-1][1] + 3.2
FADES = [T_DIENTE, T_VARIAS, T_SOL, T_CIERRE]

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
XL, XM, XR = 270, 540, 810
OCC = 590            # plano oclusal
CREST = 815          # cresta ósea inferior
CREST_U = 385        # cresta ósea superior
LOWER = [(-78, 792), (-99, 720), (-96, 642), (-80, 608), (-54, 598), (-28, 613), (0, 602), (28, 613), (54, 598), (80, 608),
         (96, 642), (99, 720), (78, 792), (70, 880), (60, 975), (44, 1035), (28, 1032), (22, 960), (12, 880), (0, 850),
         (-12, 880), (-22, 960), (-28, 1032), (-44, 1035), (-60, 975), (-70, 880)]
ROOT_IDX = list(range(12, 26)) + [0]  # parte radicular (para el alveolo vacío)

def bump(x, c=XM, hw=175):
    u = (x - c) / hw
    return 0.5 * (1 + math.cos(math.pi * u)) if abs(u) < 1 else 0.0

def rot(p, piv, ang):
    a = math.radians(ang); x, y = p[0] - piv[0], p[1] - piv[1]
    return (piv[0] + x * math.cos(a) - y * math.sin(a), piv[1] + x * math.sin(a) + y * math.cos(a))

def lower_tooth(cx, ang=0.0, dy=0.0):
    pts = [(cx + x, y + dy) for x, y in LOWER]
    return [rot(p, (cx, 1000), ang) for p in pts] if ang else pts

def upper_tooth(cx, dy=0.0, ang=0.0):
    # espejo del inferior respecto al plano oclusal, raíces algo más cortas
    pts = [(cx + x, OCC - (y - OCC) * (0.62 if y > 790 else 1.0) + dy) for x, y in LOWER]
    pts = [(x, y if y < OCC - 200 else y) for x, y in pts]
    return [rot(p, (cx, 230), ang) for p in pts] if ang else pts

def crest_y(x, resorb):
    return CREST + 112 * resorb * bump(x)

def implant_pts(cx, top, bot):
    return [(cx - 30, top), (cx + 30, top), (cx + 25, bot - 18), (cx, bot), (cx - 25, bot - 18)]

def dientes(d, st, a0):
    """st: diccionario de estado del esquema (0..1 cada valor)."""
    ext = st.get('ext', 0); res = st.get('res', 0); tilt = st.get('tilt', 0); extr = st.get('extr', 0)
    # --- hueso inferior
    xs = list(range(90, 991, 10))
    crest = [(x, crest_y(x, res)) for x in xs]
    poly = crest + [(990, 1130), (90, 1130)]
    d.polygon([S(p) for p in poly], fill=(255, 255, 255, A(a0 * 0.10)))
    pline(d, crest, WH, a0 * 0.95, 3)
    pline(d, [(990, crest[-1][1]), (990, 1130), (90, 1130), (90, crest[0][1])], WH, a0 * 0.5, 2)
    # --- encía inferior (banda translúcida + línea)
    gum = [(x, crest_y(x, res) - 26 + 6 * res * bump(x)) for x in xs]
    d.polygon([S(p) for p in gum + crest[::-1]], fill=(255, 255, 255, A(a0 * 0.07)))
    pline(d, gum, WH, a0 * 0.75, 3)
    # --- hueso y encía superior (baja un poco con la pieza que se extruye)
    cu = [(x, CREST_U + 38 * extr * bump(x, XM, 150)) for x in xs]
    d.polygon([S(p) for p in [(90, 300)] + cu + [(990, 300)]], fill=(255, 255, 255, A(a0 * 0.10)))
    pline(d, cu, WH, a0 * 0.95, 3)
    gu = [(x, y + 26) for x, y in cu]
    d.polygon([S(p) for p in cu + gu[::-1]], fill=(255, 255, 255, A(a0 * 0.07)))
    pline(d, gu, WH, a0 * 0.75, 3)
    # --- alveolo vacío (discontinuo), se va cerrando con la reabsorción
    sa = st.get('socket', 0) * (1 - ph(res, 0.1, 0.9))
    if sa > 0:
        rp = [lower_tooth(XM)[i] for i in ROOT_IDX]
        dpath(d, catmull(rp, False, 6), WH, a0 * sa * 0.7, 3, 10, 8)
    # --- fantasmas de posición original
    g = st.get('ghost', 0)
    if g > 0:
        for tp in (lower_tooth(XL), lower_tooth(XR), upper_tooth(XM)):
            dpath(d, catmull(tp, True, 5), WH, a0 * g * 0.35, 2, 8, 8)
    gc = st.get('ghost_crest', 0)
    if gc > 0:
        dpath(d, [(XM - 190, CREST), (XM + 190, CREST)], WH, a0 * gc * 0.8, 3, 12, 9)
    # --- dientes
    pline(d, catmull(upper_tooth(XL), True), WH, a0, 4)
    pline(d, catmull(upper_tooth(XR), True), WH, a0, 4)
    pline(d, catmull(upper_tooth(XM, dy=62 * extr), True), AMB if st.get('hl_extr', 0) > 0.5 else WH, a0, 4)
    pline(d, catmull(lower_tooth(XL, ang=9 * tilt), True), AMB if st.get('hl_tilt', 0) > 0.5 else WH, a0, 4)
    pline(d, catmull(lower_tooth(XR, ang=-9 * tilt), True), AMB if st.get('hl_tilt', 0) > 0.5 else WH, a0, 4)
    if ext < 1:
        pline(d, catmull(lower_tooth(XM, dy=-300 * ext), True), WH, a0 * (1 - ph(ext, 0.55, 1.0)), 4)
    # --- implante (solución)
    im = st.get('imp', 0)
    if im > 0:
        body = implant_pts(XM, 800, 1035)
        pline(d, body + [body[0]], AMB, a0 * im, 4)
        for k in range(8):
            y = 830 + k * 25
            if y < 1010: pline(d, [(XM - 31, y), (XM + 31, y + 10)], AMB, a0 * im * 0.85, 3)
        cr = st.get('crown', 0)
        crown = [(XM + x, y) for x, y in LOWER[:13]]
        pline(d, catmull(crown, False), WH, a0 * cr, 4)
        pline(d, [(XM - 78, 792), (XM + 78, 792)], WH, a0 * cr * 0.8, 3)
    # --- estímulo: flechas ámbar en las raíces y ondas en el hueso
    stim = st.get('stim', 0)
    if stim > 0:
        t = st.get('t', 0); dy0 = 0 if im <= 0 else 0
        for sx in (-44, 44):
            y0 = 870 + 30 * ((t * 1.4) % 1.0)
            arrow(d, (XM + sx, y0 - 40), (XM + sx, y0 + 25), AMB, a0 * stim, 5, 16)
        for k in range(3):
            ph_ = ((t * 0.9) + k / 3) % 1.0
            dring(d, (XM, 960), 90 + 90 * ph_, 50 + 55 * ph_, AMB, a0 * stim * (1 - ph_) * 0.9, 3, 40)
        arrow(d, (XM, 470 + 62 * extr - 10), (XM, 540 + 62 * extr), AMB, a0 * stim * st.get('bite', 0), 6, 20)

# ------------------------------------------------------------------ escenas
def frame_esquema(t):
    """Gancho (estado final, como adelanto) + secciones diente → consecuencias."""
    ov = Image.new('RGBA', (W * K, HH * K)); d = ImageDraw.Draw(ov)
    base = BG.copy().convert('RGBA'); dd = ImageDraw.Draw(base, 'RGBA'); dd._image = base
    if t < T_DIENTE:   # ---- GANCHO: así queda la zona años después
        a0 = ph(t, 0.0, 0.6)
        st = dict(ext=1, res=1, tilt=1, extr=1, ghost=ph(t, P(1, 0.0), P(1, 0.5)), ghost_crest=ph(t, P(1, 0.0), P(1, 0.5)))
        dientes(d, st, a0)
        r = ph(t, P(1, 0.2), P(1, 0.7))
        dring(d, (XM, CREST + 60), 210, 95, AMB, r, 5, 56)
        label(d, (XM + 150, CREST + 60), (W // 2, 1135), 'HUESO PERDIDO', 'donde faltaba la pieza', AMB, ph(t, P(1, 0.5), P(1, 1.0)))
        sec = 'gancho'
    else:
        a0 = 1.0
        # tiempos de cada cambio
        ext = ph(t, P(6, 0.25), P(7, 0.2))
        res = ph(t, P(8, 0.0), P(10, 1.0))
        tilt = ph(t, P(11, 0.2), P(11, 1.0) + 0.6)
        extr = ph(t, P(12, 0.1), P(12, 1.0) + 0.4)
        stim = ph(t, P(4, 0.3), P(4, 0.6)) * (1 - ph(t, P(6, 0.1), P(6, 0.4)))
        st = dict(ext=ext, res=res, tilt=tilt, extr=extr, stim=stim, t=t, bite=1,
                  socket=ph(t, P(6, 0.6), P(7, 0.0)), ghost=ph(t, P(11, 0.3), P(11, 0.8)),
                  ghost_crest=ph(t, P(8, 0.3), P(8, 0.8)), hl_tilt=ph(t, P(11, 0.2), P(11, 0.3)) * (1 - ph(t, P(13, 0), P(13, 0.1))),
                  hl_extr=ph(t, P(12, 0.1), P(12, 0.2)) * (1 - ph(t, P(13, 0), P(13, 0.1))))
        dientes(d, st, a0)
        # etiquetas de la sección «el diente y su hueso»
        out2 = 1 - ph(t, P(6, 0.0), P(6, 0.3))
        label(d, (XL - 45, 1000), (190, 1135), 'RAÍZ', 'sujeta el diente', WH, ph(t, P(3, 0.7), P(3, 1.0)) * out2)
        label(d, (XL + 140, 1080), (W // 2 + 30, 1135), 'HUESO', 'rodea la raíz', WH, ph(t, P(3, 0.35), P(3, 0.65)) * out2)
        label(d, (XR + 120, CREST - 20), (880, 1135), 'ENCÍA', 'cubre el hueso', WH, ph(t, P(3, 0.85), P(3, 1.0) + 0.3) * out2)
        label(d, (XM + 100, 930), (W // 2, 1135), 'ESTÍMULO', 'al masticar', AMB, ph(t, P(5, 0.0), P(5, 0.4)) * out2 if t > P(5, 0) else 0)
        # anillos e insignias de la cadena (1..5)
        b1 = ph(t, P(7, 0.0), P(7, 0.4)) * (1 - ph(t, P(8, 0.6), P(8, 1.0)))
        dring(d, (XM, 930), 110, 130, WH, b1, 4, 44); badge(d, (XM + 150, 1050), 1, 26, WH, b1)
        b2 = ph(t, P(9, 0.0), P(9, 0.4))
        if res > 0:
            yb = crest_y(XM, res)
            pline(d, [(XM, CREST + 4), (XM, yb - 4)], AMB, b2, 5)
            for yy in (CREST, yb): pline(d, [(XM - 16, yy), (XM + 16, yy)], AMB, b2, 5)
            badge(d, (XM - 70, (CREST + yb) / 2 + 6), 2, 26, AMB, b2 * (1 - ph(t, P(13, 0.0), P(13, 0.3))))
        b3 = ph(t, P(11, 0.5), P(11, 0.9)) * (1 - ph(t, P(13, 0.0), P(13, 0.3)))
        if b3 > 0:
            for cx, sgn in ((XL, 1), (XR, -1)):
                p = rot((cx + 30 * sgn, 650), (cx, 1000), 9 * sgn)
                arrow(d, (p[0] - 50 * sgn, p[1] - 70), (p[0] + 25 * sgn, p[1] - 70), AMB, b3, 5, 16)
            arrow(d, (XM + 140, 300), (XM + 140, 380), AMB, ph(t, P(12, 0.2), P(12, 0.6)) * (1 - ph(t, P(13, 0.0), P(13, 0.3))), 5, 16)
            badge(d, (XL - 20, 520), 3, 26, WH, b3)
        b4 = ph(t, P(13, 0.1), P(13, 0.5)) * (1 - ph(t, P(14, 0.2), P(14, 0.6)))
        if b4 > 0:
            dpath(d, [(110, OCC), (970, OCC)], WH, b4 * 0.85, 3, 14, 10)
            lt_ = lower_tooth(XL, 9 * tilt); rt_ = lower_tooth(XR, -9 * tilt)
            yl = min(p[1] for p in lt_); yr = min(p[1] for p in rt_)
            xl = [p for p in lt_ if p[1] == yl][0][0]; xr = [p for p in rt_ if p[1] == yr][0][0]
            pts = [(130, OCC + 8), (xl - 60, yl + 4), (xl, yl), (XM - 40, OCC + 62 * extr + 6), (XM + 40, OCC + 62 * extr + 6), (xr, yr), (xr + 60, yr + 4), (950, OCC + 8)]
            pline(d, catmull(pts, False, 6), AMB, b4, 6)
            badge(d, (960, OCC - 50), 4, 26, AMB, b4)
        b5 = ph(t, P(14, 0.4), P(14, 0.9))
        if b5 > 0:
            yb = crest_y(XM, res)
            body = implant_pts(XM, CREST - 10, CREST + 230)
            dpath(d, body + [body[0]], WH, b5 * 0.9, 3, 10, 8)
            g = ph(t, P(15, 0.1), P(15, 0.6))
            region = [(x, CREST) for x in range(XM - 175, XM + 176, 10)] + [(x, crest_y(x, res)) for x in range(XM + 175, XM - 176, -10)]
            if g > 0:
                d.polygon([S(p) for p in region], fill=AMB + (A(g * 0.28),))
                dpath(d, region + [region[0]], AMB, g, 3, 10, 7)
                label(d, (XM + 120, CREST + 30), (840, 1135), 'INJERTO', 'si falta hueso', AMB, ph(t, P(15, 0.4), P(15, 0.8)))
            badge(d, (XM + 230, CREST + 40), 5, 26, AMB, g)
        if P(8, 0.0) < t:
            label(d, (XM - 120, crest_y(XM - 120, res)), (260, 1135), 'MENOS HUESO', 'altura y anchura', AMB,
                  ph(t, P(9, 0.0), P(9, 0.5)) * (1 - ph(t, P(11, 0.0), P(11, 0.3))))
        secs = [g[0] for g in GUION]
        sec = 'diente'
        for i, s in enumerate(secs):
            if s in ('diente', 'extraccion', 'reabsorcion', 'mueven', 'consecuencias') and t >= P(i) - 0.25: sec = s
    small = ov.resize((W, HH), Image.LANCZOS)
    base.alpha_composite(small, (0, 0))
    # título con fundido cruzado al cambiar de sección
    secs_t = [('gancho', 0.0)] + [(s, SEC_INI(s) - 0.25) for s in ('diente', 'extraccion', 'reabsorcion', 'mueven', 'consecuencias')]
    for i, (s, ts) in enumerate(secs_t):
        te = secs_t[i + 1][1] if i + 1 < len(secs_t) else T_VARIAS
        a = ph(t, ts, ts + 0.4) * (1 - ph(t, te - 0.2, te + 0.2)) if i else ph(t, 0.1, 0.6) * (1 - ph(t, te - 0.2, te + 0.2))
        tag(dd, SECC[s], 150, a)
    # gancho: pastilla ámbar
    if t < T_DIENTE:
        aa = ph(t, P(0, 0.2), P(0, 0.6)) * (1 - ph(t, P(2, 0.0), P(2, 0.3)))
        if aa > 0:
            dd.rounded_rectangle([250, 196, 830, 262], radius=33, fill=PILL + (int(200 * aa),), outline=AMB + (int(255 * aa),), width=3)
            dd.text((W // 2, 229), 'SI NO SE REPONE LA PIEZA', font=F(SM, 26), fill=AMB + (int(255 * aa),), anchor='mm')
        ad = ph(t, P(2, 0.1), P(2, 0.5))
        if ad > 0:
            dd.rounded_rectangle([290, 196, 790, 262], radius=33, fill=PILL + (int(200 * ad),), outline=WH + (int(255 * ad),), width=3)
            dd.text((W // 2, 229), 'DR. MARTÍN AGUIRRE', font=F(SM, 26), fill=WH + (int(255 * ad),), anchor='mm')
    else:
        chain = [('SIN ESTÍMULO', 'el hueso deja de trabajar', WH, P(7, 0.0)),
                 ('EL HUESO SE REABSORBE', 'pierde altura y anchura', AMB, P(8, 0.0)),
                 ('LOS DIENTES SE MUEVEN', 'se inclinan y bajan', WH, P(11, 0.0)),
                 ('MORDIDA DESAJUSTADA', None, WH, P(13, 0.0)),
                 ('FALTA HUESO PARA UN IMPLANTE', None, AMB, P(15, 0.0))]
        legend(dd, chain, 1240, t, 82)
    return base.convert('RGB')

# ---- perfil facial (varias piezas)
PERFIL = [(560, 300), (520, 380), (505, 455), (485, 500), (470, 530), (440, 590), (395, 645), (378, 672), (392, 694),
          (440, 705), (432, 745), (418, 775), (440, 795), (452, 802), (440, 812), (425, 840), (432, 870), (462, 893),
          (452, 925), (430, 962), (445, 1005), (500, 1035), (600, 1050), (650, 1090), (665, 1200)]
LIP_U = (10, 11, 12); LIP_L = (14, 15, 16); LOW = range(13, 25)

TMJ = (720, 640)   # articulación: la mandíbula «cierra» girando sobre ella

def perfil_pts(u):
    """u=0: perfil con dientes; u=1: sin soporte (la mandíbula sube y avanza, los labios se hunden)."""
    out = []
    for i, (x, y) in enumerate(PERFIL):
        p = (x, y)
        wr = {13: 0.15, 14: 0.35, 15: 0.6, 16: 0.85, 22: 0.45}.get(i, 1.0 if 17 <= i <= 21 else 0.0)
        if wr: p = rot(p, TMJ, 5.5 * u * wr)
        if i in LIP_U: p = (p[0] + 14 * u * (1 if i == 11 else 0.6), p[1])
        if i in LIP_L: p = (p[0] + 16 * u * (1 if i == 15 else 0.6), p[1])
        out.append(p)
    return out

def frame_varias(t):
    lt = t - T_VARIAS
    ov = Image.new('RGBA', (W * K, HH * K)); d = ImageDraw.Draw(ov)
    a0 = ph(lt, 0, 0.5)
    u = ph(t, P(16, 0.5), P(17, 1.0))
    p0 = perfil_pts(0); p1 = perfil_pts(u)
    if u > 0: dpath(d, catmull(p0[12:], False, 6), WH, a0 * 0.45 * ph(u, 0, 0.3), 2, 8, 8)
    pline(d, catmull(p1, False, 8), WH, a0, 4)
    # ojo, oreja y mandíbula, finos
    pline(d, catmull([(505, 520), (525, 512), (548, 520)], False, 6), WH, a0 * 0.8, 3)
    pline(d, catmull([(700, 560), (735, 540), (760, 590), (750, 660), (720, 690)], False, 6), WH, a0 * 0.7, 3)
    jaw = [rot(p, TMJ, 5.5 * u) for p in [(715, 720), (705, 860), (640, 960), (520, 1000)]]
    dpath(d, catmull(jaw, False, 6), WH, a0 * 0.6, 3, 10, 8)
    # tercios faciales
    yN = 500; ySn = 705; yMe = p1[20][1] + 2
    for y, col, aa in ((yN, WH, 0.6), (ySn, WH, 0.6), (yMe, AMB if u > 0.05 else WH, 0.9)):
        dpath(d, [(260, y), (820, y)], col, a0 * aa, 3, 12, 10)
    if u > 0: dpath(d, [(260, PERFIL[20][1] + 2), (560, PERFIL[20][1] + 2)], WH, a0 * 0.5 * u, 2, 8, 8)
    X = 230
    pline(d, [(X, ySn), (X, yMe)], AMB, a0, 4)
    for y in (ySn, yMe): pline(d, [(X - 14, y), (X + 14, y)], AMB, a0, 4)
    pline(d, [(X, yN), (X, ySn)], WH, a0 * 0.7, 3)
    for y in (yN,): pline(d, [(X - 14, y), (X + 14, y)], WH, a0 * 0.7, 3)
    la = ph(t, P(17, 0.0), P(17, 0.35)); lb = ph(t, P(17, 0.55), P(17, 0.9))
    dring(d, (p1[13][0], p1[13][1]), 70, 95, WH, la, 4, 40)
    label(d, (p1[13][0] - 60, p1[13][1]), (800, 760), 'LABIOS', 'pierden soporte', WH, la)
    label(d, (X + 6, (ySn + yMe) / 2), (300, 1130), 'TERCIO INFERIOR', 'más corto', AMB, lb)
    base = BG.copy().convert('RGBA'); base.alpha_composite(ov.resize((W, HH), Image.LANCZOS))
    dd = ImageDraw.Draw(base, 'RGBA'); dd._image = base
    tag(dd, SECC['varias'], 150, a0)
    legend(dd, [('MENOS SOPORTE', 'los labios se hunden', WH, P(17, 0.0)),
                ('TERCIO INFERIOR MÁS CORTO', 'la cara pierde altura', AMB, P(17, 0.55))], 1290, t, 92)
    dd.text((W // 2, 1255), 'Esquema ilustrativo', font=F(SM, 20), fill=SUBC + (A(a0 * 0.7),), anchor='ma')
    return base.convert('RGB')

def frame_solucion(t):
    lt = t - T_SOL
    ov = Image.new('RGBA', (W * K, HH * K)); d = ImageDraw.Draw(ov)
    a0 = ph(lt, 0, 0.5)
    imp = ph(t, P(19, 0.0), P(19, 0.6)); crown = ph(t, P(19, 0.5), P(19, 1.0))
    stim = ph(t, P(20, 0.2), P(20, 0.6))
    st = dict(ext=1, res=0, tilt=0, extr=0, imp=imp, crown=crown, stim=stim, t=t, bite=1)
    dientes(d, st, a0)
    keep = ph(t, P(18, 0.3), P(18, 0.8))
    for cx in (XL, XR): dring(d, (cx, 700), 120, 120, WH, keep * (1 - ph(t, P(19, 0), P(19, 0.3))), 4, 40)
    label(d, (XM + 32, 940), (860, 1135), 'IMPLANTE', 'transmite la fuerza al hueso', AMB, ph(t, P(19, 0.4), P(19, 0.9)))
    label(d, (XM - 150, CREST), (230, 1135), 'HUESO', 'se conserva mejor', WH, ph(t, P(20, 0.3), P(20, 0.8)))
    base = BG.copy().convert('RGBA'); base.alpha_composite(ov.resize((W, HH), Image.LANCZOS))
    dd = ImageDraw.Draw(base, 'RGBA'); dd._image = base
    tag(dd, SECC['solucion'], 150, a0)
    legend(dd, [('REPONER A TIEMPO', 'ayuda a que no se muevan', WH, P(18, 0.1)),
                ('IMPLANTE', 'estimula el hueso, como la raíz', AMB, P(19, 0.3)),
                ('VALORACIÓN INDIVIDUAL', 'cada caso es diferente', WH, P(21, 0.0))], 1290, t, 92)
    return base.convert('RGB')

LOGO = Image.open(os.path.join(RAIZ, 'assets/logo-blanco.png')).convert('RGBA')
LOGO = LOGO.resize((300, int(300 * LOGO.height / LOGO.width)), Image.LANCZOS)

def frame_cierre(t):
    im = BG.copy(); d = ImageDraw.Draw(im, 'RGBA'); lt = t - T_CIERRE
    a = ph(lt, 0.2, 0.9)
    lg = LOGO.copy(); lg.putalpha(lg.getchannel('A').point(lambda v: int(v * a))); im.paste(lg, ((W - LOGO.width) // 2, 560), lg)
    a2 = ph(lt, 0.6, 1.2)
    d.text((W // 2, 830), '¿Te gustaría ver cómo', font=fCap, fill=WH + (int(255 * a2),), anchor='ma')
    d.text((W // 2, 890), 'podría cambiar tu sonrisa?', font=fCap, fill=WH + (int(255 * a2),), anchor='ma')
    fN = F('Anton-Regular.woff', 120); grs = ['681', '366', '800']; gap = 34
    bbs = [d.textbbox((0, 0), g, font=fN) for g in grs]; ws = [b[2] - b[0] for b in bbs]; x = (W - sum(ws) - gap * 2) / 2
    t_ph = P(23, 0.0) - T_CIERRE  # las cifras entran cuando la voz dice el teléfono
    for i, (g, wg) in enumerate(zip(grs, ws)):
        t0 = t_ph + 0.2 + 0.9 * i; ag = ph(lt, t0, t0 + 0.25)
        if ag <= 0: x += wg + gap; continue
        u = max(0, min(1, (lt - t0) / 0.45)); sc = 1 + 0.22 * math.sin(math.pi * u)
        p2 = max(0, min(1, (lt - (t_ph + 3.4 + 0.45 * i)) / 0.45)); sc += 0.10 * math.sin(math.pi * p2)
        gi = Image.new('RGBA', (int(wg) + 40, 190)); ImageDraw.Draw(gi).text((20 - bbs[i][0], 10), g, font=fN, fill=AMB + (int(255 * ag),))
        gi = gi.resize((int(gi.width * sc), int(gi.height * sc)), Image.LANCZOS)
        cx = x + wg / 2; im.paste(gi, (int(cx - gi.width / 2), int(1060 - gi.height / 2)), gi); x += wg + gap
    d.text((W // 2, 1740), 'Contenido informativo. No sustituye la valoración de tu odontólogo.', font=F(SM, 18), fill=SUBC + (int(220 * a),), anchor='ma')
    d.text((W // 2, 1772), 'Cada caso es diferente y los resultados pueden variar.', font=F(SM, 18), fill=SUBC + (int(220 * a),), anchor='ma')
    return im

def frame(t):
    if t < T_VARIAS: im = frame_esquema(t)
    elif t < T_SOL: im = frame_varias(t)
    elif t < T_CIERRE: im = frame_solucion(t)
    else: im = frame_cierre(t)
    for tb in FADES:                       # fundidos cortos a azul
        if tb - 0.35 <= t < tb: im = Image.blend(im, BG, ph(t, tb - 0.35, tb))
        if tb <= t < tb + 0.3: im = Image.blend(BG, im, ph(t, tb, tb + 0.3))
    if t < 0.3: im = Image.blend(BG, im, ph(t, 0, 0.3))
    if t >= T_CIERRE - 0.35 and t < T_CIERRE: return im          # en el cierre la pregunta y el teléfono ya están en pantalla
    if t < T_CIERRE:
        for i, (a, b) in enumerate(TIEMPOS):
            if GUION[i][0] == 'cierre': break
            nb = TIEMPOS[i + 1][0] if i + 1 < len(TIEMPOS) else b + 0.4
            hold = min(nb, b + 0.35)
            if a - 0.05 <= t < hold:
                caption(im, GUION[i][1], min(ph(t, a - 0.05, a + 0.2), 1 - ph(t, hold - 0.2, hold))); break
    return im

# ------------------------------------------------------------------ portada
def portada(path):
    im = BG.copy().convert('RGBA')
    ov = Image.new('RGBA', (W * K, HH * K)); d = ImageDraw.Draw(ov)
    dientes(d, dict(ext=1, res=1, tilt=1, extr=1, ghost=1, ghost_crest=1, hl_tilt=1, hl_extr=1), 1.0)
    dring(d, (XM, CREST + 60), 210, 95, AMB, 1, 5, 56)
    sch = ov.resize((W, HH), Image.LANCZOS).crop((0, 230, W, 1140))
    sch = sch.resize((int(W * 0.78), int(sch.height * 0.78)), Image.LANCZOS)
    im.alpha_composite(sch, ((W - sch.width) // 2, 690))
    dd = ImageDraw.Draw(im, 'RGBA')
    lg = LOGO.resize((240, int(240 * LOGO.height / LOGO.width)), Image.LANCZOS); im.alpha_composite(lg, ((W - 240) // 2, 315))
    fA = F('Anton-Regular.woff', 104)
    dd.text((W // 2, 420), '¿TE FALTA UNA MUELA?', font=fA, fill=WH, anchor='ma')
    dd.text((W // 2, 545), 'TU HUESO LO NOTA', font=fA, fill=AMB, anchor='ma')
    dd.rounded_rectangle([380, 1360, 700, 1408], radius=24, fill=PILL + (210,))
    dd.text((W // 2, 1384), 'HUESO PERDIDO', font=F(SM, 26), fill=AMB, anchor='mm')
    dd.text((W // 2, 1450), 'Qué pasa cuando no repones una pieza', font=F(SM, 27), fill=SUBC, anchor='ma')
    dd.rounded_rectangle([340, 1520, 740, 1600], radius=40, fill=AMB)
    dd.text((W // 2, 1560), 'PASO A PASO', font=F(SM, 32), fill=(40, 60, 95), anchor='mm')
    im.convert('RGB').save(path)

# ------------------------------------------------------------------ voz (ElevenLabs, un solo audio)
def generar_voz():
    import base64, hashlib
    cfg = json.load(open(os.path.join(RAIZ, 'assets/marca.json')))['elevenlabs']
    body = {'text': TEXTO_VOZ, 'model_id': cfg.get('modelo', 'eleven_multilingual_v2'), 'voice_settings': cfg['ajustes']}
    fmt = cfg.get('formato', 'mp3_44100_192')
    key = hashlib.sha1(json.dumps([cfg['voice_id'], body, fmt], sort_keys=True).encode()).hexdigest()[:16]
    cache = os.path.join(SAL, 'voz-cache'); os.makedirs(cache, exist_ok=True)
    mp3, tj = os.path.join(cache, f'el_{key}.mp3'), os.path.join(cache, f'el_{key}.json')
    if not os.path.exists(mp3):
        bf = os.path.join(cache, 'req.json'); json.dump(body, open(bf, 'w'))
        r = subprocess.run(['curl', '-sS', '-X', 'POST', f"https://api.elevenlabs.io/v1/text-to-speech/{cfg['voice_id']}/with-timestamps?output_format={fmt}",
                            '-H', 'xi-api-key: ' + os.environ.get('ELEVENLABS_API_KEY', 'proxy-injected'), '-H', 'Content-Type: application/json',
                            '--data', '@' + bf], capture_output=True, text=True)
        os.remove(bf); dj = json.loads(r.stdout)
        if 'audio_base64' not in dj: sys.exit(f'ElevenLabs: {str(dj)[:400]}')
        open(mp3, 'wb').write(base64.b64decode(dj['audio_base64'])); json.dump(dj['alignment'], open(tj, 'w'))
    al = json.load(open(tj)); st, en = al['character_start_times_seconds'], al['character_end_times_seconds']
    off = 0.5; tiempos = []; pos = 0
    for v in VOZ:
        i0 = TEXTO_VOZ.index(v, pos); i1 = i0 + len(v) - 1; pos = i1 + 1
        tiempos.append([round(st[i0] + off, 3), round(en[i1] + off, 3)])
    json.dump(tiempos, open(TJ, 'w'))
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', mp3, '-af', f'adelay={int(off*1000)}:all=1,loudnorm=I=-14:TP=-1.5:LRA=11',
                    '-ar', '48000', os.path.join(SAL, 'voz.wav')], check=True)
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
        out = os.path.join(SAL, NOMBRE + '.mp4'); voz = os.path.join(SAL, 'voz.wav')
        cmd = ['ffmpeg', '-y', '-loglevel', 'error', '-framerate', str(FPS), '-i', os.path.join(fr, 'f%05d.png')]
        if os.path.exists(voz) and os.path.exists(TJ): cmd += ['-i', voz, '-c:a', 'aac', '-b:a', '192k', '-ar', '48000', '-shortest']
        cmd += ['-vf', 'scale=out_color_matrix=bt709:out_range=tv,format=yuv420p', '-c:v', 'libx264', '-preset', 'slow', '-crf', '15',
                '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-color_range', 'tv', '-movflags', '+faststart', out]
        subprocess.run(cmd, check=True); srt(os.path.join(SAL, NOMBRE + '.srt')); portada(os.path.join(SAL, NOMBRE + '_portada.png'))
        print('listo', out, f'{END:.1f} s', 'con voz' if '-i' in cmd[cmd.index('-vf') - 8:] and os.path.exists(TJ) else '(tiempos estimados, sin voz)')
    elif a[0] == '--rango':
        for i in range(int(a[1]), int(a[2])): frame(i / FPS).save(os.path.join(SAL, 'fr', f'f{i:05d}.png'))
    elif a[0] == '--ver':
        pv = os.path.join(SAL, 'prev'); os.makedirs(pv, exist_ok=True)
        for x in a[1:]: frame(float(x)).save(os.path.join(pv, f't{float(x):06.2f}.png'))
    elif a[0] == '--portada': portada(os.path.join(SAL, NOMBRE + '_portada.png'))
    elif a[0] == '--texto-voz':
        open(os.path.join(SAL, 'texto-elevenlabs.txt'), 'w', encoding='utf-8').write(TEXTO_VOZ + '\n'); print(TEXTO_VOZ)
    elif a[0] == '--voz': generar_voz()
    elif a[0] == '--tiempos':
        for (s, c, _), (x, y) in zip(GUION, TIEMPOS): print(f'{x:6.2f} {y:6.2f}  {s:13s} {c}')
        print('fin', round(END, 2))
