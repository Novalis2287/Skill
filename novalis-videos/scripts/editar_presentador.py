#!/usr/bin/env python3
"""Edita un vídeo del Dr. Aguirre hablando a cámara: quita el fondo, pone un fondo de
estudio azul y anima cuadros de texto en azules de distinta saturación al ritmo de la voz.

Uso:
  python scripts/editar_presentador.py edicion.json -o salida.mp4 [--preview 3,9,15]

El JSON de edición indica el vídeo, el recorte y los elementos (gancho, lista, caja).
Las palabras de cada cuadro aparecen cuando el doctor las dice (transcripción con
faster-whisper; se guarda en <video>.words.json para no repetirla).
"""
import argparse, json, math, os, re, subprocess, sys, unicodedata, urllib.request
import numpy as np
import cv2
from PIL import Image, ImageDraw, ImageFilter, ImageFont

W, H, FPS = 1080, 1920, 30
BOX_Y = 1230  # cuadros inferiores: sobre el pecho, sin tapar el bordado del nombre
AQUI = os.path.dirname(os.path.abspath(__file__))
FUENTES = os.path.join(AQUI, "..", "assets", "fuentes")
MODELO_URL = ("https://storage.googleapis.com/mediapipe-models/image_segmenter/"
              "selfie_multiclass_256x256/float32/latest/selfie_multiclass_256x256.tflite")

AZ = {  # paleta azul de Novalis (marca.json) + marino profundo
    "claro": "#E6F5FD", "celeste": "#A6DBF4", "medio": "#45ACE0",
    "fuerte": "#0A7DB8", "marino": "#06456B", "tinta": "#06324A",
}


def rgb(h, a=255):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4)) + (a,)


def fuente(size, peso="SemiBold"):
    f = ImageFont.truetype(os.path.join(FUENTES, "Fraunces.ttf"), size)
    f.set_variation_by_name(peso)
    return f


def ease_back(t, k=1.6):
    t = min(max(t, 0), 1) - 1
    return 1 + (k + 1) * t ** 3 + k * t ** 2


def ease_out(t):
    t = min(max(t, 0), 1)
    return 1 - (1 - t) ** 3


def norm(w):
    w = unicodedata.normalize("NFD", w.lower())
    return re.sub(r"[^a-zñ0-9]", "", "".join(c for c in w if unicodedata.category(c) != "Mn"))


# ---------------------------------------------------------------- transcripción
def transcribir(video, cache):
    if os.path.exists(cache):
        return json.load(open(cache))
    from faster_whisper import WhisperModel
    pcm = subprocess.run(["ffmpeg", "-v", "error", "-i", video, "-ac", "1", "-ar", "16000",
                          "-f", "s16le", "-"], capture_output=True, check=True).stdout
    audio = np.frombuffer(pcm, np.int16).astype(np.float32) / 32768
    os.environ.setdefault("HF_HUB_DISABLE_XET", "1")
    m = WhisperModel("small", device="cpu", compute_type="int8")
    segs, _ = m.transcribe(audio, language="es", word_timestamps=True)
    words = [dict(w=x.word.strip(), s=round(x.start, 2), e=round(x.end, 2))
             for s in segs for x in s.words]
    json.dump(words, open(cache, "w"), ensure_ascii=False, indent=0)
    return words


def tiempos(texto, desde, words):
    """Asigna a cada palabra de `texto` el instante en que el doctor la dice."""
    out, i, t = [], 0, desde
    while i < len(words) and words[i]["s"] < desde - 0.05:
        i += 1
    for tok in texto.split():
        n, j = norm(tok), i
        while j < len(words) and j < i + 6 and norm(words[j]["w"]) != n:
            j += 1
        if j < len(words) and j < i + 6 and n:
            t, i = words[j]["s"], j + 1
        out.append((tok, t))
    return out


# ---------------------------------------------------------------- fondo y recorte
def fondo_azul(c1="#3FA6E8", c2="#0B4F93", c3="#062D5C"):
    """Fondo de estudio: foco de luz suave arriba-izquierda que cae a azul profundo."""
    y, x = np.mgrid[0:H, 0:W].astype(np.float32)
    d = np.sqrt(((x - W * 0.38) / (W * 1.0)) ** 2 + ((y - H * 0.30) / (H * 0.75)) ** 2)
    d = np.clip(d, 0, 1)[..., None]
    a, b, c = (np.array(rgb(k)[:3], np.float32) for k in (c1, c2, c3))
    img = np.where(d < 0.55, a + (b - a) * (d / 0.55), b + (c - b) * ((d - 0.55) / 0.45))
    rng = np.random.default_rng(7)
    img += rng.normal(0, 2.2, img.shape[:2])[..., None]  # grano fino, evita bandas
    return np.clip(img, 0, 255)


class Recorte:
    def __init__(self, modelo):
        from mediapipe.tasks.python import vision, BaseOptions
        import mediapipe as mp
        self.mp = mp
        opts = vision.ImageSegmenterOptions(
            base_options=BaseOptions(model_asset_path=modelo),
            running_mode=vision.RunningMode.VIDEO, output_confidence_masks=True)
        self.seg = vision.ImageSegmenter.create_from_options(opts)
        self.prev = None

    def alfa(self, frame_rgb, ms):
        img = self.mp.Image(image_format=self.mp.ImageFormat.SRGB, data=frame_rgb)
        r = self.seg.segment_for_video(img, ms)
        a = 1.0 - r.confidence_masks[0].numpy_view().astype(np.float32)
        a = cv2.resize(a, (frame_rgb.shape[1], frame_rgb.shape[0]), interpolation=cv2.INTER_LINEAR)
        # filtro guiado: pega el borde a los contornos reales (pelo, hombros)
        guia = cv2.cvtColor(frame_rgb, cv2.COLOR_RGB2GRAY).astype(np.float32) / 255
        try:
            a = cv2.ximgproc.guidedFilter(guia, a, 6, 1e-3)
        except AttributeError:
            a = cv2.GaussianBlur(a, (0, 0), 1.6)
        a = np.clip((a - 0.4) / 0.45, 0, 1)
        a = cv2.erode(a, np.ones((3, 3), np.uint8))  # quita el halo de listones del fondo original
        a = cv2.GaussianBlur(a, (0, 0), 0.8)
        if self.prev is not None:  # suavizado temporal contra el parpadeo del borde
            a = 0.6 * a + 0.4 * self.prev
        self.prev = a
        return a


def componer(frame, alfa, bg):
    """Solo cambia el fondo: el doctor conserva exactamente sus colores y su luz."""
    a = alfa[..., None]
    return frame.astype(np.float32) * a + bg * (1 - a)


def filtro_color(video):
    """Los iPhone graban en HDR (HLG, BT.2020): se pasa la gama a BT.709 sin tocar el brillo,
    para que la piel y la luz se vean como en el móvil y no lavadas."""
    r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                        "stream=color_primaries", "-of", "csv=p=0", video], capture_output=True, text=True)
    if "bt2020" in r.stdout:
        return "colorspace=all=bt709:iall=bt2020:itrc=bt709:format=yuv420p,"
    return ""


# ---------------------------------------------------------------- elementos gráficos
def caja(w, h, color, r=34, sombra=True):
    pad = 40
    im = Image.new("RGBA", (w + pad * 2, h + pad * 2), (0, 0, 0, 0))
    if sombra:
        s = Image.new("RGBA", im.size, (0, 0, 0, 0))
        ImageDraw.Draw(s).rounded_rectangle((pad, pad + 14, pad + w, pad + h + 14), r, fill=(2, 20, 45, 110))
        im = Image.alpha_composite(im, s.filter(ImageFilter.GaussianBlur(18)))
    ImageDraw.Draw(im).rounded_rectangle((pad, pad, pad + w, pad + h), r, fill=color)
    return im, pad


def palabras_layout(toks, fnt, max_w):
    d = ImageDraw.Draw(Image.new("L", (1, 1)))
    sp = d.textlength(" ", font=fnt)
    lineas, x, y, lh = [], 0, 0, int(fnt.size * 1.12)
    out = []
    for tok, t in toks:
        w = d.textlength(tok, font=fnt)
        if x and x + w > max_w:
            x, y = 0, y + lh
        out.append((tok, t, x, y))
        x += w + sp
    return out, y + lh


def pegar(base, im, x, y, escala=1.0, alfa=1.0, ang=0.0):
    if alfa <= 0.01 or escala <= 0.01:
        return
    if ang:
        im = im.rotate(ang, resample=Image.BICUBIC, expand=True)
    if abs(escala - 1) > 0.002:
        cx, cy = x + im.width / 2, y + im.height / 2
        im = im.resize((max(1, int(im.width * escala)), max(1, int(im.height * escala))), Image.BICUBIC)
        x, y = cx - im.width / 2, cy - im.height / 2
    if alfa < 1:
        a = im.getchannel("A").point(lambda v: int(v * alfa))
        im = im.copy()
        im.putalpha(a)
    base.alpha_composite(im, (int(round(x)), int(round(y))))


def anim(t, ini, fin, dur_in=0.38, dur_out=0.22):
    """Escala y opacidad de entrada (rebote) y salida (fundido)."""
    if t < ini or t > fin:
        return 0, 0
    pin = (t - ini) / dur_in
    s = 0.82 + 0.18 * ease_back(pin) if pin < 1 else 1
    al = min(1, pin * 2.5)
    if t > fin - dur_out:
        k = (fin - t) / dur_out
        al *= k
        s *= 0.96 + 0.04 * k
    return s, al


def texto_revelado(lay, fnt, color, t, resalte=None, col_res=None):
    """Capa con las palabras que ya se han dicho; cada una entra subiendo y fundiéndose."""
    w = int(max(x + 10 + ImageDraw.Draw(Image.new("L", (1, 1))).textlength(tok, font=fnt)
                for tok, _, x, _ in lay)) + 20
    h = int(max(y for *_, y in lay) + fnt.size * 1.5)
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    for tok, tw, x, y in lay:
        k = ease_out((t - tw) / 0.22)
        if k <= 0:
            continue
        c = col_res if resalte and norm(tok) in resalte else color
        capa = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        ImageDraw.Draw(capa).text((x, y + 14 * (1 - k)), tok, font=fnt, fill=c[:3] + (int(255 * k),))
        im.alpha_composite(capa)
    return im


def el_gancho(e, t, words, base):
    """Cuadro azul marino arriba con la frase + etiqueta inclinada (como el original)."""
    s, al = anim(t, e["inicio"], e["fin"])
    if not al:
        return
    fnt = fuente(60)
    lay, th = palabras_layout(tiempos(e["texto"], e["inicio"], words), fnt, 640)
    bw, bh = 720, th + 110
    im, pad = caja(bw, bh, rgb(AZ["marino"]))
    im.alpha_composite(texto_revelado(lay, fnt, rgb("#FFFFFF"), t), (pad + 40, pad + 34))
    x, y = 56 - pad, 90 - pad
    pegar(base, im, x, y, s, al)
    et = e.get("etiqueta")
    if et and t >= et["inicio"]:
        f2 = fuente(50, "Bold")
        tw = ImageDraw.Draw(Image.new("L", (1, 1))).textlength(et["texto"], font=f2)
        ei, p2 = caja(int(tw) + 60, 86, rgb(AZ["medio"]), r=43)
        ImageDraw.Draw(ei).text((p2 + 30, p2 + 12), et["texto"], font=f2, fill=rgb("#FFFFFF"))
        s2, a2 = anim(t, et["inicio"], e["fin"], 0.45)
        pegar(base, ei, 120 - p2, 90 + bh - 52 - p2, s2, a2 * al, ang=4 * (1 - ease_out((t - et["inicio"]) / 0.5)) + 3)


def el_lista(e, t, words, base):
    s, al = anim(t, e["inicio"], e["fin"])
    if not al:
        return
    d = ImageDraw.Draw(Image.new("L", (1, 1)))
    f1, f2, fn = fuente(44, "Bold"), fuente(46), fuente(24, "Bold")
    tw = d.textlength(e["titulo"], font=f1)
    cab, p = caja(int(tw) + 64, 82, rgb(AZ["tinta"]), r=41)
    ImageDraw.Draw(cab).text((p + 32, p + 14), e["titulo"], font=f1, fill=rgb("#FFFFFF"))
    pegar(base, cab, 56 - p, 84 - p, s, al)
    activos = [it for it in e["items"] if t >= it["inicio"]]
    for n, it in enumerate(activos):
        ultimo = n == len(activos) - 1
        fondo = rgb(AZ["fuerte"]) if ultimo else rgb(AZ["claro"])
        tinta = rgb("#FFFFFF") if ultimo else rgb(AZ["tinta"])
        iw = d.textlength(it["texto"], font=f2)
        w = int(iw) + 210
        pi, p = caja(w, 92, fondo, r=46)
        dr = ImageDraw.Draw(pi)
        cx, cy = p + 48, p + 46
        dr.ellipse((cx - 30, cy - 30, cx + 30, cy + 30), fill=rgb(AZ["celeste"] if ultimo else AZ["fuerte"]))
        dr.line((cx - 12, cy + 1, cx - 3, cy + 11, cx + 14, cy - 10), fill=rgb(AZ["tinta"] if ultimo else "#FFFFFF"), width=6, joint="curve")
        dr.text((p + 96, p + 14), it["texto"], font=f2, fill=tinta)
        num = f"{n + 1:02d}"
        nx = p + 96 + iw + 24
        dr.rounded_rectangle((nx, cy - 20, nx + 62, cy + 20), 20, fill=tinta[:3] + (45,))
        dr.text((nx + 31, cy), num, font=fn, fill=tinta, anchor="mm")
        si, ai = anim(t, it["inicio"], e["fin"])
        pegar(base, pi, 56 - p, 190 + n * 112 - p, si, ai * al)


def el_caja(e, t, words, base, prog):
    """Cuadro inferior con la frase que se escribe al ritmo de la voz y barra de progreso."""
    s, al = anim(t, e["inicio"], e["fin"])
    if not al:
        return
    tono = e.get("tono", "claro")
    fondo = rgb(AZ[tono])
    claro = tono in ("claro", "celeste")
    tinta = rgb(AZ["tinta"]) if claro else rgb("#FFFFFF")
    col_res = rgb(AZ["fuerte"]) if claro else rgb(AZ["celeste"])
    fnt = fuente(64)
    bw, bh = 900, 270
    lay, _ = palabras_layout(tiempos(e["texto"], e["inicio"], words), fnt, bw - 100)
    im, pad = caja(bw, bh, fondo, r=30)
    if tono == "fuerte":  # trazos claros decorativos, como las rayas del original
        dr = ImageDraw.Draw(im)
        for yy, x0, x1 in ((0.07, 0.70, 0.94), (0.90, 0.05, 0.28), (0.90, 0.62, 0.96)):
            dr.rounded_rectangle((pad + bw * x0, pad + bh * yy, pad + bw * x1, pad + bh * yy + 7), 4, fill=(255, 255, 255, 40))
    res = {norm(w) for w in e.get("resaltar", "").split()}
    im.alpha_composite(texto_revelado(lay, fnt, tinta, t, res, col_res), (pad + 50, pad + 40))
    x, y = (W - bw) / 2 - pad, BOX_Y - pad
    pegar(base, im, x, y, s, al)
    if prog is not None:  # barra de progreso encima del cuadro
        p0, p1, v0, v1 = prog
        v = v0 + (v1 - v0) * min(max((t - p0) / max(p1 - p0, 0.01), 0), 1)
        bar = Image.new("RGBA", (bw, 60), (0, 0, 0, 0))
        dr = ImageDraw.Draw(bar)
        tw_ = bw - 140
        dr.rounded_rectangle((0, 12, tw_, 44), 16, fill=(6, 50, 74, 150), outline=(230, 245, 253, 230), width=3)
        if v > 0.01:
            dr.rounded_rectangle((6, 18, 6 + max(24, (tw_ - 12) * v), 38), 10, fill=rgb(AZ["medio"]))
        dr.rounded_rectangle((tw_ + 18, 8, bw, 48), 20, fill=rgb(AZ["claro"]))
        dr.text((tw_ + 18 + (bw - tw_ - 18) / 2, 28), f"{int(round(v * 100))}%", font=fuente(26, "Bold"), fill=rgb(AZ["tinta"]), anchor="mm")
        pegar(base, bar, (W - bw) / 2, BOX_Y - 82, 1, al)


def overlay(spec, t, words):
    base = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    prog = spec.get("progreso")
    prog = (prog["inicio"], prog["fin"], 0, 1) if prog else None
    for e in spec["elementos"]:
        if e["tipo"] == "gancho":
            el_gancho(e, t, words, base)
        elif e["tipo"] == "lista":
            el_lista(e, t, words, base)
        elif e["tipo"] == "caja":
            el_caja(e, t, words, base, prog)
    return base


# ---------------------------------------------------------------- render
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("edicion")
    ap.add_argument("-o", "--salida", required=True)
    ap.add_argument("--modelo", default=os.path.expanduser("~/.cache/novalis/selfie_multiclass.tflite"))
    ap.add_argument("--preview", help="segundos separados por comas: guarda PNG en vez de vídeo")
    a = ap.parse_args()
    spec = json.load(open(a.edicion))
    base_dir = os.path.dirname(os.path.abspath(a.edicion))
    video = os.path.join(base_dir, spec["video"]) if not os.path.isabs(spec["video"]) else spec["video"]
    words = transcribir(video, os.path.join(base_dir, "transcripcion.json"))
    if not os.path.exists(a.modelo):
        os.makedirs(os.path.dirname(a.modelo), exist_ok=True)
        urllib.request.urlretrieve(MODELO_URL, a.modelo)
    ini, fin = spec.get("inicio", 0.0), spec["fin"]

    bg = fondo_azul()
    rec = Recorte(a.modelo)

    cap = subprocess.Popen(["ffmpeg", "-v", "error", "-ss", str(ini), "-t", str(fin - ini), "-i", video,
                            "-vf", f"{filtro_color(video)}fps={FPS},scale={W}:{H}:force_original_aspect_ratio=increase:flags=lanczos:out_color_matrix=bt709,crop={W}:{H}",
                            "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE)
    previews = sorted(float(x) for x in a.preview.split(",")) if a.preview else None
    if not a.preview:
        enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24",
                                "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                                "-ss", str(ini), "-t", str(fin - ini), "-i", video,
                                "-map", "0:v", "-map", "1:a", "-vf", "scale=out_color_matrix=bt709:out_range=tv",
                                "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709",
                                "-color_range", "tv", "-c:v", "libx264", "-preset", "medium",
                                "-crf", "18", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k",
                                "-af", f"afade=t=out:st={fin - ini - 0.25}:d=0.25",
                                "-movflags", "+faststart", a.salida], stdin=subprocess.PIPE)
    n = 0
    while True:
        buf = cap.stdout.read(W * H * 3)
        if len(buf) < W * H * 3:
            break
        t_rel = n / FPS
        t = ini + t_rel
        frame = np.frombuffer(buf, np.uint8).reshape(H, W, 3)
        small = cv2.resize(frame, (W // 2, H // 2), interpolation=cv2.INTER_AREA)
        alfa = cv2.resize(rec.alfa(np.ascontiguousarray(small), int(t_rel * 1000)), (W, H), interpolation=cv2.INTER_LINEAR)
        out = componer(frame, alfa, bg)
        ov = np.asarray(overlay(spec, t, words), np.float32)
        oa = ov[..., 3:] / 255
        out = out * (1 - oa) + ov[..., :3] * oa
        out = np.clip(out, 0, 255).astype(np.uint8)
        n += 1
        if a.preview:
            if t >= previews[0] - 1e-6:
                p = previews.pop(0)
                Image.fromarray(out).save(f"{a.salida}_{p:05.2f}.png")
                if not previews:
                    break
        else:
            enc.stdin.write(out.tobytes())
        if n % 60 == 0:
            print(f"{t:5.1f}s", file=sys.stderr, flush=True)
    cap.stdout.close()
    if not a.preview:
        enc.stdin.close()
        enc.wait()
    print("listo:", a.salida)


if __name__ == "__main__":
    main()
