"""Vídeo «El caso de Carmen: atrofia de los maxilares por dentaduras de quita y pon» (estilo Visualait).
Variante de explicativo_perdida_hueso.py: resumen del estímulo óseo y el caso real de Carmen.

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
SAL = os.environ.get('SALIDA', os.path.join(RAIZ, 'videos/caso-carmen'))
FD = os.path.join(RAIZ, 'assets/fuentes/')
NOMBRE = 'caso-carmen-atrofia-maxilares'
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
    'gancho': 'PÉRDIDA DE HUESO', 'resumen': 'EL HUESO NECESITA ESTÍMULO', 'carmen': 'EL CASO DE CARMEN',
    'atrofia': 'ATROFIA DE LOS MAXILARES', 'tratamiento': 'IMPLANTES Y DIENTES FIJOS', 'resultado': 'EL RESULTADO',
    'consejo': 'ANTES Y DESPUÉS', 'cierre': '',
}
GUION = [
    ('gancho', '¿Por qué el rostro de algunas personas cambia de esta manera?', None),
    ('gancho', 'Este aspecto envejecido tiene una causa muy concreta,', None),
    ('gancho', 'y en la mayoría de los casos se puede evitar.', None),
    ('gancho', 'Soy el Dr. Martín Aguirre.', 'Soy el doctor Martín Aguirre.'),
    ('gancho', 'Esto ocurre, sobre todo, cuando se extraen los dientes', None),
    ('gancho', 'y se sustituyen por dentaduras postizas de quita y pon.', None),
    ('gancho', '¿Cuál es la causa y cómo se puede evitar?', None),
    ('gancho', 'Te lo explico con el caso de Carmen.', None),
    ('resumen', 'El hueso se mantiene gracias a los dientes.', None),
    ('resumen', 'Al masticar, la raíz le transmite fuerza,', None),
    ('resumen', 'y ese estímulo es lo que lo mantiene.', None),
    ('resumen', 'Sin dientes, el estímulo desaparece y el hueso se reabsorbe.', None),
    ('carmen', 'Mira el caso de Carmen.', None),
    ('carmen', 'Llevó muchos años dentaduras postizas de quita y pon,', None),
    ('carmen', 'y la consecuencia fue la atrofia de sus maxilares.', None),
    ('atrofia', 'La dentadura se apoyaba sobre la encía y la presionaba,', None),
    ('atrofia', 'y año tras año el hueso se fue perdiendo, arriba y abajo.', None),
    ('atrofia', 'La boca se cerró, los labios perdieron apoyo y la cara se acortó.', None),
    ('tratamiento', 'Pudimos aprovechar el hueso que aún conservaba para colocar implantes,', None),
    ('tratamiento', 'y Carmen volvió a tener dientes fijos,', None),
    ('tratamiento', 'que ahora sí transmiten la fuerza al hueso y lo mantendrán.', None),
    ('resultado', 'Y este es el resultado final.', None),
    ('resultado', 'Así era su perfil antes, y así sonríe ahora.', None),
    ('consejo', 'Mi consejo: siempre que sea posible, evita las dentaduras de quita y pon,', None),
    ('consejo', 'para no perder hueso y no comprometer la armonía de tu rostro.', None),
    ('consejo', 'Cada caso es diferente: lo valoramos contigo.', None),
    ('cierre', '¿Te gustaría tener la sonrisa de tus sueños?', None),
    ('cierre', 'Llámanos o escríbenos al 681 366 800.', 'Llámanos o escríbenos al seis, ocho, uno, tres, seis, seis, ocho, cero, cero.'),
]
VOZ = [v or c for _, c, v in GUION]
TEXTO_VOZ = ' '.join(VOZ)

# Vídeo del doctor (croma, ya cortado en src/doctor/editado.mp4, fotogramas en src/doctor/fr/):
# el gancho usa su voz real; DOC_T son las frases del gancho medidas en el clip editado.
DOC_DIR = os.path.join(SAL, 'src/doctor'); DOC_OFF = 0.4
# Por defecto el gancho usa el avatar (imagen fija del doctor) y la voz de ElevenLabs para todo el texto.
# Con DOCTOR_VIDEO=1 se usa el vídeo grabado con su voz real.
DOC_VID = os.environ.get('DOCTOR_VIDEO') == '1' and os.path.exists(os.path.join(DOC_DIR, 'fr/0001.png'))
DOC_T = [(0.15, 4.0), (4.35, 7.45), (7.85, 10.3), (10.65, 12.45), (12.75, 18.1), (18.45, 21.75), (22.1, 24.65)]
DOC_DUR = 24.75     # «Te lo explico con el caso de Carmen» ya no es del doctor: va con la voz de ElevenLabs
DOC_MP4 = os.path.join(DOC_DIR, 'editado.mp4')
# Avatar en vídeo (src/avatar/avatar.mp4, 25 fps, con su propio fondo del despacho y su voz): dice todo el
# gancho, «Te lo explico con el caso de Carmen» incluido; el resto va con la voz de ElevenLabs.
# fr/ son los fotogramas recortados (filas 450–1505 del original) y mask/ la silueta de la cabeza.
AV_DIR = os.path.join(SAL, 'src/avatar')
AV = os.environ.get('DOCTOR_VIDEO') != '1' and os.path.exists(os.path.join(AV_DIR, 'fr/0001.jpg'))
if AV:
    DOC_VID = True; DOC_OFF = 0.3; DOC_MP4 = os.path.join(AV_DIR, 'avatar.mp4')
    DOC_T = [(0.78, 3.84), (4.38, 7.26), (7.26, 9.80), (10.46, 11.92), (12.46, 15.52), (15.52, 18.86),
             (19.38, 21.52), (22.10, 23.64)]
    DOC_DUR = 24.3
# Con el avatar, por defecto todo el audio es el de ElevenLabs (la voz del vídeo del avatar va en silencio) y el
# vídeo del avatar se reajusta frase a frase a esos tiempos. AVATAR_VOZ=1 usa la voz propia del avatar en el gancho.
AV_EL = AV and os.environ.get('AVATAR_VOZ') != '1'
if AV_EL: DOC_VID = False

def estimar():
    t = 0.6; out = []; prev = None
    for i, ((sec, cap, _), v) in enumerate(zip(GUION, VOZ)):
        if DOC_VID and i < len(DOC_T):   # el gancho va con la voz real del doctor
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

T_DIENTE = SEC_INI('resumen') - 0.25      # fin del gancho
T_CAR = SEC_INI('carmen') - 0.25
T_ATR = SEC_INI('atrofia') - 0.25
T_TRA = SEC_INI('tratamiento') - 0.25
T_RESU = SEC_INI('resultado') - 0.25
T_FIN = SEC_INI('consejo') - 0.25
T_CIERRE = SEC_INI('cierre') - 0.25
END = TIEMPOS[-1][1] + 3.5
FADES = [T_DIENTE, T_CAR, T_ATR, T_TRA, T_RESU, T_FIN, T_CIERRE]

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
CREST_U = 365        # cresta ósea superior (espejo de la inferior)
ESQ_DY = 60          # el esquema baja un poco para que quepan las raíces superiores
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
    # mismo contorno que el inferior, en espejo respecto al plano oclusal
    pts = [(cx + x, OCC - (y - OCC) + dy) for x, y in LOWER]
    return [rot(p, (cx, 230), ang) for p in pts] if ang else pts

def crest_y(x, resorb):
    return CREST + 112 * resorb * bump(x)

def implant_pts(cx, top, bot):
    return [(cx - 30, top), (cx + 30, top), (cx + 25, bot - 18), (cx, bot), (cx - 25, bot - 18)]

def dientes(d, st, a0):
    """st: diccionario de estado del esquema (0..1 cada valor)."""
    ext = st.get('ext', 0); res = st.get('res', 0); tilt = st.get('tilt', 0); extr = st.get('extr', 0)
    ra = st.get('resall', 0); sin = st.get('sin', 0); ta = 1 - sin
    # --- hueso inferior
    xs = list(range(90, 991, 10))
    crest = [(x, crest_y(x, res) + 95 * ra) for x in xs]
    poly = crest + [(990, 1130), (90, 1130)]
    d.polygon([S(p) for p in poly], fill=(255, 255, 255, A(a0 * 0.10)))
    pline(d, crest, WH, a0 * 0.95, 3)
    pline(d, [(990, crest[-1][1]), (990, 1130), (90, 1130), (90, crest[0][1])], WH, a0 * 0.5, 2)
    # --- encía inferior (banda translúcida + línea)
    gum = [(x, crest_y(x, res) + 95 * ra - 26 + 6 * res * bump(x)) for x in xs]
    d.polygon([S(p) for p in gum + crest[::-1]], fill=(255, 255, 255, A(a0 * 0.07)))
    pline(d, gum, WH, a0 * 0.75, 3)
    # --- hueso y encía superior (baja un poco con la pieza que se extruye)
    cu = [(x, CREST_U + 38 * extr * bump(x, XM, 150) - 80 * ra) for x in xs]
    d.polygon([S(p) for p in [(90, 140)] + cu + [(990, 140)]], fill=(255, 255, 255, A(a0 * 0.10)))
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
    pline(d, catmull(upper_tooth(XL), True), WH, a0 * ta, 4)
    pline(d, catmull(upper_tooth(XR), True), WH, a0 * ta, 4)
    pline(d, catmull(upper_tooth(XM, dy=62 * extr), True), AMB if st.get('hl_extr', 0) > 0.5 else WH, a0 * ta, 4)
    pline(d, catmull(lower_tooth(XL, ang=9 * tilt), True), AMB if st.get('hl_tilt', 0) > 0.5 else WH, a0 * ta, 4)
    pline(d, catmull(lower_tooth(XR, ang=-9 * tilt), True), AMB if st.get('hl_tilt', 0) > 0.5 else WH, a0 * ta, 4)
    if ext < 1:
        pline(d, catmull(lower_tooth(XM, dy=-300 * ext), True), WH, a0 * ta * (1 - ph(ext, 0.55, 1.0)), 4)
    if sin > 0:   # dónde estaban los dientes
        for tp in (upper_tooth(XL), upper_tooth(XM), upper_tooth(XR), lower_tooth(XL), lower_tooth(XM), lower_tooth(XR)):
            dpath(d, catmull(tp, True, 5), WH, a0 * 0.35 * ph(sin, 0.4, 1.0), 2, 8, 8)
    if ra > 0.01:  # hueso perdido arriba y abajo
        lo = [(x, CREST) for x in xs]; up = [(x, CREST_U) for x in xs]
        for orig, now in ((lo, crest), (up, cu)):
            d.polygon([S(p) for p in orig + now[::-1]], fill=AMB + (A(a0 * 0.30 * ph(ra, 0, 0.3)),))
            dpath(d, orig, WH, a0 * 0.8 * ph(ra, 0, 0.2), 3, 12, 9)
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
    # --- dentadura removible: base apoyada en la encía, diente postizo y ganchos en los vecinos
    den = st.get('den', 0)
    if den > 0:
        gl = [(x, crest_y(x, res) - 26 + 6 * res * bump(x)) for x in range(XM - 178, XM + 179, 6)]
        top = [(x, y - 42) for x, y in gl]
        sad = gl + top[::-1]
        d.polygon([S(p) for p in sad], fill=(255, 255, 255, A(a0 * den * 0.16)))
        pline(d, sad + [sad[0]], WH, a0 * den, 4)
        cy0 = crest_y(XM, res) - 26 + 6 * res - 42
        crown = [(XM + x, y - 792 + cy0) for x, y in LOWER[:13]]
        pline(d, catmull(crown, False), WH, a0 * den, 4)
        for cx, sg in ((XL, 1), (XR, -1)):   # ganchos
            pline(d, catmull([(cx + 100 * sg, 700), (cx + 70 * sg, 735), (cx + 10 * sg, 745)], False, 6), WH, a0 * den * 0.9, 3)
        pr = st.get('press', 0)
        if pr > 0:
            for x in (XM - 140, XM + 140):
                yb = crest_y(x, res) - 75
                arrow(d, (x, yb - 70), (x, yb), AMB, a0 * pr, 5, 16)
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
    """Resumen: el diente estimula el hueso; sin dientes, el hueso se reabsorbe arriba y abajo."""
    ov = Image.new('RGBA', (W * K, HH * K)); d = ImageDraw.Draw(ov)
    base = BG.copy().convert('RGBA')
    k0, k1, k2, k3 = 'El hueso se mantiene', 'Al masticar,', 'y ese estímulo', 'Sin dientes,'
    stim = ph(t, Q(k1, 0.2), Q(k1, 0.5)) * (1 - ph(t, Q(k3, 0.05), Q(k3, 0.3)))
    sin = ph(t, Q(k3, 0.1), Q(k3, 0.45)); ra = ph(t, Q(k3, 0.45), Q(k3, 1.0) + 0.4)
    dientes(d, dict(stim=stim, t=t, bite=1, sin=sin, resall=ra), 1.0)
    out = 1 - ph(t, Q(k3, 0.0), Q(k3, 0.25))
    label(d, (XL - 45, 1000), (190, 1135), 'RAÍZ', 'sujeta el diente', WH, ph(t, Q(k0, 0.35), Q(k0, 0.65)) * out)
    label(d, (XL + 140, 1080), (W // 2 + 30, 1135), 'HUESO', 'rodea la raíz', WH, ph(t, Q(k0, 0.1), Q(k0, 0.4)) * out)
    label(d, (XM + 100, 930), (880, 1135), 'ESTÍMULO', 'al masticar', AMB, ph(t, Q(k2, 0.0), Q(k2, 0.4)) * out)
    if ra > 0:
        label(d, (XM - 120, CREST + 95 * ra), (W // 2, 1135), 'HUESO PERDIDO', 'arriba y abajo', AMB, ph(t, Q(k3, 0.6), Q(k3, 1.0)))
    base.alpha_composite(ov.resize((W, HH), Image.LANCZOS), (0, ESQ_DY))
    base = base.convert('RGB'); dd = ImageDraw.Draw(base, 'RGBA'); dd._image = base
    tag(dd, SECC['resumen'], 150, ph(t, T_DIENTE, T_DIENTE + 0.4))
    legend(dd, [('DIENTES', 'transmiten la fuerza al masticar', WH, Q(k0, 0.2)),
                ('ESTÍMULO', 'mantiene el hueso', AMB, Q(k2, 0.0)),
                ('SIN DIENTES', 'el hueso se reabsorbe', AMB, Q(k3, 0.4))], 1300, t, 84)
    return base

# ---- gancho: perfiles que se transforman (arriba) + doctor (abajo)
# La imagen de los 3 perfiles va en <SALIDA>/src/perfiles.png (fuera del repositorio: derechos
# por confirmar). Sin ella, el gancho usa el esquema dañado.
PERF_SRC = os.path.join(SAL, 'src/perfiles.png')
PERF_RX = (412, 903, 1398); PERF_Y = (11, 337); PERF_W = 315     # paneles: borde derecho (nariz), alto, ancho
PERF_S = 2.45; PERF_X0 = (W - int(PERF_W * PERF_S)) // 2; PERF_Y0 = 205
SN_Y = (92, 94, 100); ME_Y = (272, 271, 257)                    # subnasal y mentón en cada panel
# Contorno de la mandíbula (coordenadas del panel): con dientes y sin dientes (hueso alveolar
# reabsorbido, mentón que sube y avanza). Esquema ilustrativo para validar con el doctor.
MAND_A = [(58, 120), (62, 190), (72, 238), (120, 256), (180, 262), (222, 260), (240, 238), (244, 210), (238, 190),
          (236, 176), (205, 172), (160, 170), (118, 168), (100, 150), (93, 122), (80, 108), (63, 110)]
MAND_C = [(58, 120), (62, 188), (72, 232), (120, 246), (180, 250), (220, 247), (238, 228), (242, 205), (237, 199),
          (234, 197), (205, 203), (160, 206), (118, 202), (100, 165), (93, 122), (80, 108), (63, 110)]
DOC_SRC = os.path.join(SAL, 'src/doctor.png') if os.path.exists(os.path.join(SAL, 'src/doctor.png')) else os.path.join(RAIZ, 'assets/presentador-silueta.png')
_G = {}
# Pantalla partida: por debajo de CORTE_Y el doctor lleva otro fondo; la parte de arriba de su
# cabeza sobresale sobre el azul.
CORTE_Y = 1190
FONDO_DOC = os.environ.get('FONDO_DOC', 'fondo-4-despacho-desenfocado')
FONDO_DOC_Y = int(os.environ.get('FONDO_DOC_Y', '560'))   # qué franja del fondo 1080×1920 se ve

def _gancho_init():
    if _G: return _G
    import numpy as np, cv2
    src = Image.open(PERF_SRC).convert('RGB')
    w, h = int(PERF_W * PERF_S), int((PERF_Y[1] - PERF_Y[0]) * PERF_S)
    pans = [np.asarray(src.crop((rx - PERF_W, PERF_Y[0], rx, PERF_Y[1])).resize((w, h), Image.LANCZOS)).astype(np.float32) for rx in PERF_RX]
    # recorte sobre azul: el blanco se vuelve transparente; bordes del panel difuminados
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    edge = np.clip(xx / 140, 0, 1) * np.clip(yy / 50, 0, 1) * np.clip((h - yy) / 170, 0, 1)
    rgba = []
    for pnl in pans:
        dist = 255 - pnl.min(axis=2)
        al = np.clip((dist - 12) / 18, 0, 1)
        al = cv2.GaussianBlur(al, (0, 0), 1.2) * edge
        rgba.append(np.dstack([pnl, al * 255]))
    gray = [cv2.cvtColor(p_.astype(np.uint8), cv2.COLOR_RGB2GRAY) for p_ in pans]
    fl = lambda a_, b_: cv2.calcOpticalFlowFarneback(a_, b_, None, 0.5, 5, 41, 6, 7, 1.5, 0)
    _G.update(np=np, cv2=cv2, rgba=rgba, w=w, h=h, gx=xx, gy=yy,
              F=[(fl(gray[0], gray[1]), fl(gray[1], gray[0])), (fl(gray[1], gray[2]), fl(gray[2], gray[1]))])
    fb = Image.open(os.path.join(RAIZ, 'fondos-croma', FONDO_DOC + '.png')).convert('RGB')
    _G['fondo'] = fb.crop((0, FONDO_DOC_Y, W, FONDO_DOC_Y + H - CORTE_Y))
    if DOC_VID and not AV:
        _G['doc_n'] = len([f for f in os.listdir(os.path.join(DOC_DIR, 'fr')) if f.endswith('.png')])
        _G['doc_cortes'] = json.load(open(os.path.join(DOC_DIR, 'cortes.json')))['cortes']
    doc = Image.open(DOC_SRC).convert('RGBA')
    dw = doc.width if 'doctor.png' in DOC_SRC else 640   # src/doctor.png ya viene a su tamaño
    _G['doc'] = doc.resize((dw, int(doc.height * dw / doc.width)), Image.LANCZOS)
    return _G

def _morph(k, u):
    g = _gancho_init(); np, cv2 = g['np'], g['cv2']
    A_, B_ = g['rgba'][k], g['rgba'][k + 1]; fab, fba = g['F'][k]
    if u <= 0: out = A_
    elif u >= 1: out = B_
    else:
        wa = cv2.remap(A_, g['gx'] + u * fba[..., 0], g['gy'] + u * fba[..., 1], cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
        wb = cv2.remap(B_, g['gx'] + (1 - u) * fab[..., 0], g['gy'] + (1 - u) * fab[..., 1], cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
        out = wa * (1 - u) + wb * u
    return Image.fromarray(np.clip(out, 0, 255).astype(np.uint8), 'RGBA')

DOC_ESC = 1.0; DOC_TOP = 60           # escala del clip 720x1280 y franja oscura superior a recortar
DOC_CARA = (549, 1200)                # dónde queda la cara (x 394, y 500 del clip ampliado) en pantalla
DOC_EXT = 70                          # brazo izquierdo reconstruido: columnas añadidas
AV_BLUR = 2.5           # desenfoque del despacho del avatar
AV_Y0 = 865          # en pantalla, la fila 0 de los fotogramas recortados del avatar (fila 450 del original)
def _av_t(t):
    """Tiempo del vídeo del avatar que corresponde al instante t del montaje: cada frase del gancho
    (TIEMPOS, voz de ElevenLabs) se lleva a la misma frase en el avatar (DOC_T) para que cuadren los labios."""
    n = len(DOC_T); xs = [0.0]; ys = [0.0]
    sj = os.path.join(AV_DIR, 'sincro.json')   # palabra a palabra: [inicio voz, inicio avatar, fin voz, fin avatar]
    if os.path.exists(sj) and 'sincro' not in _G:
        pr = json.load(open(sj)); off = TIEMPOS[0][0] - pr[0][0]; kn = []
        for q, (e0, a0, e1, a1) in enumerate(pr):
            if q: kn.append((e0 + off, a0))
            kn.append((e1 + off, a1))
        _G['sincro'] = kn
    if 'sincro' in _G:
        for x_, y_ in _G['sincro']:
            if x_ > xs[-1] + 0.02 and y_ > ys[-1] + 0.02: xs.append(x_); ys.append(y_)
    else:
        for (a_, _), (A_, _) in zip(TIEMPOS[:n], DOC_T):
            if a_ > xs[-1] and A_ > ys[-1]: xs.append(a_); ys.append(A_)
        xs.append(TIEMPOS[n - 1][1]); ys.append(DOC_T[-1][1])
    if t >= xs[-1]: return ys[-1] + (t - xs[-1])
    import numpy as np
    return float(np.interp(t, xs, ys))

def _av_frame(te):
    """Avatar en vídeo: por debajo de CORTE_Y se ve el fotograma con su fondo del despacho; por encima,
    solo la silueta de la cabeza (máscara), sobre el fondo azul de la presentación."""
    from PIL import ImageFilter
    i = min(max(int(te * 25) + 1, 1), len(os.listdir(os.path.join(AV_DIR, 'fr'))))
    fr_ = Image.open(os.path.join(AV_DIR, f'fr/{i:04d}.jpg')).convert('RGB')
    mc = os.path.join(AV_DIR, f'mask-cuerpo/{i:04d}.png')
    if os.path.exists(mc):   # despacho ligeramente desenfocado detrás del doctor, que queda nítido
        bl = fr_.filter(ImageFilter.GaussianBlur(AV_BLUR))
        bl.paste(fr_, (0, 0), Image.open(mc).convert('L').filter(ImageFilter.GaussianBlur(1.5))); fr_ = bl
    fr_ = fr_.convert('RGBA')
    c = CORTE_Y - AV_Y0
    a = Image.new('L', fr_.size, 0); a.paste(255, (0, c, fr_.width, fr_.height))
    m = Image.open(os.path.join(AV_DIR, f'mask/{i:04d}.png')).convert('L')
    m = m.filter(ImageFilter.MinFilter(3)).filter(ImageFilter.GaussianBlur(1.2)).crop((0, 0, m.width, c))
    a.paste(m, (200, 0))
    fr_.putalpha(a)
    return fr_

def _doc_frame(te):
    """Fotograma del doctor con el croma verde quitado y su posición vertical. El brazo que el encuadre
    corta por la izquierda se reconstruye con el reflejo del derecho. Cada corte alterna un ligero
    acercamiento para que los saltos entre tomas no se noten."""
    g = _G; np, cv2 = g['np'], g['cv2']
    i = min(max(int(te * FPS), 0), g['doc_n'] - 1) + 1
    a = np.asarray(Image.open(os.path.join(DOC_DIR, f'fr/{i:04d}.png')).convert('RGB')).astype(np.float32)[DOC_TOP:]
    r, gg, b = a[..., 0], a[..., 1], a[..., 2]
    k = gg - np.maximum(r, b)
    al = 1 - np.clip((k - 4) / 16, 0, 1)
    n_, lab_, st_, _ = cv2.connectedComponentsWithStats((al > 0.5).astype(np.uint8), 8)
    if n_ > 1:   # solo la silueta del doctor: fuera las manchas del croma con sombra
        big = 1 + int(np.argmax(st_[1:, cv2.CC_STAT_AREA]))
        m_ = cv2.dilate((lab_ == big).astype(np.uint8), np.ones((5, 5), np.uint8)).astype(np.float32)
        al = al * cv2.GaussianBlur(m_, (0, 0), 1.5)
    al = cv2.GaussianBlur(cv2.erode(al, np.ones((3, 3), np.uint8)), (0, 0), 1.0)
    a[..., 1] = np.minimum(gg, np.maximum(r, b) * 1.03)             # quitar el reflejo verde
    rgba = np.dstack([a, al * 255])
    # brazo izquierdo: el encuadre lo corta; se prolonga el borde siguiendo la curva del hombro
    # (cada fila repite el color del borde; el ancho crece desde donde empieza el corte)
    h_ = rgba.shape[0]; edge = rgba[:, 3, :]; opaco = np.where(edge[:, 3] > 128)[0]
    ext = np.zeros((h_, DOC_EXT, 4), np.float32)
    if len(opaco):
        ys = opaco[0]; yy = np.arange(h_)[:, None]
        wy = DOC_EXT * np.sqrt(np.clip((yy - ys) / 140.0, 0, 1))                  # hombro redondeado
        dist = (DOC_EXT - 1 - np.arange(DOC_EXT))[None, :]                        # distancia al borde real
        aa = np.clip((wy - dist) / 4.0, 0, 1) * (edge[:, 3:4] / 255.0)
        ext[..., :3] = edge[:, None, :3] * (0.97 - 0.10 * (dist / DOC_EXT))[..., None]
        ext[..., 3] = aa * 255
    full = np.concatenate([ext, rgba], axis=1)
    im = Image.fromarray(full.clip(0, 255).astype(np.uint8), 'RGBA')
    seg = sum(1 for c in g['doc_cortes'][1:-1] if te >= c)
    zz = DOC_ESC * (1.06 if seg % 2 else 1.0)
    im = im.resize((int(im.width * zz), int(im.height * zz)), Image.LANCZOS)
    x0 = int(DOC_CARA[0] - 394 * zz); y0 = int(DOC_CARA[1] - 500 * zz)
    can = Image.new('RGBA', (W, H - y0), (0, 0, 0, 0)); can.paste(im, (x0, 0), im)
    return can, y0

def frame_gancho(t):
    if not os.path.exists(PERF_SRC): return frame_esquema(t)
    g = _gancho_init()
    s1 = ph(t, Q('¿Por qué el ro', 0.3), Q('¿Por qué el ro', 0.95)); s2 = ph(t, Q('Este aspecto', 0.1), Q('y en la mayoría', 0.6))
    face = _morph(1, s2) if s2 > 0 else _morph(0, s1)
    lm = lambda arr: (lerp(arr[1], arr[2], s2) if s2 > 0 else lerp(arr[0], arr[1], s1))
    sn, me = lm(SN_Y), lm(ME_Y)
    # zoom lento del 4 % y, al final, zoom a la mandíbula como puente al esquema
    zb = ph(t, Q('Te lo explico', 1.0) - 0.2, T_DIENTE)
    z = (1 + 0.04 * ph(t, 0, Q('Te lo explico', 1.0))) * (1 + 1.2 * zb * zb)
    ax, ay = 215 * PERF_S, 255 * PERF_S                  # ancla: mandíbula
    fw, fh = int(g['w'] * z), int(g['h'] * z)
    fz = face.resize((fw, fh), Image.LANCZOS)
    px, py = PERF_X0 + ax - ax * z, PERF_Y0 + ay - ay * z
    im = BG.copy().convert('RGBA')
    # doctor (provisional: foto fija hasta tener el vídeo)
    da = 1 - ph(t, DOC_DUR + DOC_OFF - 0.1, DOC_DUR + DOC_OFF + 0.5) if (DOC_VID and not AV_EL) else 1 - ph(t, Q('Te lo explico', 1.0) - 0.3, T_DIENTE)
    doc = g['doc']; dz = 1 + 0.02 * ph(t, 0, T_DIENTE)
    fo = g['fondo'].copy().convert('RGBA')
    if da < 1: fo.putalpha(int(255 * da))
    im.alpha_composite(fo, (0, CORTE_Y))
    if AV:
        dd_ = _av_frame(_av_t(t) if AV_EL else t - DOC_OFF)
        if da < 1: dd_.putalpha(dd_.getchannel('A').point(lambda v: int(v * da)))
        im.alpha_composite(dd_, (0, AV_Y0 + int((1 - da) * 40)))
    elif DOC_VID:
        dd_, dy_ = _doc_frame(t - DOC_OFF)
        if da < 1: dd_.putalpha(dd_.getchannel('A').point(lambda v: int(v * da)))
        im.alpha_composite(dd_, (0, dy_ + int((1 - da) * 40)))
    else:
        dd_ = doc.resize((int(doc.width * dz), int(doc.height * dz)), Image.LANCZOS)
        if da < 1: dd_.putalpha(dd_.getchannel('A').point(lambda v: int(v * da)))
        im.alpha_composite(dd_, ((W - dd_.width) // 2, 1030 + int((1 - da) * 40)))
    im.alpha_composite(fz, (int(px), int(py)))
    im = im.convert('RGB'); d = ImageDraw.Draw(im, 'RGBA')
    oa = 1 - ph(zb, 0, 0.4)
    # cota del tercio inferior (subnasal → mentón)
    ca = ph(t, Q('¿Por qué el ro', 0.05), Q('¿Por qué el ro', 0.3)) * oa
    if ca > 0:
        X = PERF_X0 + 302 * PERF_S
        ysn, yme = PERF_Y0 + sn * PERF_S, PERF_Y0 + me * PERF_S
        for y_, x0 in ((ysn, 258), (yme, 236)):
            xx0 = PERF_X0 + x0 * PERF_S; xx = xx0
            while xx < X + 40:
                d.line([(xx, y_), (min(xx + 14, X + 40), y_)], fill=WH + (int(220 * ca),), width=3); xx += 24
        col = AMB if s1 > 0.05 else WH
        d.line([(X, ysn), (X, yme)], fill=col + (int(255 * ca),), width=5)
        for y_ in (ysn, yme): d.line([(X - 16, y_), (X + 16, y_)], fill=col + (int(255 * ca),), width=5)
        d.text((X, yme + 18), 'TERCIO', font=F(SM, 20), fill=col + (int(255 * ca),), anchor='ma')
        d.text((X, yme + 42), 'INFERIOR', font=F(SM, 20), fill=col + (int(255 * ca),), anchor='ma')
    # mandíbula: contorno original (fantasma) y el actual, que se reduce en ámbar
    bu = 0.45 * s1 + 0.55 * s2
    ma = ph(t, Q('¿Por qué el ro', 0.15), Q('¿Por qué el ro', 0.45)) * oa
    if ma > 0:
        scr = lambda q: (px + q[0] * PERF_S * z, py + q[1] * PERF_S * z)
        def dash1(pts, col, a_, w_, on=14, off=10):
            pts = [scr(q) for q in catmull(pts, True, 6)]; left = on; draw = True; cur = [pts[0]]
            for p_, q_ in zip(pts, pts[1:]):
                L = math.dist(p_, q_); s_ = 0.0
                while L - s_ > 1e-6:
                    st_ = min(left, L - s_); s_ += st_; left -= st_
                    pt = (p_[0] + (q_[0] - p_[0]) * s_ / L, p_[1] + (q_[1] - p_[1]) * s_ / L)
                    if draw: cur.append(pt)
                    if left <= 1e-6:
                        if draw and len(cur) > 1:
                            d.line(cur, fill=(30, 50, 85, int(110 * a_)), width=w_ + 4); d.line(cur, fill=col + (int(255 * a_),), width=w_)
                        draw = not draw; left = on if draw else off; cur = [pt]
        cur_m = [(lerp(a_[0], c_[0], bu), lerp(a_[1], c_[1], bu)) for a_, c_ in zip(MAND_A, MAND_C)]
        if bu > 0.02:   # dónde estaba el borde del hueso (solo la parte que se pierde)
            ga = ma * 0.7 * ph(bu, 0.02, 0.2)
            pts = [scr(q) for q in catmull(MAND_A[8:14], False, 6)]; xx_ = 0
            for i_ in range(0, len(pts) - 1, 2): d.line([pts[i_], pts[i_ + 1]], fill=WH + (int(255 * ga),), width=3)
        dash1(cur_m, AMB if bu > 0.1 else WH, ma, 4)
    # título y pastilla de estado
    tag(d, SECC['gancho'], 150, ph(t, 0.1, 0.6) * oa)
    def pill(txt, col, a_):
        if a_ <= 0: return
        bb = d.textbbox((W // 2, 232), txt, font=F(SM, 26), anchor='mm')
        d.rounded_rectangle([bb[0] - 30, 199, bb[2] + 30, 265], radius=33, fill=PILL + (int(200 * a_),), outline=col + (int(255 * a_),), width=3)
        d.text((W // 2, 232), txt, font=F(SM, 26), fill=col + (int(255 * a_),), anchor='mm')
    a0 = ph(t, 0.2, 0.6) * oa; f1 = ph(s1, 0.4, 0.6); f2 = ph(s2, 0.4, 0.6)
    pill('FALTA UNA PIEZA', WH, a0 * (1 - f1)); pill('FALTAN VARIAS', WH, a0 * f1 * (1 - f2)); f3 = ph(t, Q('y se sustituyen', 0.2), Q('y se sustituyen', 0.45))
    f4 = ph(t, Q('Te lo explico', 0.05), Q('Te lo explico', 0.3))
    pill('SIN DIENTES', AMB, a0 * f2 * (1 - f3)); pill('DENTADURA DE QUITA Y PON', AMB, a0 * f3 * (1 - f4)); pill('EL CASO DE CARMEN', AMB, a0 * f4)
    d.text((W // 2, PERF_Y0 + g['h'] - 30), 'Caso avanzado · imagen ilustrativa', font=F(SM, 20), fill=SUBC + (int(220 * f2 * oa),), anchor='ma')
    if False:   # (aviso de simulación retirado: el avatar es la versión elegida)
        d.rounded_rectangle([250, 48, 830, 92], radius=22, fill=PILL + (int(210 * da),))
        d.text((W // 2, 70), 'SIMULACIÓN · VÍDEO POR GRABAR', font=F(SM, 20), fill=AMB + (int(255 * da),), anchor='mm')
    return im.convert('RGB')

# ---- atrofia de los maxilares (vista lateral, mirando a la derecha como el perfil del gancho)
ATM = (250, 500)
CU, CL, OCCL = 640, 800, 720          # cresta superior, cresta inferior, plano oclusal
MAXILAR = [(300, 482), (560, 470), (800, 480), (858, 505), (820, 522), (806, 560), (800, 600), (785, 640), (700, 642),
           (560, 645), (420, 645), (360, 640), (330, 600), (300, 540)]
MAX_CREST = range(6, 12)               # puntos del proceso alveolar superior
MANDIB = [(238, 492), (276, 500), (310, 560), (355, 528), (385, 560), (392, 770), (430, 800), (560, 803), (700, 803),
          (780, 800), (806, 842), (818, 900), (836, 950), (812, 1000), (760, 1016), (560, 1002), (380, 986), (300, 962),
          (266, 922), (246, 700), (232, 560)]
MAND_CREST = range(5, 11)
DIENTES_X = [(418, 58), (484, 56), (545, 42), (596, 42), (646, 38), (700, 36), (748, 36)]   # centro, ancho (de atrás a delante)
PERF_LAT = [(770, 250), (806, 320), (880, 392), (930, 452), (902, 482), (868, 500), (884, 560), (906, 640), (896, 700), (878, 724),
            (900, 760), (898, 806), (868, 852), (896, 910), (902, 958), (868, 1030), (760, 1058), (640, 1072)]
P_LIP_U = (7, 8); P_LOW0 = 9           # desde el estomión hacia abajo gira con la mandíbula

def _diente_lat(cx, w, sup, ang):
    if sup:
        pts = [(cx - w / 2, CU + 12), (cx - w / 2 + 2, OCCL - 14), (cx - w / 3, OCCL), (cx + w / 3, OCCL), (cx + w / 2 - 2, OCCL - 14),
               (cx + w / 2, CU + 12), (cx + w / 4, CU - 40), (cx, CU - 58), (cx - w / 4, CU - 40)]
        piv = (cx, CU - 58)
    else:
        pts = [(cx - w / 2, CL - 12), (cx - w / 2 + 2, OCCL + 14), (cx - w / 3, OCCL), (cx + w / 3, OCCL), (cx + w / 2 - 2, OCCL + 14),
               (cx + w / 2, CL - 12), (cx + w / 4, CL + 40), (cx, CL + 58), (cx - w / 4, CL + 40)]
        piv = (cx, CL + 58)
    return [rot(p, piv, ang) for p in pts] if ang else pts

def _interp(pts, x):
    pts = sorted(pts)
    if x <= pts[0][0]: return pts[0][1]
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        if x0 <= x <= x1: return y0 + (y1 - y0) * (x - x0) / max(1e-6, x1 - x0)
    return pts[-1][1]

def _dentaduras(cu_pts, cl_pts, x0=396, x1=790, sep=False):
    """Contorno de las dentaduras de quita y pon superior e inferior (coordenadas de pantalla):
    cada una es una sola silueta, de la cresta al plano donde se encuentran, con el borde de
    los dientes ondulado. Al reabsorberse el hueso, la silueta sigue a la cresta."""
    yu = lambda x: _interp(cu_pts, x); yl = lambda x: _interp(cl_pts, x)
    oc = lambda x: (yu(x) + yl(x)) / 2
    # la base no sale de las crestas (al reabsorberse y girar la mandíbula, se acortan)
    x0 = int(max(x0, min(p[0] for p in cu_pts) + 6, min(p[0] for p in cl_pts) + 6))
    x1 = int(min(x1, max(p[0] for p in cu_pts) + 20, max(p[0] for p in cl_pts) + 20))
    a_, b_ = DIENTES_X[0][0] - DIENTES_X[0][1] / 2, DIENTES_X[-1][0] + DIENTES_X[-1][1] / 2
    t0, t1 = x0 - 4, x1 - 20
    dts = [(t0 + (cx - a_) * (t1 - t0) / (b_ - a_), w * (t1 - t0) / (b_ - a_)) for cx, w in DIENTES_X]
    def borde(sg):   # borde de masticación, de delante hacia atrás
        pts = []
        for cx, w in dts[::-1]:
            for k in range(9):
                u = k / 8; x = cx + w / 2 - w * u
                pts.append((x, oc(x) - sg * (3 + 7 * (1 - math.sin(math.pi * u)))))
        return pts
    sup = [(x, yu(x)) for x in range(x0, x1 + 1, 6)]
    sup += [(x1 + 6, yu(x1) + 14), (t1 + 6, oc(t1) - 12)] + borde(1) + [(t0 - 6, oc(t0) - 12), (x0 - 6, yu(x0) + 14)]
    inf = [(x, yl(x)) for x in range(x0, x1 + 1, 6)]
    inf += [(x1 + 6, yl(x1) - 14), (t1 + 6, oc(t1) + 12)] + borde(-1) + [(t0 - 6, oc(t0) + 12), (x0 - 6, yl(x0) - 14)]
    if sep:   # dientes fijos: líneas entre los dientes
        seps = []
        for cx, w in dts[:-1]:
            x = cx + w / 2; o = oc(x); seps += [[(x, o - 4), (x, o - 34)], [(x, o + 4), (x, o + 34)]]
        return sup, inf, seps
    return sup, inf

def frame_atrofia(t, modo='atrofia'):
    lt = t - (T_ATR if modo == 'atrofia' else T_TRA)
    ov = Image.new('RGBA', (W * K, HH * K)); d = ImageDraw.Draw(ov)
    a0 = ph(lt, 0, 0.5)
    k1, k2, k3 = 'La dentadura se apoyaba', 'y año tras año', 'La boca se cerró'
    j1, j2, j3 = 'Pudimos aprovechar', 'y Carmen volvió', 'que ahora sí'
    tf = 1.0
    if modo == 'atrofia':
        den = ph(lt, 0.1, 0.7); press = ph(t, Q(k1, 0.3), Q(k1, 0.7)) * (1 - ph(t, Q(k3, 0.0), Q(k3, 0.3)))
        ur = ph(t, Q(k2, 0.0), Q(k2, 1.0) + 0.3); uc = ph(t, Q(k3, 0.0), Q(k3, 0.9)); imp = fix = stim = 0
    else:
        den = press = 0; ur = 1.0
        imp = ph(t, Q(j1, 0.4), Q(j1, 0.9)); fix = ph(t, Q(j2, 0.1), Q(j2, 0.6))
        uc = 1 - 0.85 * ph(t, Q(j2, 0.2), Q(j2, 1.0)); stim = ph(t, Q(j3, 0.2), Q(j3, 0.5))
    ang = -9.0 * uc
    R = lambda p: rot(p, ATM, ang)
    # --- maxilar (fijo; la cresta sube y retrocede)
    mx = [((x - 55 * ur) if i in MAX_CREST and i <= 7 else x, (y - 88 * ur) if i in MAX_CREST else y) for i, (x, y) in enumerate(MAXILAR)]
    md = [(x, (y + 92 * ur) if i in MAND_CREST else y) for i, (x, y) in enumerate(MANDIB)]
    md = [R(p) for p in md]
    for poly in (mx, md):
        cp = catmull(poly, True, 6)
        d.polygon([S(p) for p in cp], fill=(255, 255, 255, A(a0 * 0.10)))
        pline(d, cp + [cp[0]], WH, a0, 3)
    # ATM
    c = S(ATM); r = 14 * K; d.ellipse([c[0] - r, c[1] - r, c[0] + r, c[1] + r], outline=WH + (A(a0),), width=3 * K)
    for txt, xy in (('ATM', (ATM[0] - 70, ATM[1] - 12)), ('MAXILAR', (520, 505)), ('MANDÍBULA', R((560, 940)))):
        d.text(S(xy), txt, font=F(SM, 20 * K), fill=WH + (A(a0 * 0.75),), anchor='la' if txt == 'ATM' else 'ma')
    # --- dientes naturales -> fantasmas discontinuos
    for i, (cx, w) in enumerate(DIENTES_X):
        inc = i >= 5
        up = _diente_lat(cx, w, True, -6 if inc else 0); lo = [R(p) for p in _diente_lat(cx, w, False, 5 if inc else 0)]
        for tp in (up, lo):
            cp = catmull(tp, True, 5)
            if tf < 1: pline(d, cp + [cp[0]], WH, a0 * (1 - tf), 4)
            ga = a0 * 0.4 * ph(tf, 0.3, 1.0) * (1 - den) * (1 - fix)
            if ga > 0: dpath(d, cp + [cp[0]], WH, ga, 2, 7, 7)
    # --- dentaduras de quita y pon
    if den > 0:
        cu_pts = [mx[i] for i in MAX_CREST]; cl_pts = [md[i] for i in MAND_CREST]
        for poly in _dentaduras(cu_pts, cl_pts):
            d.polygon([S(p) for p in poly], fill=(255, 255, 255, A(a0 * den * 0.12)))
            pline(d, poly + [poly[0]], WH, a0 * den, 4)
        if press > 0:
            for x in (470, 720):
                y_ = _interp(cu_pts, x); arrow(d, (x, y_ - 8), (x, y_ - 78), AMB, a0 * press, 5, 16)
                y_ = _interp(cl_pts, x); arrow(d, (x, y_ + 8), (x, y_ + 78), AMB, a0 * press, 5, 16)
    if imp > 0:   # implantes en el hueso que queda
        cu_pts = [mx[i] for i in MAX_CREST]; cl_pts = [md[i] for i in MAND_CREST]
        for x in (455, 600, 735):
            for sg, pts_ in ((-1, cu_pts), (1, cl_pts)):
                y0 = _interp(pts_, x) - sg * 6; L = (60 if sg < 0 else 92) * imp
                body = [(x - 15, y0), (x + 15, y0), (x + 12, y0 + sg * (L - 12)), (x, y0 + sg * L), (x - 12, y0 + sg * (L - 12))]
                pline(d, body + [body[0]], AMB, a0 * ph(imp, 0, 0.3), 4)
                for k in range(int(L // 22)):
                    yy = y0 + sg * (16 + 22 * k); pline(d, [(x - 15, yy), (x + 15, yy + sg * 7)], AMB, a0 * 0.85, 3)
                if stim > 0:
                    for q in range(2):
                        ph_ = ((t * 0.9) + q / 2) % 1.0
                        dring(d, (x, y0 + sg * 55), 30 + 40 * ph_, 42 + 40 * ph_, AMB, a0 * stim * (1 - ph_) * 0.8, 3, 30)
    if fix > 0:   # dientes fijos sobre los implantes
        sup, inf, seps = _dentaduras([mx[i] for i in MAX_CREST], [md[i] for i in MAND_CREST], sep=True)
        for poly in (sup, inf):
            d.polygon([S(p) for p in poly], fill=(255, 255, 255, A(a0 * fix * 0.14)))
            pline(d, poly + [poly[0]], WH, a0 * fix, 4)
        for sp in seps: pline(d, sp, WH, a0 * fix * 0.8, 3)
    # (encima de las dentaduras, para que se vea cuánto hueso se ha perdido)
    # hueso perdido: zona ámbar entre la cresta original (discontinua) y la actual
    if ur > 0.02:
        for orig, now, rr in ((MAXILAR, mx, None), (MANDIB, md, R)):
            idx = list(MAX_CREST if orig is MAXILAR else MAND_CREST)
            o = [orig[i] if rr is None else rr(orig[i]) for i in idx]; n_ = [now[i] for i in idx]
            region = catmull(o, False, 6) + catmull(n_[::-1], False, 6)
            d.polygon([S(p) for p in region], fill=AMB + (A(a0 * 0.30 * ph(ur, 0.02, 0.3)),))
            dpath(d, catmull(o, False, 6), WH, a0 * 0.9 * ph(ur, 0.02, 0.2), 3, 10, 8)
    if den > 0:   # contorno de las dentaduras por encima de la zona ámbar
        for poly in _dentaduras([mx[i] for i in MAX_CREST], [md[i] for i in MAND_CREST]):
            pline(d, poly + [poly[0]], WH, a0 * den, 4)
    if fix > 0:
        for poly in _dentaduras([mx[i] for i in MAX_CREST], [md[i] for i in MAND_CREST]):
            pline(d, poly + [poly[0]], WH, a0 * fix, 4)
    # --- perfil blando: los labios pierden apoyo, el mentón sube y avanza
    pf = []
    for i, (x, y) in enumerate(PERF_LAT):
        q = (x, y)
        if i in P_LIP_U: q = (x - 40 * uc, y)
        if i >= P_LOW0:
            q = rot(q, ATM, ang * {9: 0.2, 10: 0.4, 11: 0.6, 12: 0.8}.get(i, 1.0))
            if i in (9, 10, 11): q = (q[0] - 30 * uc, q[1])
        pf.append(q)
    if uc > 0: dpath(d, catmull(PERF_LAT[6:], False, 6), WH, a0 * 0.45 * ph(uc, 0, 0.3), 2, 8, 8)
    pline(d, catmull(pf, False, 8), WH, a0, 4)
    # referencia vertical desde el labio superior: el mentón queda por delante
    if uc > 0.05:
        xl_ = pf[P_LIP_U[0]][0]; xm_ = max(p[0] for p in pf[12:16])
        dpath(d, [(xl_, pf[P_LIP_U[0]][1] - 30), (xl_, pf[14][1] + 40)], AMB, a0 * ph(uc, 0.3, 0.8) * 0.9, 3, 10, 8)
        if xm_ > xl_ + 6:
            yy = pf[14][1] + 20; arrow(d, (xl_ + 4, yy), (xm_ + 4, yy), AMB, a0 * ph(uc, 0.5, 1.0), 4, 12)
    # cota del tercio inferior (subnasal -> mentón blando)
    X = 1000; ysn = PERF_LAT[5][1]; yme = pf[15][1]
    col = AMB if uc > 0.05 else WH
    pline(d, [(X, ysn), (X, yme)], col, a0, 4)
    for y_ in (ysn, yme): pline(d, [(X - 14, y_), (X + 14, y_)], col, a0, 4)
    if uc > 0.05: dpath(d, [(X - 30, PERF_LAT[15][1]), (X + 20, PERF_LAT[15][1])], WH, a0 * 0.6, 2, 6, 6)
    # zoom lento a los maxilares; las etiquetas van en otra capa (puntos transformados)
    if modo == 'atrofia': z = 1 + 0.16 * ph(t, Q(k1, 0.0), Q(k3, 1.0))
    else: z = 1.16 - 0.16 * ph(lt, 0.0, 1.2)
    ZC = (760, 760)
    zp = lambda p: (ZC[0] + (p[0] - ZC[0]) * z, ZC[1] + (p[1] - ZC[1]) * z)
    sc_ = ov.resize((W, HH), Image.LANCZOS)
    if z > 1.001:
        sc_ = sc_.resize((int(W * z), int(HH * z)), Image.LANCZOS)
        ox, oy = int(ZC[0] * (z - 1)), int(ZC[1] * (z - 1)); sc_ = sc_.crop((ox, oy, ox + W, oy + HH))
    ov2 = Image.new('RGBA', (W * K, HH * K)); d2 = ImageDraw.Draw(ov2)
    if modo == 'atrofia':
        label(d2, zp(R((700, CL - 20))), (300, 1135), 'DENTADURA DE QUITA Y PON', 'presiona la encía', AMB, ph(t, Q(k1, 0.2), Q(k1, 0.6)) * (1 - ph(t, Q(k2, 0.0), Q(k2, 0.3))))
        label(d2, zp((600, mx[9][1] - 10)), (250, 300), 'MAXILAR SUPERIOR', 'se reabsorbe hacia arriba', AMB, ph(t, Q(k2, 0.1), Q(k2, 0.5)) * (1 - ph(t, Q(k3, 0.0), Q(k3, 0.3))))
        label(d2, zp(R((560, md[8][1] + 20))), (300, 1135), 'MANDÍBULA', 'pierde altura', AMB, ph(t, Q(k2, 0.4), Q(k2, 0.8)) * (1 - ph(t, Q(k3, 0.0), Q(k3, 0.3))))
        label(d2, zp((X - 4, (ysn + yme) / 2)), (840, 1135), 'CARA MÁS CORTA', 'el mentón avanza', AMB, ph(t, Q(k3, 0.3), Q(k3, 0.8)))
        items = [('DENTADURA DE QUITA Y PON', 'presiona la encía', AMB, Q(k1, 0.3)),
                 ('MAXILARES ATROFIADOS', 'arriba y abajo', AMB, Q(k2, 0.0)),
                 ('CARA MÁS CORTA', 'labios sin apoyo, mentón adelantado', WH, Q(k3, 0.3))]
    else:
        label(d2, zp((735, _interp([mx[i] for i in MAX_CREST], 735) - 70)), (250, 300), 'IMPLANTES', 'en el hueso que conservaba', AMB, ph(t, Q(j1, 0.5), Q(j1, 0.9)) * (1 - ph(t, Q(j2, 0.0), Q(j2, 0.3))))
        label(d2, zp((560, OCCL + 20)), (300, 1135), 'DIENTES FIJOS', 'sobre los implantes', WH, ph(t, Q(j2, 0.3), Q(j2, 0.8)) * (1 - ph(t, Q(j3, 0.0), Q(j3, 0.2))))
        label(d2, zp((600, _interp([md[i] for i in MAND_CREST], 600) + 80)), (300, 1135), 'ESTÍMULO', 'mantiene el hueso', AMB, ph(t, Q(j3, 0.3), Q(j3, 0.7)))
        label(d2, zp((X - 4, (ysn + yme) / 2)), (840, 1135), 'LABIOS CON APOYO', 'la cara recupera altura', WH, ph(t, Q(j2, 0.6), Q(j2, 1.0)))
        items = [('IMPLANTES', 'en el hueso que conservaba', AMB, Q(j1, 0.5)),
                 ('DIENTES FIJOS', 'sobre los implantes', WH, Q(j2, 0.2)),
                 ('EL HUESO SE MANTIENE', 'recibe la fuerza al masticar', AMB, Q(j3, 0.2))]
    base_ = BG.copy().convert('RGBA'); base_.alpha_composite(sc_); base_.alpha_composite(ov2.resize((W, HH), Image.LANCZOS))
    base_ = base_.convert('RGB'); dd = ImageDraw.Draw(base_, 'RGBA'); dd._image = base_
    tag(dd, SECC[modo if modo == 'atrofia' else 'tratamiento'], 150, a0)
    legend(dd, items, 1270, t, 88)
    dd.text((W // 2, 1238), 'Esquema ilustrativo', font=F(SM, 20), fill=SUBC + (A(a0 * 0.7),), anchor='ma')
    return base_.convert('RGB')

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

# ------------------------------------------------------------------ caso de Carmen (fotos reales)
# Las fotos van en <SALIDA>/src/carmen/ (fuera del repositorio). P3 ya convertido a sRGB; sin enfoque.
CAR = os.path.join(SAL, 'src/carmen')
_C = {}
def _foto(n):
    if n not in _C:
        im = Image.open(os.path.join(CAR, n + '.png')).convert('RGB')
        if n == 'perfil-despues':   # mira a la izquierda: se voltea y se alinea con el de antes (nariz y ojo)
            im = im.transpose(Image.FLIP_LEFT_RIGHT).transform(im.size, Image.AFFINE, (1, 0, 20, 0, 1, 0), fillcolor=(255, 255, 255))
        if n == 'frente-antes':     # misma escala y posición de la cara que en el después
            s_ = 270 / 250; sm = im.resize((int(im.width * s_), int(im.height * s_)), Image.LANCZOS)
            im = Image.new('RGB', (1254, 1254), (255, 255, 255)); im.paste(sm, (635 - int(565 * s_), 516 - int(514 * s_)))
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

CX0, CY0, CW, CH = 70, 250, 940, 1100

def frame_carmen(t):
    """Perfil de antes; zoom a la zona de los maxilares con la atrofia."""
    lt = t - T_CAR; a0 = ph(lt, 0, 0.4)
    kz = 'y la consecuencia fue'
    u = ph(t, Q(kz, 0.0), Q(kz, 0.7))
    zoom = lerp(1.45 * (1 + 0.04 * ph(lt, 0, 4.0)), 2.5, u)
    cx, cy = lerp(0.66, 0.79, u), lerp(0.62, 0.66, u)
    c, (x0, y0, k) = _carta(_foto('perfil-antes'), CW, CH, cx, cy, zoom)
    im = BG.copy(); _pegar(im, c, CX0, CY0)
    m = lambda ox, oy: (CX0 + (ox - x0) / k, CY0 + (oy - y0) / k)    # foto -> pantalla
    ov = Image.new('RGBA', (W * K, H * K)); d = ImageDraw.Draw(ov)
    la = ph(t, Q(kz, 0.5), Q(kz, 0.9))
    if la > 0:
        dring(d, m(1015, 830), 200 * 1.0, 260, AMB, la, 5, 56)
        label(d, m(1003, 782), (290, 1400), 'LABIOS SIN APOYO', 'se hunden hacia dentro', AMB, la)
        label(d, m(1043, 905), (790, 1400), 'MENTÓN ADELANTADO', 'la cara se acorta', AMB, ph(t, Q(kz, 0.7), Q(kz, 1.0)))
    im = im.convert('RGBA'); im.alpha_composite(ov.resize((W, H), Image.LANCZOS)); im = im.convert('RGB')
    dd = ImageDraw.Draw(im, 'RGBA')
    tag(dd, SECC['carmen'], 150, a0)
    _pill(dd, (W // 2, CY0 + 50), 'AÑOS CON DENTADURAS DE QUITA Y PON', WH, ph(t, Q('Llevó muchos', 0.0), Q('Llevó muchos', 0.3)) * (1 - la))
    return im

def frame_resultado(t):
    """Perfil antes -> después con un barrido que se queda."""
    lt = t - T_RESU; a0 = ph(lt, 0, 0.4); kk = 'Así era su perfil'
    zoom = 1.45 * (1 + 0.04 * ph(lt, 0, 6.0))
    ca, _ = _carta(_foto('perfil-antes'), CW, CH, 0.66, 0.62, zoom); cd, _ = _carta(_foto('perfil-despues'), CW, CH, 0.66, 0.62, zoom)
    u = ph(t, Q(kk, 0.45), Q(kk, 0.95)); xs = int(CW * (1 - u))
    comp = ca.copy()
    if xs < CW: comp.paste(cd.crop((xs, 0, CW, CH)), (xs, 0))
    im = BG.copy(); _pegar(im, comp, CX0, CY0); d = ImageDraw.Draw(im, 'RGBA')
    if 0 < u < 1:
        x = CX0 + xs; d.line([x, CY0, x, CY0 + CH], fill=AMB + (255,), width=4)
        d.ellipse([x - 22, CY0 + CH / 2 - 22, x + 22, CY0 + CH / 2 + 22], fill=AMB + (255,))
    _pill(d, (CX0 + 140, CY0 + CH - 50), 'ANTES', WH, a0 * (1 - ph(u, 0.6, 0.9)))
    _pill(d, (CX0 + CW - 170, CY0 + CH - 50), 'DESPUÉS', AMB, ph(u, 0.5, 0.9))
    tag(d, SECC['resultado'], 150, a0)
    return im

def frame_final(t):
    """Rostro completo antes y después; termina el vídeo con el teléfono y el aviso legal."""
    lt = t - T_FIN; a0 = ph(lt, 0, 0.4)
    z = 1.0 + 0.04 * ph(lt, 0, END - T_FIN)
    im = BG.copy(); d = ImageDraw.Draw(im, 'RGBA'); hh = 680
    for k_, (n, txt, col, cy) in enumerate((('frente-antes', 'ANTES', WH, 0.45), ('frente-despues', 'DESPUÉS', AMB, 0.44))):
        c, _ = _carta(_foto(n), CW, hh, 0.5, cy, z)
        y = 235 + k_ * (hh + 20); _pegar(im, c, CX0, y, 30, a0)
        _pill(d, (CX0 + 130, y + hh - 45), txt, col, a0)
    tag(d, SECC['consejo'], 150, a0)
    return im

def frame(t):
    if t < T_DIENTE: im = frame_gancho(t)
    elif t < T_CAR: im = frame_esquema(t)
    elif t < T_ATR: im = frame_carmen(t)
    elif t < T_TRA: im = frame_atrofia(t)
    elif t < T_RESU: im = frame_atrofia(t, 'trat')
    elif t < T_FIN: im = frame_resultado(t)
    elif t < T_CIERRE: im = frame_final(t)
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

# ------------------------------------------------------------------ portada
def portada(path):
    im = BG.copy().convert('RGBA')
    ov = Image.new('RGBA', (W * K, HH * K)); d = ImageDraw.Draw(ov)
    dientes(d, dict(ext=1, res=1, tilt=1, extr=1, ghost=1, ghost_crest=1, hl_tilt=1, hl_extr=1), 1.0)
    dring(d, (XM, CREST + 60), 210, 95, AMB, 1, 5, 56)
    sch = ov.resize((W, HH), Image.LANCZOS).crop((0, 130, W, 1140))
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

def voz_externa(mp3):
    """Voz ya generada fuera (p. ej. en la web de ElevenLabs) con el texto completo. El gancho lleva la voz
    real del doctor; de este audio se usa desde la primera frase después del gancho. Se transcribe con
    faster-whisper para saber cuándo empieza cada frase y se escriben tiempos.json y voz.wav."""
    import numpy as np, unicodedata, re
    from faster_whisper import WhisperModel
    tmp = os.path.join(SAL, 'voz-cache'); os.makedirs(tmp, exist_ok=True); wav = os.path.join(tmp, 'externa16k.wav')
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', mp3, '-ac', '1', '-ar', '16000', wav], check=True)
    import wave
    w_ = wave.open(wav); au = np.frombuffer(w_.readframes(w_.getnframes()), np.int16).astype(np.float32) / 32768
    os.environ.setdefault('HF_HUB_DISABLE_XET', '1')
    segs, _ = WhisperModel('small', device='cpu', compute_type='int8').transcribe(au, language='es', word_timestamps=True)
    norm = lambda x: re.sub(r'[^a-zñ0-9]', '', unicodedata.normalize('NFD', x.lower()).encode('ascii', 'ignore').decode()) if x else ''
    ws = [(norm(x.word), x.start, x.end) for sg in segs for x in sg.words]
    n0 = len(DOC_T) if DOC_VID else 0
    starts, pos = [], 0
    for i in range(n0, len(GUION)):
        k = [norm(x) for x in VOZ[i].split()[:2]]
        j = next(j for j in range(pos, len(ws) - 1) if ws[j][0] == k[0] and ws[j + 1][0].startswith(k[1][:4]))
        starts.append(j); pos = j + 1
    ini = ws[starts[0]][1] - 0.15                                   # corte del audio externo
    off = (DOC_DUR + DOC_OFF + 0.7 if DOC_VID else 0.5) - ini      # dónde cae en el vídeo
    tiempos = [[a_ + DOC_OFF, b_ + DOC_OFF] for a_, b_ in DOC_T[:n0]]
    for q, j in enumerate(starts):
        jn = starts[q + 1] - 1 if q + 1 < len(starts) else len(ws) - 1
        tiempos.append([round(ws[j][1] + off, 3), round(ws[jn][2] + off, 3)])
    json.dump(tiempos, open(TJ, 'w'))
    dur = tiempos[-1][1] + 3.5
    ins = ['-i', mp3]; flt = f'[0:a]atrim=start={ini:.3f},asetpts=PTS-STARTPTS,afade=t=in:d=0.05,adelay={int((ini + off) * 1000)}:all=1[e]'
    if DOC_VID:
        ins += ['-i', DOC_MP4]
        flt += f';[1:a]adelay={int(DOC_OFF * 1000)}:all=1,loudnorm=I=-14:TP=-1.5:LRA=11[d];[e]loudnorm=I=-14:TP=-1.5:LRA=11[e2];[d][e2]amix=inputs=2:normalize=0:duration=longest[m]'
    else: flt += ';[e]loudnorm=I=-14:TP=-1.5:LRA=11[m]'
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error'] + ins + ['-filter_complex', flt + ';[m]apad[o]', '-map', '[o]', '-t', f'{dur:.2f}', '-ar', '48000',
                    os.path.join(SAL, 'voz.wav')], check=True)
    print('voz lista:', round(tiempos[-1][1], 1), 's; audio externo desde', round(ini, 2), 's')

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
        sim = os.path.exists(PERF_SRC) or 'doctor.png' not in DOC_SRC   # imagen sin derechos confirmados o doctor provisional
        out = os.path.join(SAL, NOMBRE + ('_simulacion' if sim else '') + '.mp4'); voz = os.path.join(SAL, 'voz.wav')
        cmd = ['ffmpeg', '-y', '-loglevel', 'error', '-framerate', str(FPS), '-i', os.path.join(fr, 'f%05d.png')]
        if os.path.exists(voz) and os.path.exists(TJ): cmd += ['-i', voz, '-c:a', 'aac', '-b:a', '192k', '-ar', '48000', '-shortest']
        elif DOC_VID:   # solo la voz del doctor (gancho); el resto, en silencio hasta tener la voz
            dw_ = os.path.join(SAL, 'audio-doctor.wav')
            subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', DOC_MP4, '-vn', '-af',
                            f'adelay={int(DOC_OFF * 1000)}:all=1,loudnorm=I=-14:TP=-1.5:LRA=11,apad', '-t', f'{END:.2f}', '-ar', '48000', dw_], check=True)
            cmd += ['-i', dw_, '-c:a', 'aac', '-b:a', '192k', '-ar', '48000', '-shortest']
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
        tv = ' '.join(VOZ[len(DOC_T):]) if DOC_VID else TEXTO_VOZ
        open(os.path.join(SAL, 'texto-elevenlabs.txt'), 'w', encoding='utf-8').write(tv + '\n'); print(tv)
    elif a[0] == '--voz': generar_voz()
    elif a[0] == '--voz-externa': voz_externa(a[1])
    elif a[0] == '--tiempos':
        for (s, c, _), (x, y) in zip(GUION, TIEMPOS): print(f'{x:6.2f} {y:6.2f}  {s:13s} {c}')
        print('fin', round(END, 2))
