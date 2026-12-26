"""Música de fondo para testimonios (sintetizada, sin licencias ni créditos).

Dos propuestas, lentas y sin percusión, en un registro que no pisa la voz (se recorta 1–4 kHz):
  A «Pulso»  — pad cálido + ostinato muy suave de corcheas (minimalista): sostiene la atención
               con un movimiento constante, sin crescendos.
  B «Piano»  — piano de fieltro con arpegio lento sobre un pad casi inaudible: íntimo, emocional.
  A1 / A2   — la A con notas aisladas de piano clásico (A1: notas sueltas; A2: motivo pregunta-respuesta).
  C «Nocturno» — piano clásico de cola, 3/4 lento: bajo + acorde y una melodía sencilla y cantable.
  D «Preludio» — piano clásico de cola: arpegio continuo y sereno, un acorde por compás.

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


# ------------------------------------------------------------------ piano clásico (propuestas C y D)
def piano(m, dur, vel=0.5, semilla=0):
    """Piano de cola sintetizado: 3 cuerdas desafinadas (batido), inarmonicidad según el registro,
    caída en dos etapas, brillo según la fuerza y golpe de martillo."""
    f = hz(m); n = int(dur * SR); t = np.arange(n) / SR; rng = np.random.default_rng(semilla + m)
    B = 0.00008 * 2 ** ((m - 48) / 18); x = np.zeros(n)
    kmax = int(min(18, (SR / 2.3) / f))
    for k in range(1, kmax + 1):
        a = (1 / k ** (1.9 - 0.8 * vel)) * (1 if k == 1 else 0.85)
        if k % 7 == 0: a *= 0.25                                   # punto de golpeo del martillo
        fk = f * k * np.sqrt(1 + B * k * k)
        d1 = 0.6 + 0.25 * k + (m - 40) * 0.04                       # caída rápida (sonido «prompt»)
        d2 = 0.18 + 0.05 * k + (m - 40) * 0.012                     # caída lenta (resonancia)
        env = 0.6 * np.exp(-t * d1) + 0.4 * np.exp(-t * d2)
        for c in (-0.9, 0.0, 0.8):                                  # tres cuerdas, ±0,9 cents
            x += a * env * np.sin(2 * np.pi * fk * (1 + c * 0.00052) * t + rng.random() * 6.28) / 3
    x *= np.minimum(t / 0.004, 1)
    ruido = rng.standard_normal(min(n, int(0.03 * SR))) * np.exp(-np.arange(min(n, int(0.03 * SR))) / SR * 160)
    x[:len(ruido)] += _lp(ruido, min(4 * f, 3000), 2) * 0.04 * vel  # golpe de martillo
    return _lp(x * vel, 2500 + 5000 * vel, 1)


def _tocar(notas, dur, ped=None):
    """notas: [(t, midi, fuerza, duración)]. Estéreo según el registro (graves izq., agudos der.)."""
    n = int(dur * SR); L = np.zeros(n); R = np.zeros(n); rng = np.random.default_rng(1)
    for i, (t0, m, v, d) in enumerate(notas):
        t0 += rng.normal(0, 0.008); x = piano(m, d + 1.2, v, i)
        rel = np.ones(len(x)); r0 = int(d * SR)
        if r0 < len(x): rel[r0:] = np.exp(-np.arange(len(x) - r0) / SR * 7)   # apagador al soltar
        x *= rel; i0 = max(int(t0 * SR), 0); mm = min(len(x), n - i0)
        if mm <= 0: continue
        p = np.clip(0.3 + (m - 36) / 60, 0.2, 0.8)
        L[i0:i0 + mm] += x[:mm] * (1 - p) * 1.2; R[i0:i0 + mm] += x[:mm] * p * 1.2
    return L, R


def nocturno(dur):
    """C «Nocturno»: 3/4 lento, bajo + acorde en la mano izquierda y una melodía sencilla y cantable."""
    bpm = 64; b = 60 / bpm; comp = b * 3
    prog = [(38, [57, 61, 66]), (43, [59, 62, 66]), (35, [57, 62, 66]), (45, [57, 61, 64]),
            (38, [57, 62, 66]), (43, [59, 62, 67]), (40, [59, 62, 67]), (45, [57, 61, 64])]   # D · G · Bm · A …
    mel = [(0, 0, 74, 3), (1, 0, 71, 1.5), (1, 1.5, 74, 1.5), (2, 0, 73, 2), (2, 2, 71, 1), (3, 0, 69, 3),
           (4, 0, 74, 2), (4, 2, 76, 1), (5, 0, 78, 3), (6, 0, 76, 1.5), (6, 1.5, 74, 1.5), (7, 0, 73, 3)]
    notas = []; nc = int(np.ceil(dur / comp))
    for c in range(nc):
        bajo, ac = prog[c % 8]; t0 = c * comp
        notas.append((t0, bajo, 0.42, comp * 0.98))
        for j in (1, 2):
            for q, m in enumerate(ac): notas.append((t0 + j * b + q * 0.012, m, 0.24, b * 0.9))
    for v in range(int(np.ceil(nc / 8))):
        for c, bt, m, d in mel:
            if v * 8 + c < nc - 1:
                t0 = (v * 8 + c) * comp + bt * b; arco = min(1, t0 / (dur * 0.85))       # evolución lenta, sin crescendo
                notas.append((t0, m, (0.40 if bt == 0 else 0.34) * (0.9 + 0.15 * arco), d * b * 0.97))
                if t0 > dur * 0.5: notas.append((t0 + 0.01, m + 12, 0.13, d * b * 0.97))   # 2.ª mitad: octava suave
    return _tocar(notas, dur)


def preludio(dur):
    """D «Preludio»: arpegio continuo y tranquilo (corcheas que suben y bajan), un acorde por compás."""
    bpm = 58; e = 60 / bpm / 2; comp = e * 8
    prog = [[36, 43, 52, 55, 60, 64], [33, 40, 48, 52, 57, 60], [29, 41, 45, 48, 53, 57], [31, 38, 47, 50, 55, 59],
            [33, 40, 48, 52, 57, 60], [28, 40, 47, 52, 55, 59], [29, 36, 45, 48, 53, 57], [31, 38, 43, 50, 53, 59]]  # C Am F G Am Em F G
    figura = [0, 1, 2, 3, 4, 5, 4, 3]
    notas = []
    for c in range(int(np.ceil(dur / comp))):
        ac = prog[c % 8]
        for k, i in enumerate(figura):
            t0 = c * comp + k * e; v = 0.40 if k == 0 else (0.30 if k == 5 else 0.24)
            arco = min(1, t0 / (dur * 0.85))
            notas.append((t0, ac[i] + 12, v * (0.9 + 0.15 * arco), comp - k * e if k < 2 else e * 2.2))
        if c * comp > dur * 0.5: notas.append((c * comp + e * 4, ac[5] + 24, 0.16, comp * 1.4))   # 2.ª mitad: voz superior
    return _tocar(notas, dur)


def gotas(dur, variante):
    """Notas aisladas de piano clásico sobre la A (mismos acordes y tempo, 68 bpm).
    A1: una nota suelta cada dos compases, notas del acorde en registro agudo, con eco de octava a veces.
    A2: un motivo de 2–3 notas cada cuatro compases que vuelve con variaciones (pregunta-respuesta);
        en la segunda mitad las notas aparecen algo más a menudo para sostener la atención."""
    b = 60 / 68; cd = b * 8; notas = []; rng = np.random.default_rng(21)
    nc = int(np.ceil(dur / cd))
    for c in range(nc):
        ac = ACORDES[c % 4]; t0 = c * cd
        if variante == 'A1':
            if c % 1 == 0 and t0 > 2:
                m = [ac[4], ac[5], ac[3], ac[5]][c % 4] + 24; d = b * 3
                notas.append((t0 + b * 2, m, 0.30, d))
                if c % 2 == 1: notas.append((t0 + b * 5.5, m - 12, 0.20, d))
        else:
            seg = t0 > dur * 0.5
            if c % 2 == 0 and t0 > 2:
                mot = [(0, ac[5] + 12), (1, ac[4] + 12), (2.5, ac[3] + 12)] if (c // 2) % 2 == 0 else \
                      [(0, ac[4] + 12), (1, ac[5] + 12), (2.5, ac[5] + 24 - 12)]
                for bt, m in mot: notas.append((t0 + b * (1 + bt), m + 12, 0.27, b * 2.5))
            elif seg: notas.append((t0 + b * 3, ac[5] + 24, 0.22, b * 3))
    return _tocar(notas, dur)


def musica(prop, dur):
    if prop in ('C', 'D'):                                 # piano clásico solo, sala con reverb larga
        L, R = nocturno(dur) if prop == 'C' else preludio(dur)
        L, R = reverb(L, 3.6, 0.32, 3), reverb(R, 3.6, 0.32, 4)
        x = np.stack([_hp(L, 45), _hp(R, 45)], 1); t = np.arange(len(x)) / SR
        x *= np.minimum(np.minimum(t / 0.6, 1), np.minimum((dur - t) / 3.0, 1))[:, None]
        return (x / np.abs(x).max() * 0.5).astype(np.float32)
    if prop in ('A', 'A1', 'A2'):
        pL, pR = pad(dur, 60 / 68 * 8); oL, oR = pulso(dur)
        L = 0.55 * pL + 0.9 * oL; R = 0.55 * pR + 0.9 * oR
        if prop != 'A':                                    # notas aisladas de piano clásico por encima
            gL, gR = gotas(dur, prop); k = 0.42 * max(np.abs(L).max(), 1e-9) / max(np.abs(gL).max(), 1e-9)
            L = L + k * gL; R = R + k * gR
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
