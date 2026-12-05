#!/usr/bin/env python3
"""
Renderiza un vídeo educativo vertical (1080x1920, 9:16) para Novalis
a partir de un guion JSON.

Uso:
    python render.py guion.json -o salida/                # sin voz (solo subtítulos)
    python render.py guion.json -o salida/ --voz          # voz sintética (edge-tts)
    python render.py guion.json -o salida/ --voz --voz-id es-ES-AlvaroNeural
    python render.py guion.json -o salida/ --preview      # solo PNG de cada escena

Salida en la carpeta indicada:
    <slug>.mp4      vídeo final
    <slug>.srt      subtítulos (para subir aparte si la red lo permite)
    <slug>_portada.png  miniatura / portada
Requisitos: Python 3.9+, Pillow, ffmpeg en el PATH. Opcional: pip install edge-tts
"""
import argparse
import asyncio
import json
import math
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unicodedata
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

W, H = 1080, 1920
AV = 370          # diámetro de la miniatura del presentador
AV_X = 50         # margen izquierdo de la miniatura
# apertura documental: retrato grande en un lateral + títulos apilados en el otro
DOC_Y, DOC_H = 360, 640                            # zona vertical de los títulos
DOC_COL_X, DOC_COL_W = 570, 460                    # columna de títulos (lado derecho)
SIL_H, SIL_X = 1200, -170                          # silueta recortada del doctor (lado izquierdo)
DISC_C, DISC_R = (270, 1000), 400                  # disco de color detrás del doctor
DOC_CAP_X, DOC_CAP_Y = 560, 1190                   # bocadillo de subtítulos en la apertura
FPS = 30
SKILL_DIR = Path(__file__).resolve().parent.parent

# ---------------------------------------------------------------- utilidades

def slugify(s):
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-zA-Z0-9]+", "-", s).strip("-").lower() or "video"


def hex2rgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def mix(c1, c2, t):
    return tuple(int(a + (b - a) * t) for a, b in zip(c1, c2))


def ease_out_back(t, k=1.7):
    """Entrada con un pequeño rebote (pasa de 1 y vuelve)."""
    t = max(0.0, min(1.0, t))
    return 1 + (k + 1) * (t - 1) ** 3 + k * (t - 1) ** 2


def ease_out(t):
    t = max(0.0, min(1.0, t))
    return 1 - (1 - t) ** 3


FONT_CANDIDATES = {
    "bold": [
        "/usr/share/fonts/opentype/inter/Inter-Bold.otf",
        "/usr/share/fonts/truetype/inter/Inter-Bold.ttf",
        "/Library/Fonts/Arial Bold.ttf",
        "/System/Library/Fonts/Supplemental/Arial Bold.ttf",
        "C:/Windows/Fonts/arialbd.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    ],
    "regular": [
        "/usr/share/fonts/opentype/inter/Inter-Medium.otf",
        "/usr/share/fonts/truetype/inter/Inter-Medium.ttf",
        "/Library/Fonts/Arial.ttf",
        "/System/Library/Fonts/Supplemental/Arial.ttf",
        "C:/Windows/Fonts/arial.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    ],
}
FONT_CANDIDATES["redonda"] = [str(SKILL_DIR / "assets/fuentes/MPLUSRounded1c-ExtraBold.woff")] + FONT_CANDIDATES["bold"]
FONT_CANDIDATES["ancha"] = [str(SKILL_DIR / "assets/fuentes/ArchivoBlack-Regular.woff")] + FONT_CANDIDATES["bold"]
FONT_CANDIDATES["mono"] = [str(SKILL_DIR / "assets/fuentes/SpaceMono-Bold.woff"),
                           "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf"] + FONT_CANDIDATES["bold"]
FONT_CANDIDATES["titular"] = [str(SKILL_DIR / "assets/fuentes/Anton-Regular.woff")] + FONT_CANDIDATES["bold"]
FONT_CANDIDATES["titular_sec"] = [str(SKILL_DIR / "assets/fuentes/Poppins-SemiBoldItalic.woff")] + FONT_CANDIDATES["regular"]
FONT_CANDIDATES["titular_con"] = [str(SKILL_DIR / "assets/fuentes/Poppins-ExtraBoldItalic.woff")] + FONT_CANDIDATES["bold"]
FONT_CANDIDATES["redonda_media"] = [str(SKILL_DIR / "assets/fuentes/MPLUSRounded1c-Medium.woff")] + FONT_CANDIDATES["regular"]
_font_cache = {}


def font(kind, size, brand):
    key = (kind, size)
    if key in _font_cache:
        return _font_cache[key]
    custom = brand.get("fuentes", {}).get(kind)
    paths = ([str((SKILL_DIR / custom))] if custom else []) + FONT_CANDIDATES[kind]
    f = None
    for p in paths:
        if p and os.path.exists(p):
            f = ImageFont.truetype(p, size)
            break
    if f is None:
        f = ImageFont.load_default(size)
    _font_cache[key] = f
    return f


def wrap(text, fnt, max_w):
    words, lines, cur = text.split(), [], ""
    for w in words:
        test = (cur + " " + w).strip()
        if fnt.getlength(test) <= max_w or not cur:
            cur = test
        else:
            lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines


def fit_text(text, kind, size, max_w, max_lines, brand, min_size=40):
    """Reduce el tamaño hasta que el texto quepa en max_lines."""
    while size > min_size:
        f = font(kind, size, brand)
        lines = wrap(text, f, max_w)
        if len(lines) <= max_lines:
            return f, lines
        size -= 4
    f = font(kind, min_size, brand)
    return f, wrap(text, f, max_w)


def text_block(text, kind, size, max_w, color, brand, max_lines=4, align="center",
               line_gap=1.18, highlight=None):
    """Devuelve una capa RGBA ajustada con el texto. *palabras* entre asteriscos
    se pintan con el color de acento."""
    fnt, lines = fit_text(text.replace("*", ""), kind, size, max_w, max_lines, brand)
    # reconstruir marcas de resaltado
    marked = set()
    if highlight:
        for m in re.findall(r"\*([^*]+)\*", text):
            marked.update(w.lower() for w in m.split())
    asc, desc = fnt.getmetrics()
    lh = int((asc + desc) * line_gap)
    img = Image.new("RGBA", (max_w, lh * len(lines) + 10), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    for i, line in enumerate(lines):
        lw = fnt.getlength(line)
        x = (max_w - lw) / 2 if align == "center" else 0
        y = i * lh
        for wi, word in enumerate(line.split(" ")):
            c = highlight if (highlight and word.lower().strip(".,:;!?¿¡") in marked) else color
            d.text((x, y), word, font=fnt, fill=c)
            x += fnt.getlength(word + " ")
    return img


def rounded(size, radius, fill):
    img = Image.new("RGBA", size, (0, 0, 0, 0))
    ImageDraw.Draw(img).rounded_rectangle([0, 0, size[0] - 1, size[1] - 1], radius, fill=fill)
    return img


def shadow(layer, blur=24, alpha=90, offset=(0, 14)):
    pad = blur * 3
    s = Image.new("RGBA", (layer.width + pad * 2, layer.height + pad * 2), (0, 0, 0, 0))
    a = layer.getchannel("A").point(lambda v: v * alpha // 255)
    blk = Image.new("RGBA", layer.size, (0, 0, 0, 255))
    blk.putalpha(a)
    s.paste(blk, (pad + offset[0], pad + offset[1]), blk)
    s = s.filter(ImageFilter.GaussianBlur(blur))
    s.alpha_composite(layer, (pad, pad))
    return s, pad

# ---------------------------------------------------------------- iconos

def icon(name, size, color, accent):
    """Iconos vectoriales simples dibujados con Pillow (sin dependencias)."""
    S = size * 4  # supersampling
    img = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    lw = max(4, S // 22)
    c, a = color, accent

    def tooth(x0, y0, w, h, fill=None, outline=c):
        # corona + dos raíces
        crown_h = h * 0.55
        d.rounded_rectangle([x0, y0, x0 + w, y0 + crown_h], radius=w * 0.32, fill=fill, outline=outline, width=lw)
        d.polygon([(x0 + w * 0.08, y0 + crown_h * 0.6), (x0 + w * 0.92, y0 + crown_h * 0.6),
                   (x0 + w * 0.80, y0 + h), (x0 + w * 0.62, y0 + h),
                   (x0 + w * 0.5, y0 + crown_h * 1.05),
                   (x0 + w * 0.38, y0 + h), (x0 + w * 0.20, y0 + h)],
                  fill=fill, outline=outline)
        d.line([(x0 + w * 0.08, y0 + crown_h * 0.6), (x0 + w * 0.20, y0 + h), (x0 + w * 0.38, y0 + h),
                (x0 + w * 0.5, y0 + crown_h * 1.05), (x0 + w * 0.62, y0 + h), (x0 + w * 0.80, y0 + h),
                (x0 + w * 0.92, y0 + crown_h * 0.6)], fill=outline, width=lw, joint="curve")
        if fill is None:
            d.rectangle([x0 + lw, y0 + crown_h * 0.5, x0 + w - lw, y0 + crown_h * 0.75], fill=(0, 0, 0, 0))

    if name == "diente":
        tooth(S * 0.2, S * 0.12, S * 0.6, S * 0.76, fill=c, outline=c)
        d.arc([S * 0.30, S * 0.20, S * 0.50, S * 0.40], 180, 270, fill=a, width=lw)
    elif name == "implante":
        # corona
        d.rounded_rectangle([S * 0.28, S * 0.06, S * 0.72, S * 0.34], radius=S * 0.12, fill=c)
        # pilar
        d.rectangle([S * 0.42, S * 0.34, S * 0.58, S * 0.44], fill=a)
        # tornillo
        top, bot = S * 0.46, S * 0.92
        d.polygon([(S * 0.36, top), (S * 0.64, top), (S * 0.56, bot), (S * 0.44, bot)], fill=a)
        n = 6
        for i in range(n):
            y = top + (bot - top) * (i + 0.5) / n
            hw = S * (0.17 - 0.07 * i / n)
            d.line([(S * 0.5 - hw, y + S * 0.02), (S * 0.5 + hw, y - S * 0.02)], fill=c, width=lw)
    elif name == "alineador":
        # arcada en U transparente
        d.arc([S * 0.12, S * 0.18, S * 0.88, S * 1.10], 180, 360, fill=c, width=lw * 3)
        d.arc([S * 0.24, S * 0.32, S * 0.76, S * 0.96], 180, 360, fill=a, width=lw)
        for ang in range(195, 350, 22):
            r = S * 0.34
            x = S * 0.5 + r * math.cos(math.radians(ang))
            y = S * 0.64 + r * 1.05 * math.sin(math.radians(ang))
            d.ellipse([x - S * 0.05, y - S * 0.05, x + S * 0.05, y + S * 0.05], fill=c)
        d.line([(S * 0.12, S * 0.64), (S * 0.12, S * 0.80)], fill=c, width=lw * 3)
        d.line([(S * 0.88, S * 0.64), (S * 0.88, S * 0.80)], fill=c, width=lw * 3)
    elif name == "sonrisa":
        d.chord([S * 0.12, S * 0.20, S * 0.88, S * 0.86], 0, 180, fill=c)
        for i in range(6):
            x = S * (0.20 + i * 0.10)
            d.line([(x + S * 0.05, S * 0.53), (x + S * 0.05, S * 0.66)], fill=a, width=lw // 2 + 1)
        d.line([(S * 0.14, S * 0.53), (S * 0.86, S * 0.53)], fill=a, width=lw // 2 + 1)
        star(d, S * 0.80, S * 0.18, S * 0.10, a)
    elif name == "cepillo":
        d.rounded_rectangle([S * 0.10, S * 0.56, S * 0.90, S * 0.70], radius=S * 0.07, fill=c)
        for i in range(7):
            x = S * (0.14 + i * 0.05)
            d.rounded_rectangle([x, S * 0.30, x + S * 0.03, S * 0.56], radius=S * 0.015, fill=a)
    elif name == "check":
        d.ellipse([S * 0.08, S * 0.08, S * 0.92, S * 0.92], fill=a)
        d.line([(S * 0.28, S * 0.52), (S * 0.44, S * 0.68), (S * 0.74, S * 0.36)], fill=c, width=lw * 2, joint="curve")
    elif name == "alerta":
        d.polygon([(S * 0.5, S * 0.08), (S * 0.94, S * 0.88), (S * 0.06, S * 0.88)], fill=a)
        d.rounded_rectangle([S * 0.46, S * 0.34, S * 0.54, S * 0.64], radius=S * 0.04, fill=c)
        d.ellipse([S * 0.45, S * 0.70, S * 0.55, S * 0.80], fill=c)
    elif name == "reloj":
        d.ellipse([S * 0.08, S * 0.08, S * 0.92, S * 0.92], outline=c, width=lw * 2)
        d.line([(S * 0.5, S * 0.5), (S * 0.5, S * 0.24)], fill=a, width=lw * 2)
        d.line([(S * 0.5, S * 0.5), (S * 0.70, S * 0.60)], fill=a, width=lw * 2)
        d.ellipse([S * 0.46, S * 0.46, S * 0.54, S * 0.54], fill=c)
    elif name == "calendario":
        d.rounded_rectangle([S * 0.10, S * 0.18, S * 0.90, S * 0.90], radius=S * 0.08, outline=c, width=lw * 2)
        d.rectangle([S * 0.10, S * 0.18, S * 0.90, S * 0.36], fill=c)
        for x in (0.30, 0.70):
            d.rounded_rectangle([S * (x - 0.03), S * 0.08, S * (x + 0.03), S * 0.26], radius=S * 0.03, fill=a)
        for r in range(3):
            for k in range(4):
                x, y = S * (0.22 + k * 0.17), S * (0.46 + r * 0.14)
                d.rounded_rectangle([x, y, x + S * 0.10, y + S * 0.08], radius=S * 0.02,
                                    fill=a if (r, k) == (1, 2) else c)
    elif name == "estrella":
        star(d, S * 0.5, S * 0.52, S * 0.42, a)
    elif name == "pregunta":
        d.ellipse([S * 0.08, S * 0.08, S * 0.92, S * 0.92], fill=a)
        f = ImageFont.load_default(int(S * 0.6))
        d.text((S * 0.5, S * 0.52), "?", font=f, fill=c, anchor="mm")
    elif name == "comida":
        d.ellipse([S * 0.10, S * 0.30, S * 0.90, S * 0.90], fill=c)
        d.ellipse([S * 0.22, S * 0.40, S * 0.78, S * 0.80], fill=a)
        d.line([(S * 0.5, S * 0.30), (S * 0.56, S * 0.10)], fill=c, width=lw * 2)
    else:  # escudo (prevención) por defecto
        d.polygon([(S * 0.5, S * 0.06), (S * 0.88, S * 0.20), (S * 0.82, S * 0.62),
                   (S * 0.5, S * 0.94), (S * 0.18, S * 0.62), (S * 0.12, S * 0.20)], fill=c)
        d.line([(S * 0.32, S * 0.50), (S * 0.46, S * 0.64), (S * 0.70, S * 0.38)], fill=a, width=lw * 2, joint="curve")
    return img.resize((size, size), Image.LANCZOS)


def star(d, cx, cy, r, fill):
    pts = []
    for i in range(10):
        ang = math.radians(-90 + i * 36)
        rr = r if i % 2 == 0 else r * 0.45
        pts.append((cx + rr * math.cos(ang), cy + rr * math.sin(ang)))
    d.polygon(pts, fill=fill)

# ---------------------------------------------------------------- estilo: bento + glass + neumorfismo

DEFAULT_PALETA = ["#E6F5FD", "#A6DBF4", "#45ACE0", "#0A7DB8", "#06456B"]  # claro -> profundo
GLASS_ALPHA = [205, 175, 150, 150, 170]  # opacidad del tinte de cada tono (0-255)


def paleta(brand):
    return [hex2rgb(c) for c in brand.get("paleta_azules", DEFAULT_PALETA)]


def tone_rgb(brand, tone):
    return brand["_acc"] if tone == "a" else paleta(brand)[tone]


def is_light(tone):
    return tone == "a" or tone <= 1


def tone_text(brand, tone):
    """Color de texto legible sobre cada tono (oscuro en claros, blanco en oscuros)."""
    colors = brand["_c"]
    return colors["tinta"] if is_light(tone) else (255, 255, 255)


def tone_highlight(brand, tone):
    pal = paleta(brand)
    if tone == "a":
        return pal[4]
    return pal[3] if tone <= 1 else brand["_acc"]


def lighten(c, k):
    return mix(c, (255, 255, 255), k)


def darken(c, k):
    return mix(c, (0, 0, 0), k)


def glass_card(w, h, tone, brand, radius=44):
    """Tarjeta glassmorphism: tinte translúcido + reflejo + borde de luz.
    Devuelve (imagen con sombra, máscara de cristal, padding). El desenfoque del
    fondo se aplica en cada fotograma (ver render_frame)."""
    pal = paleta(brand)
    tint = tone_rgb(brand, tone)
    card = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    mask = Image.new("L", (w, h), 0)
    ImageDraw.Draw(mask).rounded_rectangle([0, 0, w - 1, h - 1], radius, fill=255)
    body = Image.new("RGBA", (w, h), tint + (225 if tone == "a" else GLASS_ALPHA[tone],))
    # reflejo diagonal (luz arriba-izquierda)
    g = Image.linear_gradient("L").resize((w, h)).rotate(0)
    g = g.point(lambda v: int(max(0, 70 - v * 0.55)))
    hl = Image.new("RGBA", (w, h), (255, 255, 255, 0))
    hl.putalpha(g)
    body.alpha_composite(hl)
    card.paste(body, (0, 0), mask)
    # borde de luz: más brillante arriba
    border = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    ImageDraw.Draw(border).rounded_rectangle([1, 1, w - 2, h - 2], radius, outline=(255, 255, 255, 255), width=3)
    fade = Image.linear_gradient("L").resize((w, h)).point(lambda v: int(150 - v * 0.45))
    border.putalpha(Image.composite(fade, Image.new("L", (w, h), 0), border.getchannel("A")))
    card.alpha_composite(border)
    sh, pad = shadow(card, blur=26, alpha=70, offset=(0, 18))
    gm = Image.new("L", sh.size, 0)
    gm.paste(mask, (pad, pad))
    return sh, gm, pad


def neu(w, h, base, brand, text=None, fnt=None, color=(255, 255, 255), radius=None, content=None):
    """Botón / pastilla neumórfica del mismo color que su fondo, con sombras suaves."""
    radius = h // 2 if radius is None else radius
    pad = 44
    img = Image.new("RGBA", (w + pad * 2, h + pad * 2), (0, 0, 0, 0))
    for off, col, a in (((-12, -12), lighten(base, 0.35), 170), ((14, 14), darken(base, 0.45), 190)):
        s = Image.new("RGBA", img.size, (0, 0, 0, 0))
        ImageDraw.Draw(s).rounded_rectangle([pad + off[0], pad + off[1], pad + off[0] + w, pad + off[1] + h],
                                            radius, fill=col + (a,))
        img.alpha_composite(s.filter(ImageFilter.GaussianBlur(14)))
    face = Image.new("RGBA", (w, h))
    grad = Image.linear_gradient("L").resize((w, h))
    face.paste(Image.composite(Image.new("RGBA", (w, h), darken(base, 0.06) + (255,)),
                               Image.new("RGBA", (w, h), lighten(base, 0.10) + (255,)), grad))
    m = Image.new("L", (w, h), 0)
    ImageDraw.Draw(m).rounded_rectangle([0, 0, w - 1, h - 1], radius, fill=255)
    img.paste(face, (pad, pad), m)
    ImageDraw.Draw(img).rounded_rectangle([pad, pad, pad + w - 1, pad + h - 1], radius,
                                          outline=lighten(base, 0.25) + (120,), width=2)
    if text:
        ImageDraw.Draw(img).text((pad + w / 2, pad + h / 2 + 2), text, font=fnt, fill=color, anchor="mm")
    if content is not None:
        img.alpha_composite(content, (pad + (w - content.width) // 2, pad + (h - content.height) // 2))
    return img, pad


def title3d(t, top, bottom, ext, depth=9, shadow_a=150):
    """Titular con impacto: relleno degradado, relieve 3D (extrusión) y sombra suave.
    t = capa RGBA con el texto (se usa su alfa como forma)."""
    pad = 40
    m = t.getchannel("A")
    W2, H2 = t.width + pad * 2, t.height + pad * 2
    out = Image.new("RGBA", (W2, H2), (0, 0, 0, 0))
    sm = Image.new("L", (W2, H2), 0)
    sm.paste(m, (pad + depth + 4, pad + depth + 10))
    sh = Image.new("RGBA", (W2, H2), (0, 12, 35, 0))
    sh.putalpha(sm.filter(ImageFilter.GaussianBlur(12)).point(lambda v: v * shadow_a // 255))
    out.alpha_composite(sh)
    for d in range(depth, 0, -1):  # extrusión
        l = Image.new("RGBA", t.size, mix(ext, (0, 0, 0), 0.25 * d / depth) + (255,))
        l.putalpha(m)
        out.alpha_composite(l, (pad + d, pad + d))
    g = Image.linear_gradient("L").resize(t.size)
    face = Image.composite(Image.new("RGBA", t.size, bottom + (255,)), Image.new("RGBA", t.size, top + (255,)), g)
    face.putalpha(m)
    out.alpha_composite(face, (pad, pad))
    # brillo fino en el borde superior
    rim = ImageChops.subtract(m, ImageChops.offset(m, 0, 3)).point(lambda v: v * 120 // 255)
    hl = Image.new("RGBA", t.size, (255, 255, 255, 0))
    hl.putalpha(rim)
    out.alpha_composite(hl, (pad, pad))
    return out, pad


def neu_text(t, base, face=None, depth=1.0):
    """Letras neumórficas: relieve suave con luz arriba-izquierda y sombra abajo-derecha.
    t = capa RGBA con el texto (su color se conserva como cara de las letras)."""
    pad = 40
    a = t.getchannel("A")
    W2, H2 = t.width + pad * 2, t.height + pad * 2
    out = Image.new("RGBA", (W2, H2), (0, 0, 0, 0))
    d = int(7 * depth)
    for off, col, alpha, blur in (((-d, -d), lighten(base, 0.45), 200, 9),
                                  ((d + 2, d + 2), darken(base, 0.50), 215, 12)):
        m = Image.new("L", (W2, H2), 0)
        m.paste(a, (pad + off[0], pad + off[1]))
        m = m.filter(ImageFilter.GaussianBlur(blur)).point(lambda v: v * alpha // 255)
        sh = Image.new("RGBA", (W2, H2), col + (0,))
        sh.putalpha(m)
        out.alpha_composite(sh)
    # cara con degradado suave (más clara arriba) para dar volumen
    faceimg = t.copy()
    g = Image.linear_gradient("L").resize(t.size).point(lambda v: int(v * 0.22))
    dark = Image.new("RGBA", t.size, darken(base, 0.35) + (0,))
    dark.putalpha(Image.composite(g, Image.new("L", t.size, 0), a))
    faceimg.alpha_composite(dark)
    # brillo fino en el borde superior
    hl = Image.new("L", (W2, H2), 0)
    hl.paste(a, (pad, pad))
    inner = Image.new("L", (W2, H2), 0)
    inner.paste(a, (pad + 2, pad + 3))
    rim = Image.composite(Image.new("L", (W2, H2), 0), hl, inner).filter(ImageFilter.GaussianBlur(1)).point(lambda v: v * 150 // 255)
    out.alpha_composite(faceimg, (pad, pad))
    rimimg = Image.new("RGBA", (W2, H2), (255, 255, 255, 0))
    rimimg.putalpha(rim)
    out.alpha_composite(rimimg)
    return out, pad


def sticker(img, stroke=16, angle=0.0, shadow_alpha=110):
    """Efecto pegatina: recorte con borde blanco grueso, sombra suave y ligero giro."""
    pad = stroke + 50
    W2, H2 = img.width + pad * 2, img.height + pad * 2
    a = Image.new("L", (W2, H2), 0)
    a.paste(img.getchannel("A").point(lambda v: 255 if v > 110 else 0), (pad, pad))
    outline = a.filter(ImageFilter.GaussianBlur(stroke * 0.55)).point(lambda v: 255 if v > 12 else 0)
    outline = outline.filter(ImageFilter.GaussianBlur(1.2))
    out = Image.new("RGBA", (W2, H2), (0, 0, 0, 0))
    sh = Image.new("RGBA", (W2, H2), (2, 20, 40, 0))
    sm = Image.new("L", (W2, H2), 0)
    sm.paste(outline, (6, 16))
    sh.putalpha(sm.filter(ImageFilter.GaussianBlur(18)).point(lambda v: v * shadow_alpha // 255))
    out.alpha_composite(sh)
    white = Image.new("RGBA", (W2, H2), (255, 255, 255, 0))
    white.putalpha(outline)
    out.alpha_composite(white)
    out.alpha_composite(img, (pad, pad))
    if angle:
        out = out.rotate(angle, resample=Image.BICUBIC, expand=True)
    return out


def bg_color_at(brand, y):
    c = brand["_c"]
    return mix(c["fondo1"], c["fondo2"], max(0, min(1, y / H)))


def bento_grid(spans, cols=2):
    """Posición (fila, columna) de cada celda (ancho, alto) en una rejilla de 2 columnas."""
    occ, pos = set(), []
    for cs, rs in spans:
        cs = min(cs, cols)
        r = 0
        while True:
            c = next((c for c in range(cols - cs + 1)
                      if all((r + i, c + j) not in occ for i in range(rs) for j in range(cs))), None)
            if c is not None:
                occ.update((r + i, c + j) for i in range(rs) for j in range(cs))
                pos.append((r, c))
                break
            r += 1
    return pos


def bento_layout(spans, x0, y0, width, row_h, gap=24, cols=2, row_heights=None):
    """Rectángulos de cada celda. row_heights permite que cada fila tenga su altura."""
    cw = (width - gap * (cols - 1)) / cols
    pos = bento_grid(spans, cols)
    nrows = max(r + rs for (r, _), (_, rs) in zip(pos, spans))
    rh = list(row_heights) if row_heights else [row_h] * nrows
    ys = [y0]
    for r in range(nrows - 1):
        ys.append(ys[-1] + rh[r] + gap)
    rects = []
    for (r, c), (cs, rs) in zip(pos, spans):
        cs = min(cs, cols)
        rects.append((int(x0 + c * (cw + gap)), int(ys[r]),
                      int(cs * cw + (cs - 1) * gap), int(sum(rh[r:r + rs]) + (rs - 1) * gap)))
    return rects


class Layer:
    """Capa animada. depth = factor de parallax (más alto = se mueve más y entra desde más lejos).
    spin = vueltas del giro de entrada sobre el eje vertical (back = cara trasera opcional).
    glass = máscara para desenfocar el fondo detrás (glassmorphism)."""

    def __init__(self, img, x, y, delay=0.0, dur=0.6, dy=50, scale_in=False,
                 depth=1.0, spin=0, back=None, glass=None, pop=False, reveal=None, blur_in=False, sync=None):
        self.img, self.x, self.y = img, int(x), int(y)
        self.delay, self.dur, self.dy, self.scale_in = delay, dur, dy, scale_in
        self.depth, self.spin, self.back, self.glass, self.pop = depth, spin, back, glass, pop
        self.reveal = reveal  # color de la barra que "dibuja" la línea de izquierda a derecha
        self.blur_in = blur_in  # entra desenfocada y se enfoca
        self.sync = sync  # palabra de la locución que marca su aparición
        self._bbox = img.getbbox() or (0, 0, img.width, img.height)
        self._cache = {}

    def frame_img(self, t):
        dur = self.dur * (1.8 if self.spin else 1)
        p = ease_out((t - self.delay) / dur)
        if p <= 0:
            return None, 0, 0, None
        q = round(p * 30) / 30
        if q not in self._cache:
            im, gm = self.img, self.glass
            if self.blur_in and q < 1:
                r = (1 - q) * 22
                im = self.img.filter(ImageFilter.GaussianBlur(r)) if r > 0.4 else self.img
                s_ = 1.06 - 0.06 * q
                im = im.resize((max(1, int(im.width * s_)), max(1, int(im.height * s_))), Image.BILINEAR)
                im = im.copy()
                im.putalpha(im.getchannel("A").point(lambda v: int(v * min(1.0, q * 1.8))))
                self._cache[q] = (im, None)
                im, gm = self._cache[q]
            elif self.reveal is not None and q < 1:
                x0, y0, x1, y1 = self._bbox
                vis = int(x0 + (x1 - x0 + 30) * q)
                im = Image.new("RGBA", self.img.size, (0, 0, 0, 0))
                im.paste(self.img.crop((0, 0, max(1, min(vis, self.img.width)), self.img.height)), (0, 0))
                ImageDraw.Draw(im).rounded_rectangle([vis - 4, y0 - 6, vis + 10, y1 + 6], 6, fill=self.reveal + (255,))
                self._cache[q] = (im, None)
                im, gm = self._cache[q]
                ox = oy = 0
                return im, self.x, self.y + int(self.dy * self.depth * (1 - p)), None
            if self.spin and q < 1:
                th = (1 - q) * math.pi * self.spin
                cs = math.cos(th)
                src = self.back if (cs < 0 and self.back is not None) else im
                if cs < 0 and self.back is None:
                    src = im.transpose(Image.FLIP_LEFT_RIGHT)
                nw = max(1, int(im.width * abs(cs)))
                im = Image.new("RGBA", self.img.size, (0, 0, 0, 0))
                im.alpha_composite(src.resize((nw, src.height), Image.BILINEAR), ((self.img.width - nw) // 2, 0))
                gm = None
            elif (self.scale_in or self.pop) and q < 1:
                s = (0.86 + 0.14 * ease_out_back(min(1.0, (t - self.delay) / dur))) if self.pop else (0.85 + 0.15 * q)
                im = im.resize((max(1, int(im.width * s)), max(1, int(im.height * s))), Image.BILINEAR)
                if gm is not None:
                    gm = gm.resize(im.size, Image.BILINEAR)
            if q < 1:
                a = min(1.0, q * 1.6)
                im = im.copy()
                im.putalpha(im.getchannel("A").point(lambda v: int(v * a)))
                if gm is not None:
                    gm = gm.point(lambda v: int(v * a))
            self._cache[q] = (im, gm)
        im, gm = self._cache[q]
        ox = (self.img.width - im.width) // 2
        oy = (self.img.height - im.height) // 2
        # parallax: entra desde más lejos según su profundidad y deriva lentamente
        drift = -self.depth * 2.5 * max(0.0, t - self.delay)
        return im, self.x + ox, self.y + oy + int(self.dy * self.depth * (1 - p) + drift), gm


def make_background(brand, variant=0):
    """Degradado base estático (el decorado con parallax va aparte)."""
    c1, c2 = brand["_c"]["fondo1"], brand["_c"]["fondo2"]
    grad = Image.new("RGB", (1, 256))
    for y in range(256):
        grad.putpixel((0, y), mix(c1, c2, y / 255))
    return grad.resize((W, H), Image.BICUBIC).convert("RGBA")


def make_deco(brand):
    """Dos planos de decorado para el parallax: manchas suaves (lejos) y formas nítidas
    (cerca) que se ven desenfocadas a través de las tarjetas de cristal."""
    pal = paleta(brand)
    HH = H + 700
    far = Image.new("RGBA", (W, HH), (0, 0, 0, 0))
    d = ImageDraw.Draw(far)
    for (x, y), r, c, a in [((-260, -100), 700, pal[1], 70), ((W - 380, 700), 760, pal[2], 80),
                            ((-200, 1500), 820, pal[0], 45), ((W - 300, 2100), 600, pal[1], 60)]:
        d.ellipse([x, y, x + r, y + r], fill=c + (a,))
    far = far.filter(ImageFilter.GaussianBlur(80))
    near = Image.new("RGBA", (W, HH), (0, 0, 0, 0))  # sin formas: fondo limpio
    return far, near


def header(brand, idx, total):
    """Barra de progreso tipo 'stories' (el logo se dibuja aparte para poder girarlo)."""
    lay = Image.new("RGBA", (W, 20), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    txt, acc = brand["_c"]["texto"], brand["_c"]["acento"]
    margin, gap = 90, 12
    seg = (W - 2 * margin - gap * (total - 1)) / total
    for i in range(total):
        x0 = margin + i * (seg + gap)
        col = acc + (255,) if i <= idx else txt + (70,)
        d.rounded_rectangle([x0, 0, x0 + seg, 8], 4, fill=col)
    return lay


def header_logo(brand):
    logo = brand.get("_logo_img")
    if logo is not None:
        lg = logo.copy()
        lg.thumbnail((420, 120))
        return lg
    f = font("bold", 44, brand)
    name = " ".join(brand["nombre"].upper())
    im = Image.new("RGBA", (int(f.getlength(name)) + 10, 70), (0, 0, 0, 0))
    ImageDraw.Draw(im).text((5, 35), name, font=f, fill=(255, 255, 255), anchor="lm")
    return im


def tile(w, h, tone, brand, radius=44):
    """Tarjeta de cristal vacía lista para dibujar encima: devuelve (img, mask, pad, draw-offset)."""
    return glass_card(w, h, tone, brand, radius)


def glass_layer(img, gm, pad, x, y, delay, depth=1.0, **kw):
    kw.setdefault("pop", True)  # las tarjetas entran con un pequeño rebote
    return Layer(img, x - pad, y - pad, delay, glass=gm, depth=depth, **kw)


def cell_content(cell, w, h, tone, brand, measure=False):
    """Contenido de una celda bento: icono, cifra, título y texto según lo que traiga."""
    ink = tone_text(brand, tone)
    hl = tone_highlight(brand, tone)
    pal = paleta(brand)
    lay = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    padx, y = 38, 34
    inner = w - padx * 2
    tall = cell.get("alto", 1) >= 2  # celda alta: icono grande arriba y título enorme
    if cell.get("icono"):
        isz = 96 if (w >= 600 or tall) else 60
        icol = (255, 255, 255)
        ibase = pal[4] if tone == "a" else (pal[3] if tone <= 1 else darken(brand["_acc"], 0.15))
        ic = icon(cell["icono"], int(isz * 0.62), icol + (255,), lighten(ibase, 0.55) + (255,))
        b, bp = neu(isz, isz, ibase, brand, radius=isz // 3, content=ic)
        if not tall:  # celda de una fila: icono en la esquina para ganar altura
            lay.alpha_composite(b, (w - isz - 26 - bp, 26 - bp))
            inner -= isz + 10
        else:
            lay.alpha_composite(b, (padx - bp, y - bp))
            y += isz + 26
    if cell.get("cifra"):
        f = font("bold", 124 if w > 600 else 104, brand)
        lay_t = Image.new("RGBA", (w, f.size + 20), (0, 0, 0, 0))
        ImageDraw.Draw(lay_t).text((padx, (f.size + 20) // 2), cell["cifra"], font=f, fill=hl, anchor="lm")
        lay.alpha_composite(lay_t, (0, y - 10))
        y += f.size + 10
    if cell.get("titulo"):
        size = 70 if w > 600 else (84 if tall else 50)
        if tall:  # que la palabra más larga quepa en una línea
            while size > 50 and max(font("bold", size, brand).getlength(wd) for wd in cell["titulo"].replace("*", "").split()) > inner:
                size -= 4
        t = text_block(cell["titulo"], "bold", size, inner, ink, brand, 3, align="left", highlight=hl)
        lay.alpha_composite(t, (padx, y))
        y += t.height + 12
    if cell.get("texto"):
        size = cell.get("_tsize") or (48 if w > 600 else 40)
        kind = "bold" if not cell.get("titulo") else "regular"
        col = ink if kind == "bold" else mix(ink, tone_rgb(brand, tone), 0.2)
        t = text_block(cell["texto"], kind, size, inner, col, brand, 6, align="left", highlight=hl)
        lay.alpha_composite(t, (padx, y))
        y += t.height
    return lay, y + 30


def bento_layers(cells, brand, x0, y0, width, row_h, delay0=0.0, step=0.18, gap=24):
    spans = [(c.get("ancho", 1), c.get("alto", 1)) for c in cells]
    # altura de fila mínima para que quepa el contenido de cada celda
    probe = bento_layout(spans, x0, y0, width, 100, gap)
    pos = bento_grid(spans)
    nrows = max(r + rs for (r, _), (_, rs) in zip(pos, spans))
    rh = [row_h] * nrows
    needs = [cell_content(cell, w, 2000, cell.get("tono", 0), brand)[1]
             for cell, (_, _, w, _) in zip(cells, probe)]
    for (r, _), (_, rs), need in zip(pos, spans, needs):  # filas simples: su propia altura
        if rs == 1:
            rh[r] = max(rh[r], need)
    for (r, _), (_, rs), need in zip(pos, spans, needs):  # celdas altas: reparte lo que falte
        if rs > 1:
            have = sum(rh[r:r + rs]) + (rs - 1) * gap
            if need > have:
                extra = (need - have) / rs
                for i in range(r, r + rs):
                    rh[i] += extra
    rects = bento_layout(spans, x0, y0, width, row_h, gap, row_heights=[int(v) for v in rh])
    tones_cycle = [3, "a", 0, 4, 2]
    layers, bottom = [], y0
    for i, (cell, (x, y, w, h)) in enumerate(zip(cells, rects)):
        tone = cell.get("tono", tones_cycle[i % len(tones_cycle)])
        img, gm, pad = glass_card(w, h, tone, brand)
        img.alpha_composite(cell_content(cell, w, h, tone, brand)[0], (pad, pad))
        depth = 0.7 + 0.25 * (i % 3)
        layers.append(glass_layer(img, gm, pad, x, y, delay0 + i * step, depth=depth))
        bottom = max(bottom, y + h)
    return layers, bottom


def editorial_title(titulo, brand, y, numero=None, etiqueta=None, cap_c=104, cap_w=82, delay0=0.0, x=70):
    """Titular con el estilo de la apertura: etiqueta monoespaciada ("CONSEJO 2"), línea
    condensada (Anton, blanco) y palabra destacada *así* en letra extendida (Archivo Black,
    color de acento). Cada línea entra desenfocada y se sincroniza con la voz."""
    LW = W - 2 * x
    m = re.match(r"^\s*(\d+)\s*[.)]\s*(.*)$", titulo)
    if m:
        numero = numero if numero is not None else int(m.group(1))
        titulo = m.group(2)
    tag = etiqueta or (f"CONSEJO {int(numero)}" if numero is not None else None)
    hm = re.match(r"^(.*?)\*([^*]+)\*(.*)$", titulo)
    lines = []
    if hm:
        before, hl, after = hm.group(1).strip(), hm.group(2).strip(), hm.group(3).strip()
        if after and all(ch in "?!.,…:;¿¡" for ch in after):
            hl, after = hl + after, ""
        if before:
            lines.append(("condensada", before))
        lines.append(("ancha", hl))
        if after:
            lines.append(("condensada", after))
    else:
        lines.append(("condensada", titulo.strip()))
    layers, d = [], delay0
    c = brand["_c"]
    if tag:
        f = font("mono", 36, brand)
        tw = int(f.getlength(tag)) + 32
        im = Image.new("RGBA", (tw, 56), brand["_acc"] + (255,))
        ImageDraw.Draw(im).text((16, 28), tag, font=f, fill=c["tinta"], anchor="lm")
        layers.append(Layer(im, x, y, d, dur=0.28, dy=0, depth=0.3, blur_in=True))
        y += 56 + 12
        d += 0.12
    split = []
    for est, texto in lines:  # una línea condensada demasiado larga se parte en dos
        tx = texto.upper()
        if est == "condensada" and font("titular", cap_c, brand).getlength(tx) > LW * 1.25 and len(tx.split()) > 2:
            words = tx.split()
            best = min(range(1, len(words)), key=lambda k: abs(len(" ".join(words[:k])) - len(" ".join(words[k:]))))
            split += [(est, " ".join(words[:best])), (est, " ".join(words[best:]))]
        else:
            split.append((est, texto))
    lines = split
    for est, texto in lines:
        texto = texto.upper()
        kind = "ancha" if est == "ancha" else "titular"
        size = cap_w if est == "ancha" else cap_c
        while size > 36 and font(kind, size, brand).getlength(texto) > LW:
            size -= 2
        f = font(kind, size, brand)
        bb = f.getbbox(texto)
        im = Image.new("RGBA", (bb[2] - bb[0] + 8, bb[3] - bb[1] + 8), (0, 0, 0, 0))
        col = brand["_acc"] if est == "ancha" else (255, 255, 255)
        ImageDraw.Draw(im).text((4 - bb[0], 4 - bb[1]), texto, font=f, fill=col)
        first = re.sub(r"[^\wáéíóúüñÁÉÍÓÚÜÑ]", "", texto.split()[0]) if texto.split() else None
        layers.append(Layer(im, x, y, d, dur=0.28, dy=0, depth=0.3, blur_in=True, sync=first))
        y += im.height + 6
        d += 0.18
    return layers, y


def build_scene(sc, brand, idx, total):
    c = brand["_c"]
    txt, acc, ink = c["texto"], c["acento"], c["tinta"]
    pal = paleta(brand)
    layers = []
    tipo = sc.get("tipo", "punto")
    X0, CW = 90, W - 180  # zona útil (márgenes seguros de Reels/TikTok)

    if tipo == "portada" and sc.get("titulo_lineas"):
        # titular editorial: líneas a todo el ancho, muy juntas, alternando tipografía condensada
        # y extendida; cada línea entra desenfocada y se enfoca cuando se dice
        LW = W - 2 * 70
        y = 335
        for i, ln in enumerate(sc["titulo_lineas"]):
            est = ln.get("estilo", "condensada")
            texto = ln["texto"].upper()
            if est == "etiqueta":  # etiqueta pequeña monoespaciada sobre barra de color
                f = font("mono", 40, brand)
                tw = int(f.getlength(texto)) + 36
                im = Image.new("RGBA", (tw, 62), brand["_acc"] + (255,))
                ImageDraw.Draw(im).text((18, 31), texto, font=f, fill=c["tinta"], anchor="lm")
                layers.append(Layer(im, 70, y + 8, 0.4 + i * 0.4, dur=0.3, dy=0, depth=0.3, blur_in=True,
                                    sync=ln.get("palabra")))
                y += 62 + 14
                continue
            kind = "ancha" if est == "ancha" else "titular"
            size = 400
            while size > 40 and font(kind, size, brand).getlength(texto) > LW * ln.get("ancho", 1.0):
                size -= 4
            f = font(kind, size, brand)
            bb = f.getbbox(texto)
            im = Image.new("RGBA", (bb[2] - bb[0] + 8, bb[3] - bb[1] + 8), (0, 0, 0, 0))
            col = brand["_acc"] if ln.get("resaltado") else (255, 255, 255)
            ImageDraw.Draw(im).text((4 - bb[0], 4 - bb[1]), texto, font=f, fill=col)
            layers.append(Layer(im, 70, y, 0.4 + i * 0.4, dur=0.28, dy=0, depth=0.3, blur_in=True,
                                sync=ln.get("palabra", ln["texto"].split()[0])))
            y += im.height + 6  # interlineado muy apretado, como en el titular de referencia
        sc["_bottom"] = y

    elif tipo == "portada":
        # títulos apilados de arriba abajo en un lateral; cada línea se ajusta al ancho
        partes = sc.get("titulo_partes") or [{"texto": w, "tam": "l"} for w in sc["titulo"].replace("*", "").split()]
        caps = {"s": 60, "m": 130, "l": 180, "xl": 400}
        blocks = []
        for pt in partes:
            tam = pt.get("tam", "m")
            if pt.get("insignia"):
                # insignia redonda de color (opcional)
                acc2 = hex2rgb(brand.get("acentos", ["#FF7A6B"] * 2)[1])
                f = font("redonda", 62, brand)
                badge, bp = neu(116, 116, acc2, brand, pt["texto"].upper(), f, color=(255, 255, 255))
                blocks.append((badge, "badge", bp))
                continue
            if tam == "s" and len(pt["texto"].strip()) <= 3:
                # conector corto ("o", "y", "vs"): letra sola, sin fondo, centrada entre las palabras
                f = font("titular_con", 84, brand)
                tx = pt["texto"].strip()
                bbw = f.getbbox(tx)
                t = Image.new("RGBA", (bbw[2] - bbw[0] + 4, bbw[3] - bbw[1] + 4), (0, 0, 0, 0))
                ImageDraw.Draw(t).text((2 - bbw[0], 2 - bbw[1]), tx, font=f, fill=(255, 255, 255))
                blocks.append((t, "conector", 0))
                continue
            bold = tam != "s"
            col = brand["_acc"] if pt.get("resaltado") else ((255, 255, 255) if bold else pal[0])
            texto = pt["texto"].upper() if pt.get("mayus", bold) else pt["texto"]
            kind = "titular" if bold else "titular_sec"
            caps = {"s": 62, "m": 120, "l": 230, "xl": 420}
            size = caps.get(tam, 120)
            while size > 30 and font(kind, size, brand).getlength(texto) > DOC_COL_W - 10:
                size -= 4  # cada línea llena el ancho de la columna
            t = text_block(texto, kind, size, DOC_COL_W, col, brand, 1, align="left", line_gap=1.0)
            bb = t.getbbox() or (0, 0, t.width, t.height)
            t = t.crop((0, bb[1], t.width, bb[3]))  # sin aire vertical: bloque compacto
            blocks.append((t, bold, 1 if pt.get("resaltado") else 0))
        total_h = sum((116 if b == "badge" else t.height) for t, b, _ in blocks)
        gap = max(22, min(44, (DOC_H - total_h) / max(1, len(blocks) - 1)))
        y = DOC_Y + max(0, (DOC_H - total_h - gap * (len(blocks) - 1)) / 2)
        widths = [((t.getbbox() or (0, 0, t.width, 0))[2]) if b not in ("badge", "conector") else 0
                  for t, b, _ in blocks]
        for i, (t, bold, bp) in enumerate(blocks):
            depth = [1.8, 1.0, 2.4, 1.4, 2.0][i % 5]
            if bold == "badge":
                # centrada bajo las palabras que une, solapando un poco ambas líneas
                nb = [w_ for w_ in (widths[i - 1] if i else 0, widths[i + 1] if i + 1 < len(blocks) else 0) if w_]
                cxb = DOC_COL_X + (sum(nb) / len(nb) if nb else DOC_COL_W) / 2
                layers.append(Layer(t, cxb - 58 - bp, y - bp - gap * 0.15, 0.25 + i * 0.18, dur=0.7, dy=0,
                                    depth=depth, pop=True))
                y += 116 - gap * 0.3 + gap
                continue
            if bold == "conector":
                nb = [w_ for w_ in (widths[i - 1] if i else 0, widths[i + 1] if i + 1 < len(blocks) else 0) if w_]
                cxb = DOC_COL_X + (sum(nb) / len(nb) if nb else DOC_COL_W) / 2
                nt, npad = title3d(t, (255, 255, 255), (205, 235, 255), darken(BRAND_FONDO, 0.55), depth=5)
                layers.append(Layer(nt, cxb - t.width / 2 - npad, y - npad, 0.35 + i * 0.22, dur=0.5, dy=0,
                                    depth=depth, pop=True))
                y += t.height + gap
                continue
            ext = darken(BRAND_FONDO, 0.55)
            if not bold:  # líneas secundarias: cursiva limpia con sombra suave
                nt, npad = title3d(t, pal[0], pal[1], ext, depth=2, shadow_a=110)
            elif bp:  # palabra destacada: degradado del acento
                nt, npad = title3d(t, lighten(brand["_acc"], 0.35), darken(brand["_acc"], 0.08), ext, depth=10)
            else:
                nt, npad = title3d(t, (255, 255, 255), (198, 232, 255), ext, depth=10)
            layers.append(Layer(nt, DOC_COL_X - npad, y - npad, 0.35 + i * 0.22, dur=0.55, dy=24, depth=depth,
                                reveal=hex2rgb(brand.get("acentos", DEFAULT_ACENTOS)[i % 2])))
            y += t.height + gap

    elif tipo in ("punto", "paso"):
        tl_, y = editorial_title(sc["titulo"], brand, 330, numero=sc.get("numero"), etiqueta=sc.get("etiqueta"))
        layers += tl_
        y += 24
        if sc.get("texto"):
            has_icon = not sc.get("visual")
            inner = CW - 76 - (190 if has_icon else 0)
            bd = text_block(sc["texto"], "regular", 46, inner, mix(ink, pal[0], 0.15), brand, 5, align="left")
            h = max(170 if not has_icon else 220, bd.height + 80)
            img, gm, pad = glass_card(CW, h, 0, brand)
            img.alpha_composite(bd, (pad + 38, pad + (h - bd.height) // 2))
            if has_icon:  # icono neumórfico en la celda
                ic = icon(sc.get("icono", "diente"), 100, (255, 255, 255, 255), c["tinta"] + (255,))
                nb, nbp = neu(150, 150, brand["_acc"], brand, radius=48, content=ic)
                img.alpha_composite(nb, (pad + CW - 190 - nbp, pad + (h - 150) // 2 - nbp))
            layers.append(glass_layer(img, gm, pad, X0, y, 0.45, depth=1.0))
            y += h
        sc["_bottom"] = y

    elif tipo == "dato":
        cells = [{"cifra": sc["cifra"], "ancho": 2, "alto": 1, "tono": 3},
                 {"texto": sc["texto"], "ancho": 2, "alto": 1, "tono": 0, "_tsize": 50}]
        ls, bottom = bento_layers(cells, brand, X0, 340, CW, 300)
        layers += ls
        if sc.get("fuente"):
            s = text_block("Fuente: " + sc["fuente"], "regular", 30, CW, txt, brand, 2)
            layers.append(Layer(s, X0, bottom + 20, 0.6, depth=0.5))

    elif tipo == "mito":
        y = 360
        red = (214, 84, 96)
        for k, (lab, val, tone) in enumerate([("MITO", sc["mito"], 4), ("REALIDAD", sc["realidad"], 0)]):
            col = tone_text(brand, tone)
            body = text_block(val, "bold" if k else "regular", 50, CW - 80, col, brand, 4,
                              align="left", highlight=tone_highlight(brand, tone) if k else None)
            h = body.height + 150
            img, gm, pad = glass_card(CW, h, tone, brand)
            f = font("bold", 30, brand)
            lw = int(f.getlength(lab)) + 56
            base = red if k == 0 else pal[3]
            pill, pp = neu(lw, 56, base, brand, lab, f)
            img.alpha_composite(pill, (pad + 38 - pp, pad + 36 - pp))
            ic = icon("alerta" if k == 0 else "check", 70, (255, 255, 255, 255), (base if k == 0 else pal[2]) + (255,))
            img.alpha_composite(ic, (pad + CW - 110, pad + 30))
            img.alpha_composite(body, (pad + 38, pad + 116))
            layers.append(glass_layer(img, gm, pad, X0, y, 0.0 if k == 0 else 1.2, depth=0.8 + 0.4 * k))
            y += h + 26

    elif tipo == "lista":
        y = 350
        if sc.get("titulo"):
            tl_, y = editorial_title(sc["titulo"], brand, 330)
            layers += tl_
            y += 26
        items = sc["items"][:5]
        patterns = {1: [(2, 1)], 2: [(2, 1), (2, 1)], 3: [(2, 1), (1, 1), (1, 1)],
                    4: [(2, 1), (1, 2), (1, 1), (1, 1)], 5: [(2, 1), (1, 1), (1, 1), (1, 1), (1, 1)]}
        spans = patterns[len(items)]
        ic = sc.get("icono_items", "check")
        cells = [{"texto": it, "icono": ic, "ancho": a, "alto": b, "_tsize": 38 if a == 1 else 44}
                 for it, (a, b) in zip(items, spans)]
        per = max(0.45, (sc.get("_dur", 6) - 1.5) / max(1, len(items)))
        row_h = 170
        ls, bottom = bento_layers(cells, brand, X0, y, CW, row_h, delay0=0.3, step=per)
        layers += ls
        sc["_bottom"] = bottom

    elif tipo == "bento":
        y = 350
        if sc.get("titulo"):
            tl_, y = editorial_title(sc["titulo"], brand, 330)
            layers += tl_
            y += 26
        vis = sc.get("visual") or {}
        if vis.get("posicion") == "arriba":  # el visual va justo bajo el título
            sc["_vis_rect"] = (X0, y, CW, vis.get("alto", 520))
            y += vis.get("alto", 520) + 30
        ls, bottom = bento_layers(sc["celdas"], brand, X0, y, CW, sc.get("alto_fila", 140), delay0=0.25,
                                  step=sc.get("ritmo", 0.35))
        layers += ls
        sc["_bottom"] = bottom

    elif tipo == "cierre" and sc.get("telefono"):
        # cierre: titular + bloque de cita a la izquierda + móvil con WhatsApp a la derecha
        tl_, y = editorial_title(sc.get("titulo", "Síguenos para más *salud dental*"), brand, 330, delay0=0.1)
        layers += tl_
        y += 40
        tel = sc["telefono"]
        colw = 450
        t1 = text_block(tel.get("pregunta", "¿Quieres una cita personal?").upper(), "titular", 70, colw,
                        (255, 255, 255), brand, 3, align="left", line_gap=1.0)
        layers.append(Layer(t1, 70, y, 0.6, dur=0.3, dy=0, depth=0.3, blur_in=True, sync=tel.get("palabra", "cita")))
        y2 = y + t1.height + 14
        y3 = y2 + 6
        if tel.get("texto"):  # línea opcional entre la pregunta y el número
            t2 = text_block(tel["texto"], "titular_sec", 38, colw, pal[0], brand, 2, align="left")
            layers.append(Layer(t2, 70, y2, 0.9, dur=0.3, dy=0, depth=0.3, blur_in=True, sync="llamarnos"))
            y3 = y2 + t2.height + 8
        num = tel.get("numero", "")
        fz = 120
        while font("titular", fz, brand).getlength(num) > colw and fz > 40:
            fz -= 2
        fn = font("titular", fz, brand)
        bb = fn.getbbox(num)
        ni = Image.new("RGBA", (bb[2] - bb[0] + 8, bb[3] - bb[1] + 8), (0, 0, 0, 0))
        ImageDraw.Draw(ni).text((4 - bb[0], 4 - bb[1]), num, font=fn, fill=brand["_acc"])
        layers.append(Layer(ni, 70, y3, 1.2, dur=0.3, dy=0, depth=0.3, blur_in=True,
                            sync=num.split()[0] if num else None))
        sc["_tel_rect"] = (530, y - 30, W - 530 - 30, 1330 - (y - 30))
        aviso = sc.get("aviso", brand.get("aviso_legal"))
        if aviso:
            a = text_block(aviso, "regular", 24, CW, mix(txt, c["fondo1"], 0.25), brand, 3)
            layers.append(Layer(a, X0, 1840 - a.height, 0.7, dy=0, depth=0))

    elif tipo == "cierre":
        ic = icon(sc.get("icono", "sonrisa"), 120, (255, 255, 255, 255), pal[1] + (255,))
        disc, dp = neu(190, 190, darken(brand["_acc"], 0.1), brand, content=ic)
        layers.append(Layer(disc, (W - 190) / 2 - dp, 340 - dp, 0.0, dy=60, depth=1.5))
        tl_, y = editorial_title(sc.get("titulo", "¿Tienes *dudas*?"), brand, 560, delay0=0.15)
        layers += tl_
        y += 34
        cta = sc.get("cta", brand.get("cta", "Pide tu cita"))
        f = font("bold", 48, brand)
        bw = int(f.getlength(cta)) + 130
        btn, bp = neu(bw, 120, brand["_acc"], brand, cta, f, color=c["tinta"])
        layers.append(Layer(btn, (W - bw) / 2 - bp, y - bp, 0.35, scale_in=True, dy=0, depth=0.6))
        y += 160
        contacto = sc.get("contacto") or brand.get("contacto")
        if contacto:
            ct = text_block(contacto, "bold", 38, CW - 80, txt, brand, 2)
            img, gm, pad = glass_card(ct.width + 80, ct.height + 40, 3, brand, radius=36)
            img.alpha_composite(ct, (pad + 40, pad + 20))
            layers.append(glass_layer(img, gm, pad, X0, y, 0.55, depth=0.8))
        aviso = sc.get("aviso", brand.get("aviso_legal"))
        if aviso:
            a = text_block(aviso, "regular", 28, CW, mix(txt, c["fondo1"], 0.25), brand, 4)
            layers.append(Layer(a, X0, 1740 - a.height, 0.7, dy=0, depth=0))
    else:
        raise ValueError(f"Tipo de escena desconocido: {tipo}")
    return layers


def caption_layers(chunks, brand, bubble=None, max_w=None, hl=None):
    """Pre-renderiza cada fragmento como píldora/bocadillo, con una variante por palabra
    para el efecto karaoke (la palabra que se está diciendo va en color)."""
    colors = brand["_c"]
    hl = hl or colors["acento"]
    out = []
    if bubble is None:
        bubble = brand.get("_avatar") is not None
    f = font("bold", 46 if bubble else 58, brand)
    if max_w is None:
        max_w = (W - CAP_X_AV - 70 - 100) if bubble else (W - 260)
    tail = 22 if bubble else 0
    for text, t0, t1 in chunks:
        lines = wrap(text, f, max_w)
        if len(lines) == 2:  # equilibrar: evitar una palabra suelta en la 2.ª línea
            mw = max_w
            while mw > 200:
                trial = wrap(text, f, mw - 20)
                if len(trial) > 2:
                    break
                lines, mw = trial, mw - 20
        asc, desc = f.getmetrics()
        lh = int((asc + desc) * 1.12)
        bw = int(max(f.getlength(l) + 6 * (len(l.split()) - 1) for l in lines)) + 64
        bh = lh * len(lines) + 40
        base = Image.new("RGBA", (bw + tail, bh), (0, 0, 0, 0))
        base.alpha_composite(rounded((bw, bh), 30, colors["tinta"] + (230,)), (tail, 0))
        if bubble:  # pico del bocadillo apuntando al presentador
            ImageDraw.Draw(base).polygon([(0, bh / 2), (tail + 2, bh / 2 - 18), (tail + 2, bh / 2 + 18)],
                                         fill=colors["tinta"] + (230,))
        words = [(li, w) for li, l in enumerate(lines) for w in l.split(" ")]
        variants = []
        for k in range(len(words)):
            pill = base.copy()
            d = ImageDraw.Draw(pill)
            wi = 0
            for li, l in enumerate(lines):
                lw = f.getlength(l)
                x = (tail + 32) if bubble else (bw - lw) / 2
                yc = 20 + li * lh + lh / 2
                for w in l.split(" "):
                    if wi == k:  # resalte de la palabra actual
                        ww = f.getlength(w)
                        d.rounded_rectangle([x - 6, yc - lh / 2 + 6, x + ww + 6, yc + lh / 2 - 4], 10, fill=hl)
                        d.text((x, yc), w, font=f, fill=colors["tinta"], anchor="lm")
                    else:
                        d.text((x, yc), w, font=f, fill=(255, 255, 255), anchor="lm")
                    x += f.getlength(w + " ") + 6  # algo más de aire entre palabras
                    wi += 1
            variants.append(pill)
        # tiempo de cada palabra, proporcional a su longitud
        lens = [len(w) + 2 for _, w in words]
        tot, acc_, starts = sum(lens), 0, []
        for L in lens:
            starts.append(t0 + (t1 - t0) * acc_ / tot)
            acc_ += L
        out.append((variants[0], t0, t1, variants, starts, [w for _, w in words]))
    return out


CAPTION_Y = 1470  # centro de los subtítulos: bajo el contenido y por encima de la UI inferior de Reels/TikTok
CAPTION_Y_AV = 1400  # con presentador: fila miniatura + bocadillo algo más arriba
CAP_X_AV = AV_X + AV + 18  # x del bocadillo junto a la miniatura


def split_chunks(text, max_words=5):
    """Divide la locución en fragmentos cortos respetando la puntuación."""
    words = text.replace("*", "").split()
    chunks, cur = [], []
    for w in words:
        cur.append(w)
        if len(cur) >= max_words or (w[-1] in ".,;:!?" and len(cur) >= 2):
            chunks.append(" ".join(cur))
            cur = []
    if cur:
        if chunks and len(cur) <= 1:
            chunks[-1] += " " + " ".join(cur)
        else:
            chunks.append(" ".join(cur))
    return chunks


def time_chunks(chunks, start, end, boundaries=None):
    """Asigna tiempos a cada fragmento: con marcas de palabra de la voz si
    existen; si no, proporcional al número de caracteres."""
    if boundaries:
        res, bi = [], 0
        for ch in chunks:
            n = len(ch.split())
            seg = boundaries[bi:bi + n]
            bi += n
            if not seg:
                break
            res.append([ch, start + seg[0][0], start + seg[-1][1]])
        for i in range(len(res) - 1):
            res[i][2] = res[i + 1][1]
        if res:
            res[-1][2] = end
            return [tuple(r) for r in res]
    total = sum(len(c) + 4 for c in chunks) or 1
    t, res = start, []
    for c in chunks:
        dur = (end - start) * (len(c) + 4) / total
        res.append((c, t, t + dur))
        t += dur
    return res


def srt_time(t):
    ms = int(round(t * 1000))
    h, ms = divmod(ms, 3600000)
    m, ms = divmod(ms, 60000)
    s, ms = divmod(ms, 1000)
    return f"{h:02}:{m:02}:{s:02},{ms:03}"

# ---------------------------------------------------------------- voz

PROXY = os.environ.get("HTTPS_PROXY") or os.environ.get("https_proxy") or None


def elevenlabs_tts(text, cfg, path, cache_dir):
    """Voz de ElevenLabs (voz clonada del doctor). Pide marcas de tiempo por carácter para
    sincronizar el karaoke y guarda audio + tiempos en caché (no se vuelve a gastar saldo
    si el texto no cambia). La clave la añade el proxy del entorno (cabecera xi-api-key);
    fuera de él, define ELEVENLABS_API_KEY."""
    import base64, hashlib
    body = {"text": text, "model_id": cfg.get("modelo", "eleven_multilingual_v2"),
            "voice_settings": cfg.get("ajustes", {"stability": 0.5, "similarity_boost": 0.8,
                                                  "style": 0.15, "use_speaker_boost": True})}
    key = hashlib.sha1(json.dumps([cfg["voice_id"], body, cfg.get("formato", "mp3_44100_128")],
                                  sort_keys=True).encode()).hexdigest()[:16]
    cache_dir.mkdir(parents=True, exist_ok=True)
    mp3, tj = cache_dir / f"el_{key}.mp3", cache_dir / f"el_{key}.json"
    if not (mp3.exists() and tj.exists()):
        bf = cache_dir / f"el_{key}_req.json"
        bf.write_text(json.dumps(body), encoding="utf-8")
        apikey = os.environ.get("ELEVENLABS_API_KEY", "proxy-injected")
        r = subprocess.run(["curl", "-sS", "-X", "POST",
                            f"https://api.elevenlabs.io/v1/text-to-speech/{cfg['voice_id']}/with-timestamps"
                            f"?output_format={cfg.get('formato', 'mp3_44100_128')}",
                            "-H", f"xi-api-key: {apikey}", "-H", "Content-Type: application/json",
                            "--data", f"@{bf}"], capture_output=True, text=True)
        bf.unlink(missing_ok=True)
        try:
            d = json.loads(r.stdout)
        except json.JSONDecodeError:
            sys.exit(f"ElevenLabs no respondió JSON: {r.stdout[:300]} {r.stderr[:300]}")
        if "audio_base64" not in d:
            sys.exit(f"ElevenLabs: {d}")
        mp3.write_bytes(base64.b64decode(d["audio_base64"]))
        tj.write_text(json.dumps(d.get("alignment") or {}), encoding="utf-8")
    al = json.loads(tj.read_text(encoding="utf-8"))
    # marcas por palabra a partir de las de cada carácter
    words, cur = [], None
    for ch, a, b in zip(al.get("characters", []), al.get("character_start_times_seconds", []),
                        al.get("character_end_times_seconds", [])):
        if ch.isspace():
            if cur:
                words.append(tuple(cur))
            cur = None
        elif cur is None:
            cur = [a, b]
        else:
            cur[1] = b
    if cur:
        words.append(tuple(cur))
    shutil.copy(mp3, path)
    return words


def piper_tts(text, model, path, speaker=None, length_scale=1.0):
    """Voz local y gratuita con Piper (pip install piper-tts). Sin internet."""
    cmd = [sys.executable, "-m", "piper", "-m", str(model), "-f", str(path),
           "--length-scale", str(length_scale)]
    if speaker is not None:
        cmd += ["-s", str(speaker)]
    subprocess.run(cmd, input=text.encode("utf-8"), check=True, capture_output=True)


async def _tts(text, voice, rate, path):
    import edge_tts
    words = []
    try:
        com = edge_tts.Communicate(text, voice, rate=rate, boundary="WordBoundary", proxy=PROXY)
    except TypeError:
        com = edge_tts.Communicate(text, voice, rate=rate, proxy=PROXY)
    with open(path, "wb") as fh:
        async for ch in com.stream():
            if ch["type"] == "audio":
                fh.write(ch["data"])
            elif ch["type"] == "WordBoundary":
                s = ch["offset"] / 1e7
                words.append((s, s + ch["duration"] / 1e7))
    return words


AUDIO_EXT = (".m4a", ".mp3", ".wav", ".aac", ".ogg", ".opus", ".mp4", ".mov", ".caf")


def find_audio(folder, name):
    """Busca el audio tal cual o con otra extensión (los móviles graban en m4a/opus/...)."""
    p = folder / name
    if p.exists():
        return p
    for ext in AUDIO_EXT:
        q = (folder / name).with_suffix(ext)
        if q.exists():
            return q
    return None


def audio_duration(path):
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                          "-of", "default=nw=1:nk=1", str(path)], capture_output=True, text=True)
    return float(out.stdout.strip())

# ---------------------------------------------------------------- principal

def make_avatar(foto, brand, AV=AV):
    """Miniatura circular del presentador: versión en reposo y halo 'hablando'."""
    colors = {k: hex2rgb(v) for k, v in brand["colores"].items()}
    acc, txt = colors["acento"], colors["texto"]
    pad = 40
    S = AV + pad * 2
    ph = Image.open(foto).convert("RGB")
    side = min(ph.size)
    ph = ph.crop(((ph.width - side) // 2, 0, (ph.width - side) // 2 + side, side)).resize((AV - 16, AV - 16), Image.LANCZOS)
    m = Image.new("L", (AV - 16, AV - 16), 0)
    ImageDraw.Draw(m).ellipse([0, 0, AV - 17, AV - 17], fill=255)
    base = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    ImageDraw.Draw(base).ellipse([pad, pad, pad + AV - 1, pad + AV - 1], fill=txt + (255,))
    base.paste(ph, (pad + 8, pad + 8), m)
    base, spad = shadow(base, blur=16, alpha=80, offset=(0, 8))
    glow = Image.new("RGBA", base.size, (0, 0, 0, 0))
    o = spad + pad - 12
    ImageDraw.Draw(glow).ellipse([o, o, o + AV + 23, o + AV + 23], outline=acc + (255,), width=8)
    glow = glow.filter(ImageFilter.GaussianBlur(3))
    pal = paleta(brand)
    # etiqueta neumórfica con el nombre
    p = brand["presentador"]
    f = font("bold", 32, brand)
    nombre = p.get("nombre", "")
    tw = int(f.getlength(nombre)) + 48
    tag, tp = neu(tw, 56, pal[3], brand, nombre, f)
    return dict(base=base, glow=glow, off=spad + pad, tag=tag, tag_pad=tp)


def load_brand(path):
    brand = json.loads(Path(path).read_text(encoding="utf-8"))
    logo = brand.get("logo")
    brand["_logo_img"] = None
    if logo:
        lp = (Path(path).parent / logo)
        if lp.exists():
            brand["_logo_img"] = Image.open(lp).convert("RGBA")
    brand["_c"] = {k: hex2rgb(v) for k, v in brand["colores"].items()}
    brand["_acc"] = hex2rgb((brand.get("acentos") or DEFAULT_ACENTOS)[0])
    brand["_avatar"] = None
    pres = brand.get("presentador") or {}
    if pres.get("foto") and (Path(path).parent / pres["foto"]).exists():
        brand["_avatar"] = make_avatar(Path(path).parent / pres["foto"], brand)
        stp = Path(path).parent / (pres.get("sticker") or "")
        brand["_sticker"] = Image.open(stp).convert("RGBA") if pres.get("sticker") and stp.exists() else None
        sp = Path(path).parent / (pres.get("silueta") or "")
        brand["_silueta"] = Image.open(sp).convert("RGBA") if pres.get("silueta") and sp.exists() else None
    return brand


VIS_BOTTOM = 1195  # límite inferior de los visuales (encima de la miniatura del doctor)
DEFAULT_ACENTOS = ["#FFC145", "#FF7A6B", "#3FD9B5", "#B9A5FF"]   # ámbar, coral, menta, lavanda
DEFAULT_FONDOS = [["#0A6FC2", "#063F7E"], ["#0796B8", "#045F80"], ["#2E68D6", "#1A3F8F"],
                  ["#0B86C9", "#07507F"], ["#1C5FB8", "#0B3570"]]
BRAND_FONDO = (5, 139, 192)
TR_DUR = 0.5
TRANSICIONES = ["empuje", "circulo", "barrido", "zoom"]


def transition(pf, nf, p, kind, acc):
    """Mezcla el último fotograma de la escena anterior (pf) con el nuevo (nf)."""
    e = ease_out(p) if kind != "empuje" else (1 - (1 - p) ** 3)
    if kind == "empuje":  # la escena nueva empuja a la anterior hacia la izquierda
        out = Image.new("RGBA", (W, H))
        dx = int(W * e)
        out.paste(pf.crop((dx, 0, W, H)), (0, 0))
        out.paste(nf.crop((0, 0, dx, H)), (W - dx, 0))
        if 0 < dx < W:
            ImageDraw.Draw(out).rectangle([W - dx - 10, 0, W - dx + 10, H], fill=acc + (255,))
        return out
    if kind == "circulo":  # círculo que se abre desde el centro con borde de color
        r = int(e * 1150)
        m = Image.new("L", (W, H), 0)
        ImageDraw.Draw(m).ellipse([W / 2 - r, H / 2 - r, W / 2 + r, H / 2 + r], fill=255)
        out = Image.composite(nf, pf, m)
        if r > 0:
            ImageDraw.Draw(out).ellipse([W / 2 - r, H / 2 - r, W / 2 + r, H / 2 + r], outline=acc + (255,), width=16)
        return out
    if kind == "barrido":  # barrido diagonal con franja de color
        off = int(-700 + e * (W + 1400))
        m = Image.new("L", (W, H), 0)
        ImageDraw.Draw(m).polygon([(0, 0), (off, 0), (off - 700, H), (0, H)], fill=255)
        out = Image.composite(nf, pf, m)
        band = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        ImageDraw.Draw(band).polygon([(off, 0), (off + 46, 0), (off - 654, H), (off - 700, H)], fill=acc + (255,))
        out.alpha_composite(band)
        return out
    if kind == "zoom":  # la anterior se acerca y se desvanece
        z = 1 + 0.18 * e
        zw, zh = int(W * z), int(H * z)
        big = pf.resize((zw, zh), Image.BILINEAR).crop(((zw - W) // 2, (zh - H) // 2, (zw - W) // 2 + W, (zh - H) // 2 + H))
        return Image.blend(big, nf, e)
    return Image.blend(pf, nf, e)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("guion")
    ap.add_argument("-o", "--out", default="salida")
    ap.add_argument("--marca", default=str(SKILL_DIR / "assets" / "marca.json"))
    ap.add_argument("--voz", action="store_true", help="Generar locución con edge-tts")
    ap.add_argument("--voz-id", default=None, help="Voz edge-tts (p.ej. es-ES-ElviraNeural)")
    ap.add_argument("--velocidad", default="+5%", help="Velocidad de la voz (edge-tts)")
    ap.add_argument("--elevenlabs", action="store_true",
                    help="Voz de ElevenLabs configurada en marca.json (voz clonada del doctor)")
    ap.add_argument("--piper", default=None, help="Modelo Piper .onnx (voz local gratuita, sin internet)")
    ap.add_argument("--piper-speaker", default=None, help="Locutor del modelo Piper (p.ej. 0 = hombre en sharvard)")
    ap.add_argument("--piper-velocidad", type=float, default=1.0, help="Piper: >1 más lento, <1 más rápido")
    ap.add_argument("--musica", default=None, help="MP3 de música de fondo (con licencia)")
    ap.add_argument("--preview", action="store_true", help="Solo PNG por escena, sin vídeo")
    ap.add_argument("--sin-intro", action="store_true", help="No añadir la intro con el logo")
    args = ap.parse_args()

    if not shutil.which("ffmpeg") and not args.preview:
        sys.exit("ffmpeg no está instalado o no está en el PATH.")

    guion = json.loads(Path(args.guion).read_text(encoding="utf-8"))
    brand = load_brand(args.marca)
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    slug = slugify(guion.get("titulo", Path(args.guion).stem))
    escenas = guion["escenas"]
    tmp = Path(tempfile.mkdtemp(prefix="novalis_"))
    voice = args.voz_id or brand.get("voz", "es-ES-ElviraNeural")
    musica = args.musica or brand.get("musica")

    # 1) duraciones (+ audio de voz)
    PAD_IN, PAD_OUT = (guion.get("pausas") or brand.get("pausas") or [0.35, 0.45])
    timeline, t = [], 0.0
    intro = brand.get("intro") or {}
    intro_img = None
    if intro.get("imagen") and not args.sin_intro:
        ip = Path(args.marca).parent / intro["imagen"]
        if ip.exists():
            intro_img = Image.open(ip).convert("RGB")
            idur = float(intro.get("duracion", 2.0))
            timeline.append(dict(sc={"tipo": "intro"}, start=0.0, dur=idur, audio=None, chunks=[], intro=True))
            t = idur
    use_voice = args.voz and not args.preview
    if use_voice:
        try:
            import edge_tts  # noqa: F401
        except ImportError:
            sys.exit("Falta edge-tts:  pip install edge-tts")
    voces = []
    for i, sc in enumerate(escenas):
        loc = sc.get("locucion", "").strip()
        bounds, apath = None, None
        rec = find_audio(Path(args.guion).parent, sc.get("audio")) if sc.get("audio") else None
        if sc.get("audio") and not rec and not args.preview:
            print(f"  Aviso: no encuentro el audio '{sc['audio']}' (escena {i + 1}); se usa duración estimada.")
        if rec:  # voz grabada por el presentador
            apath = rec
            speech = audio_duration(apath)
        elif args.elevenlabs and loc and not args.preview:
            cfg = json.loads(json.dumps(brand.get("elevenlabs") or {}))
            cfg.setdefault("ajustes", {})
            cfg["ajustes"].update(guion.get("voz_ajustes", {}))  # ajustes del vídeo (p. ej. "speed")
            if sc.get("velocidad_voz"):  # ritmo de una escena concreta (0.7–1.2)
                cfg["ajustes"]["speed"] = sc["velocidad_voz"]
            if not cfg.get("voice_id"):
                sys.exit("Falta 'elevenlabs.voice_id' en marca.json")
            apath = tmp / f"voz_{i:02}.mp3"
            bounds = elevenlabs_tts(loc.replace("*", ""), cfg, apath, Path(args.guion).parent / "voz-cache")
            speech = audio_duration(apath)
        elif args.piper and loc and not args.preview:
            apath = tmp / f"voz_{i:02}.wav"
            piper_tts(loc.replace("*", ""), args.piper, apath, args.piper_speaker, args.piper_velocidad)
            speech = audio_duration(apath)
        elif use_voice and loc:
            apath = tmp / f"voz_{i:02}.mp3"
            bounds = asyncio.run(_tts(loc.replace("*", ""), voice, args.velocidad, apath))
            speech = audio_duration(apath)
        else:
            speech = max(1.5, len(loc.split()) / 2.7)  # ~160 palabras/min
        voces.append([apath, bounds, speech, bool(rec)])

    # ritmo: acelera la voz sin cambiar el tono (atempo), fijo o para llegar a una duración
    tempo = float(guion.get("tempo_voz", brand.get("tempo_voz", 1.0)))
    if guion.get("duracion_objetivo") and any(v[0] for v in voces):
        habla = sum(v[2] for v in voces)
        pausas = len(escenas) * (PAD_IN + PAD_OUT)
        tempo = habla / max(1.0, float(guion["duracion_objetivo"]) - pausas)
        tempo = max(0.85, min(1.35, tempo))
    if abs(tempo - 1.0) > 0.01:
        print(f"Ritmo de voz x{tempo:.2f} (sin cambiar el tono)")
        for k, v in enumerate(voces):
            if v[0] and not args.preview:
                src = v[0]
                dst = tmp / f"voz_{k:02}_t.wav"
                subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(src), "-af", f"atempo={tempo:.4f}",
                                "-ar", "44100", str(dst)], check=True)
                v[0] = dst
                v[2] = audio_duration(dst)
                if v[1]:
                    v[1] = [(a / tempo, b / tempo) for a, b in v[1]]

    for i, sc in enumerate(escenas):
        loc = sc.get("locucion", "").strip()
        apath, bounds, speech, _rec = voces[i]
        dur = sc.get("duracion") or (PAD_IN + speech + PAD_OUT)
        dur = max(dur, 2.5)
        sc["_dur"] = dur
        chunks = time_chunks(split_chunks(loc), t + PAD_IN, t + PAD_IN + speech, bounds) if loc else []
        timeline.append(dict(sc=sc, start=t, dur=dur, audio=apath, chunks=chunks))
        t += dur
    total = t
    print(f"Duración total: {total:.1f} s en {len(escenas)} escenas" + (" + intro" if intro_img else ""))
    if total > 90:
        print("AVISO: más de 90 s. Para Reels/TikTok se recomienda 30–60 s.")

    # 2) escenas -> capas
    base_bg = make_background(brand)
    deco_far, deco_near = make_deco(brand)
    lg0 = header_logo(brand).copy()
    lg0.thumbnail((260, 72))
    logo_pill, logo_pad = neu(lg0.width + 56, lg0.height + 34, bg_color_at(brand, 200), brand, content=lg0)
    scenes_tl = [tl for tl in timeline if not tl.get("intro")]
    global BRAND_FONDO
    BRAND_FONDO = brand["_c"]["fondo1"]  # azul liso de la apertura
    acentos = [hex2rgb(h) for h in brand.get("acentos", DEFAULT_ACENTOS)]
    fondos = [(hex2rgb(a), hex2rgb(b)) for a, b in brand.get("fondos", DEFAULT_FONDOS)]
    base_acc = brand["_c"]["acento"]
    for i, tl in enumerate(scenes_tl):
        # cada escena: su propio azul de fondo y su color de acento
        acc_i = hex2rgb(tl["sc"]["acento"]) if tl["sc"].get("acento") else acentos[i % len(acentos)]
        brand["_acc"] = acc_i
        tl["acc"] = acc_i
        if i > 0:
            brand["_c"]["fondo1"], brand["_c"]["fondo2"] = fondos[(i - 1) % len(fondos)]
            if tl["sc"].get("fondo"):  # fondo propio de la escena
                brand["_c"]["fondo1"], brand["_c"]["fondo2"] = [hex2rgb(h_) for h_ in tl["sc"]["fondo"]]
        tl["bg"] = make_background(brand)
        brand["_c"]["acento"] = acc_i
        tl["hdr"] = header(brand, i, len(scenes_tl))
        brand["_c"]["acento"] = base_acc
        tl["layers"] = build_scene(tl["sc"], brand, i, len(scenes_tl))
        if tl["sc"].get("_tel_rect"):
            from visuales import Telefono
            tl["vis"] = Telefono(tl["sc"]["telefono"], tl["sc"]["_tel_rect"], brand,
                                 dict(font=font, wrap=wrap, ink=brand["_c"]["tinta"], logo=brand.get("_logo_img"),
                                      fondo=BRAND_FONDO))
        if tl["sc"].get("visual"):
            from visuales import Visual
            vspec = tl["sc"]["visual"]
            rect = tl["sc"].get("_vis_rect")
            if rect is None:
                top = tl["sc"].get("_bottom", 700) + 30
                rect = (90, top, W - 180, max(200, VIS_BOTTOM - top))
            tl["vis"] = Visual(vspec, rect, Path(args.guion).parent, brand,
                               dict(hex2rgb=hex2rgb, sticker=sticker, font=font, neu=neu, star=star,
                                    ink=brand["_c"]["tinta"]))
        big = i == 0 and brand.get("_avatar") is not None and tl["sc"].get("tipo") == "portada"
        tl["big"] = big
        tl["caps"] = caption_layers([(c, a - tl["start"], b - tl["start"]) for c, a, b in tl["chunks"]], brand,
                                    bubble=True if big else None, max_w=(W - DOC_CAP_X - 50 - 100) if big else None,
                                    hl=acc_i)
    brand["_c"]["fondo1"] = BRAND_FONDO

    # pegatinas de producto en la apertura: aparecen cuando se nombran
    def norm(w):
        return unicodedata.normalize("NFKD", w.lower()).encode("ascii", "ignore").decode().strip(".,;:!?¿¡")
    for tl in scenes_tl:
        tl["stickers"] = []
        for spec in tl["sc"].get("stickers", []):
            ip = Path(args.guion).parent / spec["imagen"]
            if not ip.exists():
                print(f"  Aviso: no encuentro la imagen de pegatina {ip}")
                continue
            im = Image.open(ip).convert("RGBA")
            h_ = spec.get("alto", 340)
            im = im.resize((max(1, int(im.width * h_ / im.height)), h_), Image.LANCZOS)
            t_ = spec.get("t", 1.5)
            if spec.get("palabra"):
                target = norm(spec["palabra"])
                for cap in tl["caps"]:
                    if len(cap) > 5:
                        hit = next((st for st, w in zip(cap[4], cap[5]) if norm(w).startswith(target)), None)
                        if hit is not None:
                            t_ = hit
                            break
            tl["stickers"].append(dict(img=sticker(im, stroke=14, angle=spec.get("giro", 0)),
                                       cx=spec.get("cx", 200), cy=spec.get("cy", 560), t=t_))
        # capas sincronizadas con la voz: aparecen cuando se dice su palabra
        for L in tl["layers"]:
            if getattr(L, "sync", None):
                target = norm(L.sync)
                for cap in tl["caps"]:
                    if len(cap) > 5:
                        hit = next((st for st, w in zip(cap[4], cap[5]) if norm(w).startswith(target)), None)
                        if hit is not None:
                            L.delay = max(0.05, hit - 0.08)
                            break

    # chispas de color que flotan (dinamismo sutil, no en la apertura)
    import random as _r
    rr = _r.Random(3)
    sparks = []
    for j in range(14):
        sz = rr.randint(14, 30)
        col = acentos[j % len(acentos)] if j % 3 else (255, 255, 255)
        im = Image.new("RGBA", (sz * 4, sz * 4), (0, 0, 0, 0))
        star(ImageDraw.Draw(im), sz * 2, sz * 2, sz * 2 - 2, col + (255,))
        im = im.resize((sz, sz), Image.LANCZOS)
        sparks.append(dict(img=im, x=rr.uniform(40, W - 60), y=rr.uniform(300, H - 200),
                           vy=rr.uniform(12, 30), ph=rr.uniform(0, 6.28), sp=rr.uniform(1.5, 3.5)))

    if intro_img is not None:
        lw = 1000
        logo = intro_img.resize((lw, int(intro_img.height * lw / intro_img.width)), Image.LANCZOS)
        intro_base = Image.new("RGB", (W, H), (0, 0, 0))
        intro_base.paste(logo, ((W - lw) // 2, (H - logo.height) // 2 - 60))
        intro_black = Image.new("RGB", (W, H), (0, 0, 0))

    def intro_frame(lt):
        """Logo neón que 'se enciende' con un parpadeo y queda brillando."""
        flicker = [(0.00, 0.0), (0.18, 0.0), (0.24, 0.55), (0.30, 0.05), (0.40, 0.8),
                   (0.46, 0.25), (0.60, 1.0)]
        k = 1.0
        for (t0, v0), (t1, v1) in zip(flicker, flicker[1:]):
            if t0 <= lt < t1:
                k = v0 + (v1 - v0) * (lt - t0) / (t1 - t0)
                break
        if lt >= 0.60:
            k = 0.92 + 0.08 * math.sin((lt - 0.6) * 9)
        return Image.blend(intro_black, intro_base, max(0.0, min(1.0, k))).convert("RGBA")

    doc = None
    if brand.get("_avatar") is not None:
        doc = {}
        pal_ = paleta(brand)
        sil = brand.get("_silueta")
        if brand.get("_sticker") is not None:  # freeze sticker: recorte con borde blanco y giro
            st = brand["_sticker"]
            sc_ = (SIL_H - 120) / st.height
            st = st.resize((int(st.width * sc_), SIL_H - 120), Image.LANCZOS)
            doc["sil"] = sticker(st, stroke=20, angle=-3)
            doc["sticker"] = True
        elif sil is not None:
            sc_ = SIL_H / sil.height
            sil = sil.resize((int(sil.width * sc_), SIL_H), Image.LANCZOS)
            fw = 340  # borde derecho de la foto: se funde con el fondo (curva suave)
            fade = Image.linear_gradient("L").rotate(90, expand=True).resize((fw, SIL_H))
            fade = fade.point(lambda v: int(255 * (1 - (v / 255) ** 2.2)))  # opaco a la izquierda
            m_ = Image.new("L", sil.size, 255)
            m_.paste(fade, (sil.width - fw, 0))
            sil.putalpha(ImageChops.multiply(sil.getchannel("A"), m_))
            doc["sil"] = sil
        # disco degradado + aro fino detrás del doctor
        R = DISC_R
        dsz = R * 2 + 200
        disc = Image.new("RGBA", (dsz, dsz), (0, 0, 0, 0))
        gm_ = Image.radial_gradient("L").resize((R * 2, R * 2))
        body = Image.new("RGBA", (R * 2, R * 2), pal_[2] + (255,))  # disco liso, sin degradado
        dm = Image.new("L", (R * 2, R * 2), 0)
        ImageDraw.Draw(dm).ellipse([0, 0, R * 2 - 1, R * 2 - 1], fill=235)
        disc.paste(body, (100, 100), dm)
        ImageDraw.Draw(disc).ellipse([30, 30, dsz - 31, dsz - 31], outline=(255, 255, 255, 120), width=4)
        doc["disc"] = disc
        # viñeta y grano de película (solo en la apertura)
        vg = Image.new("L", (W // 4, H // 4), 0)
        for yy in range(vg.height):
            for xx in range(vg.width):
                dx, dy_ = (xx / vg.width - 0.5) * 1.6, (yy / vg.height - 0.5) * 1.2
                vg.putpixel((xx, yy), int(max(0, min(1, (dx * dx + dy_ * dy_) ** 0.5 - 0.35)) * 190))
        vig = Image.new("RGBA", (W, H), (2, 20, 34, 0))
        vig.putalpha(vg.resize((W, H), Image.BICUBIC).filter(ImageFilter.GaussianBlur(20)))
        doc["vig"] = vig
        import random
        rnd = random.Random(7)
        grains = []
        for _ in range(6):
            n = Image.frombytes("L", (W // 2, H // 2), bytes(rnd.getrandbits(8) for _ in range((W // 2) * (H // 2))))
            gimg = Image.new("RGBA", (W, H), (255, 255, 255, 0))
            gimg.putalpha(n.resize((W, H), Image.NEAREST).point(lambda v: 22 if v > 200 else 0))
            grains.append(gimg)
        doc["grains"] = grains
        # rótulo con el nombre (lower third documental) en cristal oscuro
        pres = brand.get("presentador", {})
        f1, f2 = font("redonda", 40, brand), font("redonda_media", 28, brand)
        nombre, cargo = pres.get("nombre", ""), pres.get("cargo", "")
        lw_ = int(max(f1.getlength(nombre), f2.getlength(cargo))) + 90
        img, gm, gpad = glass_card(lw_, 128, 4, brand, radius=30)
        dd = ImageDraw.Draw(img)
        dd.rounded_rectangle([gpad + 26, gpad + 26, gpad + 34, gpad + 102], 4, fill=brand["_c"]["acento"])
        dd.text((gpad + 56, gpad + 22), nombre, font=f1, fill=(255, 255, 255))
        dd.text((gpad + 56, gpad + 74), cargo, font=f2, fill=paleta(brand)[1])
        doc["lt"], doc["lt_gm"], doc["lt_pad"] = img, gm, gpad

    def draw_doc_back(fr, tl, lt, gt):
        """Apertura: disco de color y silueta del doctor (detrás de los títulos)."""
        k = ease_out((lt - (tl["dur"] - 0.8)) / 0.8)
        ent = ease_out((gt - 0.1) / 1.0)
        if ent <= 0 or k >= 1:
            return
        alpha = ent * (1 - k)
        # disco: crece desde el centro (plano lejano)
        de = ease_out((gt - 0.05) / 0.9)
        dimg = doc["disc"]
        dsc = 0.6 + 0.4 * de
        dimg = dimg.resize((int(dimg.width * dsc), int(dimg.height * dsc)), Image.BILINEAR)
        dimg.putalpha(dimg.getchannel("A").point(lambda v: int(v * alpha)))
        dy_ = int(10 * math.sin(gt * 0.9)) + int(240 * k)
        fr.alpha_composite(dimg, (DISC_C[0] - dimg.width // 2, DISC_C[1] - dimg.height // 2 + dy_))
        if doc.get("sticker"):
            # freeze sticker: aparece de golpe, grande, y se asienta con rebote
            sil = doc["sil"]
            pr = (gt - 0.12) / 0.5
            if pr > 0:
                sc_ = 1.22 - 0.22 * ease_out_back(pr, 2.2) + 0.03 * min(1.0, lt / max(1.0, tl["dur"]))
                simg = sil.resize((int(sil.width * sc_), int(sil.height * sc_)), Image.BILINEAR)
                a_ = min(1.0, pr * 6) * (1 - k)
                if a_ < 1:
                    simg.putalpha(simg.getchannel("A").point(lambda v: int(v * a_)))
                sx = SIL_X - 40 - (simg.width - sil.width) // 2
                sy = H - simg.height + 110 + int(420 * k)
                fr.paste(simg, (sx, sy), simg)
            for st in tl.get("stickers", []):  # pegatinas de producto, al nombrarlos
                pr2 = (lt - st["t"]) / 0.45
                if pr2 <= 0:
                    continue
                sc2 = max(0.05, ease_out_back(pr2, 2.4))
                wob = 4 * math.sin(lt * 2.2 + st["t"])  # balanceo suave
                im = st["img"].rotate(wob, resample=Image.BICUBIC, expand=True)
                im = im.resize((max(1, int(im.width * sc2)), max(1, int(im.height * sc2))), Image.BILINEAR)
                if k > 0:
                    im.putalpha(im.getchannel("A").point(lambda v: int(v * (1 - k))))
                fr.alpha_composite(im, (int(st["cx"] - im.width / 2), int(st["cy"] - im.height / 2 + 300 * k))) \
                    if st["cy"] - im.height / 2 >= 0 else fr.paste(im, (int(st["cx"] - im.width / 2), int(st["cy"] - im.height / 2)), im)
        elif "sil" in doc:
            # silueta: sube desde abajo (plano cercano) con zoom lento tipo Ken Burns
            sil = doc["sil"]
            z = 1.0 + 0.05 * min(1.0, lt / max(1.0, tl["dur"]))
            simg = sil.resize((int(sil.width * z), int(sil.height * z)), Image.BILINEAR)
            if alpha < 1:
                simg.putalpha(simg.getchannel("A").point(lambda v: int(v * alpha)))
            sx = SIL_X - (simg.width - sil.width) // 2
            sy = H + 40 - simg.height + int(260 * (1 - ent)) + int(420 * k)
            fr.alpha_composite(simg, (sx, sy)) if sy >= 0 else fr.paste(simg, (sx, sy), simg)

    def frost(fr, x, y, gm):
        """Glassmorphism: desenfoca lo que hay detrás de la tarjeta."""
        x0, y0 = max(0, x), max(0, y)
        x1, y1 = min(W, x + gm.width), min(H, y + gm.height)
        if x1 - x0 < 8 or y1 - y0 < 8:
            return
        reg = fr.crop((x0, y0, x1, y1))
        small = reg.resize((max(1, reg.width // 5), max(1, reg.height // 5)), Image.BILINEAR)
        blur = small.filter(ImageFilter.GaussianBlur(4)).resize(reg.size, Image.BILINEAR)
        fr.paste(blur, (x0, y0), gm.crop((x0 - x, y0 - y, x1 - x, y1 - y)))

    def spin_img(front, back, th):
        cs = math.cos(th)
        src = front if cs >= 0 else back
        nw = max(1, int(front.width * abs(cs)))
        out = Image.new("RGBA", front.size, (0, 0, 0, 0))
        out.alpha_composite(src.resize((nw, src.height), Image.BILINEAR), ((front.width - nw) // 2, 0))
        return out

    def render_frame(tl, lt, with_caps=True):
        if tl.get("intro"):
            return intro_frame(lt)
        gt = tl["start"] + lt  # tiempo global: el decorado se mueve de forma continua
        if tl.get("big"):  # apertura: azul liso, sin degradados ni manchas
            fr = Image.new("RGBA", (W, H), brand["_c"]["fondo1"] + (255,))
        else:
            fr = tl.get("bg", base_bg).copy()
            fr.alpha_composite(deco_far.crop((0, min(699, int(gt * 3)), W, min(699, int(gt * 3)) + H)))
            for sp in sparks:  # chispas que suben y titilan
                a_ = 0.35 + 0.65 * (0.5 + 0.5 * math.sin(gt * sp["sp"] + sp["ph"]))
                yy = (sp["y"] - gt * sp["vy"]) % (H - 300) + 250
                im = sp["img"]
                if a_ < 1:
                    im = im.copy()
                    im.putalpha(im.getchannel("A").point(lambda v: int(v * a_ * 0.8)))
                fr.alpha_composite(im, (int(sp["x"]), int(yy)))
        fr.alpha_composite(tl["hdr"], (0, 150))
        # logo neumórfico que avanza por la barra de progreso (izquierda -> derecha)
        frac = max(0.0, min(1.0, gt / total))
        lw = logo_pill.width - 2 * logo_pad
        cx = 90 + lw / 2 + frac * (W - 180 - lw)
        fr.alpha_composite(logo_pill, (int(cx - logo_pill.width / 2), 178 - logo_pad))
        if tl.get("big") and doc is not None:
            draw_doc_back(fr, tl, lt, gt)
        for L in tl["layers"]:
            im, x, y, gm = L.frame_img(lt)
            if im is None:
                continue
            if gm is not None:
                frost(fr, x, y, gm)
            if x >= 0 and y >= 0:
                fr.alpha_composite(im, (x, y))
            else:
                fr.paste(im, (x, y), im)
        if tl.get("vis") is not None:
            tl["vis"].draw(fr, lt, tl["dur"])
        av = brand.get("_avatar")
        cierre = tl["sc"].get("tipo") == "cierre"
        if av:
            cy = (1395 if tl["sc"].get("telefono") else 1290) if cierre else CAPTION_Y_AV
        else:
            cy = 1330 if cierre else CAPTION_Y  # en el cierre, por encima del aviso legal
        speaking = None
        if with_caps:
            for cap in tl["caps"]:
                pill, a, b = cap[0], cap[1], cap[2]
                if a <= lt < b:
                    if len(cap) > 3:  # karaoke
                        wi = max(i for i, st in enumerate(cap[4]) if st <= lt) if cap[4][0] <= lt else 0
                        pill = cap[3][wi]
                    speaking = (pill, a)
        if av:
            fy = int(7 * math.sin(gt * 1.7))  # flotación suave
            k = 1.0  # 0 = apertura documental, 1 = miniatura fija
            if tl.get("big"):
                k = ease_out((lt - (tl["dur"] - 0.8)) / 0.8)
            if k < 1:
                ent = ease_out((gt - 0.1) / 1.0)  # entrada con parallax
                if ent > 0:
                    # rótulo con el nombre: entra deslizándose desde la izquierda
                    le = ease_out((lt - 1.0) / 0.6) * (1 - k)
                    if le > 0:
                        img = doc["lt"]
                        if le < 1:
                            img = img.copy()
                            img.putalpha(img.getchannel("A").point(lambda v: int(v * le)))
                        lx = 50 - doc["lt_pad"] - int(140 * (1 - le))
                        ly = 1520 - doc["lt_pad"]
                        frost(fr, lx, ly, doc["lt_gm"].point(lambda v: int(v * le)))
                        fr.alpha_composite(img, (lx, ly))
                if k > 0:  # la miniatura circular aparece en su sitio
                    base = av["base"].copy()
                    base.putalpha(base.getchannel("A").point(lambda v: int(v * k)))
                    fr.alpha_composite(base, (AV_X - av["off"], cy - AV // 2 - av["off"] + fy))
                    tag, tp = av["tag"].copy(), av["tag_pad"]
                    tag.putalpha(tag.getchannel("A").point(lambda v: int(v * k)))
                    fr.alpha_composite(tag, (AV_X + AV // 2 - tag.width // 2, cy + AV // 2 - 24 - tp + fy // 2))
            else:
                ax, ay = AV_X - av["off"], cy - AV // 2 - av["off"] + fy
                if speaking:  # halo que late mientras habla
                    kk = 0.55 + 0.45 * math.sin(lt * 7.5)
                    g = av["glow"].copy()
                    g.putalpha(g.getchannel("A").point(lambda v: int(v * kk)))
                    fr.alpha_composite(g, (ax, ay))
                fr.alpha_composite(av["base"], (ax, ay))
                tag, tp = av["tag"], av["tag_pad"]
                fr.alpha_composite(tag, (AV_X + AV // 2 - tag.width // 2, cy + AV // 2 - 24 - tp + fy // 2))
        if speaking:
            pill, a = speaking
            k = ease_out((lt - a) / 0.12)
            p = pill if k >= 1 else pill.copy()
            if k < 1:
                p.putalpha(p.getchannel("A").point(lambda v: int(v * k)))
            if tl.get("big"):  # apertura: bocadillo a la derecha del doctor
                fr.alpha_composite(p, (DOC_CAP_X, DOC_CAP_Y - pill.height // 2 + int(12 * (1 - k))))
            else:
                x = CAP_X_AV if av else (W - pill.width) // 2
                fr.alpha_composite(p, (x, cy - pill.height // 2 + int(12 * (1 - k))))
        if tl.get("big") and doc is not None and doc.get("sticker") and 0.1 < gt < 0.6:
            # "freeze": destello blanco + pequeña sacudida al aparecer la pegatina
            fl = 1 - ease_out((gt - 0.1) / 0.35)
            if fl > 0:
                fr.alpha_composite(Image.new("RGBA", (W, H), (255, 255, 255, int(200 * fl))))
            amp = int(12 * (1 - (gt - 0.1) / 0.5))
            if amp > 0:
                dx, dy = int(amp * math.sin(gt * 90)), int(amp * math.cos(gt * 70))
                sh_ = Image.new("RGBA", (W, H), BRAND_FONDO + (255,))
                sh_.paste(fr, (dx, dy))
                fr = sh_
        return fr

    if args.preview:
        for i, tl in enumerate(scenes_tl):
            lt = min(3.0, tl["dur"] - 1.0) if tl.get("big") else tl["dur"] - 0.3
            if tl["caps"]:  # mostrar el último subtítulo sobre la escena completa
                tl["caps"] = [(tl["caps"][-1][0], 0, 1e9)]
            fr = render_frame(tl, lt)
            fr.convert("RGB").save(out / f"{slug}_escena{i + 1:02}.png")
        print(f"Previsualizaciones en {out}/")
        return

    # portada
    render_frame(scenes_tl[0], 3.0, with_caps=False).convert("RGB").save(out / f"{slug}_portada.png")

    # 2b) efectos de sonido sincronizados con lo que pasa en pantalla
    sfx_path = None
    if (guion.get("efectos_sonido", brand.get("efectos_sonido", True))) and not args.preview:
        from sfx import build_track
        ev = []
        for i, tl in enumerate(scenes_tl):
            st = tl["start"]
            tipo = tl["sc"].get("tipo")
            if i == 0 and tl.get("big") and doc is not None and doc.get("sticker"):
                ev.append((0.08, "flash", 1.0))
            if i > 0:
                ev += [(st - 0.05, "whoosh", 1.0), (st + 0.32, "ding", 0.8)]
            for stk in tl.get("stickers", []):
                ev.append((st + stk["t"], "pop", 0.9))
            if tipo in ("lista",) or tl["sc"].get("etiqueta", "").upper().startswith("RECUERDA") \
                    or tl["sc"].get("titulo", "").replace("*", "").lower().startswith("pero recuerda"):
                ev.append((st + 0.45, "bell2", 0.9))
            v = tl.get("vis")
            if v is not None:
                vt = getattr(v, "tipo", "telefono")
                t0 = st + getattr(v, "t0", 0.5)
                if vt in ("imagen", "sticker", "emoji", "presion", "premio"):
                    ev.append((t0, "pop", 0.9))
                if vt == "presion":
                    ev.append((t0 + 0.6, "buzz", 0.45))
                if vt == "premio":
                    ev.append((t0 + 0.7, "chime", 1.0))
                if vt == "temporizador":
                    run = max(0.1, tl["dur"] - getattr(v, "t0", 0.5) - 1.6)
                    ev.append((t0 + 0.3 + run, "blip", 0.9))
                if vt == "telefono":
                    ev += [(t0 + 1.2, "blip", 0.8), (t0 + 2.0, "phone", 1.0), (st + 0.45, "bell2", 0.9)]
        sfx_path = build_track(ev, total, tmp / "sfx.wav")

    # 3) audio final
    audio_path = None
    have_voice = any(tl["audio"] for tl in timeline)
    if have_voice or musica:
        inputs, filters, labels = [], [], []
        n = 0
        for tl in timeline:
            if tl["audio"]:
                inputs += ["-i", str(tl["audio"])]
                ms = int((tl["start"] + PAD_IN) * 1000)
                proc = brand.get("voz_procesado")  # p. ej. graves + compresión (tono robusto)
                pre = f"{proc}," if proc else ""
                filters.append(f"[{n}:a]{pre}adelay={ms}|{ms},aresample=44100[v{n}]")
                labels.append(f"[v{n}]")
                n += 1
        if sfx_path:
            inputs += ["-i", str(sfx_path)]
            filters.append(f"[{n}:a]volume={brand.get('volumen_efectos', 0.7)},aresample=44100[fx]")
            labels.append("[fx]")
            n += 1
        if musica:
            mp = Path(musica)
            if not mp.is_absolute() and not mp.exists():
                mp = SKILL_DIR / "assets" / musica
            inputs += ["-stream_loop", "-1", "-i", str(mp)]
            vol = 0.10 if have_voice else 0.35
            filters.append(f"[{n}:a]volume={vol},atrim=0:{total:.2f},afade=t=out:st={max(0, total - 1.5):.2f}:d=1.5,aresample=44100[m]")
            labels.append("[m]")
        norm_ = ",loudnorm=I=-14:TP=-1.5:LRA=11,aresample=48000" if brand.get("voz_procesado") else ""
        filters.append(f"{''.join(labels)}amix=inputs={len(labels)}:normalize=0{norm_},apad,atrim=0:{total:.2f}[a]")
        audio_path = tmp / "audio.m4a"
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", *inputs, "-filter_complex", ";".join(filters),
                        "-map", "[a]", "-c:a", "aac", "-b:a", "192k", str(audio_path)], check=True)

    # 4) vídeo
    mp4 = out / f"{slug}.mp4"
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
           "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-"]
    if audio_path:
        cmd += ["-i", str(audio_path), "-c:a", "copy", "-shortest"]
    cmd += ["-c:v", "libx264", "-preset", "medium", "-crf", "20", "-pix_fmt", "yuv420p",
            "-movflags", "+faststart", str(mp4)]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    nframes = int(math.ceil(total * FPS))
    for fi in range(nframes):
        gt = fi / FPS
        idx = next(i for i, tl in enumerate(timeline) if gt < tl["start"] + tl["dur"] or i == len(timeline) - 1)
        tl = timeline[idx]
        lt = gt - tl["start"]
        fr = render_frame(tl, lt)
        if idx > 0 and lt < TR_DUR:  # transición con la escena anterior
            prev = timeline[idx - 1]
            pf = render_frame(prev, prev["dur"] - 0.01, with_caps=False)
            kind = TRANSICIONES[(idx - 1) % len(TRANSICIONES)] if not prev.get("big") else "fundido"
            fr = transition(pf, fr, lt / TR_DUR, kind, tl.get("acc", (255, 200, 80)))
        proc.stdin.write(fr.convert("RGB").tobytes())
        if fi % (FPS * 5) == 0:
            print(f"  {gt:5.1f}/{total:.1f} s", flush=True)
    proc.stdin.close()
    if proc.wait() != 0:
        sys.exit("ffmpeg falló al codificar el vídeo.")

    # 5) subtítulos SRT
    lines, k = [], 1
    for tl in timeline:
        for c, a, b in tl["chunks"]:
            lines.append(f"{k}\n{srt_time(a)} --> {srt_time(b)}\n{c}\n")
            k += 1
    (out / f"{slug}.srt").write_text("\n".join(lines), encoding="utf-8")
    shutil.rmtree(tmp, ignore_errors=True)
    print(f"Listo: {mp4}")


if __name__ == "__main__":
    main()
