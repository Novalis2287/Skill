"""Reel «Perder dientes puede hacerte ganar peso» (Clínica Novalis, Dr. Martín Aguirre). ≈ 60 s, 1080×1920, 30 fps.

Tramos (tiempos del montaje):
  1) gancho    avatar HeyGen 0,00–4,25 s con su audio y lipsync; rótulo «Perder dientes → ganar peso».
  2) estudios  voz en off (m4a desde 2,4 s hasta el final) sobre el degradado azul, con tarjetas de datos.
  3) avatar    desde 4,42 s del avatar hasta el final, con rótulos de apoyo.
  4) cartela   2,5 s: logo, «¿Te gustaría tener la sonrisa de tus sueños?» y el teléfono.
Color: el vídeo del avatar no se toca (SDR BT.709, sin filtros); los gráficos se codifican con matriz BT.709.

Material fuera del repositorio, en videos/dientes-peso/src/: avatar.mp4 (HeyGen) y voz.m4a (voz en off).
Uso (desde novalis-videos/):
  python3 scripts/casos/reel_dientes_peso.py --preparar      # fotogramas del avatar + audio montado + transcripción
  python3 scripts/casos/reel_dientes_peso.py --ver 2 8 20    # fotogramas sueltos en <SALIDA>/prev
  python3 scripts/casos/reel_dientes_peso.py --todo          # render + mp4 + srt
"""
import json, math, os, subprocess, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import explicativo_blanqueamiento_v2 as b          # utilidades comunes (fuentes, subtítulos, supermuestreo…)
from PIL import Image, ImageDraw, ImageFilter

F, A, S, K, ph, ease, lerp, _sobre, caption = b.F, b.A, b.S, b.K, b.ph, b.ease, b.lerp, b._sobre, b.caption
W, H, FPS = 1080, 1920, 30
RAIZ = b.RAIZ
SAL = os.environ.get('SALIDA', os.path.join(RAIZ, 'videos/dientes-peso'))
SRC = os.path.join(SAL, 'src')
NOMBRE = 'perder-dientes-ganar-peso'
AZUL, NEGRO, BLA = (10, 127, 217), (20, 22, 28), (255, 255, 255)
MPR = 'MPLUSRounded1c-ExtraBold.woff'; MPM = 'MPLUSRounded1c-Medium.woff'; ANTON = 'Anton-Regular.woff'

# degradado de la marca para el tramo de los estudios
BG = Image.new('RGB', (W, H)); _d = ImageDraw.Draw(BG)
for y in range(H):
    u = y / H; _d.line([(0, y), (W, y)], fill=tuple(int(p * (1 - u) + q * u) for p, q in zip((0x6A, 0x88, 0xB0), (0x46, 0x64, 0x8E))))

# ------------------------------------------------------------------ línea de tiempo
G_FIN = 4.25                 # fin del gancho (tiempo del avatar = tiempo del montaje)
M_INI, M_FIN = 2.25, 25.30   # tramo de la voz en off (tiempos del m4a): «Lo» empieza en 2,30 s; termina en «23 %»
AV2_INI = 4.42               # el avatar se retoma aquí…
AV_FIN = 34.6                # …hasta el final del vídeo de HeyGen
T_EST = G_FIN                                  # empiezan los estudios
T_AV2 = T_EST + (M_FIN - M_INI)                # vuelve el avatar
T_CART = T_AV2 + (AV_FIN - AV2_INI)            # cartela
CART_DUR = 2.5
END = T_CART + CART_DUR
def m2t(m): return T_EST + (m - M_INI)         # tiempo del m4a → montaje
def a2t(a): return T_AV2 + (a - AV2_INI)       # tiempo del avatar (tramo 3) → montaje

# ------------------------------------------------------------------ rótulo Novalis (caja blanca, borde azul, letra negra redondeada)
def rotulo(im, txt, y, a=1.0, fs=54):
    if a <= 0 or not txt: return im
    f = F(MPR, fs * K); md = ImageDraw.Draw(Image.new('L', (1, 1)))
    partes = txt.split('→'); FL = 74 * K          # la flecha se dibuja (la fuente redondeada no la tiene)
    ws = [md.textlength(p_.strip(), font=f) for p_ in partes]; tw = sum(ws) + FL * (len(partes) - 1)
    bw, bh = tw + 70 * K, fs * K + 48 * K; x0 = (W * K - bw) // 2; y0 = int(y * K + (1 - ease(a)) * 14 * K)
    ov = Image.new('RGBA', (W * K, H * K))
    sm = Image.new('L', ov.size, 0); ImageDraw.Draw(sm).rounded_rectangle([x0, y0 + 8 * K, x0 + bw, y0 + bh + 8 * K], 24 * K, fill=int(90 * a))
    sh = Image.new('RGBA', ov.size, (10, 25, 50, 0)); sh.putalpha(sm.filter(ImageFilter.GaussianBlur(10 * K))); ov.alpha_composite(sh)
    d = ImageDraw.Draw(ov)
    d.rounded_rectangle([x0, y0, x0 + bw, y0 + bh], 24 * K, fill=BLA + (A(a),), outline=AZUL + (A(a),), width=5 * K)
    x = (W * K - tw) / 2; yc = y0 + bh // 2
    for i, (p_, w_) in enumerate(zip(partes, ws)):
        d.text((x, yc), p_.strip(), font=f, fill=NEGRO + (A(a),), anchor='lm'); x += w_
        if i + 1 < len(partes):          # flecha azul
            x1, x2 = x + 16 * K, x + FL - 16 * K
            d.line([(x1, yc), (x2 - 10 * K, yc)], fill=AZUL + (A(a),), width=6 * K)
            d.polygon([(x2, yc), (x2 - 18 * K, yc - 13 * K), (x2 - 18 * K, yc + 13 * K)], fill=AZUL + (A(a),)); x += FL
    return _sobre(im, ov)

# ------------------------------------------------------------------ rótulo «liquid glass»
# Cristal esmerilado: lo que hay detrás se ve difuminado y algo más claro a través de la píldora, con un borde
# fino luminoso, un brillo especular arriba, una sombra suave y el texto blanco redondeado con sombra.
GLASS = {'A': dict(tinte=(255, 255, 255), fuerza=0.16, texto=BLA, sombra_txt=True),     # cristal claro, letra blanca
         'B': dict(tinte=(255, 255, 255), fuerza=0.55, texto=NEGRO, sombra_txt=False),  # cristal lechoso, letra oscura
         'C': dict(tinte=AZUL, fuerza=0.30, texto=BLA, sombra_txt=True)}                # cristal azul Novalis
def rotulo_glass(im, txt, y, a=1.0, fs=50, var='A'):
    if a <= 0 or not txt: return im
    from PIL import ImageEnhance, ImageChops
    g = GLASS[var]; f = F(MPR, fs); md = ImageDraw.Draw(Image.new('L', (1, 1)))
    partes = txt.split('→'); FL = 66
    ws = [md.textlength(p_.strip(), font=f) for p_ in partes]; tw = sum(ws) + FL * (len(partes) - 1)
    bw, bh = int(tw + 84), int(fs + 52); x0 = (W - bw) // 2; y0 = int(y + (1 - ease(a)) * 16); R = bh // 2
    caja = (x0, y0, x0 + bw, y0 + bh)
    m = Image.new('L', (bw, bh), 0); ImageDraw.Draw(m).rounded_rectangle([0, 0, bw - 1, bh - 1], R, fill=255)
    # sombra suave
    sm = Image.new('L', im.size, 0); ImageDraw.Draw(sm).rounded_rectangle([x0, y0 + 14, x0 + bw, y0 + bh + 14], R, fill=int(70 * a))
    base = im.convert('RGBA'); base.paste((5, 15, 35), (0, 0), sm.filter(ImageFilter.GaussianBlur(22)))
    # fondo esmerilado: desenfoque grande, algo más luminoso y tintado
    pad = 40; bx = base.crop((x0 - pad, y0 - pad, x0 + bw + pad, y0 + bh + pad)).convert('RGB').filter(ImageFilter.GaussianBlur(22))
    bx = ImageEnhance.Brightness(bx).enhance(1.10).crop((pad, pad, pad + bw, pad + bh))
    bx = Image.blend(bx, Image.new('RGB', bx.size, g['tinte']), g['fuerza'])
    # brillo especular: degradado blanco de arriba (fuerte) a la mitad (nada)
    gr = Image.new('L', (bw, bh), 0); gd = ImageDraw.Draw(gr)
    for yy in range(bh // 2): gd.line([(0, yy), (bw, yy)], fill=int(70 * (1 - yy / (bh / 2)) ** 1.6))
    bx = Image.composite(Image.new('RGB', bx.size, (255, 255, 255)), bx, gr)
    pegado = base.copy(); pegado.paste(bx, (x0, y0), m)
    base = Image.blend(base, pegado, a)
    ov = Image.new('RGBA', (W * K, H * K)); d = ImageDraw.Draw(ov)
    # borde: aro blanco fino, más luminoso arriba (luz) y tenue abajo; y un filo interior suave
    d.rounded_rectangle([S((x0, y0)), S((x0 + bw, y0 + bh))], R * K, outline=(255, 255, 255, A(a * 0.55)), width=2 * K)
    d.rounded_rectangle([S((x0 + 3, y0 + 3)), S((x0 + bw - 3, y0 + bh - 3))], (R - 3) * K, outline=(255, 255, 255, A(a * 0.18)), width=2 * K)
    d.arc([S((x0 + 2, y0 + 1)), S((x0 + bh, y0 + bh))], 180, 270, fill=(255, 255, 255, A(a * 0.95)), width=3 * K)
    d.line([S((x0 + R, y0 + 1.5)), S((x0 + bw * 0.55, y0 + 1.5))], fill=(255, 255, 255, A(a * 0.85)), width=3 * K)
    # texto
    fK = F(MPR, fs * K); x = (W - tw) / 2; yc = y0 + bh / 2
    if g['sombra_txt']:
        st = Image.new('L', ov.size, 0); sd = ImageDraw.Draw(st); xx = x
        for p_, w_ in zip(partes, ws): sd.text(S((xx, yc + 3)), p_.strip(), font=fK, fill=255, anchor='lm'); xx += w_ + FL
        sh = Image.new('RGBA', ov.size, (5, 15, 35, 0)); sh.putalpha(st.filter(ImageFilter.GaussianBlur(6 * K)).point(lambda v: int(v * 0.55 * a)))
        ov.alpha_composite(sh); d = ImageDraw.Draw(ov)
    col = g['texto']
    for i, (p_, w_) in enumerate(zip(partes, ws)):
        d.text(S((x, yc)), p_.strip(), font=fK, fill=col + (A(a),), anchor='lm'); x += w_
        if i + 1 < len(partes):
            x1, x2 = x + 14, x + FL - 14
            d.line([S((x1, yc)), S((x2 - 9, yc))], fill=col + (A(a),), width=5 * K)
            d.polygon([S((x2, yc)), S((x2 - 16, yc - 12)), S((x2 - 16, yc + 12))], fill=col + (A(a),)); x += FL
    return _sobre(base.convert('RGB'), ov)

# ------------------------------------------------------------------ subtítulos del doctor: palabra a palabra, revelados desde máscara
SUB_Y = 1050          # centro del bloque, sobre el pecho (más arriba que los subtítulos normales)
SUB_FS = 62
def subs_doctor(im, palabras, t, a_fin=1.0):
    """palabras = [(texto, inicio)]: cada palabra sube desde detrás de una máscara (su propia línea) cuando la dice."""
    if a_fin <= 0 or not palabras: return im
    f = F(MPR, SUB_FS * K); md = ImageDraw.Draw(Image.new('L', (1, 1))); esp = md.textlength(' ', font=f)
    lineas, cur, lw = [], [], 0
    for p_ in palabras:                     # líneas de ~22 caracteres, como mucho 2
        w_ = md.textlength(p_[0], font=f)
        if cur and lw + esp + w_ > 900 * K: lineas.append(cur); cur, lw = [], 0
        cur.append((p_, w_)); lw += (esp if len(cur) > 1 else 0) + w_
    lineas.append(cur)
    LH = int(SUB_FS * 1.32) * K; y0 = SUB_Y * K - LH * len(lineas) // 2
    txt = Image.new('L', (W * K, H * K), 0)
    for li, ln in enumerate(lineas):
        ancho = sum(w_ for _, w_ in ln) + esp * (len(ln) - 1); x = (W * K - ancho) / 2; ytop = y0 + li * LH
        for (pal, t0), w_ in ln:
            u = ease(min(1, max(0, (t - t0 + 0.06) / 0.22)))
            if u > 0:                       # la palabra sube dentro de la franja de su línea (la máscara la recorta)
                capa = Image.new('L', (int(w_ + 40 * K), LH), 0)
                ImageDraw.Draw(capa).text((20 * K, LH / 2 + (1 - u) * LH * 0.85), pal, font=f, fill=int(255 * u ** 0.5), anchor='lm')
                txt.paste(ImageChops_lighter(txt.crop((int(x - 20 * K), ytop, int(x - 20 * K) + capa.width, ytop + LH)), capa), (int(x - 20 * K), ytop))
            x += w_ + esp
    if a_fin < 1: txt = txt.point(lambda v: int(v * a_fin))
    ov = Image.new('RGBA', txt.size, (5, 15, 35, 0)); ov.putalpha(txt.filter(ImageFilter.GaussianBlur(7 * K)).point(lambda v: int(v * 0.75)))
    sh2 = Image.new('RGBA', txt.size, (5, 15, 35, 0)); sh2.putalpha(txt.filter(ImageFilter.GaussianBlur(2 * K)).point(lambda v: int(v * 0.5)))
    ov.alpha_composite(sh2)
    blanco = Image.new('RGBA', txt.size, BLA + (0,)); blanco.putalpha(txt); ov.alpha_composite(blanco)
    return _sobre(im, ov)
def ImageChops_lighter(a_, b_):
    from PIL import ImageChops
    return ImageChops.lighter(a_, b_)

# ------------------------------------------------------------------ tramo 2: los estudios
# (tiempo m4a, etiqueta, título): cabecera; cambia con un fundido cruzado
CABS = [(2.3, 'LO DICE LA CIENCIA', '2 estudios científicos'),
        (4.3, 'ESTUDIO 1 · 2026', 'Journal of Periodontology'),
        (15.9, 'ESTUDIO 2 · 2023 · JAPÓN', 'Nutrients')]
# (tiempo m4a, número, texto línea 1, texto línea 2, estudio) — sincronizadas con la palabra en la voz.
# La voz en off termina en «subía un 23 %»: no dice el 17 % («de riesgo de perderlo»), así que esa tarjeta no va.
TARJ = [(6.8, '903', 'mayores', '4 años de seguimiento', 1),        # «a 903 personas mayores» 6,82
        (8.9, '11,5 %', 'ganó al menos un 5 %', 'de su peso', 1),   # «El 11,5 %» 8,96
        (12.7, '+ riesgo', 'con menos dientes', 'y menos muelas', 1),  # «sobre todo quienes tenían…» 12,72
        (17.9, '+60.000', 'mayores de 65 años', '3 años', 2),       # «con más de 60.000 mayores» 17,96
        (20.4, '0-9', 'dientes frente', 'a 20 o más', 2),           # «con 9 dientes o menos» 20,48
        (23.4, '+23 %', 'de riesgo', 'de ganar peso', 2)]           # «subía un 23 %» 23,54
REFS = {1: ['Functional tooth unit, periodontal status, and association with weight',
            'change in older adults. J Periodontol. 2026.'],
        2: ['Shiota C, et al. Oral Hypofunction and Risk of Weight Change among',
            'Independent Older Adults. Nutrients. 2023;15(20):4370.']}
T_CAMBIO = 15.9                 # del estudio 1 al 2 (tiempo m4a)
CARD_X, CARD_W, CARD_H, CARD_Y0, CARD_GAP = 60, 960, 236, 470, 34
ENTRA = 0.35                    # fundido + subida suave de cada tarjeta

# fondo «vivo» del tramo: el degradado de la marca con manchas de luz suaves que derivan despacio
# (el cristal necesita algo detrás para que se note: las manchas se ven difuminadas a través de las tarjetas)
MANCHAS = [(0.18, 0.30, 0.34, (140, 200, 255), 0.050, 0.0), (0.85, 0.22, 0.30, (230, 240, 255), 0.040, 1.7),
           (0.70, 0.62, 0.40, (10, 127, 217), 0.035, 3.1), (0.20, 0.78, 0.32, (170, 215, 255), 0.045, 4.4),
           (0.55, 0.45, 0.22, (255, 255, 255), 0.060, 2.2), (0.95, 0.90, 0.30, (120, 180, 245), 0.030, 5.0)]
def _fondo_vivo(t):
    w, h = W // 6, H // 6; cap = Image.new('RGBA', (w, h), (0, 0, 0, 0))
    for cx, cy, r, col, vel, fase in MANCHAS:
        x = (cx + 0.06 * math.sin(t * vel * 2 * math.pi + fase)) * w; y = (cy + 0.04 * math.cos(t * vel * 2 * math.pi * 0.8 + fase)) * h
        rr = r * w; m = Image.new('L', (w, h), 0); ImageDraw.Draw(m).ellipse([x - rr, y - rr, x + rr, y + rr], fill=150)
        c = Image.new('RGBA', (w, h), col + (0,)); c.putalpha(m.filter(ImageFilter.GaussianBlur(rr * 0.55))); cap.alpha_composite(c)
    im = BG.copy().convert('RGBA'); im.alpha_composite(cap.resize((W, H), Image.BICUBIC)); return im.convert('RGB')

def _vidrio(im, caja, R, a, tinte=(255, 255, 255), fuerza=0.14, sombra=70):
    """Panel de cristal esmerilado en caja (x0, y0, x1, y1): devuelve la imagen con el cristal y una capa (×K)
    con el borde luminoso y el brillo, para dibujar encima el contenido y fundirla con _sobre."""
    from PIL import ImageEnhance
    x0, y0, x1, y1 = [int(v) for v in caja]; bw, bh = x1 - x0, y1 - y0
    base = im.convert('RGBA')
    sm = Image.new('L', im.size, 0); ImageDraw.Draw(sm).rounded_rectangle([x0, y0 + 16, x1, y1 + 16], R, fill=int(sombra * a))
    base.paste((5, 15, 35), (0, 0), sm.filter(ImageFilter.GaussianBlur(24)))
    pad = 50; bx = base.crop((x0 - pad, y0 - pad, x1 + pad, y1 + pad)).convert('RGB').filter(ImageFilter.GaussianBlur(26))
    bx = ImageEnhance.Brightness(bx).enhance(1.12).crop((pad, pad, pad + bw, pad + bh))
    bx = Image.blend(bx, Image.new('RGB', bx.size, tinte), fuerza)
    gr = Image.new('L', (bw, bh), 0); gd = ImageDraw.Draw(gr)
    for yy in range(int(bh * 0.55)): gd.line([(0, yy), (bw, yy)], fill=int(55 * (1 - yy / (bh * 0.55)) ** 1.8))
    bx = Image.composite(Image.new('RGB', bx.size, (255, 255, 255)), bx, gr)
    m = Image.new('L', (bw, bh), 0); ImageDraw.Draw(m).rounded_rectangle([0, 0, bw - 1, bh - 1], R, fill=255)
    pegado = base.copy(); pegado.paste(bx, (x0, y0), m); base = Image.blend(base, pegado, a)
    ov = Image.new('RGBA', (W * K, H * K)); d = ImageDraw.Draw(ov)
    d.rounded_rectangle([S((x0, y0)), S((x1, y1))], R * K, outline=(255, 255, 255, A(a * 0.5)), width=2 * K)
    d.rounded_rectangle([S((x0 + 3, y0 + 3)), S((x1 - 3, y1 - 3))], (R - 3) * K, outline=(255, 255, 255, A(a * 0.16)), width=2 * K)
    d.arc([S((x0 + 1.5, y0 + 1.5)), S((x0 + 2 * R, y0 + 2 * R))], 180, 270, fill=(255, 255, 255, A(a * 0.95)), width=3 * K)
    d.line([S((x0 + R, y0 + 1.5)), S((x0 + bw * 0.5, y0 + 1.5))], fill=(255, 255, 255, A(a * 0.8)), width=3 * K)
    d.arc([S((x1 - 2 * R, y1 - 2 * R)), S((x1 - 1.5, y1 - 1.5))], 0, 90, fill=(255, 255, 255, A(a * 0.35)), width=2 * K)
    return base.convert('RGB'), ov

def _texto_sombra(ov, xy, txt, font, col, a, anchor, blur=6, fuerza=0.5):
    st = Image.new('L', ov.size, 0); ImageDraw.Draw(st).text((xy[0], xy[1] + 3 * K), txt, font=font, fill=255, anchor=anchor)
    sh = Image.new('RGBA', ov.size, (5, 15, 35, 0)); sh.putalpha(st.filter(ImageFilter.GaussianBlur(blur * K)).point(lambda v: int(v * fuerza * a)))
    ov.alpha_composite(sh); ImageDraw.Draw(ov).text(xy, txt, font=font, fill=col + (A(a),), anchor=anchor)

SUBC = (225, 236, 252)
def frame_estudios(t):
    m = t - T_EST + M_INI
    im = _fondo_vivo(t); capas = []
    # cabecera: etiqueta en una pastilla de cristal azul + título blanco
    for i, (tc, et, ti) in enumerate(CABS):
        tn = CABS[i + 1][0] if i + 1 < len(CABS) else 99
        a = ph(m, tc, tc + ENTRA) * (1 - ph(m, tn - 0.25, tn))
        if a <= 0: continue
        dy = (1 - ease(ph(m, tc, tc + ENTRA))) * 20
        yE, yT, fsT = (760, 860, 92) if i == 0 else (230, 318, 70)
        fE = F(b.SM, 30); wE = ImageDraw.Draw(im).textlength(et, font=fE) + 64
        im, ov = _vidrio(im, (W / 2 - wE / 2, yE + dy - 32, W / 2 + wE / 2, yE + dy + 32), 32, a, AZUL, 0.38, 40)
        ImageDraw.Draw(ov).text(S((W / 2, yE + dy)), et, font=F(b.SM, 30 * K), fill=BLA + (A(a),), anchor='mm')
        fT = F(MPR, fsT * K)
        while ImageDraw.Draw(ov).textlength(ti, font=fT) > 980 * K: fT = F(MPR, int(fT.size * 0.95))
        _texto_sombra(ov, S((W / 2, yT + dy)), ti, fT, BLA, a, 'ma', 8, 0.55)
        im = _sobre(im, ov)
    # tarjetas de cristal del estudio en curso
    est = 1 if m < T_CAMBIO else 2
    fuera = 1 - ph(m, T_CAMBIO - 0.3, T_CAMBIO) if est == 1 else 1.0
    fila = 0
    for (tc, num, l1, l2, e) in TARJ:
        if e != est: continue
        a = ph(m, tc, tc + ENTRA) * fuera
        if a > 0:
            y0 = CARD_Y0 + fila * (CARD_H + CARD_GAP) + (1 - ease(a)) * 30; x0 = CARD_X
            im, ov = _vidrio(im, (x0, y0, x0 + CARD_W, y0 + CARD_H), 40, a)
            d = ImageDraw.Draw(ov)
            fN = F(ANTON, 136 * K)
            while d.textlength(num, font=fN) > 410 * K: fN = F(ANTON, int(fN.size * 0.95))
            _texto_sombra(ov, S((x0 + 44, y0 + CARD_H / 2)), num, fN, BLA, a, 'lm', 10, 0.45)
            xt = x0 + 490; d = ImageDraw.Draw(ov)
            d.line([S((xt - 34, y0 + 40)), S((xt - 34, y0 + CARD_H - 40))], fill=BLA + (A(a * 0.35),), width=2 * K)
            fT = F(MPR, 44 * K)
            while d.textlength(l1, font=fT) > (CARD_W - 490 - 34) * K: fT = F(MPR, fT.size - 2 * K)
            _texto_sombra(ov, S((xt, y0 + CARD_H / 2 - 28)), l1, fT, BLA, a, 'lm', 5, 0.4)
            _texto_sombra(ov, S((xt, y0 + CARD_H / 2 + 32)), l2, F(MPM, 40 * K), SUBC, a, 'lm', 5, 0.4)
            im = _sobre(im, ov)
        fila += 1
    # referencia del estudio, en una franja de cristal oscuro por encima de la zona del texto de Instagram
    e_ref = 1 if m < T_CAMBIO else 2
    ar = ph(m, 4.3, 4.3 + ENTRA) * (1 - ph(m, T_CAMBIO - 0.3, T_CAMBIO)) if e_ref == 1 else ph(m, T_CAMBIO, T_CAMBIO + ENTRA)
    if ar > 0:
        im, ov = _vidrio(im, (50, 1462, W - 50, 1560), 26, ar, (15, 30, 60), 0.45, 40)
        d = ImageDraw.Draw(ov)
        for k, l in enumerate(REFS[e_ref]):
            d.text(S((W / 2, 1480 + k * 31)), l, font=F(MPM, 23 * K), fill=BLA + (A(ar),), anchor='ma')
        im = _sobre(im, ov)
    return im

# ------------------------------------------------------------------ avatar (fotogramas del mp4 sin tocar el color)
AV_FR = os.path.join(SRC, 'fr')
_AVN = None
def _av(te):
    global _AVN
    if _AVN is None: _AVN = len(os.listdir(AV_FR))
    i = min(max(int(round(te * FPS)) + 1, 1), _AVN)
    return Image.open(os.path.join(AV_FR, f'{i:04d}.png')).convert('RGB')

# rótulos de apoyo del tramo 3 (tiempos del avatar, colocados en pausas de su voz); se ajustan al transcribir
ROT_GANCHO = 'Perder dientes → ganar peso'
ROT_Y = 1205                    # rótulo de cristal justo debajo de los subtítulos del doctor (cara entre 280 y 840)
ROTS3 = [(5.9, 'Faltan muelas'), (7.4, 'Masticar cuesta'), (11.0, 'Eliges lo blando'), (19.2, 'No comes más: comes peor'), (24.0, '')]
ROT_FINAL = 'Mándaselo a quien quieres'
T_FAMILIAR = 28.6               # «Si a un familiar…» empieza en 28,84 s del avatar (pausa en 28,5)

def frame_avatar(t):
    if t < G_FIN:
        im = _av(t); return rotulo_glass(im, ROT_GANCHO, ROT_Y, 1.0, var='A')
    te = t - T_AV2 + AV2_INI; im = _av(te)
    rots = list(ROTS3)
    tf = T_FAMILIAR
    if tf: rots = [r for r in rots if r[0] < tf] + [(tf, ROT_FINAL)]
    for i, (ta, txt) in enumerate(rots):
        tn = rots[i + 1][0] if i + 1 < len(rots) else 1e9
        a = ph(te, ta, ta + 0.3) * (1 - ph(te, tn - 0.2, tn))
        if a > 0: im = rotulo_glass(im, txt, ROT_Y, a, var='A')
    return im

# ------------------------------------------------------------------ cartela
LOGO = b.LOGO
def frame_cartela(t):
    lt = t - T_CART; im = BG.copy(); d = ImageDraw.Draw(im, 'RGBA')
    la = ph(lt, 0.0, 0.5)
    lg = LOGO.copy(); lg.putalpha(lg.getchannel('A').point(lambda v: int(v * la)))
    im.paste(lg, ((W - LOGO.width) // 2, 520 + int(14 * (1 - la))), lg)
    a2 = ph(lt, 0.2, 0.6)
    d.text((W // 2, 820), '¿Te gustaría tener', font=b.fCap, fill=BLA + (A(a2),), anchor='ma')
    d.text((W // 2, 880), 'la sonrisa de tus sueños?', font=b.fCap, fill=BLA + (A(a2),), anchor='ma')
    a3 = ph(lt, 0.5, 0.9)
    d.text((W // 2, 1060), '681 366 800', font=F(ANTON, 130), fill=b.AMB + (A(a3),), anchor='mm')
    al = ph(lt, 0.3, 0.8)
    for yy, l in ((1500, 'Contenido informativo. No sustituye la'), (1536, 'valoración de tu odontólogo. Cada caso es'), (1572, 'diferente y los resultados pueden variar.')):
        d.text((W // 2, yy), l, font=F(b.SM, 24), fill=BLA + (A(al),), anchor='ma')
    return im

# ------------------------------------------------------------------ subtítulos (de la transcripción, en tiempo del montaje)
SJ = os.path.join(SAL, 'subtitulos.json')
SUBS, SUBS_INFO = [], {}
if os.path.exists(SJ):
    _j = json.load(open(SJ)); SUBS = _j['subs']; SUBS_INFO = _j.get('info', {})

def frame(t):
    if t < T_EST or T_AV2 <= t < T_CART: im = frame_avatar(t)
    elif t < T_AV2: im = frame_estudios(t)
    else: im = frame_cartela(t)
    for tb in (T_EST, T_AV2, T_CART):        # fundidos muy cortos a azul en los cortes (no al arrancar)
        if tb - 0.12 <= t < tb: im = Image.blend(im, BG, ph(t, tb - 0.12, tb))
        if tb <= t < tb + 0.12: im = Image.blend(BG, im, ph(t, tb, tb + 0.12))
    if t < T_CART:
        for i, (a, b_, txt) in enumerate(SUBS):
            nb = SUBS[i + 1][0] if i + 1 < len(SUBS) else b_ + 0.4
            hold = min(nb, b_ + 0.3)
            if (i == 0 or a - 0.05 <= t) and t < hold:
                if FRASES[i][0] in 'ga':      # habla el doctor: palabras reveladas una a una, sobre el pecho
                    im = subs_doctor(im, palabras_frase(i), t, 1 - ph(t, hold - 0.15, hold)); break
                fi = 1.0 if i == 0 and t < 0.5 else ph(t, a - 0.05, a + 0.12)
                caption(im, txt, min(fi, 1 - ph(t, hold - 0.12, hold))); break
    return im

# ------------------------------------------------------------------ preparación: fotogramas, audio y transcripción
def preparar():
    av, vo = os.path.join(SRC, 'avatar.mp4'), os.path.join(SRC, 'voz.m4a')
    os.makedirs(AV_FR, exist_ok=True)
    # fotogramas del avatar a 30 fps; la conversión a RGB respeta su matriz BT.709 (sin filtros de color)
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', av, '-vf',
                    f'fps={FPS},scale={W}:{H}:flags=lanczos+accurate_rnd+full_chroma_int+full_chroma_inp:in_color_matrix=bt709:in_range=tv:out_color_matrix=bt709:out_range=pc,format=rgb24',
                    os.path.join(AV_FR, '%04d.png')], check=True)
    # audio montado: avatar 0–4,25 · voz en off 2,4–25,4 · avatar 4,42–34,6 · silencio de la cartela
    flt = (f'[0:a]aresample=48000,loudnorm=I=-14:TP=-1.5:LRA=11,aresample=48000,asplit=2[av1][av2];'
           f'[av1]atrim=0:{G_FIN},asetpts=PTS-STARTPTS,afade=t=out:st={G_FIN - 0.03}:d=0.03[a1];'
           f'[1:a]aresample=48000,atrim={M_INI}:{M_FIN},asetpts=PTS-STARTPTS,afade=t=in:d=0.03,afade=t=out:st={M_FIN - M_INI - 0.05}:d=0.05,'
           f'loudnorm=I=-14:TP=-1.5:LRA=11,aresample=48000[a2];'
           f'[av2]atrim={AV2_INI}:{AV_FIN},asetpts=PTS-STARTPTS,afade=t=in:d=0.03[a3];'
           f'[a1][a2][a3]concat=n=3:v=0:a=1,apad[o]')
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', av, '-i', vo, '-filter_complex', flt, '-map', '[o]',
                    '-t', f'{END:.3f}', '-ar', '48000', '-ac', '2', os.path.join(SAL, 'audio.wav')], check=True)
    subtitulos()

def transcribir():
    """Transcribe el audio montado palabra a palabra y lo agrupa en subtítulos (cortes en pausas y puntuación)."""
    import numpy as np, wave, re, unicodedata
    from faster_whisper import WhisperModel
    w16 = os.path.join(SAL, 'audio16k.wav')
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', os.path.join(SAL, 'audio.wav'), '-ac', '1', '-ar', '16000', w16], check=True)
    w_ = wave.open(w16); au = np.frombuffer(w_.readframes(w_.getnframes()), np.int16).astype(np.float32) / 32768
    os.environ.setdefault('HF_HUB_DISABLE_XET', '1')
    segs, _ = WhisperModel('small', device='cpu', compute_type='int8').transcribe(au, language='es', word_timestamps=True)
    ws = [(x.word.strip(), x.start, x.end) for sg in segs for x in sg.words]
    subs, cur = [], []
    for k, (wd, a, e) in enumerate(ws):
        cur.append((wd, a, e)); txt = ' '.join(c[0] for c in cur)
        sig = ws[k + 1][1] if k + 1 < len(ws) else 1e9
        corte = wd[-1] in '.?!' or (wd[-1] in ',:;' and len(txt) > 18) or sig - e > 0.35 or len(txt) > 48 \
            or any(a <= tb < sig for tb in (T_EST, T_AV2))
        if corte: subs.append([round(cur[0][1], 3), round(cur[-1][2], 3), txt]); cur = []
    info = {}
    norm = lambda x: re.sub(r'[^a-z]', '', unicodedata.normalize('NFD', x.lower()).encode('ascii', 'ignore').decode())
    for k in range(len(ws) - 2):
        if norm(ws[k][0]) == 'si' and norm(ws[k + 2][0]) == 'familiar' and ws[k][1] >= T_AV2:
            info['familiar'] = round(ws[k][1] - T_AV2 + AV2_INI, 3)
    json.dump({'subs': subs, 'info': info, 'palabras': [[w, round(a, 3), round(e, 3)] for w, a, e in ws]},
              open(SJ, 'w'), ensure_ascii=False, indent=1)
    for a, e, t_ in subs: print(f'{a:6.2f} {e:6.2f}  {t_}')

# Subtítulos: texto revisado sobre la transcripción palabra a palabra de cada pista por separado
# (pista, inicio, fin, texto) con tiempos de su propio archivo; se pasan al montaje con g/m2t/a2t.
FRASES = [
    ('g', 0.00, 2.40, 'Perder dientes puede hacer que ganes peso.'),
    ('g', 2.76, 4.10, 'Y no es porque comas más.'),
    ('m', 2.30, 3.70, 'Lo confirman dos estudios.'),
    ('m', 4.28, 6.70, 'Uno, publicado este año, siguió durante cuatro años'),
    ('m', 6.82, 8.45, 'a 903 personas mayores.'),
    ('m', 8.96, 12.40, 'El 11,5 % ganó al menos un 5 % de su peso,'),
    ('m', 12.72, 15.45, 'sobre todo quienes tenían menos dientes y menos muelas.'),
    ('m', 16.14, 19.60, 'Y otro, en Japón, con más de 60.000 mayores,'),
    ('m', 20.14, 21.95, 'vio que con 9 dientes o menos'),
    ('m', 22.14, 25.15, 'el riesgo de ganar peso subía un 23 %.'),
    ('a', 4.48, 5.70, 'La explicación es sencilla.'),
    ('a', 6.10, 8.40, 'Cuando te faltan dientes, masticar cuesta.'),
    ('a', 8.90, 11.00, 'Y sin darte cuenta empiezas a elegir lo fácil:'),
    ('a', 11.40, 13.40, 'pan blando, pasta, cosas procesadas,'),
    ('a', 14.36, 16.20, 'y dejas lo que más cuesta masticar:'),
    ('a', 16.64, 18.70, 'la fruta, la verdura, la carne.'),
    ('a', 19.36, 20.90, 'No comes más, comes peor.'),
    ('a', 21.46, 24.10, 'Y eso, con los años, se nota en la báscula.'),
    ('a', 24.58, 26.30, 'Tus dientes no son solo estética,'),
    ('a', 26.62, 28.50, 'son lo que te deja comer de todo.'),
    ('a', 28.84, 31.40, 'Si a un familiar o a alguien a quien quieres'),
    ('a', 31.70, 34.10, 'le faltan dientes, mándale este vídeo.'),
]
_PF = {}
def palabras_frase(i):
    """[(palabra, instante en el montaje)] de la frase i: inicios de palabra de la transcripción de su pista si
    coinciden en número; si no, repartidos por caracteres entre el inicio y el fin de la frase."""
    if i not in _PF:
        pista, a, e, txt = FRASES[i]; ps = txt.split()
        tr = {'g': lambda x: x, 'm': m2t, 'a': a2t}[pista]
        pj = json.load(open(os.path.join(SAL, 'palabras.json')))['voz' if pista == 'm' else 'avatar-audio']
        cand = [w for w in pj if a - 0.08 <= w[1] < e]
        if len(cand) == len(ps): ts = [w[1] for w in cand]
        else:
            tot = len(txt); ts = []; pos = 0
            for w_ in ps: ts.append(a + (e - a) * pos / tot); pos += len(w_) + 1
        ts[0] = min(ts[0], a)
        _PF[i] = [(w_, tr(t_) - (0.3 if (i == 0 and k == 0) else 0)) for k, (w_, t_) in enumerate(zip(ps, ts))]
    return _PF[i]

def subtitulos():
    tr = {'g': lambda x: x, 'm': m2t, 'a': a2t}
    subs = [[round(tr[p](a), 3), round(tr[p](e), 3), t_] for p, a, e, t_ in FRASES]
    json.dump({'subs': subs}, open(SJ, 'w'), ensure_ascii=False, indent=1)
    for a, e, t_ in subs: print(f'{a:6.2f} {e:6.2f}  {t_}')

def srt(path):
    def ts(x):
        ms = int(round(x * 1000)); h, ms = divmod(ms, 3600000); m, ms = divmod(ms, 60000); s, ms = divmod(ms, 1000)
        return f'{h:02}:{m:02}:{s:02},{ms:03}'
    with open(path, 'w', encoding='utf-8') as f:
        for i, (a, e, c) in enumerate(SUBS, 1): f.write(f'{i}\n{ts(a)} --> {ts(e + 0.3)}\n{c}\n\n')

N = int(round(END * FPS))
if __name__ == '__main__':
    os.makedirs(SAL, exist_ok=True); args = sys.argv[1:]
    if args and args[0] == '--preparar': preparar()
    elif args and args[0] == '--transcribir': transcribir()
    elif args and args[0] == '--subtitulos': subtitulos()
    elif args and args[0] == '--ver':
        pv = os.path.join(SAL, 'prev'); os.makedirs(pv, exist_ok=True)
        for x in args[1:]: frame(float(x)).save(os.path.join(pv, f't{float(x):06.2f}.png'))
    elif args and args[0] == '--rango':
        for i in range(int(args[1]), int(args[2])): frame(i / FPS).save(os.path.join(SAL, 'fr', f'f{i:05d}.png'), compress_level=1)
    elif not args or args[0] == '--todo':
        fr = os.path.join(SAL, 'fr'); os.makedirs(fr, exist_ok=True)
        for f_ in os.listdir(fr): os.remove(os.path.join(fr, f_))
        n = 4; step = (N + n - 1) // n
        ps = [subprocess.Popen([sys.executable, __file__, '--rango', str(i * step), str(min(N, (i + 1) * step))]) for i in range(n)]
        for p in ps: p.wait()
        out = os.path.join(SAL, NOMBRE + '.mp4')
        subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-framerate', str(FPS), '-i', os.path.join(fr, 'f%05d.png'),
                        '-i', os.path.join(SAL, 'audio.wav'), '-c:a', 'aac', '-b:a', '192k', '-ar', '48000', '-shortest',
                        '-vf', 'scale=in_range=pc:out_color_matrix=bt709:out_range=tv:flags=accurate_rnd+full_chroma_int,format=yuv420p', '-c:v', 'libx264', '-preset', 'slow',
                        '-crf', '15', '-profile:v', 'high', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709',
                        '-color_range', 'tv', '-movflags', '+faststart', out], check=True)
        srt(os.path.join(SAL, NOMBRE + '.srt')); print('listo', out, f'{END:.1f} s')
