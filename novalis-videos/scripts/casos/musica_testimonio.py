"""Música de fondo para testimonios (sintetizada, sin licencias ni créditos).

Dos propuestas, lentas y sin percusión, en un registro que no pisa la voz (se recorta 1–4 kHz):
  A «Pulso»  — pad cálido + ostinato muy suave de corcheas (minimalista): sostiene la atención
               con un movimiento constante, sin crescendos.
  B «Piano»  — piano de fieltro con arpegio lento sobre un pad casi inaudible: íntimo, emocional.

Uso (desde novalis-videos/):
  python3 scripts/casos/musica_testimonio.py A 60 salida.wav    # propuesta, duración (s), salida
"""
import sys
import numpy as np
from scipy import signal
from scipy.io import wavfile

SR = 48000
hz = lambda m: 440.0 * 2 ** ((m - 69) / 12)
# progresión en Mi mayor (notas MIDI): Emaj9 · C#m7 · Amaj9 · Bsus4 — tranquila, abierta, sin resolver del todo
ACORDES = [[40, 52, 56, 59, 63, 66], [37, 49, 56, 59, 61, 64], [45, 52, 57, 61, 64, 68], [47, 52, 54, 59, 64, 66]]


def _lp(x, f, o=2): return signal.sosfilt(signal.butter(o, f, fs=SR, output='sos'), x)
def _hp(x, f, o=2): return signal.sosfilt(signal.butter(o, f, btype='high', fs=SR, output='sos'), x)


def reverb(x, dur=3.2, mezcla=0.35, semilla=3):
    rng = np.random.default_rng(semilla); n = int(dur * SR); t = np.arange(n) / SR
    ir = _lp(rng.standard_normal(n) * np.exp(-t / (dur / 6.9)), 4000, 1); ir /= np.sqrt((ir ** 2).sum())
    return (1 - mezcla) * x + mezcla * signal.fftconvolve(x, ir)[:len(x)] * 0.6


def pad(dur, cd):
    """Pad: senos desafinados con trémolo lento y fundido entre acordes."""
    n = int(dur * SR); t = np.arange(n) / SR; L = np.zeros(n); R = np.zeros(n); xf = 1.8
    for i in range(int(np.ceil(dur / cd)) + 1):
        ac = ACORDES[i % 4]; t0 = i * cd
        env = np.clip(np.minimum((t - t0 + xf) / xf, (t0 + cd + xf - t) / xf), 0, 1) ** 1.5
        if env.max() == 0: continue
        for j, m in enumerate(ac):
            f = hz(m + 12 if j == 0 else m); g = 0.5 if j == 0 else 0.32
            trem = 1 + 0.12 * np.sin(2 * np.pi * (0.07 + 0.013 * j) * t + j)
            L += g * env * trem * (np.sin(2 * np.pi * f * 0.9985 * t) + 0.18 * np.sin(4 * np.pi * f * t))
            R += g * env * trem * (np.sin(2 * np.pi * f * 1.0015 * t + 1.3) + 0.18 * np.sin(4 * np.pi * f * t + 0.4))
    return _lp(L, 1500), _lp(R, 1500)


def nota_fieltro(f, dur=3.0, vel=1.0):
    """Nota de piano con fieltro: parciales ligeramente inarmónicos, ataque suave, brillo bajo."""
    n = int(dur * SR); t = np.arange(n) / SR; x = np.zeros(n); B = 0.0004
    for k in range(1, 9):
        fk = f * k * np.sqrt(1 + B * k * k)
        if fk > SR / 2.2: break
        x += (1 / k ** 1.6) * np.exp(-t * (0.9 + 0.55 * k)) * np.sin(2 * np.pi * fk * t + k)
    a = np.minimum(t / 0.012, 1)
    return _lp(x * a * vel, 1800 + 900 * vel)


def pulso(dur, bpm=68):
    """Ostinato de corcheas en registro medio, muy suave (quinta y novena del acorde)."""
    n = int(dur * SR); L = np.zeros(n); R = np.zeros(n); paso = 60 / bpm / 2; cd = 60 / bpm * 8
    rng = np.random.default_rng(5); k = 0; tt = 0.0
    while tt < dur:
        ac = ACORDES[int(tt // cd) % 4]; pat = [ac[3], ac[4], ac[3], ac[5]]
        m = pat[k % 4] + 12; v = (0.55 if k % 2 == 0 else 0.38) * (0.9 + 0.2 * rng.random())
        x = nota_fieltro(hz(m), 1.6, v) * np.exp(-np.arange(int(1.6 * SR)) / SR * 1.8)
        i = int(tt * SR); mm = min(len(x), n - i); p = 0.5 + 0.25 * np.sin(k * 0.7)
        L[i:i + mm] += x[:mm] * (1 - p); R[i:i + mm] += x[:mm] * p; tt += paso; k += 1
    return L, R


def arpegio(dur, bpm=60):
    """Piano: una nota por pulso (fundamental grave + arpegio abierto), con humanización leve."""
    n = int(dur * SR); L = np.zeros(n); R = np.zeros(n); b = 60 / bpm; cd = b * 8
    rng = np.random.default_rng(9); k = 0; tt = 0.0
    while tt < dur:
        ac = ACORDES[int(tt // cd) % 4]; pos = k % 8
        notas = [ac[0] + 12] if pos == 0 else []
        notas += [[ac[2], ac[3], ac[4], ac[5], ac[4], ac[3], ac[5], ac[4]][pos] + 12]
        for j, m in enumerate(notas):
            v = (0.8 if j == 0 and pos == 0 else 0.5) * (0.85 + 0.25 * rng.random())
            x = nota_fieltro(hz(m), 4.0, v); i = int((tt + rng.normal(0, 0.012)) * SR); i = max(i, 0)
            mm = min(len(x), n - i); p = 0.35 + 0.3 * (m % 12) / 12
            L[i:i + mm] += x[:mm] * (1 - p); R[i:i + mm] += x[:mm] * p
        tt += b; k += 1
    return L, R


def musica(prop, dur):
    if prop == 'A':
        pL, pR = pad(dur, 60 / 68 * 8); oL, oR = pulso(dur)
        L = 0.55 * pL + 0.9 * oL; R = 0.55 * pR + 0.9 * oR
    else:
        pL, pR = pad(dur, 60 / 60 * 8); aL, aR = arpegio(dur)
        L = 0.28 * pL + 1.0 * aL; R = 0.28 * pR + 1.0 * aR
    L, R = reverb(L, semilla=3), reverb(R, semilla=4)
    L, R = _hp(L, 70), _hp(R, 70)
    # hueco para la voz: rebaja suave de 1–4 kHz
    sos = signal.butter(2, [1000, 4000], btype='band', fs=SR, output='sos')
    L -= 0.45 * signal.sosfilt(sos, L); R -= 0.45 * signal.sosfilt(sos, R)
    x = np.stack([L, R], 1); n = len(x); t = np.arange(n) / SR
    x *= np.minimum(np.minimum(t / 2.5, 1), np.minimum((dur - t) / 3.0, 1))[:, None]   # entrada y salida suaves
    return (x / np.abs(x).max() * 0.5).astype(np.float32)


if __name__ == '__main__':
    p, d, sal = sys.argv[1], float(sys.argv[2]), sys.argv[3]
    wavfile.write(sal, SR, musica(p, d))
