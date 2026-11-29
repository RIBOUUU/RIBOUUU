"""Son de la scene canette : ~3 s de silence, puis chaque rebond de la canette joue une note de la main droite.
Mesure 3 (la-do#-mi x2, la-re-fa# x2) puis mesure 4. Le coup de pied joue la 1re note, puis chaque rebond joue la note suivante.
Usage : python3 canette_audio.py sortie.wav"""
import sys, wave, numpy as np, librosa
SR = 48000; TRI = 0.4876; MES = 12 * TRI
T_K1 = 3.2; S0 = T_K1; NMES = 2; GAP = 4 * TRI; END = S0 + NMES * MES + (NMES - 1) * GAP + 1.0   # GAP : silence entre deux mesures
M = {3: [["A3", "C#4", "E4"]] * 2 + [["A3", "D4", "F#4"]] * 2,
     4: [["G#3", "C4", "F#4"], ["G#3", "C#4", "E4"], ["G#3", "C#4", "D#4"], ["F#3", "C4", "D#4"]]}
def piano(f, d=3.0, v=1.0):
    t = np.arange(int(d * SR)) / SR
    s = sum(np.sin(2 * np.pi * f * k * t * (1 + 0.0004 * k * k)) * np.exp(-t * (0.9 + 0.8 * k)) / k ** 1.4 for k in range(1, 9))
    s += 0.3 * np.sin(2 * np.pi * f * t) * np.exp(-t * 0.35)
    return v * s * np.minimum(1, t / 0.003)
y = np.zeros(int((END + 3) * SR))
def put(x, ts): a = int(ts * SR); m_ = min(len(x), len(y) - a); y[a:a + m_] += x[:m_]
full = y
for m, (num, groups) in enumerate(M.items()):
    y = np.zeros_like(full)
    for b, tri in enumerate(groups):
        for k, n in enumerate(tri): put(piano(librosa.note_to_hz(n), v=0.55 + 0.15 * (k == 0)), S0 + m * (MES + GAP) + (b * 3 + k) * TRI)
    if m < len(M) - 1:                                  # etouffoir : le son s'eteint pendant le silence -> on entend que la prochaine mesure vient de la canette
        a0 = int((S0 + m * (MES + GAP) + MES + 0.1) * SR); a1 = a0 + int(0.6 * SR)
        y[a0:a1] *= np.linspace(1, 0, a1 - a0); y[a1:] = 0
    full += y
y = full
y = y[:int(END * SR)]; y /= np.abs(y).max() / 0.9
fade = int(0.8 * SR); y[-fade:] *= np.linspace(1, 0, fade)
st = np.stack([y, y], 1); w = wave.open(sys.argv[1], "wb"); w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
w.writeframes((st * 32767).astype(np.int16).tobytes()); w.close(); print("ok", round(END, 2), "s")
