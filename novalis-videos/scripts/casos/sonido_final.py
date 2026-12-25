"""Diseño sonoro sintetizado para el final de marca Novalis «Esencia» (sin samples, sin créditos).
Sonidos suaves y limpios, sincronizados con la animación de final_novalis_esencia.py:
  aire que se acerca + golpe grave suave al asentarse los corchetes, apertura con brillo de la rendija,
  un tono limpio por palabra (escala ascendente), barrido y acorde cálido al formarse NOVALIS,
  destello agudo con el brillo cian y toques mínimos para los textos inferiores. Reverb de sala suave.
Uso: python3 sonido_final.py [salida.wav] [duración]
"""
import sys
import numpy as np
from scipy import signal
from scipy.io import wavfile

SR = 48000

def env_adsr(n, a, d, sus=0.0, r=None):
    """Envolvente: ataque a (s), caída exponencial d (s) hacia sus."""
    t = np.arange(n) / SR
    e = np.where(t < a, t / max(a, 1e-4), sus + (1 - sus) * np.exp(-(t - a) / d))
    return e

def ruido_filtrado(n, f_ini, f_fin, q=0.7, semilla=0):
    """Ruido rosado con paso banda cuya frecuencia central barre de f_ini a f_fin (en bloques)."""
    rng = np.random.default_rng(semilla)
    w = rng.standard_normal(n)
    b, a = [0.049922035, -0.095993537, 0.050612699, -0.004408786], [1, -2.494956002, 2.017265875, -0.522189400]
    w = signal.lfilter(b, a, w)                             # ruido rosado
    out = np.zeros(n); blo = 512; zi = None
    for i in range(0, n, blo):
        u = i / max(n - 1, 1); fc = f_ini * (f_fin / f_ini) ** u
        lo, hi = fc / (1 + 1 / (2 * q)), min(fc * (1 + 1 / (2 * q)), SR / 2 * 0.95)
        sos = signal.butter(2, [lo, hi], btype='band', fs=SR, output='sos')
        if zi is None: zi = signal.sosfilt_zi(sos) * 0
        out[i:i + blo], zi = signal.sosfilt(sos, w[i:i + blo], zi=zi)
    return out / (np.abs(out).max() + 1e-9)

def whoosh(dur, f_ini, f_fin, pico=0.7, semilla=0):
    """Aire que pasa: ruido con barrido de frecuencia y envolvente que crece hasta 'pico' (fracción) y se apaga."""
    n = int(dur * SR); x = ruido_filtrado(n, f_ini, f_fin, 1.2, semilla)
    u = np.linspace(0, 1, n)
    e = np.where(u < pico, (u / pico) ** 2.2, np.exp(-(u - pico) / (1 - pico) * 4))
    return x * e

def golpe_grave(dur=0.9, f0=90, f1=42):
    """Golpe sub suave (sin clic): seno con caída de tono."""
    n = int(dur * SR); t = np.arange(n) / SR
    f = f1 + (f0 - f1) * np.exp(-t / 0.06); fase = 2 * np.pi * np.cumsum(f) / SR
    x = np.sin(fase) * env_adsr(n, 0.008, 0.28)
    return x

def tono(freq, dur=1.4, brillo=0.35, decay=0.55):
    """Tono limpio tipo campana suave (seno + parciales tenues), ataque muy corto."""
    n = int(dur * SR); t = np.arange(n) / SR
    x = (np.sin(2 * np.pi * freq * t) + brillo * 0.5 * np.sin(2 * np.pi * freq * 2 * t) * np.exp(-t / (decay * 0.4))
         + brillo * 0.2 * np.sin(2 * np.pi * freq * 3.01 * t) * np.exp(-t / (decay * 0.25)))
    clic = ruido_filtrado(n, 3000, 3000, 1.0, int(freq)) * np.exp(-t / 0.004) * 0.15
    return (x * env_adsr(n, 0.004, decay) + clic)

def tick(dur=0.25, f=2400, semilla=3):
    """Toque mínimo: ruido muy corto y filtrado + tono breve."""
    n = int(dur * SR); t = np.arange(n) / SR
    return ruido_filtrado(n, f, f, 2.0, semilla) * np.exp(-t / 0.012) * 0.6 + np.sin(2 * np.pi * f / 2 * t) * np.exp(-t / 0.03) * 0.25

def acorde(freqs, dur, ataque=0.12, decay=1.6):
    """Acorde cálido (pad) con leve desafinado estéreo y paso bajo."""
    n = int(dur * SR); t = np.arange(n) / SR; L = np.zeros(n); R = np.zeros(n)
    for i, f in enumerate(freqs):
        L += np.sin(2 * np.pi * f * 0.998 * t + i) ; R += np.sin(2 * np.pi * f * 1.002 * t + 2 * i)
    e = env_adsr(n, ataque, decay)
    sos = signal.butter(2, 2200, fs=SR, output='sos')
    return signal.sosfilt(sos, L * e), signal.sosfilt(sos, R * e)

def destello(dur=0.9, semilla=7):
    """Brillo agudo: parciales altos con trémolo rápido y paneo de izquierda a derecha."""
    n = int(dur * SR); t = np.arange(n) / SR; rng = np.random.default_rng(semilla)
    x = np.zeros(n)
    for f in rng.uniform(3500, 9000, 14): x += np.sin(2 * np.pi * f * t + rng.uniform(0, 6)) * (0.6 + 0.4 * np.sin(2 * np.pi * rng.uniform(8, 18) * t))
    x += ruido_filtrado(n, 6000, 9000, 1.5, semilla) * 0.8
    u = np.linspace(0, 1, n); e = np.sin(np.pi * u) ** 1.5
    x = x * e / 14; pan = u
    return x * np.cos(pan * np.pi / 2) * 1.2, x * np.sin(pan * np.pi / 2) * 1.2

def reverb(x, dur=1.6, mezcla=0.22, semilla=11):
    rng = np.random.default_rng(semilla); n = int(dur * SR); t = np.arange(n) / SR
    ir = rng.standard_normal(n) * np.exp(-t / (dur / 6.9))
    ir = signal.sosfilt(signal.butter(1, 5000, fs=SR, output='sos'), ir); ir /= np.sqrt((ir ** 2).sum())
    wet = signal.fftconvolve(x, ir)[:len(x)]
    return x * (1 - mezcla) + wet * mezcla * 1.4

def mezcla(duracion=5.6):
    n = int((duracion + 0.01) * SR); L = np.zeros(n); R = np.zeros(n)
    def pon(x, t0, g=1.0, pan=0.0):
        """pan -1 izquierda .. 1 derecha (ley de potencia constante)."""
        if isinstance(x, tuple): xl, xr = x
        else:
            a = (pan + 1) * np.pi / 4; xl, xr = x * np.cos(a) * 1.414, x * np.sin(a) * 1.414
        i = int(t0 * SR); m = min(len(xl), n - i)
        if m > 0: L[i:i + m] += xl[:m] * g; R[i:i + m] += xr[:m] * g
    # 0–1,0 s: los corchetes llegan desde la cámara (aire que se acerca) y se asientan con un golpe grave suave
    pon(whoosh(1.15, 2500, 350, 0.80, 1), 0.0, 0.42, -0.25)
    pon(whoosh(1.15, 2200, 320, 0.82, 2), 0.03, 0.42, 0.25)
    pon(golpe_grave(), 0.86, 0.55)
    pon(tick(0.3, 1800, 5), 0.88, 0.10)
    # 1,15–1,6 s: se abren; la rendija de luz se enciende con un brillo suave
    pon(whoosh(0.55, 500, 1400, 0.55, 4), 1.12, 0.16)
    pon(destello(0.7, 3), 1.18, 0.22)
    # palabras: un tono limpio por palabra, en escala ascendente (Mi mayor: B4, E5, G#5)
    for t0, f in ((1.42, 493.88), (1.97, 659.25), (2.52, 830.61)):
        pon(tono(f, 1.6, 0.35, 0.5), t0, 0.20)
        pon(whoosh(0.32, 900, 2600, 0.5, int(f)), t0 - 0.05, 0.06)
    # 3,0–3,7 s: las palabras se van y los corchetes viajan a su sitio; NOVALIS llega letra a letra
    pon(whoosh(0.85, 300, 1800, 0.65, 9), 2.95, 0.30, 0.3)
    for j in range(7): pon(tick(0.2, 2600 + 120 * j, 20 + j), 3.42 + 0.06 * j, 0.035, -0.6 + 0.2 * j)
    # NOVALIS formado: acorde cálido (Emaj9) + golpe grave muy suave
    pon(acorde([82.41, 164.81, 246.94, 311.13, 369.99, 415.30], 2.6, 0.10, 1.5), 3.80, 0.16)
    pon(golpe_grave(0.8, 75, 38), 3.80, 0.35)
    pon(tono(1318.5, 1.8, 0.2, 0.9), 3.82, 0.07)
    # brillo cian recorriendo NOVALIS
    pon(destello(0.75, 12), 4.05, 0.30)
    # textos inferiores: toques mínimos
    pon(tick(0.25, 2000, 31), 3.98, 0.05); pon(tono(987.77, 1.0, 0.2, 0.35), 4.22, 0.06)
    pon(tick(0.25, 2300, 32), 4.38, 0.05, -0.2); pon(tick(0.25, 2500, 33), 4.48, 0.04, 0.2)
    L = reverb(L, 1.8, 0.24, 1); R = reverb(R, 1.8, 0.24, 2)
    # fundido final de seguridad
    f = int(0.25 * SR); L[-f:] *= np.linspace(1, 0, f); R[-f:] *= np.linspace(1, 0, f)
    st = np.stack([L, R], 1)
    return st / (np.abs(st).max() + 1e-9) * 0.89

if __name__ == '__main__':
    out = sys.argv[1] if len(sys.argv) > 1 else 'final-esencia.wav'
    dur = float(sys.argv[2]) if len(sys.argv) > 2 else 5.6
    wavfile.write(out, SR, (mezcla(dur) * 32767).astype(np.int16)); print('listo', out)
