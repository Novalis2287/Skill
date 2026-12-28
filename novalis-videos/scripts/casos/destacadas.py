"""Portadas de historias destacadas de Instagram (1080×1920, el icono dentro del círculo central) — Clínica Novalis.

Icono «Antes y después»: un diente partido por la línea cian de los vídeos (la que descubre el DESPUÉS en los
testimonios): la mitad izquierda en contorno (antes) y la derecha rellena (después). Colores de assets/marca.json.

Uso (desde novalis-videos/):  python3 scripts/casos/destacadas.py   ->  videos/destacadas/antes-despues_{1,2,3}.png
"""
import os
import numpy as np
from PIL import Image, ImageDraw, ImageChops, ImageFilter

RAIZ = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SAL = os.path.join(RAIZ, 'videos/destacadas')
W, H, K = 1080, 1920, 4                       # se dibuja a ×4 y se reduce (bordes suaves)
AZ1, AZ2, CIAN, BLANCO, TINTA = (5, 139, 192), (4, 105, 154), (168, 230, 255), (255, 255, 255), (6, 50, 74)

def _bez(p0, p1, p2, p3, n=40):
    t = np.linspace(0, 1, n)[:, None]
    return ((1 - t) ** 3 * p0 + 3 * (1 - t) ** 2 * t * p1 + 3 * (1 - t) * t ** 2 * p2 + t ** 3 * p3).tolist()

def diente(cx, cy, s):
    """Contorno de un molar estilizado (corona con dos lóbulos y dos raíces), centrado en (cx, cy), alto ≈ 2·s."""
    P = lambda x, y: np.array([cx + x * s, cy + y * s])
    pts = []
    pts += _bez(P(0, -0.78), P(0.25, -1.02), P(0.78, -1.02), P(0.86, -0.62))       # lóbulo derecho
    pts += _bez(P(0.86, -0.62), P(0.95, -0.15), P(0.70, 0.10), P(0.62, 0.45))      # flanco derecho
    pts += _bez(P(0.62, 0.45), P(0.55, 0.80), P(0.48, 1.0), P(0.36, 1.0))          # raíz derecha
    pts += _bez(P(0.36, 1.0), P(0.22, 1.0), P(0.18, 0.62), P(0.12, 0.40))
    pts += _bez(P(0.12, 0.40), P(0.07, 0.24), P(-0.07, 0.24), P(-0.12, 0.40))      # furca
    pts += _bez(P(-0.12, 0.40), P(-0.18, 0.62), P(-0.22, 1.0), P(-0.36, 1.0))      # raíz izquierda
    pts += _bez(P(-0.36, 1.0), P(-0.48, 1.0), P(-0.55, 0.80), P(-0.62, 0.45))
    pts += _bez(P(-0.62, 0.45), P(-0.70, 0.10), P(-0.95, -0.15), P(-0.86, -0.62))  # flanco izquierdo
    pts += _bez(P(-0.86, -0.62), P(-0.78, -1.02), P(-0.25, -1.02), P(0, -0.78))    # lóbulo izquierdo
    return [tuple(p) for p in pts]

def icono(fondo, linea, relleno, contorno, grosor=0.075, s=250, cy=960, brillo=True):
    """Diente: mitad izquierda en contorno, derecha rellena, separadas por la línea vertical con brillo."""
    w, h = W * K, H * K; cx, cy, s = w / 2, cy * K, s * K; pts = diente(cx, cy, s)
    lleno = Image.new('L', (w, h), 0); ImageDraw.Draw(lleno).polygon(pts, fill=255)
    borde = Image.new('L', (w, h), 0); ImageDraw.Draw(borde).line(pts + [pts[0]], fill=255, width=int(grosor * s), joint='curve')
    der = Image.new('L', (w, h), 0); ImageDraw.Draw(der).rectangle([cx, 0, w, h], fill=255)
    capa = fondo.resize((w, h), Image.LANCZOS).convert('RGBA')
    capa.paste(Image.new('RGBA', (w, h), relleno + (255,)), (0, 0), ImageChops.multiply(lleno, der))
    capa.paste(Image.new('RGBA', (w, h), contorno + (255,)), (0, 0), borde)
    # línea vertical: brillo suave + trazo fino, un poco más larga que el diente
    y0, y1 = cy - 1.28 * s, cy + 1.28 * s; lw = int(0.035 * s)
    if brillo:
        g = Image.new('L', (w, h), 0); ImageDraw.Draw(g).rectangle([cx - 3 * lw, y0, cx + 3 * lw, y1], fill=150)
        g = g.filter(ImageFilter.GaussianBlur(10 * K)); capa.paste(Image.new('RGBA', (w, h), linea + (255,)), (0, 0), g)
    ImageDraw.Draw(capa).rounded_rectangle([cx - lw / 2, y0, cx + lw / 2, y1], lw / 2, fill=linea + (255,))
    return capa.resize((W, H), Image.LANCZOS).convert('RGB')

def degradado(c1, c2):
    y = np.linspace(0, 1, H)[:, None, None]; a = np.array(c1) * (1 - y) + np.array(c2) * y
    return Image.fromarray(np.repeat(a, W, 1).astype(np.uint8))

def liso(c): return Image.new('RGB', (W, H), c)

def main():
    os.makedirs(SAL, exist_ok=True)
    icono(degradado(AZ1, AZ2), CIAN, BLANCO, BLANCO).save(os.path.join(SAL, 'antes-despues_1.png'))       # azul Novalis
    icono(liso(BLANCO), CIAN, AZ1, AZ1).save(os.path.join(SAL, 'antes-despues_2.png'))                     # blanco
    icono(liso(TINTA), CIAN, CIAN, CIAN).save(os.path.join(SAL, 'antes-despues_3.png'))                    # tinta oscura
    print('listo', SAL)

if __name__ == '__main__':
    main()
