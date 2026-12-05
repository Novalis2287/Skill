"""
Efectos de sonido sintetizados (sin derechos de terceros) y pista de efectos sincronizada.

Estilo Novalis (copiado de la edición aprobada del reel de cepillos):
  - "flash"  : destello del freeze sticker al empezar (whoosh corto + chasquido)
  - "pop"    : aparición de pegatinas, imágenes y emojis
  - "whoosh" : cambio de escena (barrido ascendente de ruido)
  - "ding"   : nota aguda tras cada cambio de escena
  - "buzz"   : vibración del cepillo en el consejo de presión
  - "chime"  : campanilla sostenida (premio / recomendación)
  - "bell2"  : doble campana (escenas de cierre y "recuerda")
  - "phone"  : vibración de móvil (WhatsApp en el cierre)
  - "blip"   : mensaje entrante / temporizador completado
Sin música de fondo.
"""
import wave

import numpy as np

SR = 44100


def _env(n, a=0.005, d=0.3):
    t = np.arange(n) / SR
    att = np.clip(t / max(a, 1e-4), 0, 1)
    return att * np.exp(-t / max(d, 1e-4))


def _tone(freq, dur, decay, harm=((1, 1.0),), vib=0.0):
    n = int(dur * SR)
    t = np.arange(n) / SR
    s = sum(g * np.sin(2 * np.pi * freq * k * t + vib * np.sin(2 * np.pi * 5 * t)) for k, g in harm)
    return s * _env(n, 0.003, decay)


def _noise_sweep(dur, f0, f1, rising=True):
    n = int(dur * SR)
    rng = np.random.default_rng(3)
    x = rng.standard_normal(n)
    # filtro paso banda que barre (resonador de 2.º orden por muestras)
    out = np.zeros(n)
    y1 = y2 = 0.0
    for i in range(n):
        p = i / n
        f = f0 + (f1 - f0) * (p if rising else 1 - p)
        w = 2 * np.pi * f / SR
        r = 0.97
        y = x[i] * (1 - r) + 2 * r * np.cos(w) * y1 - r * r * y2
        out[i] = y
        y2, y1 = y1, y
    t = np.arange(n) / n
    shape = np.sin(np.pi * np.clip(t, 0, 1)) ** 1.5
    out = out * shape
    return out / (np.abs(out).max() + 1e-9)


def make(name):
    if name == "whoosh":
        return 0.55 * _noise_sweep(0.38, 400, 4200)
    if name == "flash":
        s = 0.5 * _noise_sweep(0.22, 1200, 6000)
        return np.concatenate([s, 0.6 * _tone(1800, 0.12, 0.03, ((1, 1), (2, .4)))])
    if name == "ding":
        return 0.40 * _tone(4000, 0.45, 0.12, ((1, 1), (2.01, .25)))
    if name == "pop":
        n = int(0.12 * SR)
        t = np.arange(n) / SR
        f = 900 * np.exp(-t * 18) + 380  # caída rápida de tono: "pop"
        ph = 2 * np.pi * np.cumsum(f) / SR
        return 0.75 * np.sin(ph) * _env(n, 0.002, 0.035)
    if name == "blip":
        return 0.45 * np.concatenate([_tone(1400, 0.08, 0.03), _tone(2100, 0.12, 0.05)])
    if name == "buzz":
        n = int(2.6 * SR)
        t = np.arange(n) / SR
        s = np.sign(np.sin(2 * np.pi * 150 * t)) * 0.5 + np.sin(2 * np.pi * 1300 * t) * 0.25
        am = 0.55 + 0.45 * (np.sin(2 * np.pi * 9 * t) > 0)
        fade = np.minimum(1, np.minimum(t / 0.05, (t[-1] - t) / 0.2))
        return 0.16 * s * am * fade
    if name == "chime":
        return 0.38 * _tone(2700, 1.6, 0.6, ((1, 1), (2.76, .35), (5.4, .12)), vib=0.6)
    if name == "bell2":
        a = _tone(1500, 0.6, 0.25, ((1, 1), (3.7, .3)))
        b = _tone(2100, 0.7, 0.3, ((1, 1), (3.7, .3)))
        out = np.zeros(int(0.85 * SR))
        out[:len(a)] += a
        k = int(0.1 * SR)
        out[k:k + len(b)] += b[:len(out) - k]
        return 0.38 * out
    if name == "phone":
        n = int(1.0 * SR)
        t = np.arange(n) / SR
        s = np.sin(2 * np.pi * 400 * t) * (np.sin(2 * np.pi * 24 * t) > -0.2)
        gate = ((t % 0.5) < 0.38).astype(float)
        return 0.22 * s * gate * np.minimum(1, (t[-1] - t) / 0.05)
    raise ValueError(name)


def build_track(events, total, path):
    """events: lista de (segundo, nombre, ganancia). Escribe un WAV estéreo con los efectos."""
    n = int((total + 3) * SR)
    track = np.zeros(n)
    cache = {}
    for t0, name, gain in events:
        if t0 < 0 or t0 > total:
            continue
        s = cache.setdefault(name, make(name))
        i = int(t0 * SR)
        j = min(n, i + len(s))
        track[i:j] += gain * s[:j - i]
    track = track[:int(total * SR)]
    peak = np.abs(track).max()
    if peak > 0.95:
        track *= 0.95 / peak
    pcm = (np.stack([track, track], 1) * 32767).astype(np.int16)
    with wave.open(str(path), "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(pcm.tobytes())
    return path
