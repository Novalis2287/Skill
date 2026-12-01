"""
Visuales animados por escena (se dibujan en cada fotograma dentro de un rectángulo).

En el guion, cada escena puede llevar:
    "visual": {"tipo": "imagen", "archivo": "foto.jpg", "etiquetas": ["MANUAL", "ELÉCTRICO"]}
    "visual": {"tipo": "sticker", "archivo": "mano.png"}
    "visual": {"tipo": "presion", "archivo": "cepillo-electrico.png"}
    "visual": {"tipo": "temporizador", "hasta": 60, "texto": "Temporizador incorporado"}
    "visual": {"tipo": "premio", "archivo": "cepillo-electrico.png", "texto": "Nº1"}
    "visual": {"tipo": "emoji", "emoji": "👍"}
Opcional: "posicion": "arriba" (bajo el título, antes del contenido) y "alto" (px).
"""
import math
import random
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

EMOJI_FONT = "/usr/share/fonts/truetype/noto/NotoColorEmoji.ttf"
MONO_FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf"


def _ease_out(t):
    t = max(0.0, min(1.0, t))
    return 1 - (1 - t) ** 3


def _ease_back(t, k=1.9):
    t = max(0.0, min(1.0, t))
    return 1 + (k + 1) * (t - 1) ** 3 + k * (t - 1) ** 2


def _fade(im, a):
    if a >= 1:
        return im
    im = im.copy()
    im.putalpha(im.getchannel("A").point(lambda v: int(v * max(0.0, a))))
    return im


def _scaled(im, s):
    s = max(0.02, s)
    return im.resize((max(1, int(im.width * s)), max(1, int(im.height * s))), Image.BILINEAR)


def _paste(fr, im, cx, cy):
    x, y = int(cx - im.width / 2), int(cy - im.height / 2)
    if x >= 0 and y >= 0 and x + im.width <= fr.width and y + im.height <= fr.height:
        fr.alpha_composite(im, (x, y))
    else:
        fr.paste(im, (x, y), im)


def emoji_image(ch, size):
    f = ImageFont.truetype(EMOJI_FONT, 109)
    im = Image.new("RGBA", (160, 160), (0, 0, 0, 0))
    ImageDraw.Draw(im).text((80, 80), ch, font=f, embedded_color=True, anchor="mm")
    im = im.crop(im.getbbox())
    return im.resize((size, int(size * im.height / im.width)), Image.LANCZOS)


class Visual:
    def __init__(self, spec, rect, base_dir, brand, helpers):
        self.spec, self.rect, self.brand, self.h = spec, rect, brand, helpers
        self.tipo = spec["tipo"]
        self.t0 = spec.get("retardo", 0.35)
        x, y, w, h = rect
        self.cx = x + w * spec.get("x", 0.5)   # posición horizontal relativa (0 = izquierda, 1 = derecha)
        self.cy = y + h * spec.get("y", 0.5)
        acc = [helpers["hex2rgb"](c) for c in brand.get("acentos", ["#FFC145", "#FF7A6B", "#3FD9B5", "#B9A5FF"])]
        self.acc = acc
        sticker = helpers["sticker"]
        img = None
        if spec.get("archivo"):
            p = Path(base_dir) / spec["archivo"]
            img = Image.open(p).convert("RGBA") if p.exists() else None
            if img is None:
                print(f"  Aviso: no encuentro la imagen del visual {p}")
        self.img = img

        if self.tipo == "imagen" and img is not None:
            # foto en marco redondeado con borde blanco; zoom lento (Ken Burns)
            sc = min(w / img.width, h / img.height)
            self.fw, self.fh = int(img.width * sc), int(img.height * sc)
            self.src = img.convert("RGB")
            m = Image.new("L", (self.fw, self.fh), 0)
            ImageDraw.Draw(m).rounded_rectangle([0, 0, self.fw - 1, self.fh - 1], 34, fill=255)
            self.mask = m
            border = Image.new("RGBA", (self.fw, self.fh), (0, 0, 0, 0))
            ImageDraw.Draw(border).rounded_rectangle([0, 0, self.fw - 1, self.fh - 1], 34,
                                                     outline=(255, 255, 255, 240), width=7)
            self.border = border
            pad = 60
            sm = Image.new("L", (self.fw + pad * 2, self.fh + pad * 2), 0)
            ImageDraw.Draw(sm).rounded_rectangle([pad, pad + 18, pad + self.fw, pad + self.fh + 18], 34, fill=120)
            self.shadow = Image.new("RGBA", sm.size, (0, 10, 30, 0))
            self.shadow.putalpha(sm.filter(ImageFilter.GaussianBlur(24)))
            self.labels = []
            f = helpers["font"]("redonda", 34, brand)
            for i, lab in enumerate(spec.get("etiquetas", [])):
                lw = int(f.getlength(lab)) + 56
                col = acc[i % len(acc)]
                pill, pp = helpers["neu"](lw, 62, col, brand, lab, f, color=helpers["ink"])
                self.labels.append((pill, pp, i))

        elif self.tipo in ("sticker", "presion", "premio") and img is not None:
            hmax = spec.get("alto_img", int(h * (0.95 if self.tipo == "sticker" else 0.9)))
            im = img.resize((max(1, int(img.width * hmax / img.height)), hmax), Image.LANCZOS)
            if im.width > w * 0.9:
                k = w * 0.9 / im.width
                im = im.resize((int(im.width * k), int(im.height * k)), Image.LANCZOS)
            self.stk = sticker(im, stroke=14, angle=spec.get("giro", -18 if self.tipo != "sticker" else 6))

        if self.tipo == "presion":
            self.warn_f = helpers["font"]("redonda", 34, brand)
            txt = spec.get("texto", "¡Demasiada presión!")
            lw = int(self.warn_f.getlength(txt)) + 60
            self.warn, self.warn_pad = helpers["neu"](lw, 66, (226, 74, 84), brand, txt, self.warn_f,
                                                      color=(255, 255, 255))

        if self.tipo == "temporizador":
            self.mono = ImageFont.truetype(MONO_FONT, 150) if Path(MONO_FONT).exists() else helpers["font"]("bold", 150, brand)
            self.lab_f = helpers["font"]("redonda", 34, brand)
            self.hasta = spec.get("hasta", 60)

        if self.tipo == "premio":
            self.medal = self._medal(spec.get("texto", "Nº1"))
            k = min(0.72, (h * 0.62) / self.medal.height)
            self.medal = self.medal.resize((int(self.medal.width * k), int(self.medal.height * k)), Image.LANCZOS)
            self.tag = None
            if spec.get("etiqueta"):
                f = helpers["font"]("redonda", 40, brand)
                lw = int(f.getlength(spec["etiqueta"])) + 70
                self.tag, self.tag_pad = helpers["neu"](lw, 76, acc[1], brand, spec["etiqueta"], f, color=helpers["ink"])
            rnd = random.Random(5)
            self.confetti = [dict(a=rnd.uniform(0, 2 * math.pi), v=rnd.uniform(380, 820), c=acc[i % len(acc)],
                                  s=rnd.randint(10, 18), r=rnd.uniform(0, 360), vr=rnd.uniform(-300, 300))
                             for i in range(46)]
            self.burst = self._sunburst(int(min(w, h) * 1.15))

        if self.tipo == "emoji":
            size = spec.get("tamano", int(min(w, h) * 0.75))
            self.stk = sticker(emoji_image(spec.get("emoji", "👍"), size), stroke=16, angle=spec.get("giro", -8))
            rnd = random.Random(9)
            self.sparks = [dict(a=rnd.uniform(0, 2 * math.pi), d=rnd.uniform(0.55, 0.8), c=acc[i % len(acc)])
                           for i in range(10)]

    # -------------------------------------------------------------- piezas
    def _medal(self, text):
        S = 300
        im = Image.new("RGBA", (S, S + 120), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        gold, gold_d = (255, 196, 61), (214, 140, 20)
        for dx, col in ((-60, self.acc[1]), (60, self.acc[3] if len(self.acc) > 3 else self.acc[0])):
            d.polygon([(S / 2 + dx - 40, S * 0.62), (S / 2 + dx + 40, S * 0.62), (S / 2 + dx + 40, S + 100),
                       (S / 2 + dx, S + 70), (S / 2 + dx - 40, S + 100)], fill=col)
        # roseta dentada
        pts = []
        for i in range(48):
            r = S * 0.48 if i % 2 == 0 else S * 0.43
            a = i * math.pi / 24
            pts.append((S / 2 + r * math.cos(a), S / 2 + r * math.sin(a)))
        d.polygon(pts, fill=gold_d)
        d.ellipse([S * 0.1, S * 0.1, S * 0.9, S * 0.9], fill=gold)
        d.ellipse([S * 0.17, S * 0.17, S * 0.83, S * 0.83], outline=(255, 236, 170), width=6)
        f = self.h["font"]("redonda", 92, self.brand)
        d.text((S / 2, S / 2 + 4), text, font=f, fill=(120, 70, 0), anchor="mm")
        return self.h["sticker"](im, stroke=10, angle=12)

    def _sunburst(self, size):
        im = Image.new("RGBA", (size, size), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        c = size / 2
        for i in range(16):
            a0, a1 = i * math.pi / 8, i * math.pi / 8 + math.pi / 16
            d.polygon([(c, c), (c + size * math.cos(a0), c + size * math.sin(a0)),
                       (c + size * math.cos(a1), c + size * math.sin(a1))], fill=(255, 236, 160, 60))
        m = Image.radial_gradient("L").resize((size, size)).point(lambda v: 255 - v)
        im.putalpha(Image.composite(im.getchannel("A"), Image.new("L", im.size, 0), m))
        return im.filter(ImageFilter.GaussianBlur(2))

    # -------------------------------------------------------------- dibujo
    def draw(self, fr, lt, dur, out_k=0.0):
        t = lt - self.t0
        if t <= 0 or (self.tipo in ("sticker", "presion", "premio", "imagen") and self.img is None):
            return
        alpha = 1 - out_k
        getattr(self, "_draw_" + self.tipo, lambda *a: None)(fr, t, dur - self.t0, alpha)

    def _draw_imagen(self, fr, t, dur, alpha):
        if self.img is None:
            return
        pop = _ease_back(t / 0.5)
        z = 1.0 + 0.10 * min(1.0, t / max(1.0, dur))  # zoom lento
        sw, sh = self.src.width / z, self.src.height / z
        x0, y0 = (self.src.width - sw) / 2, (self.src.height - sh) / 2
        ph = self.src.resize((self.fw, self.fh), Image.BILINEAR, box=(x0, y0, x0 + sw, y0 + sh)).convert("RGBA")
        card = Image.new("RGBA", (self.fw + 120, self.fh + 120), (0, 0, 0, 0))
        card.alpha_composite(self.shadow, (0, 0))
        card.paste(ph, (60, 60), self.mask)
        card.alpha_composite(self.border, (60, 60))
        card = _fade(_scaled(card, 0.85 + 0.15 * pop), min(1.0, t / 0.25) * alpha)
        _paste(fr, card, self.cx, self.cy)
        for pill, pp, i in self.labels:  # etiquetas que saltan una tras otra
            tl_ = t - 0.6 - i * 0.5
            if tl_ <= 0:
                continue
            p = _fade(_scaled(pill, _ease_back(tl_ / 0.4, 2.4)), alpha)
            lx = self.cx - self.fw / 2 + self.fw * (0.25 + 0.5 * i)
            _paste(fr, p, lx, self.cy + self.fh / 2 - 10)

    def _draw_sticker(self, fr, t, dur, alpha):
        s = _ease_back(t / 0.45, 2.3)
        wob = 3 * math.sin(t * 2.4)
        im = _fade(_scaled(self.stk.rotate(wob, resample=Image.BICUBIC, expand=True), s), alpha)
        _paste(fr, im, self.cx, self.cy + 6 * math.sin(t * 1.8))

    def _draw_presion(self, fr, t, dur, alpha):
        s = _ease_back(t / 0.45, 2.3)
        on = t > 0.6
        vib = (3 * math.sin(t * 95), 3 * math.cos(t * 80)) if on else (0, 0)  # vibra al apretar
        im = _fade(_scaled(self.stk, s), alpha)
        cx, cy = self.cx - 40 + vib[0], self.cy + vib[1]
        if on:  # rayos de presión que laten alrededor
            lay = Image.new("RGBA", fr.size, (0, 0, 0, 0))
            d = ImageDraw.Draw(lay)
            rx, ry = self.stk.width * 0.55, self.stk.height * 0.42
            pulse = 0.5 + 0.5 * math.sin(t * 9)
            for i in range(14):
                a = i * 2 * math.pi / 14 + 0.12
                inner = 1.0 + 0.06 * pulse
                outer = inner + 0.20 + 0.14 * pulse * (1 if i % 2 else 0.6)
                col = self.acc[1] if i % 2 else self.acc[0]
                p1 = (cx + rx * inner * math.cos(a), cy + ry * inner * math.sin(a))
                p2 = (cx + rx * outer * math.cos(a), cy + ry * outer * math.sin(a))
                d.line([p1, p2], fill=col + (int(255 * alpha),), width=14)
                d.ellipse([p2[0] - 7, p2[1] - 7, p2[0] + 7, p2[1] + 7], fill=col + (int(255 * alpha),))
            fr.alpha_composite(lay)
        _paste(fr, im, cx, cy)
        if t > 0.9:  # aviso que parpadea
            blink = 0.65 + 0.35 * math.sin(t * 7)
            w_ = _fade(_scaled(self.warn, _ease_back((t - 0.9) / 0.4, 2.2)), alpha * blink)
            x, y, w, h = self.rect
            _paste(fr, w_, x + w - w_.width / 2 + 10, y + 10)

    def _draw_temporizador(self, fr, t, dur, alpha):
        x, y, w, h = self.rect
        pw, ph = min(w, 720), min(h - 40, 300)
        s = _ease_back(t / 0.45, 2.0)
        panel = Image.new("RGBA", (pw + 80, ph + 80), (0, 0, 0, 0))
        d = ImageDraw.Draw(panel)
        ink = self.h["ink"]
        sh = Image.new("L", panel.size, 0)
        ImageDraw.Draw(sh).rounded_rectangle([40, 56, 40 + pw, 56 + ph], 44, fill=150)
        shi = Image.new("RGBA", panel.size, (0, 8, 25, 0))
        shi.putalpha(sh.filter(ImageFilter.GaussianBlur(20)))
        panel.alpha_composite(shi)
        d.rounded_rectangle([40, 40, 40 + pw, 40 + ph], 44, fill=ink + (245,), outline=(255, 255, 255, 60), width=4)
        run = max(0.1, dur - 1.6)
        sec = min(self.hasta, int(self.hasta * max(0.0, t - 0.3) / run))
        done = sec >= self.hasta
        col = self.acc[2] if done else self.acc[0]
        txt = f"{sec // 60:02d}:{sec % 60:02d}"
        mono = self.mono.font_variant(size=int(min(150, ph * 0.5)))
        d.text((40 + pw / 2, 40 + ph * 0.52), txt, font=mono, fill=col, anchor="mm")
        # barra de progreso
        bx0, bx1, by = 40 + 50, 40 + pw - 50, 40 + ph - max(30, ph * 0.16)
        d.rounded_rectangle([bx0, by, bx1, by + 18], 9, fill=(255, 255, 255, 40))
        d.rounded_rectangle([bx0, by, bx0 + max(18, (bx1 - bx0) * sec / self.hasta), by + 18], 9, fill=col)
        lab = self.spec.get("texto")
        if lab:
            lf = self.lab_f.font_variant(size=int(min(34, ph * 0.13)))
            d.text((40 + 40, 40 + ph * 0.14), lab.upper(), font=lf, fill=(255, 255, 255, 170), anchor="lm")
        if done:  # check verde al llegar
            cx_, cy_ = 40 + pw - 60, 40 + ph * 0.16
            d.ellipse([cx_ - 32, cy_ - 32, cx_ + 32, cy_ + 32], fill=col)
            d.line([(cx_ - 14, cy_), (cx_ - 3, cy_ + 12), (cx_ + 16, cy_ - 12)], fill=ink, width=8, joint="curve")
        _paste(fr, _fade(_scaled(panel, 0.85 + 0.15 * s), min(1.0, t / 0.2) * alpha), self.cx, self.cy)

    def _draw_premio(self, fr, t, dur, alpha):
        burst = _fade(self.burst.rotate(t * 12, resample=Image.BICUBIC), min(1.0, t / 0.6) * alpha)
        _paste(fr, burst, self.cx, self.cy)
        s = _ease_back(t / 0.45, 2.2)
        im = _fade(_scaled(self.stk, s), alpha)
        bx = self.cx - 150
        _paste(fr, im, bx, self.cy + 4 * math.sin(t * 2))
        if self.tag is not None and t > 0.35:  # etiqueta con el nombre del ganador
            tg = _fade(_scaled(self.tag, _ease_back((t - 0.35) / 0.4, 2.2)), alpha)
            _paste(fr, tg, self.cx + 150, self.rect[1] + self.rect[3] - tg.height / 2 + 6)
        tm = t - 0.7
        if tm > 0:
            mx, my = self.cx + 150, self.rect[1] + self.medal.height / 2 - 10
            m = _fade(_scaled(self.medal, _ease_back(tm / 0.45, 2.6) * 0.95), alpha)
            _paste(fr, m, mx, my)
            if tm < 2.5:  # confeti que sale de la medalla
                lay = Image.new("RGBA", fr.size, (0, 0, 0, 0))
                d = ImageDraw.Draw(lay)
                for c in self.confetti:
                    px = mx + math.cos(c["a"]) * c["v"] * tm
                    py = my + math.sin(c["a"]) * c["v"] * tm + 700 * tm * tm
                    a_ = int(255 * alpha * max(0.0, 1 - tm / 2.5))
                    r = c["s"]
                    ang = math.radians(c["r"] + c["vr"] * tm)
                    pts = [(px + r * math.cos(ang + k * math.pi / 2) * (1 if k % 2 == 0 else 0.5),
                            py + r * math.sin(ang + k * math.pi / 2) * (1 if k % 2 == 0 else 0.5)) for k in range(4)]
                    d.polygon(pts, fill=c["c"] + (a_,))
                fr.alpha_composite(lay)

    def _draw_emoji(self, fr, t, dur, alpha):
        s = _ease_back(t / 0.5, 2.6) * (1 + 0.04 * math.sin(t * 4))
        im = _fade(_scaled(self.stk, s), alpha)
        if 0.2 < t < 1.4:  # destellos al aparecer
            lay = Image.new("RGBA", fr.size, (0, 0, 0, 0))
            d = ImageDraw.Draw(lay)
            k = (t - 0.2) / 1.2
            for sp in self.sparks:
                r = self.stk.width * sp["d"] * (0.6 + 0.6 * k)
                px, py = self.cx + r * math.cos(sp["a"]), self.cy + r * math.sin(sp["a"])
                a_ = int(255 * alpha * (1 - k))
                self.h["star"](d, px, py, 18 * (1 - 0.5 * k), sp["c"] + (a_,))
            fr.alpha_composite(lay)
        _paste(fr, im, self.cx, self.cy)


# ---------------------------------------------------------------- maqueta de teléfono

def _whatsapp_icon(size, green=(37, 211, 102)):
    """Icono genérico de chat con auricular (círculo verde)."""
    S = size * 4
    im = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.ellipse([0, 0, S - 1, S - 1], fill=green)
    # bocadillo blanco con pico
    d.ellipse([S * 0.18, S * 0.16, S * 0.84, S * 0.80], outline=(255, 255, 255), width=int(S * 0.07))
    d.polygon([(S * 0.22, S * 0.66), (S * 0.16, S * 0.86), (S * 0.38, S * 0.76)], fill=(255, 255, 255))
    # auricular
    d.rounded_rectangle([S * 0.36, S * 0.32, S * 0.46, S * 0.44], radius=S * 0.04, fill=(255, 255, 255))
    d.rounded_rectangle([S * 0.54, S * 0.52, S * 0.66, S * 0.62], radius=S * 0.04, fill=(255, 255, 255))
    d.line([(S * 0.41, S * 0.42), (S * 0.58, S * 0.58)], fill=(255, 255, 255), width=int(S * 0.08))
    return im.resize((size, size), Image.LANCZOS)


class Telefono:
    """Móvil con chat y botón de WhatsApp que late. spec: numero, nombre, mensaje."""

    def __init__(self, spec, rect, brand, h):
        self.spec, self.rect, self.brand, self.h = spec, rect, brand, h
        x, y, w, hh = rect
        self.t0 = spec.get("retardo", 0.5)
        pw, ph = 420, 840  # se diseña a tamaño fijo y se escala al hueco disponible
        self.pw, self.ph = pw, ph
        self.k = min(w / (pw + 120), hh / (ph + 120))
        self.cx, self.cy = x + w / 2, y + hh / 2
        font = h["font"]
        green = (37, 211, 102)
        ink = h["ink"]
        # carcasa + pantalla
        body = Image.new("RGBA", (pw + 120, ph + 120), (0, 0, 0, 0))
        sm = Image.new("L", body.size, 0)
        ImageDraw.Draw(sm).rounded_rectangle([60, 80, 60 + pw, 80 + ph], 54, fill=160)
        sh = Image.new("RGBA", body.size, (0, 8, 30, 0))
        sh.putalpha(sm.filter(ImageFilter.GaussianBlur(26)))
        body.alpha_composite(sh)
        d = ImageDraw.Draw(body)
        d.rounded_rectangle([60, 60, 60 + pw, 60 + ph], 54, fill=(18, 24, 38))
        sx0, sy0, sx1, sy1 = 60 + 12, 60 + 12, 60 + pw - 12, 60 + ph - 12
        d.rounded_rectangle([sx0, sy0, sx1, sy1], 44, fill=(236, 229, 221))  # fondo del chat
        d.rounded_rectangle([60 + pw / 2 - 46, sy0 + 10, 60 + pw / 2 + 46, sy0 + 34], 12, fill=(18, 24, 38))  # isla
        # cabecera del chat
        hy = sy0 + 46
        d.rectangle([sx0, hy, sx1, hy + 86], fill=(7, 94, 84))
        d.rounded_rectangle([sx0, sy0 + 40, sx1, hy + 20], 0, fill=(7, 94, 84))
        logo = h["logo"]
        av = Image.new("RGBA", (60, 60), (0, 0, 0, 0))
        ImageDraw.Draw(av).ellipse([0, 0, 59, 59], fill=h["fondo"])
        if logo is not None:
            lg = logo.copy()
            lg.thumbnail((44, 44))
            av.alpha_composite(lg, ((60 - lg.width) // 2, (60 - lg.height) // 2))
        body.alpha_composite(av, (int(sx0 + 18), int(hy + 13)))
        d.text((sx0 + 92, hy + 30), spec.get("nombre", "Clínica Novalis"), font=font("bold", 26, brand),
               fill=(255, 255, 255), anchor="lm")
        d.text((sx0 + 92, hy + 60), "en línea", font=font("regular", 20, brand), fill=(200, 235, 225), anchor="lm")
        self.body = body
        self.screen = (sx0, hy + 86, sx1, sy1)
        # mensaje (llega con animación)
        f = font("regular", 25, brand)
        msg = spec.get("mensaje", "¡Hola! Quiero pedir una cita.")
        lines = h["wrap"](msg, f, pw - 120)
        bw_ = int(max(f.getlength(l) for l in lines)) + 36
        bh_ = 32 * len(lines) + 30
        bub = Image.new("RGBA", (bw_, bh_), (0, 0, 0, 0))
        bd = ImageDraw.Draw(bub)
        bd.rounded_rectangle([0, 0, bw_ - 1, bh_ - 1], 18, fill=(217, 253, 211))
        for i, l in enumerate(lines):
            bd.text((18, 16 + i * 32), l, font=f, fill=(30, 40, 40))
        self.bubble = bub
        # tarjeta con el número
        num = spec.get("numero", "")
        fn = font("titular", 64, brand)
        while fn.getlength(num) > pw - 70 and fn.size > 30:
            fn = fn.font_variant(size=fn.size - 2)
        card = Image.new("RGBA", (pw - 50, 132), (0, 0, 0, 0))
        cd = ImageDraw.Draw(card)
        cd.rounded_rectangle([0, 0, pw - 51, 131], 22, fill=(255, 255, 255))
        cd.text((22, 30), "Llámanos o escríbenos", font=font("regular", 22, brand), fill=(90, 100, 110), anchor="lm")
        cd.text((22, 86), num, font=fn, fill=ink, anchor="lm")
        self.card = card
        # botón WhatsApp
        bf = font("bold", 34, brand)
        bwid = pw - 50
        btn = Image.new("RGBA", (bwid, 92), (0, 0, 0, 0))
        b = ImageDraw.Draw(btn)
        b.rounded_rectangle([0, 0, bwid - 1, 91], 46, fill=green)
        ic = _whatsapp_icon(60, (255, 255, 255))
        ic2 = _whatsapp_icon(56, green)
        btn.alpha_composite(ic, (18, 16))
        btn.alpha_composite(ic2, (20, 18))
        b.text((bwid / 2 + 30, 46), "WhatsApp", font=bf, fill=(255, 255, 255), anchor="mm")
        self.btn = btn

    def draw(self, fr, lt, dur, out_k=0.0):
        t = lt - self.t0
        if t <= 0:
            return
        e = _ease_back(t / 0.55, 1.8)
        ph = self.body.copy()
        sx0, sy0, sx1, sy1 = self.screen
        # mensaje entrante (con "escribiendo…" antes)
        if 0.5 < t < 1.2:
            d = ImageDraw.Draw(ph)
            for k in range(3):
                a = 0.4 + 0.6 * (0.5 + 0.5 * math.sin(t * 10 + k))
                d.ellipse([sx0 + 30 + k * 26, sy0 + 34, sx0 + 46 + k * 26, sy0 + 50], fill=(140, 150, 150, int(255 * a)))
        if t >= 1.2:
            m = _scaled(self.bubble, _ease_back((t - 1.2) / 0.35, 2.0))
            ph.alpha_composite(m, (int(sx1 - 24 - m.width), int(sy0 + 24)))
        if t >= 1.6:  # tarjeta con el número
            cdk = _ease_out((t - 1.6) / 0.4)
            c_ = _fade(self.card, cdk)
            ph.alpha_composite(c_, (int(sx0 + 13), int(sy1 - 260 + 30 * (1 - cdk))))
        if t >= 2.0:  # botón que late
            pulse = 1 + 0.05 * (0.5 + 0.5 * math.sin((t - 2.0) * 6))
            b = _scaled(self.btn, _ease_back((t - 2.0) / 0.4, 2.2) * pulse)
            bx = int((sx0 + sx1) / 2 - b.width / 2)
            by = int(sy1 - 70 - b.height / 2)
            if (t - 2.0) % 1.6 < 0.6:  # onda de "toque"
                r = 40 + 160 * ((t - 2.0) % 1.6) / 0.6
                ring = Image.new("RGBA", ph.size, (0, 0, 0, 0))
                ImageDraw.Draw(ring).ellipse([(sx0 + sx1) / 2 - r, sy1 - 70 - r * 0.5, (sx0 + sx1) / 2 + r,
                                              sy1 - 70 + r * 0.5], outline=(37, 211, 102, int(200 * (1 - r / 200))), width=6)
                ph.alpha_composite(ring)
            ph.alpha_composite(b, (bx, by))
        ph = _fade(_scaled(ph, self.k * (0.8 + 0.2 * e)), min(1.0, t / 0.2) * (1 - out_k))
        _paste(fr, ph, self.cx, self.cy + 80 * (1 - _ease_out(t / 0.55)) + 6 * math.sin(t * 1.6))
