"""Son de la scene canette + ballon (meme calendrier que canette.html).
- gros plan silencieux (INTRO), ~3 s de marche sans son
- la CANETTE joue les triolets : mesures 3, 4 et 5 (un rebond = une note), avec un silence entre chaque mesure
- il rend le ballon, la petite fille se releve, le ballon se charge, puis le BALLON fait « tin… tin » (la melodie entre)
  et enchaine les mesures 6 a 9 comme dans la vraie sonate (melodie + triolets + basse en octaves)
Usage : python3 canette_audio.py sortie.wav"""
import sys, wave, numpy as np, librosa
SR = 48000; TRI = 0.4876; MES = 12 * TRI; CYCLE = 2 * TRI; GAP = 2 * CYCLE
INTRO = 3.6
T_K1 = 3.2
T_CATCH = T_K1 + 2 * (MES + GAP) + MES + 0.35; T_STOP = T_CATCH + 2.4; T_UP = T_STOP + 0.2 + 0.8 + 0.8; T_M5 = T_UP + 1.15
CAN = [[["A3", "C#4", "E4"]] * 2 + [["A3", "D4", "F#4"]] * 2,                                  # mesure 3
       [["G#3", "C4", "F#4"], ["G#3", "C#4", "E4"], ["G#3", "C#4", "D#4"], ["F#3", "C4", "D#4"]],   # mesure 4 (C4 = si diese)
       [["G#3", "C#4", "E4"]] * 4]                                                              # mesure 5
# le ballon : mesures 6 a 9 (triolets) + melodie + basse ; en triolets depuis T_M5 (le « tin… tin » occupe les 3 premiers)
TRIP = [[["G#3", "D#4", "F#4"]] * 4,
        [["G#3", "C#4", "E4"]] * 2 + [["A3", "C#4", "F#4"]] * 2,
        [["G#3", "B3", "E4"]] * 2 + [["A3", "B3", "D#4"]] * 2,
        [["G#3", "B3", "E4"]] * 4]
MEL = [(0, 2.25, "G#4"), (2.25, 0.75, "G#4"), (3, 9, "G#4"), (12, 2.25, "G#4"), (14.25, 0.75, "G#4"), (15, 6, "G#4"), (21, 6, "A4"),
       (27, 6, "G#4"), (33, 3, "F#4"), (36, 3, "B4"), (39, 12, "E4")]
BASS = [(3, 12, ["B#1", "B#2"]), (15, 6, ["C#2", "C#3"]), (21, 6, ["F#1", "F#2"]), (27, 6, ["B1", "B2"]), (33, 6, ["B1", "B2"]), (39, 12, ["E2", "E3"])]
END = INTRO + T_M5 + (3 + 48) * TRI + 1.8
hz = lambda n: librosa.note_to_hz(n.replace("B#", "C").replace("C1", "C2") if n.startswith("B#") else n) if not n.startswith("B#") else librosa.note_to_hz("C" + str(int(n[-1]) + 1))
def piano(f, d=3.0, v=1.0, dec=1.0):
    t = np.arange(int(d * SR)) / SR
    s = sum(np.sin(2 * np.pi * f * k * t * (1 + 0.0004 * k * k)) * np.exp(-t * (0.9 + 0.8 * k) * dec) / k ** 1.4 for k in range(1, 9))
    s += 0.3 * np.sin(2 * np.pi * f * t) * np.exp(-t * 0.35 * dec)
    return v * s * np.minimum(1, t / 0.003)
y = np.zeros(int((END + 4) * SR))
def put(x, ts, buf): a = int(ts * SR); m_ = min(len(x), len(buf) - a); buf[a:a + m_] += x[:m_]
for m, groups in enumerate(CAN):                         # la canette
    b_ = np.zeros_like(y); st = INTRO + T_K1 + m * (MES + GAP)
    for b, tri in enumerate(groups):
        for k, n in enumerate(tri): put(piano(hz(n), v=0.55 + 0.15 * (k == 0)), st + (b * 3 + k) * TRI, b_)
    a0 = int((st + MES + 0.1) * SR); a1 = a0 + int(0.6 * SR); b_[a0:a1] *= np.linspace(1, 0, a1 - a0); b_[a1:] = 0   # etouffoir
    y += b_
T0 = INTRO + T_M5                                        # le ballon
for i, (u, d, n) in enumerate(MEL): put(piano(hz(n), max(3.0, d * TRI + 1.5), v=1.15), T0 + u * TRI, y)
for mi, groups in enumerate(TRIP):
    for b, tri in enumerate(groups):
        for k, n in enumerate(tri): put(piano(hz(n), v=0.42), T0 + (3 + mi * 12 + b * 3 + k) * TRI, y)
for u, d, ns in BASS:
    for n in ns: put(piano(hz(n), d * TRI + 1.5, v=0.5, dec=0.6), T0 + u * TRI, y)
y = y[:int(END * SR)]; y /= np.abs(y).max() / 0.9
fade = int(1.5 * SR); y[-fade:] *= np.linspace(1, 0, fade)
st = np.stack([y, y], 1); w = wave.open(sys.argv[1], "wb"); w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
w.writeframes((st * 32767).astype(np.int16).tobytes()); w.close(); print("ok", round(END, 2), "s ; ballon a", round(T0, 2), "s")
