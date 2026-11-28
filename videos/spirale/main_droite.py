"""Main droite seule, debut du 1er mouvement de la Sonate au clair de lune (mesures 1 a 5), piano synthetise.
Tempo cale sur l'enregistrement : un triolet toutes les 0,4876 s (une mesure = 12 triolets = 5,85 s)."""
import numpy as np, wave, librosa
SR = 48000; TRI = 0.4876
M = {  # mesure -> 4 temps de triolets (3 notes chacun)
  1: [["G#3", "C#4", "E4"]] * 4,
  2: [["G#3", "C#4", "E4"]] * 4,
  3: [["A3", "C#4", "E4"]] * 2 + [["A3", "D4", "F#4"]] * 2,
  4: [["G#3", "C4", "F#4"], ["G#3", "C#4", "E4"], ["G#3", "C#4", "D#4"], ["F#3", "C4", "D#4"]],   # C4 = si diese (B#3)
  5: [["G#3", "C#4", "E4"]] * 4,
}
MELODIE = [(5, 3, 0.0, "G#4", 0.75), (5, 3, 0.75, "G#4", 0.25)]   # (mesure, temps, decalage en temps, note, duree) : la melodie entre
notes = []
for m, temps in M.items():
    for b, tri in enumerate(temps):
        for k, n in enumerate(tri): notes.append(((m - 1) * 12 + b * 3 + k, n, 0.0))
t0 = 0.5
def piano(f, d=3.0, v=1.0):
    t = np.arange(int(d * SR)) / SR
    s = sum(np.sin(2 * np.pi * f * k * t * (1 + 0.0004 * k * k)) * np.exp(-t * (0.9 + 0.8 * k)) / k ** 1.4 for k in range(1, 9))
    s += 0.3 * np.sin(2 * np.pi * f * t) * np.exp(-t * 0.35)                      # resonance (pedale)
    return v * s * np.minimum(1, t / 0.003)
dur = t0 + 5 * 12 * TRI + 3; y = np.zeros(int(dur * SR))
def put(x, ts): a = int(ts * SR); m_ = min(len(x), len(y) - a); y[a:a + m_] += x[:m_]
for i, n, _ in notes: put(piano(librosa.note_to_hz(n), v=0.55), t0 + i * TRI)
for m, b, off, n, d in MELODIE: put(piano(librosa.note_to_hz(n), 3.5, v=1.0), t0 + ((m - 1) * 12 + b * 3) * TRI + off * 3 * TRI)
y /= np.abs(y).max() / 0.9; st = np.stack([y, y], 1)
w = wave.open("main_droite.wav", "wb"); w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((st * 32767).astype(np.int16).tobytes()); w.close()
print(len(notes), "notes de triolets +", len(MELODIE), "notes de melodie,", round(dur, 1), "s")
