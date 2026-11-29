# Beat synthétique (128 BPM) : kick, clap, charleston, basse. Coupé pendant « La vraie histoire… » pour l'effet de suspense.
# usage : python3 beat.py mots.json durée sortie.wav
import sys, json, wave, numpy as np
mots = json.load(open(sys.argv[1])); total = float(sys.argv[2]); out = sys.argv[3]
SR = 48000; BPM = 128; beat = 60 / BPM
n = int(total * SR); y = np.zeros(n)
rng = np.random.default_rng(3)
def add(sig, t):
    i = int(t * SR); j = min(n, i + len(sig))
    if i < n: y[i:j] += sig[:j - i]
def kick():
    t = np.arange(int(.32 * SR)) / SR; f = 45 + 110 * np.exp(-t * 28)
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 9) * .9
def clap():
    t = np.arange(int(.18 * SR)) / SR; s = rng.standard_normal(len(t)) * np.exp(-t * 28)
    return np.convolve(s, np.ones(6) / 6, 'same') * .35
def hat():
    t = np.arange(int(.05 * SR)) / SR; s = rng.standard_normal(len(t)); s = np.diff(s, prepend=0)
    return s * np.exp(-t * 90) * .12
def bass(freq, d):
    t = np.arange(int(d * SR)) / SR
    return np.tanh(2 * np.sin(2 * np.pi * freq * t)) * np.minimum(1, t * 60) * np.exp(-t * 2.5) * .22
K, C, Hh = kick(), clap(), hat()
notes = [55, 55, 65.4, 49]  # La, La, Do, Sol
stop_a = mots[2][0]['s'] - .05; stop_b = mots[3][0]['s']
k = 0; t = 0.0
while t < total:
    if not (stop_a <= t < stop_b):
        add(K, t)
        if k % 2 == 1: add(C, t)
        add(Hh, t + beat / 2)
        if k % 2 == 0: add(bass(notes[(k // 4) % 4], beat * 1.8), t)
    k += 1; t = k * beat
# montée (riser) juste avant la reprise
r = np.arange(int((stop_b - stop_a) * SR)) / SR
if len(r):
    s = rng.standard_normal(len(r)) * (r / r[-1]) ** 2 * .15
    add(s, stop_a)
y = y / max(1e-9, np.abs(y).max()) * .8
with wave.open(out, 'wb') as w:
    w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((y * 32767).astype(np.int16).tobytes())
print('beat ok', out)
