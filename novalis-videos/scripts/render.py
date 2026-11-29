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

from PIL import Image, ImageDraw, ImageFilter, ImageFont

W, H = 1080, 1920
AV = 370          # diámetro de la miniatura del presentador
AV_X = 50         # margen izquierdo de la miniatura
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

# ---------------------------------------------------------------- escenas

class Layer:
    def __init__(self, img, x, y, delay=0.0, dur=0.55, dy=50, scale_in=False):
        self.img, self.x, self.y = img, int(x), int(y)
        self.delay, self.dur, self.dy, self.scale_in = delay, dur, dy, scale_in
        self._alpha_cache = {}

    def frame_img(self, t):
        p = ease_out((t - self.delay) / self.dur)
        if p <= 0:
            return None, 0, 0
        q = round(p * 20) / 20
        if q not in self._alpha_cache:
            im = self.img
            if self.scale_in and q < 1:
                s = 0.85 + 0.15 * q
                im = im.resize((max(1, int(im.width * s)), max(1, int(im.height * s))), Image.BILINEAR)
            if q < 1:
                im = im.copy()
                im.putalpha(im.getchannel("A").point(lambda v: int(v * q)))
            self._alpha_cache[q] = im
        im = self._alpha_cache[q]
        ox = (self.img.width - im.width) // 2
        oy = (self.img.height - im.height) // 2
        return im, self.x + ox, self.y + oy + int(self.dy * (1 - p))


def make_background(brand, variant=0):
    c1, c2 = hex2rgb(brand["colores"]["fondo1"]), hex2rgb(brand["colores"]["fondo2"])
    grad = Image.new("RGB", (1, 256))
    for y in range(256):
        grad.putpixel((0, y), mix(c1, c2, y / 255))
    bg = grad.resize((W, H), Image.BICUBIC).convert("RGBA")
    deco = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(deco)
    acc = hex2rgb(brand["colores"]["acento"])
    spots = [((-200, -150), 620), ((W - 260, H - 700), 720), ((W - 180, 380), 300)]
    if variant % 2:
        spots = [((W - 420, -220), 640), ((-300, H - 820), 760), ((80, 520), 260)]
    for (x, y), r in spots:
        d.ellipse([x, y, x + r, y + r], fill=acc + (34,))
    deco = deco.filter(ImageFilter.GaussianBlur(60))
    bg.alpha_composite(deco)
    return bg


def header(brand, idx, total):
    """Marca + barra de progreso tipo 'stories' (estático por escena)."""
    lay = Image.new("RGBA", (W, 200), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    txt = hex2rgb(brand["colores"]["texto"])
    acc = hex2rgb(brand["colores"]["acento"])
    margin, gap = 90, 12
    seg = (W - 2 * margin - gap * (total - 1)) / total
    for i in range(total):
        x0 = margin + i * (seg + gap)
        col = acc + (255,) if i <= idx else txt + (70,)
        d.rounded_rectangle([x0, 0, x0 + seg, 8], 4, fill=col)
    logo = brand.get("_logo_img")
    if logo is not None:
        lg = logo.copy()
        lg.thumbnail((420, 120))
        lay.alpha_composite(lg, ((W - lg.width) // 2, 32))
    else:
        f = font("bold", 40, brand)
        name = brand["nombre"].upper()
        spaced = " ".join(name)
        d.text((W // 2, 70), spaced, font=f, fill=txt + (235,), anchor="mm")
        if brand.get("lema"):
            d.text((W // 2, 120), brand["lema"], font=font("regular", 28, brand),
                   fill=txt + (170,), anchor="mm")
    return lay


def build_scene(sc, brand, idx, total):
    colors = {k: hex2rgb(v) for k, v in brand["colores"].items()}
    txt, acc, card = colors["texto"], colors["acento"], colors["tarjeta"]
    ink = colors["tinta"]
    layers = []
    tipo = sc.get("tipo", "punto")
    CW = W - 180  # ancho útil (márgenes de 90 px; zona segura de Reels/TikTok)

    if tipo == "portada":
        hs = 300  # halo del icono
        ic = icon(sc.get("icono", "diente"), 200, txt + (255,), acc + (255,))
        halo = Image.new("RGBA", (hs, hs), (0, 0, 0, 0))
        ImageDraw.Draw(halo).ellipse([0, 0, hs - 1, hs - 1], fill=acc + (60,))
        halo.alpha_composite(ic, ((hs - 200) // 2, (hs - 200) // 2))
        layers.append(Layer(halo, (W - hs) / 2, 290, 0.0, scale_in=True, dy=0))
        y = 290 + hs + 25
        if sc.get("etiqueta"):
            f = font("bold", 34, brand)
            lw = int(f.getlength(sc["etiqueta"].upper())) + 70
            pill = rounded((lw, 70), 35, acc + (255,))
            ImageDraw.Draw(pill).text((lw / 2, 36), sc["etiqueta"].upper(), font=f, fill=ink, anchor="mm")
            layers.append(Layer(pill, (W - lw) / 2, y, 0.15))
            y += 95
        t = text_block(sc["titulo"], "bold", 96, CW, txt, brand, max_lines=3, highlight=acc)
        layers.append(Layer(t, 90, y, 0.25))
        y += t.height + 20
        if sc.get("subtitulo"):
            s = text_block(sc["subtitulo"], "regular", 48, CW, mix(txt, colors["fondo1"], 0.2), brand, 2)
            layers.append(Layer(s, 90, y, 0.45))

    elif tipo in ("punto", "paso"):
        tt = text_block(sc["titulo"], "bold", 80, CW - 100, ink, brand, 3, align="left", highlight=colors["fondo1"])
        bd = None
        if sc.get("texto"):
            bd = text_block(sc["texto"], "regular", 52, CW - 100, mix(ink, card, 0.25), brand, 6, align="left")
        card_h = max(620, 250 + tt.height + (bd.height + 30 if bd else 0) + 60)
        cardimg = rounded((CW, card_h), 48, card + (255,))
        cd = ImageDraw.Draw(cardimg)
        if sc.get("numero") is not None:
            cd.ellipse([50, 50, 170, 170], fill=acc)
            cd.text((110, 112), str(sc["numero"]), font=font("bold", 64, brand), fill=ink, anchor="mm")
        ic = icon(sc.get("icono", "diente"), 150, ink + (255,), acc + (255,))
        cardimg.alpha_composite(ic, (CW - 200, 36))
        cardimg.alpha_composite(tt, (50, 230))
        if bd:
            cardimg.alpha_composite(bd, (50, 250 + tt.height + 20))
        sh, pad = shadow(cardimg)
        top = max(380, (1180 - card_h) // 2 + 200)
        layers.append(Layer(sh, 90 - pad, top - pad, 0.0))

    elif tipo == "dato":
        f = font("bold", 260, brand)
        cifra = sc["cifra"]
        while f.getlength(cifra) > CW and f.size > 120:
            f = font("bold", f.size - 20, brand)
        ci = Image.new("RGBA", (CW, f.size + 60), (0, 0, 0, 0))
        ImageDraw.Draw(ci).text((CW / 2, (f.size + 60) / 2), cifra, font=f, fill=acc, anchor="mm")
        layers.append(Layer(ci, 90, 480, 0.0, scale_in=True, dy=0))
        t = text_block(sc["texto"], "bold", 64, CW, txt, brand, 4, highlight=acc)
        layers.append(Layer(t, 90, 520 + ci.height + 20, 0.25))
        if sc.get("fuente"):
            s = text_block("Fuente: " + sc["fuente"], "regular", 30, CW, mix(txt, colors["fondo1"], 0.35), brand, 2)
            layers.append(Layer(s, 90, 560 + ci.height + t.height + 40, 0.45))

    elif tipo == "mito":
        y = 380
        for k, (lab, val, col) in enumerate([("MITO", sc["mito"], (226, 92, 92)),
                                              ("REALIDAD", sc["realidad"], acc)]):
            body = text_block(val, "bold" if k else "regular", 50, CW - 100, ink, brand, 4,
                              align="left", highlight=colors["fondo1"] if k else None)
            h = body.height + 140
            c = rounded((CW, h), 40, card + (255,))
            cd = ImageDraw.Draw(c)
            f = font("bold", 34, brand)
            lw = int(f.getlength(lab)) + 50
            cd.rounded_rectangle([50, 40, 50 + lw, 96], 28, fill=col)
            cd.text((50 + lw / 2, 69), lab, font=f, fill=(255, 255, 255) if k == 0 else ink, anchor="mm")
            c.alpha_composite(body, (50, 120))
            sh, pad = shadow(c)
            layers.append(Layer(sh, 90 - pad, y - pad, 0.0 if k == 0 else 1.2))
            y += h + 28

    elif tipo == "lista":
        if sc.get("titulo"):
            t = text_block(sc["titulo"], "bold", 68, CW, txt, brand, 2, highlight=acc)
            layers.append(Layer(t, 90, 360, 0.0))
            y = 370 + t.height + 30
        else:
            y = 420
        items = sc["items"][:5]
        per = max(0.5, (sc.get("_dur", 6) - 1.5) / max(1, len(items)))
        for i, it in enumerate(items):
            body = text_block(it, "bold", 44, CW - 190, ink, brand, 2, align="left")
            h = max(120, body.height + 44)
            c = rounded((CW, h), 34, card + (255,))
            c.alpha_composite(icon(sc.get("icono_items", "check"), 84, ink + (255,), acc + (255,)), (34, (h - 84) // 2))
            c.alpha_composite(body, (150, (h - body.height) // 2 + 4))
            layers.append(Layer(c, 90, y, 0.3 + i * per))
            y += h + 20

    elif tipo == "cierre":
        ic = icon(sc.get("icono", "sonrisa"), 170, txt + (255,), acc + (255,))
        layers.append(Layer(ic, (W - 170) / 2, 320, 0.0, scale_in=True, dy=0))
        t = text_block(sc.get("titulo", "¿Tienes dudas?"), "bold", 84, CW, txt, brand, 3, highlight=acc)
        layers.append(Layer(t, 90, 520, 0.15))
        y = 550 + t.height
        cta = sc.get("cta", brand.get("cta", "Pide tu cita"))
        f = font("bold", 52, brand)
        bw = int(f.getlength(cta)) + 140
        btn = rounded((bw, 120), 60, acc + (255,))
        ImageDraw.Draw(btn).text((bw / 2, 62), cta, font=f, fill=ink, anchor="mm")
        sh, pad = shadow(btn, blur=18)
        layers.append(Layer(sh, (W - bw) / 2 - pad, y - pad, 0.35, scale_in=True, dy=0))
        y += 170
        contacto = sc.get("contacto") or brand.get("contacto")
        if contacto:
            c = text_block(contacto, "regular", 44, CW, txt, brand, 3)
            layers.append(Layer(c, 90, y, 0.55))
            y += c.height + 20
        aviso = sc.get("aviso", brand.get("aviso_legal"))
        if aviso:
            a = text_block(aviso, "regular", 28, CW, mix(txt, colors["fondo1"], 0.35), brand, 4)
            layers.append(Layer(a, 90, 1740 - a.height, 0.7, dy=0))
    else:
        raise ValueError(f"Tipo de escena desconocido: {tipo}")
    return layers


def caption_layers(chunks, brand):
    """Pre-renderiza cada fragmento de subtítulo como una 'píldora'."""
    colors = {k: hex2rgb(v) for k, v in brand["colores"].items()}
    out = []
    bubble = brand.get("_avatar") is not None
    f = font("bold", 46 if bubble else 58, brand)
    max_w = (W - CAP_X_AV - 40 - 60) if bubble else (W - 260)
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
        bw = int(max(f.getlength(l) for l in lines)) + 64
        bh = lh * len(lines) + 40
        pill = Image.new("RGBA", (bw + tail, bh), (0, 0, 0, 0))
        pill.alpha_composite(rounded((bw, bh), 30, colors["tinta"] + (225,)), (tail, 0))
        d = ImageDraw.Draw(pill)
        if bubble:  # pico del bocadillo apuntando al presentador
            d.polygon([(0, bh / 2), (tail + 2, bh / 2 - 18), (tail + 2, bh / 2 + 18)], fill=colors["tinta"] + (225,))
        for i, l in enumerate(lines):
            if bubble:
                d.text((tail + 32, 20 + i * lh + lh / 2), l, font=f, fill=(255, 255, 255), anchor="lm")
            else:
                d.text((bw / 2, 22 + i * lh + lh / 2), l, font=f, fill=(255, 255, 255), anchor="mm")
        out.append((pill, t0, t1))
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

def make_avatar(foto, brand):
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
    # etiqueta con el nombre
    p = brand["presentador"]
    f = font("bold", 32, brand)
    nombre = p.get("nombre", "")
    tw = int(f.getlength(nombre)) + 40
    tag = rounded((tw, 52), 26, acc + (255,))
    ImageDraw.Draw(tag).text((tw / 2, 27), nombre, font=f, fill=colors["tinta"], anchor="mm")
    return dict(base=base, glow=glow, off=spad + pad, tag=tag)


def load_brand(path):
    brand = json.loads(Path(path).read_text(encoding="utf-8"))
    logo = brand.get("logo")
    brand["_logo_img"] = None
    if logo:
        lp = (Path(path).parent / logo)
        if lp.exists():
            brand["_logo_img"] = Image.open(lp).convert("RGBA")
    brand["_avatar"] = None
    pres = brand.get("presentador") or {}
    if pres.get("foto") and (Path(path).parent / pres["foto"]).exists():
        brand["_avatar"] = make_avatar(Path(path).parent / pres["foto"], brand)
    return brand


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("guion")
    ap.add_argument("-o", "--out", default="salida")
    ap.add_argument("--marca", default=str(SKILL_DIR / "assets" / "marca.json"))
    ap.add_argument("--voz", action="store_true", help="Generar locución con edge-tts")
    ap.add_argument("--voz-id", default=None, help="Voz edge-tts (p.ej. es-ES-ElviraNeural)")
    ap.add_argument("--velocidad", default="+5%", help="Velocidad de la voz (edge-tts)")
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
    PAD_IN, PAD_OUT = 0.35, 0.45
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
    for i, sc in enumerate(escenas):
        loc = sc.get("locucion", "").strip()
        bounds, apath = None, None
        rec = find_audio(Path(args.guion).parent, sc.get("audio")) if sc.get("audio") else None
        if sc.get("audio") and not rec and not args.preview:
            print(f"  Aviso: no encuentro el audio '{sc['audio']}' (escena {i + 1}); se usa duración estimada.")
        if rec:  # voz grabada por el presentador
            apath = rec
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
    bgs = [make_background(brand, 0), make_background(brand, 1)]
    scenes_tl = [tl for tl in timeline if not tl.get("intro")]
    for i, tl in enumerate(scenes_tl):
        tl["bg"] = bgs[i % 2].copy()
        tl["bg"].alpha_composite(header(brand, i, len(scenes_tl)), (0, 150))
        tl["layers"] = build_scene(tl["sc"], brand, i, len(scenes_tl))
        tl["caps"] = caption_layers([(c, a - tl["start"], b - tl["start"]) for c, a, b in tl["chunks"]], brand)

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

    def render_frame(tl, lt, with_caps=True):
        if tl.get("intro"):
            return intro_frame(lt)
        fr = tl["bg"].copy()
        for L in tl["layers"]:
            im, x, y = L.frame_img(lt)
            if im is not None:
                if x >= 0 and y >= 0:
                    fr.alpha_composite(im, (x, y))
                else:
                    fr.paste(im, (x, y), im)
        av = brand.get("_avatar")
        cierre = tl["sc"].get("tipo") == "cierre"
        if av:
            cy = 1290 if cierre else CAPTION_Y_AV
        else:
            cy = 1330 if cierre else CAPTION_Y  # en el cierre, por encima del aviso legal
        speaking = None
        if with_caps:
            for pill, a, b in tl["caps"]:
                if a <= lt < b:
                    speaking = (pill, a)
        if av:
            ax, ay = AV_X - av["off"], cy - AV // 2 - av["off"]
            if speaking:  # halo que late mientras habla
                k = 0.55 + 0.45 * math.sin(lt * 7.5)
                g = av["glow"].copy()
                g.putalpha(g.getchannel("A").point(lambda v: int(v * k)))
                fr.alpha_composite(g, (ax, ay))
            fr.alpha_composite(av["base"], (ax, ay))
            tag = av["tag"]
            fr.alpha_composite(tag, (AV_X + AV // 2 - tag.width // 2, cy + AV // 2 - 18))
        if speaking:
            pill, a = speaking
            k = ease_out((lt - a) / 0.12)
            p = pill if k >= 1 else pill.copy()
            if k < 1:
                p.putalpha(p.getchannel("A").point(lambda v: int(v * k)))
            x = CAP_X_AV if av else (W - pill.width) // 2
            fr.alpha_composite(p, (x, cy - pill.height // 2 + int(12 * (1 - k))))
        return fr

    if args.preview:
        for i, tl in enumerate(scenes_tl):
            fr = render_frame(tl, tl["dur"] - 0.3, with_caps=False)
            if tl["caps"]:  # mostrar el último subtítulo sobre la escena completa
                last = tl["caps"][-1]
                tl["caps"] = [(last[0], 0, 1e9)]
                fr = render_frame(tl, tl["dur"] - 0.3)
            fr.convert("RGB").save(out / f"{slug}_escena{i + 1:02}.png")
        print(f"Previsualizaciones en {out}/")
        return

    # portada
    render_frame(scenes_tl[0], 3.0, with_caps=False).convert("RGB").save(out / f"{slug}_portada.png")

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
                filters.append(f"[{n}:a]adelay={ms}|{ms},aresample=44100[v{n}]")
                labels.append(f"[v{n}]")
                n += 1
        if musica:
            mp = Path(musica)
            if not mp.is_absolute() and not mp.exists():
                mp = SKILL_DIR / "assets" / musica
            inputs += ["-stream_loop", "-1", "-i", str(mp)]
            vol = 0.10 if have_voice else 0.35
            filters.append(f"[{n}:a]volume={vol},atrim=0:{total:.2f},afade=t=out:st={max(0, total - 1.5):.2f}:d=1.5,aresample=44100[m]")
            labels.append("[m]")
        filters.append(f"{''.join(labels)}amix=inputs={len(labels)}:normalize=0,apad,atrim=0:{total:.2f}[a]")
        audio_path = tmp / "audio.m4a"
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", *inputs, "-filter_complex", ";".join(filters),
                        "-map", "[a]", "-c:a", "aac", "-b:a", "160k", str(audio_path)], check=True)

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
        if idx > 0 and lt < 0.25:  # fundido cruzado con la escena anterior
            prev = timeline[idx - 1]
            pf = render_frame(prev, prev["dur"] - 0.01, with_caps=False)
            fr = Image.blend(pf, fr, ease_out(lt / 0.25))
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
