"""Miniatura de Instagram (1080×1920 + recorte 4:5) para testimonios, estilo de las portadas Novalis.

La paciente recortada con birefnet-portrait, nítida y algo más cerca, sobre el fondo de la consulta sin ella
(inpaint) y muy difuminado; frase en Archivo Black (blanco y naranja) con sombra difusa sobre la ropa, sin tapar
la cara, y una línea pequeña debajo. Todo lo importante dentro del recorte central 4:5 (filas 285–1635).
Textos y segundo del fotograma en src/portada.json → "miniatura" (fuera del repositorio: palabras de la paciente).

Alta calidad: el fotograma (720p) se amplía ×4 con Real-ESRGAN x4plus (ONNX, licencia BSD-3; modelo fuera del
repositorio, ruta en la variable MODELO_SR) mezclado con un Lanczos para no inventar detalle, y la miniatura se
exporta a 2160×3840 (+ 1080×1920 y el recorte 4:5).

Uso (desde novalis-videos/):  MODELO_SR=/ruta/real-esrgan-x4plus-128.onnx python3 scripts/casos/miniatura_testimonio.py paz A
"""
import os, sys, json, subprocess
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFilter, ImageFont

RAIZ = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
S = 2                        # factor de salida: 2160×3840
W, H = 1080 * S, 1920 * S
COL = {'blanco': (255, 255, 255), 'naranja': (247, 196, 48)}
FT = lambda s: ImageFont.truetype(os.path.join(RAIZ, 'assets/fuentes/ArchivoBlack-Regular.woff'), s)
def FJ(s, v='Medium'):
    f = ImageFont.truetype(os.path.join(RAIZ, 'assets/fuentes/Jost.ttf'), s); f.set_variation_by_name(v); return f
RGB = ('scale=720:1280:flags=lanczos+accurate_rnd+full_chroma_int+full_chroma_inp:in_color_matrix=bt709:in_range=tv:'
       'out_color_matrix=bt709:out_range=pc,format=rgb24')
ESCALA, CABEZA_Y, X_DESP, DESENFOQUE, Y_TIT = 1.22, 300 * S, -60 * S, 18 * S, 1160 * S

def superres(img, modelo, mezcla=0.75, tile=128, solape=16):
    """×4 con Real-ESRGAN por teselas solapadas; se mezcla con Lanczos para un resultado natural."""
    import onnxruntime as ort
    ses = ort.InferenceSession(modelo); a = np.asarray(img, np.float32) / 255; h, w, _ = a.shape
    out = np.zeros((h * 4, w * 4, 3), np.float32); peso = np.zeros((h * 4, w * 4, 1), np.float32)
    paso = tile - 2 * solape; v = np.minimum(np.arange(tile * 4) + 1, np.arange(tile * 4)[::-1] + 1).astype(np.float32)
    ven = np.minimum(np.minimum(v[:, None], v[None, :]) / (solape * 4), 1)[..., None]
    for y in list(range(0, h - tile, paso)) + [h - tile]:
        for x in list(range(0, w - tile, paso)) + [w - tile]:
            t = a[y:y + tile, x:x + tile].transpose(2, 0, 1)[None]
            r = ses.run(None, {'image': t})[0][0].transpose(1, 2, 0)
            out[y * 4:(y + tile) * 4, x * 4:(x + tile) * 4] += r * ven; peso[y * 4:(y + tile) * 4, x * 4:(x + tile) * 4] += ven
    sr = Image.fromarray((np.clip(out / peso, 0, 1) * 255 + 0.5).astype(np.uint8))
    return Image.blend(img.resize(sr.size, Image.LANCZOS), sr, mezcla)


def main(caso, var):
    sal = os.path.join(RAIZ, 'videos', caso); src = os.path.join(sal, 'src')
    cfg = json.load(open(os.path.join(src, 'portada.json')))['miniatura']; v = cfg[var]
    fr_p = os.path.join(src, 'mini_fotograma.png'); mk_p = os.path.join(src, 'mini_mascara.png')
    if not cfg.get('foto') and not os.path.exists(fr_p):
        subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-ss', str(cfg['segundo']), '-i', os.path.join(src, 'testimonio.mp4'),
                        '-frames:v', '1', '-vf', RGB, fr_p], check=True)
    base = os.path.join(src, cfg['foto']) if cfg.get('foto') else fr_p          # foto elegida por el usuario o fotograma
    sr_p = os.path.join(src, 'mini_sr_' + os.path.splitext(os.path.basename(base))[0] + '.png')
    mk_p = os.path.join(src, 'mini_mascara_' + os.path.splitext(os.path.basename(base))[0] + '.png')
    if not os.path.exists(sr_p):
        b0 = Image.open(base).convert('RGB')
        if cfg.get('superres', True): superres(b0, os.environ['MODELO_SR']).save(sr_p)
        else: b0.save(sr_p)                                   # foto ya en 1080p o más: sin IA, solo ampliación Lanczos
    foto = Image.open(sr_p).convert('RGB').resize((W, H), Image.LANCZOS)
    if not os.path.exists(mk_p):
        from rembg import remove, new_session
        remove(foto.resize((1080, 1920), Image.LANCZOS), session=new_session('birefnet-portrait'), only_mask=True).save(mk_p)
    mask = Image.open(mk_p).convert('L').resize((W, H), Image.LANCZOS)
    # fondo: la consulta sin la paciente, muy difuminada y un poco más oscura
    pq = (W // 4, H // 4)
    hueco = np.array(mask.resize(pq).point(lambda x: 255 if x > 20 else 0).filter(ImageFilter.MaxFilter(15)))
    rel = cv2.inpaint(np.array(foto.resize(pq, Image.LANCZOS)), hueco, 9, cv2.INPAINT_TELEA)
    lienzo = Image.fromarray(rel).resize((W, H), Image.BICUBIC).filter(ImageFilter.GaussianBlur(DESENFOQUE))
    lienzo = Image.blend(lienzo, Image.new('RGB', (W, H), (10, 24, 40)), 0.22)
    # paciente nítida y más cerca, con un halo de luz muy suave detrás para que se despegue del fondo
    esc = cfg.get('escala', ESCALA)                       # 1.0 = encuadre original de la foto, sin acercar
    fw, fh = round(W * esc), round(H * esc)
    fg, mg = foto.resize((fw, fh), Image.LANCZOS), mask.resize((fw, fh), Image.LANCZOS)
    filas = np.where((np.array(mg)[:, fw // 2 - 250 * S: fw // 2 + 250 * S] > 128).any(1))[0]
    x0, y0 = ((W - fw) // 2 + X_DESP, CABEZA_Y - int(filas[0])) if esc != 1.0 else (0, 0)
    halo = Image.new('L', (W, H), 0); halo.paste(mg, (x0, y0)); halo = halo.filter(ImageFilter.GaussianBlur(60 * S)).point(lambda x: int(x * 0.35))
    lienzo.paste(Image.new('RGB', (W, H), (235, 245, 255)), (0, 0), halo)
    lienzo.paste(fg, (x0, y0), mg.filter(ImageFilter.GaussianBlur(1)))
    im = lienzo.convert('RGBA')
    # degradado oscuro abajo para la frase
    g = Image.linear_gradient('L').resize((W, H)).point(lambda x: int(190 * max(0, (x - 120) / 135) ** 1.2))
    neg = Image.new('RGBA', (W, H), (6, 14, 26, 255)); neg.putalpha(g); im.alpha_composite(neg)
    # frase
    capa = Image.new('RGBA', (W, H), (0, 0, 0, 0)); som = Image.new('L', (W, H), 0)
    d, ds = ImageDraw.Draw(capa), ImageDraw.Draw(som); y = Y_TIT
    for txt, col, alto in v['lineas']:
        alto *= S; f = FT(alto); bx = d.textbbox((0, 0), txt, font=f)
        while bx[2] - bx[0] > W - 90 * S: alto -= 2; f = FT(alto); bx = d.textbbox((0, 0), txt, font=f)
        x = (W - (bx[2] - bx[0])) // 2 - bx[0]
        d.text((x, y - bx[1]), txt, font=f, fill=COL[col]); ds.text((x, y - bx[1]), txt, font=f, fill=255); y += bx[3] - bx[1] + 24 * S
    sub, col = v['sub']; f = FJ(40 * S, 'Medium'); bx = d.textbbox((0, 0), sub, font=f); y += 18 * S
    d.text(((W - (bx[2] - bx[0])) // 2 - bx[0], y - bx[1]), sub, font=f, fill=COL[col]); ds.text(((W - (bx[2] - bx[0])) // 2 - bx[0], y - bx[1]), sub, font=f, fill=255)
    y_fin = y + bx[3] - bx[1]
    som = som.filter(ImageFilter.MaxFilter(9 * S - 1)).filter(ImageFilter.GaussianBlur(22 * S))
    sh = Image.new('RGBA', (W, H), (0, 0, 0, 255)); sh.putalpha(som.point(lambda x: int(x * 0.85))); im.alpha_composite(sh); im.alpha_composite(capa)
    if cfg.get('logo'):                                   # logo Novalis nítido arriba a la izquierda (como en el reel)
        lg = Image.open(os.path.join(RAIZ, 'assets/logo-azul.png')).convert('RGBA'); lw = 150 * S
        lg = lg.resize((lw, round(lw * lg.height / lg.width)), Image.LANCZOS)
        a = np.array(lg); a[..., :3] = (4, 98, 150); lg = Image.fromarray(a)
        sl = Image.new('RGBA', (W, H), (0, 0, 0, 0)); sl.paste(lg, (46 * S, 66 * S))
        sh = Image.new('RGBA', (W, H), (0, 0, 0, 255)); sh.putalpha(sl.getchannel('A').filter(ImageFilter.GaussianBlur(6 * S)).point(lambda x: int(x * 0.3)))
        im.alpha_composite(sh, (0, 2 * S)); im.alpha_composite(sl)
    out = os.path.join(sal, f'testimonio-{caso}_miniatura-{var}.png')
    im = im.convert('RGB'); im.save(out.replace('.png', '-2160.png'))
    p1 = im.resize((1080, 1920), Image.LANCZOS); p1.save(out); p1.crop((0, 285, 1080, 1635)).save(out.replace('.png', '-4x5.png'))
    print(out, '· frase hasta y =', y_fin)

if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else 'A')
