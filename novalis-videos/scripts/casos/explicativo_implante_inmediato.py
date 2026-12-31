"""Reel explicativo «Implante inmediato» (1080×1920, 30 fps), estilo casos clínicos / explicativos (línea Visualait).

Gancho: el doctor a cámara (src/gancho.mp4, con su voz) y pastillas ámbar → fundido al azul.
Explicación con esquemas animados sobre la voz (src/audio_usuario.m4a, desde «Cuando una muela…»):
muela dañada → extracción cuidadosa (queda la forma de las raíces) → implante centrado en el mismo hueco →
¿por qué en la misma cita? (hueco vacío frente a implante) → los meses siguientes → muela definitiva →
las ventajas → cada caso es diferente / escríbeme VALORACIÓN → final de marca «Esencia».
Reutiliza los esquemas de explicativo_perdida_hueso.py (dientes, hueso, encía, etiquetas, leyenda, subtítulos).

Uso (desde novalis-videos/):
  python3 scripts/casos/explicativo_implante_inmediato.py --preparar   # fotogramas del gancho, audio y tiempos
  python3 scripts/casos/explicativo_implante_inmediato.py --ver 2 12 20 # fotogramas sueltos en prev/
  python3 scripts/casos/explicativo_implante_inmediato.py               # montaje completo
"""
import os, sys, json, math, subprocess
import numpy as np
from PIL import Image, ImageDraw

AQUI = os.path.dirname(os.path.abspath(__file__)); RAIZ = os.path.normpath(os.path.join(AQUI, '../..'))
os.environ.setdefault('SALIDA', os.path.join(RAIZ, 'videos/perdida-hueso'))   # el módulo base lee sus propios tiempos
sys.path.insert(0, AQUI)
import explicativo_perdida_hueso as B
from explicativo_perdida_hueso import (W, H, K, HH, ESQ_DY, XM, XL, XR, OCC, CREST, LOWER, ROOT_IDX, WH, AMB, SUBC, PILL, BADGE,
                                       SM, F, ph, catmull, pline, dpath, dring, arrow, label, tag, caption, legend, dientes,
                                       lower_tooth, crest_y, rot)
import sonido_final as SF

SAL = os.path.join(RAIZ, 'videos/implante-inmediato'); SRC = os.path.join(SAL, 'src')
NOMBRE = 'implante-inmediato'
FPS = 30
G_END = 9.40                 # fin del gancho (vídeo del doctor)
V0 = 24.00                   # en la voz: justo antes de «Cuando una muela…»
FIN_DIR = os.path.join(RAIZ, 'videos/final/fr'); CART_DUR = 5.6

# ------------------------------------------------------------------ tiempos
def _pal(f): return json.load(open(os.path.join(SRC, f))) if os.path.exists(os.path.join(SRC, f)) else []
PG = _pal('palabras_gancho.json')                                    # [palabra, ini, fin] en el vídeo del gancho
PV = [[w, a - V0 + G_END, b - V0 + G_END] for w, a, b in _pal('palabras_voz.json') if a >= V0 - 0.05]   # voz en la línea del reel
V_FIN = PV[-1][2] if PV else 60
T_CART = V_FIN + 0.7; END = T_CART + CART_DUR

def T(palabra, n=1, desde=0.0):
    """Instante (línea del reel) de la n-ésima aparición de `palabra` en la voz a partir de `desde`."""
    k = 0
    for w, a, b in PV:
        if a >= desde and w.lower().strip('.,:;¿?¡!') == palabra.lower():
            k += 1
            if k == n: return a
    raise KeyError(palabra)

S_DAN = T('Cuando') - 0.3; S_EXT = T('extraemos') - 0.3; S_IMP = T('Y', 1, T('rodea')) - 0.2; S_POR = T('Así') - 0.25
S_MES = T('En', 1, T('vacío')) - 0.25; S_DEF = T('después') - 0.3; S_VEN = T('Una', 1, T('definitiva')) - 0.3; S_VAL = T('No', 1, T('tratamiento')) - 0.3
SECC = [(G_END, 'LA MUELA DAÑADA'), (S_EXT, 'EXTRACCIÓN CUIDADOSA'), (S_IMP, 'IMPLANTE INMEDIATO'), (S_POR, '¿POR QUÉ EN LA MISMA CITA?'),
        (S_MES, 'EN LOS MESES SIGUIENTES'), (S_DEF, 'LA MUELA DEFINITIVA'), (S_VEN, 'LAS VENTAJAS'), (S_VAL, 'CADA CASO ES DIFERENTE')]

def frases(pal, maxc=62):
    """Agrupa las palabras en subtítulos (por puntuación y longitud)."""
    out, cur = [], []
    for w, a, b in pal:
        cur.append((w, a, b)); txt = ' '.join(x[0] for x in cur)
        if w[-1] in '.?' or w[-1] in ',:;' and len(txt) > 22 or len(txt) > maxc:
            out.append((txt, cur[0][1], cur[-1][2])); cur = []
    if cur: out.append((' '.join(x[0] for x in cur), cur[0][1], cur[-1][2]))
    return out
SUB_G = frases(PG); SUB_V = frases(PV)
SUB_G = [(s.replace('esto.', 'esto:'), a, b) for s, a, b in SUB_G]

def subtitulo(im, t, subs, hasta):
    for i, (txt, a, b) in enumerate(subs):
        fin = min(subs[i + 1][1] if i + 1 < len(subs) else hasta, b + 0.6)
        al = ph(t, a - 0.08, a + 0.17) * (1 - ph(t, fin - 0.12, fin + 0.08))
        if al > 0: caption(im, txt, al)

# ------------------------------------------------------------------ dibujo
IX = XM                                    # implante centrado en el hueco de la muela
def implante(d, a=1.0, dy=0.0, corona=0.0, dyc=0.0):
    if a <= 0: return
    top, bot = 812 + dy, 1030 + dy
    body = [(IX - 22, top), (IX + 22, top), (IX + 18, bot - 16), (IX, bot), (IX - 18, bot - 16)]
    pline(d, body + [body[0]], AMB, a, 4)
    for k in range(8):
        y = top + 25 + k * 24
        if y < bot - 22: pline(d, [(IX - 23, y), (IX + 23, y + 8)], AMB, a * 0.85, 3)
    if corona > 0:
        pline(d, [(IX - 10, 812), (IX - 10, 792), (IX + 10, 792), (IX + 10, 812)], WH, a * corona, 3)          # pilar
        pline(d, catmull([(XM + x, y + dyc) for x, y in LOWER[:13]], False), AMB, a * corona, 5)
        pline(d, [(XM - 78, 792 + dyc), (XM + 78, 792 + dyc)], WH, a * corona * 0.8, 3)

def alveolo(d, a=0.8):
    if a > 0: dpath(d, catmull([lower_tooth(XM)[i] for i in ROOT_IDX], False, 6), WH, a, 3, 10, 8)

def esquema(st, extra=None):
    ov = Image.new('RGBA', (W * K, HH * K)); d = ImageDraw.Draw(ov)
    dientes(d, st, st.get('a0', 1.0))
    if extra: extra(d)
    return ov.resize((W, HH), Image.LANCZOS)

def pastilla(dd, txt, y, a, col=AMB, f=26):
    if a <= 0: return
    fo = F(SM, f); bb = dd.textbbox((W // 2, y), txt, font=fo, anchor='mm')
    dd.rounded_rectangle([bb[0] - 34, y - 33, bb[2] + 34, y + 33], radius=33, fill=PILL + (int(205 * a),), outline=col + (int(255 * a),), width=3)
    dd.text((W // 2, y), txt, font=fo, fill=col + (int(255 * a),), anchor='mm')

LEY = [('MUELA MUY DAÑADA', 'ya no se puede salvar', AMB, 'dañada'), ('EXTRACCIÓN CUIDADOSA', 'se conserva el hueso', WH, 'extraemos'),
       ('IMPLANTE EN EL MISMO HUECO', 'hace de nueva raíz', AMB, 'colocamos'), ('SE APROVECHA EL HUESO', 'antes de que se pierda', WH, 'aprovechamos'),
       ('EL HUESO SE UNE AL IMPLANTE', 'en los meses siguientes', WH, 'une'), ('MUELA DEFINITIVA', None, AMB, 'definitiva')]

def esc_dientes(t):
    """Escenas con el esquema completo (muela dañada → muela definitiva, salvo la comparación)."""
    st = {}; ex = []
    if t < S_EXT:                                                       # muela dañada (se mueve)
        st['a0'] = ph(t, G_END - 0.1, G_END + 0.5)
        dmg = ph(t, T('dañada') - 0.1, T('dañada') + 0.4); mv = ph(t, T('dañada'), T('dañada') + 0.3)
        wob = 2.2 * math.sin(t * 7.5) * mv
        st['ext'] = 1.0                                                 # la muela central se dibuja aparte (con su vaivén)
        def f(d):
            pts = [rot(p, (XM, 1000), wob) for p in lower_tooth(XM)]
            pline(d, catmull(pts, True), WH, st['a0'], 4)
            cr = [rot(p, (XM, 1000), wob) for p in [(XM - 10, 600), (XM + 8, 640), (XM - 6, 680), (XM + 12, 730)]]
            pline(d, cr, AMB, dmg, 4)
            c = rot((XM + 50, 665), (XM, 1000), wob)
            if dmg > 0: d.ellipse([B.S((c[0] - 20, c[1] - 25)), B.S((c[0] + 20, c[1] + 25))], fill=AMB + (B.A(dmg * 0.35),), outline=AMB + (B.A(dmg),), width=6)
            dring(d, (XM, 800), 150, 270, AMB, dmg, 5, 56)
            for sg in (-1, 1): arrow(d, (XM + 150 * sg, 560), (XM + (205 + 8 * math.sin(t * 7.5)) * sg, 560), AMB, mv, 5, 16)
            label(d, (XM + 120, 700), (840, 1135), 'MUELA DAÑADA', 'se mueve y duele', AMB, ph(t, T('salvar') - 0.2, T('salvar') + 0.3))
        ex.append(f)
    elif t < S_IMP:                                                     # extracción cuidadosa
        e = ph(t, T('extraemos'), T('rodea') + 0.3) * 0.62 + 0.38 * ph(t, S_IMP - 0.9, S_IMP - 0.1)
        st.update(ext=e, socket=ph(t, T('extraemos') + 0.3, T('cuidado') + 0.3))
        hi = ph(t, T('intacto') - 0.1, T('intacto') + 0.4)
        def f(d):
            for sx in (-1, 1): pline(d, [(XM + 105 * sx, CREST + 10), (XM + 85 * sx, 1040)], WH, hi, 6)
            label(d, (XM + 100, 960), (840, 1135), 'HUESO INTACTO', 'paredes del alveolo', WH, ph(t, T('hueso', 1, S_EXT), T('hueso', 1, S_EXT) + 0.4))
            arrow(d, (XM, 470), (XM, 380), WH, ph(t, T('extraemos'), T('extraemos') + 0.3) * (1 - ph(t, T('rodea'), T('rodea') + 0.3)), 5, 18)
        ex.append(f)
    elif t < S_POR:                                                     # implante inmediato
        st['ext'] = 1
        baja = ph(t, T('colocamos') - 0.2, T('implante', 1, S_IMP) + 0.2)
        def f(d):
            alveolo(d, 0.8)
            implante(d, ph(t, T('colocamos') - 0.3, T('colocamos')), dy=-300 * (1 - baja))
            label(d, (IX + 22, 930), (840, 1135), 'IMPLANTE', 'la nueva raíz', AMB, ph(t, T('nueva'), T('nueva') + 0.4))
            label(d, (XM - 60, 980), (230, 1135), 'HUECO DE LA MUELA', 'forma de sus raíces', WH, ph(t, T('hueco', 1, S_IMP), T('hueco', 1, S_IMP) + 0.4))
        ex.append(f)
    elif t >= S_MES and t < S_DEF:                                      # osteointegración
        st['ext'] = 1
        def f(d):
            alveolo(d, 0.8 - 0.65 * ph(t, S_MES, S_DEF - 0.3)); implante(d)
            ri = ph(t, T('hueso', 1, S_MES) - 0.3, T('hueso', 1, S_MES) + 0.2)
            for k in range(3):
                u = ((t * 0.7) + k / 3) % 1.0
                dring(d, (IX, 920), 40 + 70 * u, 115 + 70 * u, WH, ri * (1 - u) * 0.95, 3, 40)
            label(d, (IX + 70, 980), (840, 1135), 'OSTEOINTEGRACIÓN', 'el hueso se une', WH, ph(t, T('une') - 0.1, T('une') + 0.4))
        ex.append(f)
    elif t >= S_DEF and t < S_VEN:                                      # muela definitiva
        st['ext'] = 1
        c = ph(t, T('colocamos', 1, S_DEF) - 0.1, T('muela', 1, S_DEF) + 0.2)
        def f(d):
            implante(d, corona=ph(t, T('colocamos', 1, S_DEF) - 0.2, T('colocamos', 1, S_DEF) + 0.1), dyc=-220 * (1 - c))
            dring(d, (XM, 700), 140, 120, AMB, ph(t, T('definitiva') - 0.1, T('definitiva') + 0.3) * 0.85, 4, 48)
            label(d, (XM + 60, 680), (840, 1135), 'MUELA DEFINITIVA', 'sobre el implante', AMB, ph(t, T('definitiva'), T('definitiva') + 0.4))
        ex.append(f)
    else:
        return None
    return esquema(st, (lambda d: [g(d) for g in ex]))

def esc_comparacion(t):
    """Arriba: el hueco vacío pierde hueso. Abajo: con el implante inmediato se mantiene."""
    def panel(st, ex):
        p = esquema(st, ex).crop((60, 595, 1020, 1150)); return p.resize((int(p.width * 0.78), int(p.height * 0.78)), Image.LANCZOS)
    res = ph(t, T('pasa') - 0.2, T('vacío') + 0.4)
    top = panel(dict(ext=1, res=res, ghost_crest=ph(t, T('pasa') - 0.2, T('pasa') + 0.2), socket=1),
                lambda d: dring(d, (XM, crest_y(XM, 1) - 20), 200, 80, AMB, ph(t, T('vacío') - 0.2, T('vacío') + 0.3), 5, 56))
    bot = panel(dict(ext=1), lambda d: (alveolo(d, 0.8), implante(d)))
    return top, bot, ph(t, S_POR, S_POR + 0.4), ph(t, S_POR + 0.6, S_POR + 1.0)

def fondo(): return B.BG.copy().convert('RGBA')

def explicacion(t):
    im = fondo()
    if S_POR <= t < S_MES:
        top, bot, at, ab = esc_comparacion(t)
        top.putalpha(top.getchannel('A').point(lambda x: int(x * at))); bot.putalpha(bot.getchannel('A').point(lambda x: int(x * ab)))
        im.alpha_composite(top, ((W - top.width) // 2, 300)); im.alpha_composite(bot, ((W - bot.width) // 2, 830))
        dd = ImageDraw.Draw(im, 'RGBA')
        dd.text((W // 2, 280), 'SI EL HUECO SE QUEDA VACÍO', font=F(SM, 30), fill=AMB + (int(255 * at),), anchor='mb')
        dd.text((W // 2, 300 + top.height - 18), 'el hueso se pierde', font=F(SM, 24), fill=AMB + (int(255 * at),), anchor='mb')
        dd.text((W // 2, 810), 'CON EL IMPLANTE INMEDIATO', font=F(SM, 30), fill=WH + (int(255 * ab),), anchor='mb')
        dd.text((W // 2, 830 + bot.height - 18), 'el hueso se mantiene', font=F(SM, 24), fill=SUBC + (int(255 * ab),), anchor='mb')
    elif t < S_VEN:
        im.alpha_composite(esc_dientes(t), (0, ESQ_DY))
    im = im.convert('RGB'); dd = ImageDraw.Draw(im, 'RGBA'); dd._image = im
    # título de sección con fundido cruzado
    for i, (ts, txt) in enumerate(SECC):
        te = SECC[i + 1][0] if i + 1 < len(SECC) else T_CART
        a = ph(t, ts, ts + 0.4) * (1 - ph(t, te - 0.2, te + 0.15))
        tag(dd, txt, 150, a)
    if S_IMP <= t < S_POR: pastilla(dd, 'EN EL MISMO HUECO · EL MISMO DÍA', 229, ph(t, T('hueco', 1, S_IMP), T('hueco', 1, S_IMP) + 0.4) * (1 - ph(t, S_POR - 0.3, S_POR)))
    if t < S_VEN:                                                        # leyenda acumulativa
        it = [(a, b, c, T(k, 1, G_END)) for a, b, c, k in LEY]
        al = 1 - ph(t, S_VEN - 0.3, S_VEN)
        if al < 1:
            ov = Image.new('RGBA', im.size); d2 = ImageDraw.Draw(ov, 'RGBA'); d2._image = ov; legend(d2, it, 1290, t, 66)
            ov.putalpha(ov.getchannel('A').point(lambda x: int(x * al))); im.paste(ov, (0, 0), ov)
        else: legend(dd, it, 1290, t, 66)
    elif t < S_VAL: ventajas(dd, t)
    else: valoracion(dd, t)
    subtitulo(im, t, SUB_V, T_CART)
    return im

def ventajas(dd, t):
    out = 1 - ph(t, S_VAL - 0.3, S_VAL)
    fA = F('Anton-Regular.woff', 150)
    for y0, k, big, t1, t2, cue in ((260, 0, '1', 'CIRUGÍA', 'en lugar de dos', 'Una'), (720, 1, 'MENOS', 'TIEMPO', 'de tratamiento', 'menos')):
        a = ph(t, T(cue, 1, S_VEN) - 0.15, T(cue, 1, S_VEN) + 0.35) * out
        if a <= 0: continue
        dy = int((1 - a) * 24)
        dd.rounded_rectangle([110, y0 + dy, 970, y0 + 390 + dy], radius=28, fill=PILL + (int(170 * a),), outline=WH + (int(90 * a),), width=2)
        if big == '1': dd.text((290, y0 + 195 + dy), '1', font=fA, fill=AMB + (int(255 * a),), anchor='mm'); x2 = 620
        else: dd.text((290, y0 + 195 + dy), 'MENOS', font=F('Anton-Regular.woff', 92), fill=AMB + (int(255 * a),), anchor='mm'); x2 = 680
        dd.text((x2, y0 + 160 + dy), t1, font=F(SM, 52), fill=WH + (int(255 * a),), anchor='mm')
        dd.text((x2, y0 + 235 + dy), t2, font=F(SM, 30), fill=SUBC + (int(255 * a),), anchor='mm')
    fS = F(SM, 26)
    for y, nom, pasos, col, cue in ((1225, 'HABITUAL', ['EXTRACCIÓN', 'ESPERA', 'IMPLANTE', 'MUELA'], WH, 'dos'),
                                    (1365, 'INMEDIATO', ['EXTRACCIÓN + IMPLANTE', 'MUELA'], AMB, 'tiempo')):
        a0 = T(cue, 1, S_VEN)
        a = ph(t, a0 - 0.1, a0 + 0.3) * out
        if a <= 0: continue
        dd.text((110, y - 48), nom, font=F(SM, 28), fill=col + (int(255 * a),))
        x = 110; ws = [1, 1, 1, 1] if len(pasos) == 4 else [2, 1]
        for j, (p, w_) in enumerate(zip(pasos, ws)):
            aj = ph(t, a0 + 0.12 * j, a0 + 0.12 * j + 0.3) * out
            ww = 860 * w_ / 4 - 10
            dd.rounded_rectangle([x, y, x + ww, y + 62], radius=12, fill=(AMB if col == AMB else BADGE) + (int(240 * aj),))
            dd.text((x + ww / 2, y + 31), p, font=fS, fill=((30, 50, 85) if col == AMB else WH) + (int(255 * aj),), anchor='mm'); x += ww + 10

def valoracion(dd, t):
    a1 = ph(t, S_VAL + 0.2, S_VAL + 0.7)
    dd.text((W // 2, 420), 'No todos los casos', font=F(SM, 44), fill=WH + (int(255 * a1),), anchor='mm')
    dd.text((W // 2, 485), 'lo permiten', font=F(SM, 44), fill=WH + (int(255 * a1),), anchor='mm')
    for j, (y_, t_) in enumerate(((640, 'HUESO SUFICIENTE'), (740, 'SIN INFECCIÓN ACTIVA'), (840, 'ESTABILIDAD DEL IMPLANTE'))):
        a = ph(t, T('por', 1, S_VAL) + 0.35 * j, T('por', 1, S_VAL) + 0.35 * j + 0.35)
        if a <= 0: continue
        dd.ellipse([150, y_ - 22, 194, y_ + 22], outline=AMB + (int(255 * a),), width=4)
        dd.text((230 + int((1 - a) * 20), y_), t_, font=F(SM, 32), fill=WH + (int(255 * a),), anchor='lm')
    a2 = ph(t, T('Escríbeme') - 0.1, T('Escríbeme') + 0.3)
    dd.text((W // 2, 1050), 'ESCRÍBEME', font=F(SM, 40), fill=WH + (int(255 * a2),), anchor='mm')
    a3 = ph(t, T('valoración') - 0.1, T('valoración') + 0.25)
    if a3 > 0:
        s = 0.85 + 0.15 * a3 + 0.03 * math.sin(max(0, t - T('valoración')) * 4) * a3     # entra con un pequeño «pop» y late suave
        bw, bh = 740 * s, 190 * s; cx, cy = W // 2, 1195
        dd.rounded_rectangle([cx - bw / 2, cy - bh / 2, cx + bw / 2, cy + bh / 2], radius=40, fill=PILL + (int(220 * a3),), outline=AMB + (int(255 * a3),), width=5)
        dd.text((cx, cy), 'VALORACIÓN', font=F('Anton-Regular.woff', int(120 * s)), fill=AMB + (int(255 * a3),), anchor='mm')
    a4 = ph(t, T('y', 1, T('valoración')) - 0.1, T('y', 1, T('valoración')) + 0.3)
    dd.text((W // 2, 1360), 'y te cuento si el tuyo es uno de ellos', font=F(SM, 28), fill=SUBC + (int(255 * a4),), anchor='mm')

# ------------------------------------------------------------------ gancho (doctor)
GFR = os.path.join(SRC, 'gfr')
from PIL import ImageFont, ImageFilter, ImageChops
FU = os.path.join(RAIZ, 'assets/fuentes/')
def J(s, v='Medium'):
    f = ImageFont.truetype(FU + 'Jost.ttf', s); f.set_variation_by_name(v); return f
TINTA = (8, 28, 48); AMA = (0xF7, 0xC4, 0x30); BL = (255, 255, 255)
def eo(x, n=3): x = min(max(x, 0), 1); return 1 - (1 - x) ** n
def _alfa(c, a):
    if a >= 1: return c
    c = c.copy(); c.putalpha(c.getchannel('A').point(lambda v: int(v * a))); return c
def _tracking(d, xy, txt, f, fill, tr):
    ws = [d.textlength(c, font=f) for c in txt]; x = xy[0] - (sum(ws) + tr * (len(txt) - 1)) / 2
    for c, w in zip(txt, ws): d.text((x, xy[1]), c, font=f, fill=fill, anchor='lm'); x += w + tr
def _con_sombra(im, capa, al=1.0):
    """Como en los testimonios: halo oscuro amplio y suave + sombra corta, para leer el blanco sobre la bata."""
    A = capa.getchannel('A'); bb = A.getbbox()
    if not bb: return
    x0, y0, x1, y1 = bb; m = 60; cx = (max(0, x0 - m), max(0, y0 - m), min(W, x1 + m), min(H, y1 + m))
    h = A.crop(cx).filter(ImageFilter.MaxFilter(21)).filter(ImageFilter.GaussianBlur(26)).point(lambda v: int(min(255, v * 1.6) * 0.62 * al))
    n = Image.new('RGBA', h.size, TINTA + (255,)); n.putalpha(h); im.alpha_composite(n, cx[:2])
    s_ = Image.new('RGBA', (W, H), TINTA + (255,)); s_.putalpha(A.filter(ImageFilter.GaussianBlur(9)).point(lambda v: int(v * 0.75 * al)))
    im.alpha_composite(s_, (0, 3)); im.alpha_composite(_alfa(capa, al))

Y_SUBG = 1010                     # subtítulos del doctor: a la altura del pecho
def grupos_gancho(pal, maxc=24):
    out, cur = [], []
    for w, a, b in pal:
        txt = ' '.join(x[0] for x in cur + [(w,)])
        if cur and len(txt) > maxc: out.append(cur); cur = []
        cur.append((w, a, b))
        if w[-1] in '.,:;?': out.append(cur); cur = []
    if cur: out.append(cur)
    return [(' '.join(x[0] for x in g).rstrip('.,'), g[0][1], g[-1][2]) for g in out]
CORTE_G = [6, 2, 4, 4, 4, 4, 4]      # frases con sentido: «A la mayoría de mis pacientes / les sorprende / cuando les digo esto: / …»
def _por_sentido(pal):
    if len(pal) != sum(CORTE_G): return grupos_gancho(pal)
    out, i = [], 0
    for n in CORTE_G:
        g = pal[i:i + n]; i += n; txt = ' '.join(x[0] for x in g).replace('como lo', 'cómo lo')
        out.append((txt.rstrip('.,') if not txt.endswith('esto.') else txt[:-1] + ':', g[0][1], g[-1][2]))
    return out
SUBG = _por_sentido(PG)

def sub_gancho(im, t):
    for i, (txt, a, b) in enumerate(SUBG):
        e = min(SUBG[i + 1][1] if i + 1 < len(SUBG) else G_END, b + 0.5)
        if a - 0.05 <= t < e:
            ein = eo((t - a + 0.05) / 0.18); al = min(ein, 1 - ph(t, e - 0.06, e)); dy = round(10 * (1 - ein))
            capa = Image.new('RGBA', (W, H), (0, 0, 0, 0)); ImageDraw.Draw(capa).text((W / 2, Y_SUBG + dy), txt, font=J(68), fill=BL, anchor='mm')
            if ein < 1: capa = capa.filter(ImageFilter.GaussianBlur(3 * (1 - ein)))
            _con_sombra(im, capa, al); return

TIT = [('IMPLANTE INMEDIATO', 'Muela fuera e implante', 'el mismo día'), ('UNA SOLA CITA', 'Extracción + implante', 'en la misma cita')]
Y_TG = 1300                        # título: panel de vidrio oscuro sobre la parte baja de la bata (lejos de la cara)
def titulo_gancho(im, t):
    tp = T_G('Podemos')
    for k, (t0, t1) in enumerate(((0.3, tp - 0.15), (tp, G_END))):
        if not (t0 <= t < t1 + 0.3): continue
        a = eo((t - t0) / 0.45); sal = 1 - ph(t, t1 - 0.05, t1 + 0.25); al = a * sal
        if al <= 0: continue
        kick, l1, l2 = TIT[k]
        bw, bh = 860, 250; cx = W // 2; hw = bw / 2 * (0.7 + 0.3 * a)
        bb = [round(cx - hw), Y_TG - bh // 2, round(cx + hw), Y_TG + bh // 2]
        fondo = im.crop(bb).convert('RGB').filter(ImageFilter.GaussianBlur(22)); fondo = Image.blend(fondo, Image.new('RGB', fondo.size, TINTA), 0.62)
        mk = Image.new('L', fondo.size, 0); ImageDraw.Draw(mk).rounded_rectangle([0, 0, fondo.width - 1, fondo.height - 1], 34, fill=int(255 * al))
        sh = Image.new('RGBA', (W, H), (0, 0, 0, 0)); ImageDraw.Draw(sh).rounded_rectangle([bb[0], bb[1] + 16, bb[2], bb[3] + 16], 34, fill=TINTA + (int(120 * al),))
        im.alpha_composite(sh.filter(ImageFilter.GaussianBlur(22))); im.paste(fondo, bb[:2], mk)
        capa = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(capa)
        d.rounded_rectangle(bb, 34, outline=(255, 255, 255, 60), width=2)
        e1 = eo((t - t0 - 0.1) / 0.5); l = 26 * e1
        d.rectangle([cx - l, Y_TG - 86, cx + l, Y_TG - 84], fill=AMA + (255,))
        _tracking(d, (cx, Y_TG - 56), kick, J(28, 'Regular'), (255, 255, 255, int(230 * e1)), 4 + 8 * (1 - e1))
        e2 = eo((t - t0 - 0.2) / 0.5, 4); e3 = eo((t - t0 - 0.35) / 0.5, 4)
        d.text((cx, Y_TG + 10 + 20 * (1 - e2)), l1, font=J(60, 'Medium'), fill=BL + (int(255 * e2),), anchor='mm')
        d.text((cx, Y_TG + 82 + 20 * (1 - e3)), l2, font=J(60, 'SemiBold'), fill=AMA + (int(255 * e3),), anchor='mm')
        im.alpha_composite(_alfa(capa, sal))

def gancho(t):
    n = len(os.listdir(GFR)); im = Image.open(os.path.join(GFR, '%04d.png' % min(n, int(t * 25) + 1))).convert('RGBA')
    titulo_gancho(im, t); sub_gancho(im, t)
    return im.convert('RGB')

def T_G(palabra):
    for w, a, b in PG:
        if w.lower().strip('.,:;') == palabra.lower(): return a
    raise KeyError(palabra)

def final_marca(t):
    i = min(int(round((t - T_CART) * FPS)), len(os.listdir(FIN_DIR)) - 1)
    return Image.open(os.path.join(FIN_DIR, 'f%03d.png' % i)).convert('RGB')

def frame(t):
    if t < G_END - 0.15: return gancho(t)
    if t < G_END + 0.2:                                                   # fundido del doctor al azul
        return Image.blend(gancho(min(t, G_END - 0.01)), explicacion(max(t, G_END)), ph(t, G_END - 0.15, G_END + 0.2))
    if t >= T_CART:
        im = final_marca(t)
        if t < T_CART + 0.3: im = Image.blend(explicacion(T_CART - 1 / FPS), im, ph(t, T_CART, T_CART + 0.3))
        return im
    return explicacion(t)

# ------------------------------------------------------------------ audio y render
def preparar():
    os.makedirs(GFR, exist_ok=True)
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', os.path.join(SRC, 'gancho.mp4'), '-t', str(G_END + 0.2),
                    '-vf', 'scale=in_range=tv:out_range=pc:in_color_matrix=bt709:flags=accurate_rnd+full_chroma_int', os.path.join(GFR, '%04d.png')], check=True)

# ------------------------------------------------------------------ sonido: música y efectos (todo sintetizado, sin licencias)
NOTA = lambda m: 440.0 * 2 ** ((m - 69) / 12)
PENTA = [76, 79, 81, 83, 86, 88]                  # Mi menor pentatónica (tonalidad del piano de fondo): E5 G5 A5 B5 D6 E6

def cristal(f, dur=1.2):
    """Nota de cristal: tono limpio, brillo tenue y cola larga."""
    return SF.tono(f, dur, 0.45, 0.5) * 0.9

def burbuja(f0=500, f1=900, dur=0.18):
    n = int(dur * SF.SR); t = np.arange(n) / SF.SR; f = f0 + (f1 - f0) * (t / dur) ** 0.5
    return np.sin(2 * np.pi * np.cumsum(f) / SF.SR) * np.exp(-t / 0.05)

def efectos(pon):
    W_ = lambda d, a, b, s=0: SF.whoosh(d, a, b, 0.55, s)
    # gancho: entrada de cada título
    pon(W_(0.6, 400, 2400, 1), 0.05, 0.05, -0.3); pon(cristal(NOTA(76)), 0.45, 0.022)
    tp = T_G('Podemos'); pon(W_(0.5, 600, 2600, 2), tp - 0.3, 0.045, 0.3); pon(cristal(NOTA(83)), tp + 0.1, 0.022)
    # transición del doctor al esquema: aire + acorde suave
    pon(W_(0.9, 300, 3000, 3), G_END - 0.6, 0.07)
    L, R = SF.acorde([NOTA(m) for m in (52, 59, 64, 67)], 2.4, 0.25, 1.4); pon((L, R), G_END - 0.1, 0.03)
    # cambio de sección: aire breve que cruza de lado a lado
    for k, (ts, _) in enumerate(SECC[1:]): pon(W_(0.55, 700, 2200, 10 + k), ts - 0.25, 0.04, 0.4 if k % 2 else -0.4)
    # leyenda: una nota de cristal por paso, en escala ascendente
    for j, (_, _, _, cue) in enumerate(LEY): pon(cristal(NOTA(PENTA[j])), T(cue, 1, G_END), 0.022, -0.2)
    # muela dañada: dos toques graves, ligeramente tensos
    td = T('dañada'); pon(SF.tono(NOTA(55), 1.2, 0.2, 0.5), td, 0.03); pon(SF.tono(NOTA(54), 1.2, 0.2, 0.5), td + 0.22, 0.025)
    pon(SF.tick(0.2, 1800, 4), T('salvar') - 0.1, 0.05, 0.4)
    # extracción: aire que sube mientras la muela sale; toque limpio en «intacto»
    te = T('extraemos'); pon(W_(2.6, 250, 1800, 21), te - 0.1, 0.05)
    pon(cristal(NOTA(88), 1.6), T('intacto'), 0.018, 0.4); pon(SF.tick(0.2, 2400, 5), T('hueso', 1, S_EXT), 0.04, 0.4)
    # implante: baja con un barrido y asienta con un golpe grave suave
    tc = T('colocamos'); pon(W_(0.7, 2400, 500, 22), tc - 0.3, 0.05)
    tb = T('implante', 1, S_IMP) + 0.2; pon(SF.golpe_grave(0.9, 110, 50), tb, 0.10); pon(SF.tick(0.15, 3200, 6), tb, 0.03)
    pon(SF.tick(0.2, 2400, 7), T('hueco', 1, S_IMP), 0.035, -0.4); pon(cristal(NOTA(83)), T('nueva'), 0.02, 0.4)
    # comparación: el hueso que se pierde (tono que cae) y el que se mantiene (acorde estable)
    pon(W_(0.6, 500, 2000, 23), S_POR + 0.6, 0.035)
    n = int(1.6 * SF.SR); t_ = np.arange(n) / SF.SR; cae = np.sin(2 * np.pi * np.cumsum(330 * 2 ** (-t_ / 1.6)) / SF.SR) * SF.env_adsr(n, 0.15, 0.7)
    pon(cae, T('pasa') - 0.2, 0.025)
    # osteointegración: burbujas suaves con cada onda y brillo en «une»
    ti = T('hueso', 1, S_MES) - 0.3
    for k in range(int((S_DEF - ti) / 0.48)): pon(burbuja(380 + 30 * (k % 3), 620 + 40 * (k % 3)), ti + k * 0.48, 0.03, (-0.3, 0, 0.3)[k % 3])
    pon(SF.destello(1.0, 8), T('une') - 0.2, 0.06)
    # muela definitiva: baja la corona, asienta y brilla
    tcd = T('colocamos', 1, S_DEF); pon(W_(0.6, 2200, 600, 24), tcd - 0.2, 0.045)
    tm = T('muela', 1, S_DEF) + 0.2; pon(SF.golpe_grave(0.7, 120, 60), tm, 0.07); pon(SF.destello(0.9, 9), T('definitiva'), 0.07)
    L, R = SF.acorde([NOTA(m) for m in (64, 67, 71, 74)], 2.2, 0.08, 1.2); pon((L, R), T('definitiva'), 0.025)
    # ventajas: cada tarjeta con una nota; cada paso de la línea con un toque mínimo
    pon(cristal(NOTA(76)), T('Una', 1, S_VEN), 0.025); pon(SF.golpe_grave(0.5, 90, 55), T('Una', 1, S_VEN), 0.05)
    pon(cristal(NOTA(79)), T('menos', 1, S_VEN), 0.025); pon(SF.golpe_grave(0.5, 90, 55), T('menos', 1, S_VEN), 0.05)
    for j in range(4): pon(SF.tick(0.15, 2000 + 150 * j, 30 + j), T('dos', 1, S_VEN) + 0.12 * j, 0.03, -0.3 + 0.2 * j)
    for j in range(2): pon(SF.tick(0.15, 2600 + 200 * j, 40 + j), T('tiempo', 1, S_VEN) + 0.12 * j, 0.035)
    # valoración: tres toques en la lista, aire en «Escríbeme» y acorde con brillo en VALORACIÓN
    for j in range(3): pon(cristal(NOTA(PENTA[j + 1])), T('por', 1, S_VAL) + 0.35 * j, 0.016, -0.3)
    pon(W_(0.5, 600, 2400, 50), T('Escríbeme') - 0.3, 0.04)
    tv = T('valoración'); pon(SF.golpe_grave(0.7, 100, 50), tv, 0.08); pon(SF.destello(1.0, 10), tv, 0.06)
    L, R = SF.acorde([NOTA(m) for m in (52, 64, 67, 71, 76)], 2.6, 0.05, 1.6); pon((L, R), tv, 0.03)
    pon(W_(0.7, 1800, 500, 51), T_CART - 0.5, 0.04)

MUSICA = 'musica.m4a'          # piano de fondo de la clínica (src/, el mismo del reel de María, en Mi menor); se usa 0–52,5 s
def musica_fondo(voz, sr, nivel=-31.0):
    """Como en el reel de María: piano a ~ −31 LUFS, se aparta 4 dB cuando se habla y se apaga al entrar el final de marca."""
    from scipy.io import wavfile
    from scipy.ndimage import maximum_filter1d, uniform_filter1d
    n = len(voz); tmp = os.path.join(SAL, 'pase_m.wav')
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', os.path.join(SRC, MUSICA), '-t', '52.5',
                    '-af', f'loudnorm=I={nivel}:TP=-9:LRA=7,aresample={sr}', '-ac', '2', tmp], check=True)
    _, m = wavfile.read(tmp); os.remove(tmp); m = m.astype(np.float32) / 32768
    out = np.zeros((n, 2), np.float32); out[:min(n, len(m))] = m[:n]
    env = np.convolve(np.abs(voz[:, 0]), np.ones(int(0.05 * sr)) / int(0.05 * sr), 'same')
    hay = uniform_filter1d(maximum_filter1d((env > 0.02).astype(np.float32), int(0.4 * sr)), int(0.3 * sr))
    t = np.arange(n) / sr; g = (1 - 0.37 * hay) * np.clip(t / 1.0, 0, 1) * np.clip((T_CART + 0.6 - t) / 1.6, 0, 1)
    return out * g[:, None]

def audio():
    from scipy.io import wavfile
    sr = 48000; tmp = os.path.join(SAL, 'pase_')
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', os.path.join(SRC, 'gancho.mp4'), '-t', str(G_END), '-af',
                    f'afade=t=out:st={G_END - 0.12}:d=0.12,loudnorm=I=-14:TP=-1.5:LRA=11,aresample={sr}', '-ac', '2', tmp + 'g.wav'], check=True)
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-ss', str(V0), '-i', os.path.join(SRC, 'audio_usuario.m4a'), '-t', str(V_FIN - G_END + 0.5), '-af',
                    f'afade=t=in:d=0.05,loudnorm=I=-14:TP=-1.5:LRA=11,aresample={sr}', '-ac', '2', tmp + 'v.wav'], check=True)
    n = int(round(END * sr)); a = np.zeros((n, 2), np.float32)
    for f, t0 in ((tmp + 'g.wav', 0.0), (tmp + 'v.wav', G_END)):
        _, x = wavfile.read(f); x = x.astype(np.float32) / 32768; i = int(round(t0 * sr)); m = min(len(x), n - i); a[i:i + m] += x[:m]
    voz = a.copy()
    fx = np.zeros_like(a)                                                                # bus de efectos (lleva reverb)
    def pon(s_, t0, g, pan=0.0, bus=None):
        bus = fx if bus is None else bus
        if isinstance(s_, tuple): s_ = np.stack(s_, 1)
        s_ = np.asarray(s_, np.float32); s_ = s_ if s_.ndim == 2 else np.stack([s_ * (1 - max(pan, 0)), s_ * (1 + min(pan, 0))], 1)
        i = int(round(t0 * sr)); m = min(len(s_), n - i)
        if m > 0 and i >= 0: bus[i:i + m] += s_[:m] * g
    efectos(pon)
    from scipy import signal as _sg
    fxL = SF.reverb(fx[:, 0], 1.8, 0.30, 11); fxR = SF.reverb(fx[:, 1], 1.8, 0.30, 12)
    a = voz + np.stack([fxL, fxR], 1).astype(np.float32)
    a += musica_fondo(voz, sr)
    pon(SF.mezcla(CART_DUR).astype(np.float32), T_CART, 1.0, bus=a)
    x_ = np.abs(a); a = np.where(x_ > 0.9, np.sign(a) * (0.9 + 0.1 * np.tanh((x_ - 0.9) / 0.1)), a)     # limitador suave, solo en los picos
    wavfile.write(os.path.join(SAL, 'audio_final.wav'), sr, (np.clip(a, -1, 1) * 32767).astype(np.int16))
    for f in (tmp + 'g.wav', tmp + 'v.wav'): os.remove(f)

# ------------------------------------------------------------------ portada (sin el doctor: muela fuera e implante en el mismo hueco)
TIT_P = ('Extracción e implante', 'en la misma cita')
def portada(path, tit=None):
    tit = tit or TIT_P
    """Portada premium: azul noche, esquema de líneas finas que se funde con el fondo, implante iluminado en ámbar,
    título en Jost y pie mínimo (1 cirugía · 1 cita). Todo dentro del recorte 4:5 (filas 285–1635)."""
    y = np.linspace(0, 1, H)[:, None, None]
    top, bot = np.array([62, 98, 142]), np.array([40, 70, 110])
    bg = (top * (1 - y) + bot * y) * np.ones((1, W, 1))
    xx = (np.arange(W) - W / 2)[None, :]; yy = (np.arange(H) - 1080)[:, None]
    luz = np.exp(-(xx ** 2 / (2 * 420 ** 2) + yy ** 2 / (2 * 520 ** 2)))[..., None] * np.array([26, 36, 46])   # luz suave en el centro
    im = Image.fromarray(np.clip(bg + luz, 0, 255).astype(np.uint8)).convert('RGBA')
    Y0 = 585
    E = esquema(dict(ext=1), lambda d: (alveolo(d, 0.55), implante(d)))
    low = Image.new('RGBA', E.size); low.paste(E.crop((0, Y0, W, HH)), (0, Y0))
    ov = Image.new('RGBA', (W * K, HH * K)); d = ImageDraw.Draw(ov); DY = -300
    dpath(d, catmull([(x, yv + DY) for x, yv in lower_tooth(XM)], True, 6), WH, 0.7, 3, 12, 12)
    low.alpha_composite(ov.resize((W, HH), Image.LANCZOS))
    c0x, c0y, c1x, c1y = 150, 290, 930, 1075; sch = low.crop((c0x, c0y, c1x, c1y)); esc = 0.64
    sch = sch.resize((int(sch.width * esc), int(sch.height * esc)), Image.LANCZOS)
    # se funde con el fondo: muelas vecinas atenuadas y hueso que se desvanece abajo
    sw, sh_ = sch.size; u = np.abs(np.arange(sw) - sw / 2) / (sw / 2); v = np.arange(sh_) / sh_
    m = (np.clip(1.15 - u ** 1.6 * 0.95, 0.28, 1)[None, :] * np.clip((1 - v) / 0.16, 0, 1)[:, None])
    sch.putalpha(Image.fromarray((np.array(sch.getchannel('A'), float) * m).astype(np.uint8)))
    ox, oy = (W - sw) // 2, 790
    gx, gy = ox + int((IX - c0x) * esc), oy + int((920 - c0y) * esc)
    g = Image.new('L', (W, H), 0); ImageDraw.Draw(g).ellipse([gx - 70, gy - 115, gx + 70, gy + 115], fill=150)
    halo = Image.new('RGBA', (W, H), AMB + (255,)); halo.putalpha(g.filter(ImageFilter.GaussianBlur(70))); im.alpha_composite(halo)
    im.alpha_composite(sch, (ox, oy))
    dd = ImageDraw.Draw(im, 'RGBA')
    _tracking(dd, (W // 2, 410), 'IMPLANTE INMEDIATO', J(36, 'Medium'), AMB + (255,), 12)
    dd.text((W // 2, 520), tit[0], font=J(98, 'Regular'), fill=(245, 248, 252, 255), anchor='mm')
    dd.text((W // 2, 640), tit[1], font=J(112, 'SemiBold'), fill=AMB + (255,), anchor='mm')
    dd.rectangle([W // 2 - 70, 718, W // 2 + 70, 721], fill=AMB + (255,))                       # subrayado fino bajo «el mismo día»
    # pie: dos datos separados por una línea fina
    yb = 1395
    for cx, n_, t_ in ((W // 2 - 215, '1', 'CIRUGÍA'), (W // 2 + 215, '1', 'CITA')):
        fn, fl = J(84, 'Regular'), J(38, 'Medium'); wn = dd.textlength(n_, font=fn)
        wl = sum(dd.textlength(c, font=fl) for c in t_) + 8 * (len(t_) - 1); x0 = cx - (wn + 18 + wl) / 2
        dd.text((x0, yb), n_, font=fn, fill=AMB + (255,), anchor='lm')
        _tracking(dd, (x0 + wn + 18 + wl / 2, yb), t_, fl, (225, 233, 244, 255), 8)
    dd.line([(W // 2, yb - 42), (W // 2, yb + 42)], fill=(255, 255, 255, 90), width=2)
    lg = B.LOGO.resize((150, int(150 * B.LOGO.height / B.LOGO.width)), Image.LANCZOS)
    lg.putalpha(lg.getchannel('A').point(lambda q: int(q * 0.85))); im.alpha_composite(lg, ((W - 150) // 2, 1485))
    im = im.convert('RGB'); im.save(path); im.crop((0, 285, W, 1635)).save(path.replace('.png', '-4x5.png'))
    im.crop((0, 240, W, 1680)).save(path.replace('.png', '-3x4.png')); print(path)

def main():
    args = sys.argv[1:]
    if args and args[0] == '--preparar': preparar(); return
    if args and args[0] == '--portada': portada(os.path.join(SAL, NOMBRE + '_portada.png')); return
    if args and args[0] == '--ver':
        pv = os.path.join(SAL, 'prev'); os.makedirs(pv, exist_ok=True)
        for x in args[1:]: frame(float(x)).save(os.path.join(pv, f'p_{float(x):05.2f}.png'))
        return
    if args and args[0] == '--tiempos':
        for ts, s in SECC: print(f'{ts:6.2f} {s}')
        print('cartela', round(T_CART, 2), 'fin', round(END, 2)); return
    if args and args[0] == '--rango':
        for i in range(int(args[1]), int(args[2])): frame(i / FPS).save(os.path.join(SAL, 'fr', f'f{i:05d}.png'), compress_level=1)
        return
    if not os.path.isdir(GFR): preparar()
    if not os.path.isdir(FIN_DIR) or len(os.listdir(FIN_DIR)) < int(round(CART_DUR * FPS)):
        subprocess.run([sys.executable, os.path.join(AQUI, 'final_novalis_esencia.py')], check=True)
    audio()
    fr = os.path.join(SAL, 'fr'); os.makedirs(fr, exist_ok=True)
    for f_ in os.listdir(fr): os.remove(os.path.join(fr, f_))
    N = int(round(END * FPS)); k = 4; paso = (N + k - 1) // k
    ps = [subprocess.Popen([sys.executable, __file__, '--rango', str(i * paso), str(min(N, (i + 1) * paso))]) for i in range(k)]
    for p in ps: p.wait()
    out = os.path.join(SAL, NOMBRE + '.mp4'); tmp = out + '.tmp.mp4'
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-framerate', str(FPS), '-i', os.path.join(fr, 'f%05d.png'),
                    '-i', os.path.join(SAL, 'audio_final.wav'),
                    '-vf', 'scale=in_range=pc:out_color_matrix=bt709:out_range=tv:flags=accurate_rnd+full_chroma_int,format=yuv420p',
                    '-c:v', 'libx264', '-preset', 'slower', '-crf', '8', '-tune', 'film', '-profile:v', 'high', '-level', '5.1',
                    '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-color_range', 'tv',
                    '-c:a', 'aac', '-b:a', '320k', '-ar', '48000', '-shortest', tmp], check=True)
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', tmp, '-c', 'copy', '-color_primaries', 'unknown',
                    '-color_trc', 'unknown', '-colorspace', 'unknown', '-movflags', '+faststart', out], check=True)
    os.remove(tmp); print('listo', out, f'{END:.1f} s')

if __name__ == '__main__':
    main()
