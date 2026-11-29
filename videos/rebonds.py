"""Rebonds : 3 essais, même chemin en 10 étapes (toit, cheminée, antenne, mur, trampoline, branche,
corde à linge, toboggan, planche bascule, poubelle). Essai 1 raté à l'étape 4, essai 2 à l'étape 9, essai 3 réussi.
Usage : python3 rebonds.py sortie.mp4   (FPS=60 pour la version finale, PREVIEW=t1,t2,... pour des images fixes)
"""
import sys, os, math, subprocess, random
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from multiprocessing import Pool

OUT = sys.argv[1] if len(sys.argv) > 1 else "rebonds.mp4"
W, H = 1080, 1920
SS = 2                                  # suréchantillonnage (anticrénelage)
FPS = int(os.environ.get("FPS", "30"))
U = W / 540                             # pixels de sortie par unité monde (zoom 1)
GY = 880                                # niveau du sol
R = 9                                   # rayon de la balle
Z0, CY0 = 1.25, 590                     # cadrage normal
FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
random.seed(4)

# ============================== trajectoire ==============================
def lerp(a, b, s): return a + (b - a) * s
def arc(p0, p1, h):
    return lambda s: (lerp(p0[0], p1[0], s), lerp(p0[1], p1[1], s) - 4 * h * s * (1 - s))
def sub(f, s0, s1): return lambda u: f(s0 + (s1 - s0) * u)
def press(p, d): return lambda u: (p[0], p[1] + d * math.sin(math.pi * u))
def roll(p0, p1, ease=lambda u: u): return lambda u: (lerp(p0[0], p1[0], ease(u)), lerp(p0[1], p1[1], ease(u)))

RIM = (1635, 761); RX, RY = 37, 9
def rimpos(phi): return (RIM[0] + RX * math.cos(phi), RIM[1] + RY * math.sin(phi))

H0 = (96, 760)
C1 = (164, 484); C2 = (300, 391); C3 = (350, 311); C4 = (553, 633)
C5 = (730, 806); C6 = (830, 446); C7 = (1060, 593); C8 = (1267, 663); C8b = (1382, 824)
STATIONS = {1: C1, 2: C2, 3: C3, 4: C4, 5: C5, 6: C6, 7: C7, 8: C8, 9: (1414, 836), 10: (1635, 770)}
NAMES = {1: "TOIT", 2: "CHEMINÉE", 3: "ANTENNE", 4: "MUR", 5: "TRAMPOLINE", 6: "BRANCHE",
         7: "CORDE", 8: "TOBOGGAN", 9: "BASCULE", 10: "POUBELLE"}

def S(fn, dur, snd=None, st=None, tag=None, ghost=None, slow=False):
    return dict(fn=fn, dur=dur, snd=snd, st=st, tag=tag, ghost=ghost, slow=slow)

A_wall = arc(C3, C4, 170); A_wallF = arc(C3, (549, 652), 170)
COMMON = [S(arc(H0, C1, 110), 0.75, "whoosh"),
          S(arc(C1, C2, 60), 0.45, "tile", 1),
          S(arc(C2, C3, 50), 0.40, "brick", 2)]
FAIL1 = COMMON + [S(A_wallF, 1.05, "ping", 3),
                  S(arc((549, 652), (528, 871), 12), 0.45, "tok", None, "fail"),
                  S(arc((528, 871), (510, 871), 14), 0.25, "poc"),
                  S(roll((510, 871), (500, 871), lambda u: 1 - (1 - u) ** 2), 0.35, "poc2")]

def middle(pv):   # étapes 4 à 9 (pv = abscisse du pivot de la bascule)
    c9 = (pv - 66, 836) if pv < 1485 else (pv - 76, 834)
    return [S(arc(C4, C5, 90), 0.60, "graze", 4),
            S(press(C5, 20), 0.14, "boing", 5, "tramp"),
            S(arc(C5, C6, 320), 1.00),
            S(press(C6, 10), 0.12, "branch", 6, "branch"),
            S(arc(C6, C7, 70), 0.65),
            S(press(C7, 32), 0.18, "twang", 7, "line"),
            S(arc(C7, C8, 120), 0.60),
            S(roll(C8, C8b, lambda u: u * u * 0.6 + u * 0.4), 0.70, "slide", 8),
            S(arc(C8b, c9, 6), 0.15)], c9

M2, c9_2 = middle(1480)
FAIL2 = COMMON + [S(A_wall, 1.05, "ping", 3)] + M2 + [
    S(roll(c9_2, (c9_2[0] + 2, 855)), 0.10, "clonk", 9, "slam"),
    S(arc((c9_2[0] + 2, 855), rimpos(math.pi), 110), 0.85),
    S(lambda u: rimpos(math.pi + 3 * math.pi * (u * 0.75 + 0.25 * u * u)), 1.0, "rim", None, "rimroll"),
    S(arc(rimpos(0), (1712, 871), 8), 0.40, "poc", None, "fail"),
    S(arc((1712, 871), (1745, 871), 22), 0.30, "poc2"),
    S(roll((1745, 871), (1785, 871), lambda u: 1 - (1 - u) ** 2), 0.8)]

# essai 3 : même chemin, ralentis aux deux endroits de l'échec (le fantôme rouge rejoue l'échec)
M3, c9_3 = middle(1490)
A_slam3 = arc((c9_3[0] + 2, 870), rimpos(math.pi), 250)
A_ghost9 = arc((c9_3[0] + 2, 870), rimpos(math.pi), 110)
SUCC = COMMON + [S(sub(A_wall, 0, 0.72), 1.05 * 0.72, "ping", 3),
                 S(sub(A_wall, 0.72, 1), 1.25, None, None, "slow4", sub(A_wallF, 0.72, 1), True),
                 S(sub(M3[0]["fn"], 0, 0.3), 0.9, "graze", 4, "slow4", None, True),
                 S(sub(M3[0]["fn"], 0.3, 1), 0.6 * 0.7)] + M3[1:] + [
    S(roll(c9_3, (c9_3[0] + 2, 870)), 0.55, "clonk", 9, "slam", None, True),
    S(sub(A_slam3, 0, 0.45), 1.45, "launch", None, "slow9", sub(A_ghost9, 0, 0.45), True),
    S(sub(A_slam3, 0.45, 1), 0.55),
    S(lambda u: rimpos(math.pi + 0.10 * math.sin(u * math.pi * 5) * (1 - u)), 1.0, "rimtap", None, "teeter"),
    S(lambda u: (lerp(rimpos(math.pi)[0], RIM[0] - 4, u), RIM[1] - 10 * math.sin(math.pi * u * 0.6) + 40 * u * u), 0.40, None, None, "fallin"),
    S(lambda u: (RIM[0] - 4, RIM[1] + 40), 0.6, None, 10, "inside")]

def prep(path):
    t = 0
    for sg in path: sg["t0"] = t; t += sg["dur"]
    return t
DUR1, DUR2, DUR3 = prep(FAIL1), prep(FAIL2), prep(SUCC)

def ball_at(path, tl):
    for sg in path:
        if tl < sg["t0"] + sg["dur"]:
            u = max(0.0, (tl - sg["t0"]) / sg["dur"])
            g = sg["ghost"](u) if sg["ghost"] else None
            return sg["fn"](u), sg, u, g
    sg = path[-1]; return sg["fn"](1.0), sg, 1.0, None

# ============================== scénario (temps global) ==============================
T_INTRO = 3.0
T1 = 3.0; REL1 = 3.75
T2 = REL1 + DUR1 + 1.9; REL2 = T2 + 0.75
END2 = REL2 + DUR2; T_KNEEL = END2 + 1.35
T3 = T_KNEEL + 2.1; T_PUSH0, T_PUSH1 = T3 + 0.55, T3 + 1.45; T3C = T3 + 2.2; REL3 = T3C + 0.75
END3 = REL3 + DUR3; T_CLAC = END3 - 0.45; T_BACK = T_CLAC + 0.55; T_TURN = T_BACK + 0.45; T_JUMP = T_TURN + 0.3
TOTAL = T_JUMP + 3.6
ATT = [(T1, REL1, FAIL1, DUR1), (T2, REL2, FAIL2, DUR2), (T3C, REL3, SUCC, DUR3)]

def attempt_of(t):
    if t < T1: return None
    if t < T2: return 0
    if t < T3: return 1
    return 2

def ball_state(t):
    a = attempt_of(t)
    if a is None: return None
    _, rel, path, dur = ATT[a]
    if a == 2 and t < T3C: return None
    if t < rel: return "held"
    return ball_at(path, t - rel)

def hits(a):
    _, rel, path, _ = ATT[a]
    return {sg["tag"]: rel + sg["t0"] for sg in path if sg["tag"]}

HITS = [hits(i) for i in range(3)]
def station_times(a):
    _, rel, path, _ = ATT[a]
    return [(rel + sg["t0"], sg["st"]) for sg in path if sg["st"]]

# ============================== caméra ==============================
def cam_target(t):
    """(x, y, zoom, raideur) visés ; raideur None = coupe franche."""
    if t < T_INTRO:
        u = min(1, max(0, (t - 0.25) / 2.45)); u = u * u * (3 - 2 * u)
        return lerp(240, 1600, u), 560, 0.95, None
    a = attempt_of(t)
    st = ball_state(t)
    if a == 0:
        if t < REL1 + 0.15: return 245, CY0, Z0, None if t < T1 + 0.05 else 8
        if t < REL1 + DUR1 + 0.25: return max(245, st[0][0]), CY0, Z0, 5
        return 235, CY0, Z0, 3
    if a == 1:
        if t < T2 + 0.05: return 245, CY0, Z0, None
        if t < REL2 + 0.15: return 245, CY0, Z0, 8
        if t < END2 + 0.25:
            return min(1630, max(245, st[0][0] + 40)), CY0, Z0, 6
        if t < T_KNEEL - 0.25: return 1630, CY0, Z0, 6
        return 245, CY0, Z0, None
    # essai 3
    if t < T3C: return 1460, 760, 1.65, None
    if t < REL3 + 0.15: return 245, CY0, Z0, None if t < T3C + 0.05 else 8
    if t < T_CLAC + 0.5:
        pos, sg, u, _ = st
        if sg["tag"] == "slow4": return 560, 600, 1.65, 4
        if sg["tag"] in ("slam", "slow9"): return 1500, 720, 1.4, 4
        if sg["tag"] in ("teeter", "fallin", "inside"): return 1625, 740, 1.75, 4
        return min(1630, max(245, pos[0] + 40)), CY0, Z0, 5
    if t < T_BACK: return 1625, 740, 1.75, 4
    return 200, 560, 1.25, None

def build_cam():
    n = int(TOTAL * FPS) + 2
    cam = np.zeros((n, 3)); cur = None
    for i in range(n):
        t = i / FPS
        x, y, z, k = cam_target(t)
        if cur is None or k is None: cur = np.array([x, y, z], float)
        else:
            a = 1 - math.exp(-k / FPS)
            cur = cur + (np.array([x, y, z]) - cur) * a
        cam[i] = cur
    return cam

# ============================== sons (synthèse) ==============================
SR = 44100
def env(n, a, d): t = np.arange(n) / SR; return np.minimum(1, t / max(a, 1e-4)) * np.exp(-t / d)
def tone(f, dur, d, a=0.002, harm=((1, 1),)):
    n = int(dur * SR); t = np.arange(n) / SR
    return sum(w * np.sin(2 * np.pi * f * k * t) for k, w in harm) * env(n, a, d)
def noise(dur, d, lp=0.5):
    n = int(dur * SR); x = np.random.randn(n)
    y = np.zeros(n); acc = 0
    for i in range(n): acc = acc + lp * (x[i] - acc); y[i] = acc
    return y / (np.abs(y).max() + 1e-9) * env(n, 0.001, d)
def sweep(f0, f1, dur, d, vib=0):
    n = int(dur * SR); t = np.arange(n) / SR
    f = f0 + (f1 - f0) * (t / dur) + vib * np.sin(2 * np.pi * 18 * t) * f0
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * env(n, 0.003, d)
_pc = {}
def pluck(f, dur, damp=0.996):
    key = (round(f, 2), dur, damp)
    if key in _pc: return _pc[key]
    _pc[key] = _pluck(f, dur, damp); return _pc[key]
def _pluck(f, dur, damp):
    n = int(dur * SR); p = max(2, int(SR / f)); buf = np.random.uniform(-1, 1, p); out = np.zeros(n)
    for i in range(n):
        out[i] = buf[i % p]; buf[i % p] = damp * 0.5 * (buf[i % p] + buf[(i + 1) % p])
    return out

def mx(*a):
    n = max(len(x) for x in a); o = np.zeros(n)
    for x in a: o[:len(x)] += x
    return o
np.random.seed(3)
SND = {
    "whoosh": noise(0.35, 0.12, 0.08) * 0.5,
    "tile": mx(tone(850, 0.15, 0.03, harm=((1, 1), (2.3, .5))) * .6, noise(0.1, 0.02, .6) * .3),
    "brick": mx(tone(320, 0.2, 0.05, harm=((1, 1), (1.6, .4))) * .8, noise(0.1, 0.02, .4) * .3),
    "ping": tone(1900, 0.9, 0.25, harm=((1, 1), (1.42, .6), (2.76, .3))) * .45,
    "graze": mx(noise(0.18, 0.05, .7) * .5, tone(600, .1, .02) * .3),
    "tok": mx(tone(260, 0.15, 0.04) * .7, noise(.06, .015, .5) * .3),
    "poc": mx(tone(150, 0.25, 0.06, harm=((1, 1), (2, .3))) * 1.0, noise(.08, .02, .3) * .3),
    "poc2": tone(170, 0.18, 0.04) * .5,
    "boing": sweep(140, 420, 0.5, 0.25, 0.06) * .7,
    "branch": mx(noise(.25, .07, .35) * .5, tone(210, .25, .08, harm=((1, 1), (2.4, .4))) * .5),
    "twang": pluck(110, 0.8, 0.997) * .6,
    "slide": noise(0.8, 0.5, 0.05) * np.linspace(0.2, 1, int(.8 * SR)) * .5,
    "clonk": mx(tone(180, 0.3, 0.07, harm=((1, 1), (2.7, .5))) * 1.0, noise(.08, .02, .4) * .4),
    "launch": sweep(300, 900, 0.4, 0.2) * .35,
    "rim": tone(520, 1.1, 0.5, harm=((1, 1), (2.4, .5), (3.9, .3))) * .4 * (0.6 + 0.4 * np.sin(np.arange(int(1.1 * SR)) / SR * 2 * np.pi * 9)),
    "rimtap": tone(540, 0.4, 0.12, harm=((1, 1), (2.4, .5))) * .4,
    "clac": mx(noise(0.12, 0.025, .8) * .9, tone(380, .2, .05, harm=((1, 1), (2.2, .5))) * .7),
    "thud": mx(tone(90, 0.3, 0.08) * .9, noise(.1, .03, .2) * .4),
    "laugh": np.concatenate([np.concatenate([sweep(2600, 3300, 0.09, 0.05), np.zeros(int(0.05 * SR))]) for _ in range(6)]) * .35,
    "pop": noise(0.06, 0.015, .9) * .4,
    "badge": tone(1320, 0.12, 0.05, harm=((1, 1), (2, .3))) * .25,
    "title": sweep(500, 1000, 0.25, 0.12) * .3,
    "fail": tone(196, 0.5, 0.2, harm=((1, 1), (1.5, .3))) * .25,
}
def fanfare():
    seq = [(523, 0), (659, .12), (784, .24), (1047, .36)]
    out = np.zeros(int(1.4 * SR))
    for f, st in seq:
        s = mx(pluck(f, 1.0, 0.998) * .5, tone(f, 1.0, .3, harm=((1, 1), (2, .3))) * .2)
        i = int(st * SR); out[i:i + len(s)] += s[:len(out) - i]
    return out
SND["fanfare"] = fanfare()

def build_audio():
    n = int((TOTAL + 0.5) * SR); mix = np.zeros(n)
    def add(t, name, g=1.0):
        s = SND[name] * g; i = int(t * SR)
        if 0 <= i < n: mix[i:i + len(s)] += s[:n - i]
    # présentation du parcours
    for k in range(1, 11): add(badge_time(k), "badge", 1 + k * 0.05)
    for (ts, rel, path, _), a in zip(ATT, range(3)):
        add(ts, "title")
        for sg in path:
            if sg["snd"]: add(rel + sg["t0"], sg["snd"])
    add(REL1 + DUR1 - 0.6, "fail"); add(T_KNEEL, "thud"); add(T_KNEEL + 0.35, "laugh")
    add(T_PUSH0 + 0.2, "tok", .5); add(T_CLAC, "clac"); add(T_JUMP, "fanfare")
    for k in range(5): add(T_JUMP + 0.05 + k * 0.12, "pop")
    # tambour de tension pendant les ralentis de l'essai 3
    for tag in ("slow4", "slow9", "teeter"):
        segs = [sg for sg in SUCC if sg["tag"] == tag]
        t0 = REL3 + segs[0]["t0"]; t1 = REL3 + segs[-1]["t0"] + segs[-1]["dur"]
        tt = t0
        while tt < t1:
            add(tt, "poc2", 0.25); tt += 0.07
    # musique légère (accords pincés), coupée pendant le silence de l'essai 2 et les ralentis
    chords = [(196, 247, 294), (220, 262, 330), (175, 220, 262), (196, 247, 294)]
    music = np.zeros(n); beat = 60 / 112; t = 0.0; k = 0
    while t < TOTAL:
        ch = chords[(k // 4) % 4]
        for j, f in enumerate(ch):
            s = pluck(f * (2 if k % 2 else 1), 0.6, 0.995) * 0.16
            i = int((t + j * 0.03) * SR); music[i:i + len(s)] += s[:n - i]
        t += beat / 2; k += 1
    tt = np.arange(n) / SR; g = np.ones(n)
    def mute(a, b, f=0.15): g[:] = np.minimum(g, np.clip(np.maximum((a - tt) / f, (tt - b) / f), 0, 1))
    mute(REL2 + DUR2 - 1.5, T_KNEEL + 0.1)
    for tag in ("slow4", "slow9"):
        segs = [sg for sg in SUCC if sg["tag"] == tag]
        mute(REL3 + segs[0]["t0"], REL3 + segs[-1]["t0"] + segs[-1]["dur"])
    mute(REL3 + [sg for sg in SUCC if sg["tag"] == "teeter"][0]["t0"], T_JUMP - 0.05)
    mix += music * g
    mix = np.tanh(mix * 0.9) * 0.8
    st = np.stack([mix, mix], 1)
    return (st * 32767).astype(np.int16)

# ============================== dessin ==============================
SKY0, SKY1 = (120, 190, 245), (205, 235, 255)
GRASS, GRASS2, DIRT = (110, 190, 80), (90, 165, 65), (120, 85, 55)

def badge_time(k): return 0.25 + 2.45 * (k - 0.6) / 10

class Ctx:
    def __init__(self, img, cam):
        self.d = ImageDraw.Draw(img); self.cx, self.cy, self.z = cam; self.k = U * self.z * SS
    def P(self, x, y): return ((x - self.cx) * self.k + W * SS / 2, (y - self.cy) * self.k + H * SS / 2)
    def L(self, v): return v * self.k
    def poly(self, pts, fill, outline=None, w=0):
        self.d.polygon([self.P(*p) for p in pts], fill=fill, outline=outline, width=int(self.L(w)) if w else 1)
    def rect(self, x0, y0, x1, y1, fill, outline=None, w=0):
        a = self.P(x0, y0); b = self.P(x1, y1)
        self.d.rectangle([a, b], fill=fill, outline=outline, width=max(1, int(self.L(w))) if outline else 0)
    def circ(self, x, y, r, fill=None, outline=None, w=0):
        cx, cy = self.P(x, y); rr = self.L(r)
        self.d.ellipse([cx - rr, cy - rr, cx + rr, cy + rr], fill=fill, outline=outline, width=max(1, int(self.L(w))) if outline else 0)
    def ell(self, x, y, rx, ry, fill=None, outline=None, w=0):
        cx, cy = self.P(x, y)
        self.d.ellipse([cx - self.L(rx), cy - self.L(ry), cx + self.L(rx), cy + self.L(ry)], fill=fill, outline=outline, width=max(1, int(self.L(w))) if outline else 0)
    def line(self, pts, fill, w, joint="curve"):
        self.d.line([self.P(*p) for p in pts], fill=fill, width=max(1, int(self.L(w))), joint=joint)
        r = self.L(w) / 2
        for p in (pts[0], pts[-1]):
            x, y = self.P(*p); self.d.ellipse([x - r, y - r, x + r, y + r], fill=fill)

def rot(p, c, a):
    s, co = math.sin(a), math.cos(a); x, y = p[0] - c[0], p[1] - c[1]
    return (c[0] + x * co - y * s, c[1] + x * s + y * co)

def damp(dt, amp, period, tau):
    if dt < 0: return 0.0
    return amp * math.exp(-dt / tau) * math.sin(2 * math.pi * dt / period)

def last_hit(t, tag):
    a = attempt_of(t)
    if a is None: return None
    return HITS[a].get(tag)

def draw_sky(img, cam):
    d = ImageDraw.Draw(img); cx, cy, z = cam
    for i, (x, y, s) in enumerate([(200, 150, 1.0), (700, 90, 1.3), (1150, 170, 0.9), (1600, 110, 1.1), (-200, 120, 1.0), (2000, 160, 1)]):
        px = ((x - cx * 0.4) * U * z * 0.8 + W / 2) * SS; py = ((y - cy * 0.6) * U * z * 0.8 + H / 2) * SS - 300 * SS * (z - 0.8)
        for ox, oy, r in [(0, 0, 40), (40, 10, 32), (-38, 12, 28), (15, -18, 30)]:
            rr = r * s * U * z * SS * 0.8
            d.ellipse([px + ox * s * U * z * SS * .8 - rr, py + oy * s * U * z * SS * .8 - rr, px + ox * s * U * z * SS * .8 + rr, py + oy * s * U * z * SS * .8 + rr], fill=(250, 252, 255))

def draw_world(c, t, cam):
    # collines lointaines (parallaxe légère dessinée en coordonnées monde décalées)
    for base, col, amp, per, par in [(700, (150, 205, 150), 60, 420, 0.5), (760, (130, 195, 120), 40, 300, 0.3)]:
        pts = []
        for x in range(-1000, 2800, 40):
            xx = x + c.cx * par
            pts.append((xx, base - amp * (0.5 + 0.5 * math.sin(x / per * 2 * math.pi))))
        pts += [(2800 + c.cx * par, GY + 10), (-1000 + c.cx * par, GY + 10)]
        c.poly(pts, col)
    # sol
    c.rect(-1500, GY, 3500, 2400, DIRT)
    c.rect(-1500, GY, 3500, GY + 22, GRASS)
    for x in range(-600, 2600, 23):
        c.poly([(x, GY + 2), (x + 4, GY - 9 - (x * 7) % 6), (x + 8, GY + 2)], GRASS2)
    # ---------- maison ----------
    c.rect(120, 560, 360, GY, (238, 214, 170), (120, 90, 60), 2)
    c.rect(160, 600, 215, 660, (150, 205, 240), (255, 255, 255), 4)
    c.rect(265, 600, 320, 660, (150, 205, 240), (255, 255, 255), 4)
    c.rect(160, 720, 215, 780, (150, 205, 240), (255, 255, 255), 4)
    c.rect(262, 760, 312, GY, (150, 80, 50), (110, 60, 35), 2)
    c.circ(302, 822, 3, (240, 200, 60))
    c.rect(285, 395, 315, 480, (170, 70, 55), (110, 45, 35), 2)       # cheminée
    c.rect(280, 388, 320, 402, (150, 60, 45), (110, 45, 35), 2)
    c.poly([(100, 560), (240, 420), (380, 560)], (200, 70, 55), (130, 40, 30), 3)   # toit
    for i in range(1, 6):
        y = 420 + i * 23
        c.line([(240 - (y - 420), y), (240 + (y - 420), y)], (170, 55, 45), 1.5)
    # antenne (vibre après le choc)
    hb = last_hit_station(t, 3); wob = damp(t - hb, 0.12, 0.18, 0.35) if hb else 0
    base = (365, 548); top = rot((365, 300), base, wob)
    c.line([base, top], (90, 90, 100), 4)
    for y, hw in [(320, 25), (340, 18), (358, 12)]:
        m = rot((365, y), base, wob)
        a = rot((365 - hw, y), base, wob); b = rot((365 + hw, y), base, wob)
        c.line([a, b], (90, 90, 100), 3)
    # ---------- mur du voisin ----------
    c.rect(560, 640, 600, GY, (175, 95, 70), (120, 60, 45), 2)
    for row, y in enumerate(range(640, GY, 16)):
        c.line([(560, y), (600, y)], (130, 70, 50), 1)
        for x in range(560 + (row % 2) * 10, 600, 20):
            c.line([(x, y), (x, min(GY, y + 16))], (130, 70, 50), 1)
    c.rect(556, 634, 604, 642, (150, 150, 150), (110, 110, 110), 1)
    # ---------- trampoline ----------
    ht = last_hit(t, "tramp")
    dep = 0.0
    st = ball_state(t)
    if st not in (None, "held") and st[1]["tag"] == "tramp": dep = 20 * math.sin(math.pi * st[2])
    elif ht: dep = damp(t - ht - 0.14, -6, 0.16, 0.2)
    for x in (668, 792): c.line([(x, 815), (x - 8 if x < 700 else x + 8, GY)], (60, 60, 70), 5)
    c.line([(660, 815), (730, 815 + dep), (800, 815)], (40, 40, 50), 4, None)
    c.ell(730, 815, 72, 6, None, (40, 110, 200), 3)
    c.line([(660, 815), (800, 815)], (40, 110, 200), 3) if dep == 0 else None
    # ---------- arbre ----------
    c.poly([(925, GY), (935, 380), (962, 380), (975, GY)], (125, 85, 50), (90, 60, 35), 2)
    hbr = last_hit(t, "branch"); bend = 0.0
    if st not in (None, "held") and st[1]["tag"] == "branch": bend = 10 * math.sin(math.pi * st[2])
    elif hbr: bend = damp(t - hbr - 0.12, -5, 0.22, 0.25)
    for (x, y, r, col) in [(950, 300, 120, (70, 150, 60)), (870, 260, 80, (80, 165, 70)), (1030, 270, 85, (75, 158, 65)),
                           (950, 210, 90, (85, 170, 75)), (900, 340, 70, (70, 150, 60)), (1010, 350, 70, (65, 145, 58))]:
        c.circ(x, y, r, col)
    tip = (785, 452 + bend * 1.3); mid = (830, 455 + bend)
    c.line([(935, 470), (880, 463 + bend * 0.5), mid, tip], (125, 85, 50), 9)
    c.circ(tip[0] - 4, tip[1] - 6, 9, (85, 170, 75)); c.circ(800, 445 + bend, 7, (80, 165, 70))
    # ---------- corde à linge ----------
    c.rect(1155, 580, 1165, GY, (150, 110, 70), (100, 75, 45), 1)
    c.rect(1140, 576, 1180, 584, (150, 110, 70), (100, 75, 45), 1)
    hl = last_hit(t, "line"); sag = 0.0
    if st not in (None, "held") and st[1]["tag"] == "line": sag = 32 * math.sin(math.pi * st[2])
    elif hl: sag = damp(t - hl - 0.18, -10, 0.3, 0.3)
    A, B, Mx = (962, 590), (1160, 590), 1060
    def liney(x):
        if x < Mx: return A[1] + (12 + sag) * (x - A[0]) / (Mx - A[0])
        return B[1] + (12 + sag) * (B[0] - x) / (B[0] - Mx)
    c.line([A, (Mx, 602 + sag), B], (240, 240, 240), 2, None)
    for x, col, kind in [(990, (230, 80, 80), "shirt"), (1125, (80, 130, 230), "sock"), (1140, (250, 200, 60), "sock")]:
        y = liney(x)
        if kind == "shirt":
            c.poly([(x - 14, y), (x + 14, y), (x + 20, y + 10), (x + 12, y + 12), (x + 12, y + 38), (x - 12, y + 38), (x - 12, y + 12), (x - 20, y + 10)], col)
        else:
            c.poly([(x - 5, y), (x + 5, y), (x + 5, y + 22), (x + 12, y + 28), (x + 10, y + 33), (x - 5, y + 30)], col)
        c.rect(x - 2, y - 4, x + 2, y + 4, (200, 170, 120))
    # ---------- toboggan ----------
    for x in (1200, 1225):
        c.line([(x, GY), (x, 640)], (230, 60, 60), 4)
    for y in range(660, GY, 30): c.line([(1200, y), (1225, y)], (230, 60, 60), 3)
    c.rect(1196, 636, 1244, 644, (230, 60, 60))
    c.poly([(1240, 640), (1384, 842), (1384, 850), (1236, 646)], (250, 200, 50), (200, 150, 30), 2)
    c.line([(1376, 846), (1376, GY)], (230, 60, 60), 4)
    c.line([(1236, 632), (1380, 834)], (250, 210, 80), 3)

def last_hit_station(t, k):
    a = attempt_of(t)
    if a is None: return None
    for ts, s in station_times(a):
        if s == k and ts <= t: return ts
    return None

def seesaw_state(t):
    pv = 1480.0
    if t >= T_PUSH0: pv = 1480 + 10 * min(1, max(0, (t - T_PUSH0) / (T_PUSH1 - T_PUSH0)))
    th0 = math.radians(13); th = th0
    a = attempt_of(t)
    if a in (1, 2):
        hs = HITS[a].get("slam")
        if hs and t >= hs and not (a == 2 and t < T3C):
            target = math.radians(-2 if a == 1 else -13)
            dd = 0.10 if a == 1 else 0.55
            u = min(1, (t - hs) / dd); th = lerp(th0, target, u * u)
    return pv, th

def draw_seesaw(c, t):
    pv, th = seesaw_state(t)
    c.poly([(pv - 14, GY), (pv, 862), (pv + 14, GY)], (110, 110, 120), (70, 70, 80), 2)
    a = (pv - 82 * math.cos(th), 862 - 82 * math.sin(th)); b = (pv + 82 * math.cos(th), 862 + 82 * math.sin(th))
    c.line([a, b], (170, 110, 60), 7)
    c.line([(a[0], a[1] - 2), (b[0], b[1] - 2)], (200, 140, 80), 2)

def draw_can_back(c, t):
    c.ell(1635, 770, 38, 9, (40, 50, 45))

def lid_angle(t):
    if t < T_CLAC - 0.25 or attempt_of(t) != 2 or t < T3C: return -1.75
    u = min(1, (t - (T_CLAC - 0.25)) / 0.25)
    return lerp(-1.75, 0, u * u)

def draw_can_front(c, t):
    body = [(1597, 770), (1673, 770), (1667, GY), (1603, GY)]
    c.poly(body, (90, 130, 100), (50, 80, 60), 2)
    for x in (1612, 1626, 1640, 1654):
        c.line([(x, 785), (x + (x - 1635) * -0.02, GY - 10)], (70, 110, 85), 3)
    c.d.arc([*c.P(1597, 761), *c.P(1673, 779)], 0, 180, fill=(60, 95, 75), width=max(1, int(c.L(4))))
    c.d.arc([*c.P(1597, 761), *c.P(1673, 779)], 180, 360, fill=(110, 150, 120), width=max(1, int(c.L(3))))
    # couvercle articulé à l'arrière-droite
    ang = lid_angle(t); hinge = (1674, 766)
    pts = [(1674 - 80 * i / 12, 766 - 12 * math.sin(math.pi * i / 12)) for i in range(13)] + [(1594, 770), (1674, 770)]
    c.poly([rot(p, hinge, ang) for p in pts], (100, 145, 110), (50, 80, 60), 2)
    hd = rot((1634, 752), hinge, ang); c.circ(hd[0], hd[1], 4, (60, 90, 70))

def draw_ball(c, x, y, spin, ghost=False):
    if ghost:
        c.circ(x, y, R, None, (230, 40, 40), 2.2)
        return
    c.ell(x, GY + 1, R * 0.9 * max(0.2, 1 - (GY - y) / 500), 2.5 * max(0.2, 1 - (GY - y) / 500), (70, 120, 50))
    c.circ(x, y, R, (240, 90, 40), (150, 40, 20), 1.2)
    a = spin
    c.line([(x - R * 0.8 * math.cos(a), y - R * 0.8 * math.sin(a)), (x + R * 0.8 * math.cos(a), y + R * 0.8 * math.sin(a))], (255, 230, 200), 2)
    c.circ(x - 3, y - 3, 2.4, (255, 190, 150))

# ---------- le héros ----------
POSES = {
    "idle":    dict(hip=(0, -48), neck=(0, -90), head=(2, -110), eF=(10, -70), hF=(14, -50), eB=(-10, -70), hB=(-14, -50), kF=(6, -24), fF=(8, 0), kB=(-6, -24), fB=(-10, 0)),
    "windup":  dict(hip=(0, -48), neck=(-4, -89), head=(-6, -109), eF=(14, -74), hF=(24, -84), eB=(-18, -78), hB=(-30, -96), kF=(10, -24), fF=(16, 0), kB=(-8, -24), fB=(-14, 0)),
    "release": dict(hip=(2, -48), neck=(8, -89), head=(12, -108), eF=(-4, -70), hF=(-12, -56), eB=(18, -102), hB=(26, -120), kF=(10, -24), fF=(18, 0), kB=(-8, -22), fB=(-16, -2)),
    "scratch": dict(hip=(0, -48), neck=(0, -90), head=(4, -109), eF=(18, -96), hF=(6, -124), eB=(-10, -70), hB=(-12, -50), kF=(6, -24), fF=(8, 0), kB=(-6, -24), fB=(-10, 0)),
    "kneel":   dict(hip=(-4, -26), neck=(8, -64), head=(14, -82), eF=(16, -42), hF=(24, -6), eB=(2, -42), hB=(10, -6), kF=(10, -4), fF=(-16, -2), kB=(4, -4), fB=(-22, -2)),
    "crossed": dict(hip=(0, -48), neck=(0, -90), head=(1, -111), eF=(14, -70), hF=(-8, -76), eB=(-14, -70), hB=(8, -78), kF=(6, -24), fF=(9, 0), kB=(-6, -24), fB=(-11, 0)),
    "jump":    dict(hip=(0, -50), neck=(0, -92), head=(0, -113), eF=(16, -106), hF=(22, -130), eB=(-16, -106), hB=(-22, -130), kF=(12, -30), fF=(6, -8), kB=(-12, -30), fB=(-6, -8)),
    "push":    dict(hip=(-8, -40), neck=(10, -74), head=(18, -92), eF=(24, -54), hF=(38, -44), eB=(20, -58), hB=(36, -48), kF=(8, -22), fF=(14, 0), kB=(-16, -18), fB=(-28, 0)),
}
def mixp(a, b, u): return {k: (lerp(a[k][0], b[k][0], u), lerp(a[k][1], b[k][1], u)) for k in a}
def ease(u): u = min(1, max(0, u)); return u * u * (3 - 2 * u)

def hero_state(t):
    """(x, sens, pose, bulle, bouche, décalage vertical)"""
    P_ = POSES
    if t < T1: return 70, 1, P_["idle"], None, "smile", 0
    a = attempt_of(t)
    if a in (0, 1) or (a == 2 and t >= T3C):
        ts, rel, _, dur = ATT[a]
        if t < rel - 0.45: return 70, 1, P_["idle"], None, "smile", 0
        if t < rel - 0.05: return 70, 1, mixp(P_["idle"], P_["windup"], ease((t - rel + 0.45) / 0.3)), None, "focus", 0
        if t < rel + 0.12: return 70, 1, mixp(P_["windup"], P_["release"], ease((t - rel + 0.05) / 0.1)), None, "focus", 0
        if a == 0:
            if t < rel + dur + 0.1: return 70, 1, mixp(P_["release"], P_["idle"], ease((t - rel - 0.12) / 0.4)), None, "o", 0
            u = ease((t - rel - dur - 0.1) / 0.3)
            return 70, 1, mixp(P_["idle"], P_["scratch"], u), "Presque !", "meh", 0
        if a == 1:
            if t < T_KNEEL: return 70, 1, mixp(P_["release"], P_["idle"], ease((t - rel - 0.12) / 0.4)), None, "o", 0
            return 70, 1, mixp(P_["idle"], P_["kneel"], ease((t - T_KNEEL) / 0.15)), None, "sad", 0
        # essai 3 : il se retourne, bras croisés, sûr de lui
        if t < rel + 0.6: return 70, 1, mixp(P_["release"], P_["idle"], ease((t - rel - 0.12) / 0.3)), None, "smile", 0
        if t < T_TURN: return 70, -1, mixp(P_["idle"], P_["crossed"], ease((t - rel - 0.6) / 0.3)), None, "smug", 0
        if t < T_JUMP: return 70, 1, P_["crossed"], None, "o", 0
        tj = t - T_JUMP; hop = abs(math.sin(tj * math.pi / 0.42)) * 34
        return 70, 1, P_["jump"], "OUIII !", "joy", -hop
    # entre l'essai 2 et le lancer 3 : réglage de la bascule
    if t < T_PUSH0: return 1425, 1, mixp(P_["idle"], P_["push"], ease((t - T3) / 0.4)), None, "focus", 0
    if t < T_PUSH1: return 1425 + 10 * ease((t - T_PUSH0) / (T_PUSH1 - T_PUSH0)), 1, P_["push"], None, "focus", 0
    return 1435, 1, mixp(P_["push"], P_["idle"], ease((t - T_PUSH1) / 0.3)), None, "smile", 0

def draw_hero(c, t, held_ball):
    x, f, p, bubble, mouth, dy = hero_state(t)
    def Q(k): return (x + f * p[k][0], GY + p[k][1] + dy)
    skin, shirt, pants, cap = (245, 200, 160), (50, 140, 230), (50, 60, 90), (230, 60, 60)
    c.line([Q("hip"), Q("kB"), Q("fB")], pants, 10)
    c.line([Q("neck"), Q("eB"), Q("hB")], (40, 115, 200), 8)
    c.line([Q("hip"), Q("kF"), Q("fF")], pants, 10)
    c.line([Q("hip"), Q("neck")], shirt, 24)
    c.line([Q("neck"), Q("eF"), Q("hF")], shirt, 8)
    for k in ("hF", "hB"): c.circ(*Q(k), 5, skin)
    for k in ("fF", "fB"): fx, fy = Q(k); c.ell(fx + f * 4, fy - 2, 8, 4, (40, 40, 40))
    hx, hy = Q("head")
    c.circ(hx, hy, 17, skin, (180, 130, 100), 1)
    c.poly([(hx - 17, hy - 4), (hx - 15, hy - 16), (hx, hy - 21), (hx + 15, hy - 16), (hx + 17, hy - 4)], cap)
    c.poly([(hx + f * 8, hy - 7), (hx + f * 30, hy - 4), (hx + f * 8, hy - 2)], (200, 45, 45))
    if f == -1 and mouth == "smug":   # de dos : on ne voit que la nuque
        c.circ(hx, hy + 2, 15, (120, 80, 50)); return
    ex = hx + f * 7
    c.circ(ex, hy - 1, 3, (30, 30, 30)); c.circ(ex - f * 9, hy - 1, 3, (30, 30, 30))
    my = hy + 8
    if mouth in ("smile", "smug", "joy"):
        r = 6 if mouth != "joy" else 8
        c.d.chord([*c.P(ex - f * 4 - r, my - r), *c.P(ex - f * 4 + r, my + r)], 0, 180, fill=(150, 40, 40) if mouth == "joy" else None, outline=(60, 30, 30), width=max(1, int(c.L(2))))
    elif mouth == "o": c.circ(ex - f * 4, my + 1, 3.5, (90, 30, 30))
    elif mouth == "sad": c.d.arc([*c.P(ex - f * 4 - 6, my), *c.P(ex - f * 4 + 6, my + 10)], 180, 360, fill=(60, 30, 30), width=max(1, int(c.L(2))))
    elif mouth == "meh": c.line([(ex - f * 9, my + 2), (ex + f * 1, my)], (60, 30, 30), 2)
    else: c.line([(ex - f * 8, my + 1), (ex, my + 1)], (60, 30, 30), 2)
    if held_ball:
        bx, by = Q("hB"); draw_ball(c, bx, by - 6, 0.5)

def draw_bird(c, t):
    bx, by = 112, 548
    laugh = T_KNEEL + 0.3 <= t < T_KNEEL + 2.0
    hop = abs(math.sin((t - T_KNEEL) * 14)) * 5 if laugh else 0
    by -= hop
    c.ell(bx, by, 13, 10, (60, 60, 70)); c.circ(bx + 9, by - 9, 7, (60, 60, 70))
    c.poly([(bx + 15, by - 11), (bx + 24 + (4 if laugh else 0), by - 8), (bx + 15, by - 6)], (250, 180, 40))
    if laugh: c.poly([(bx + 15, by - 6), (bx + 23, by - 2), (bx + 15, by - 4)], (250, 180, 40))
    c.circ(bx + 11, by - 11, 2, (255, 255, 255)); c.circ(bx + 11.5, by - 11, 1, (0, 0, 0))
    c.poly([(bx - 12, by - 2), (bx - 24, by - 8), (bx - 20, by + 2)], (50, 50, 60))
    c.line([(bx - 2, by + 9), (bx - 2, by + 12)], (250, 180, 40), 1.5); c.line([(bx + 4, by + 9), (bx + 4, by + 12)], (250, 180, 40), 1.5)
    return laugh, (bx, by)

# ---------- textes / interface ----------
_fc = {}
def font(sz):
    if sz not in _fc: _fc[sz] = ImageFont.truetype(FONT, sz)
    return _fc[sz]

def text(d, s, x, y, sz, fill=(255, 255, 255), stroke=(20, 20, 30), anchor="mm", sw=None):
    d.text((x, y), s, font=font(int(sz)), fill=fill, anchor=anchor, stroke_width=int(sw if sw is not None else max(2, sz // 9)), stroke_fill=stroke)

def bubble(c, d, x, y, s, sz=52):
    px, py = c.P(x, y)
    f = font(sz * SS); bb = d.textbbox((0, 0), s, font=f)
    w, h = bb[2] - bb[0] + 50 * SS, bb[3] - bb[1] + 40 * SS
    x0, y0 = px - w / 2, py - h
    d.rounded_rectangle([x0, y0, x0 + w, y0 + h], radius=24 * SS, fill=(255, 255, 255), outline=(30, 30, 30), width=4 * SS)
    d.polygon([(px - 18 * SS, y0 + h - 2 * SS), (px + 6 * SS, y0 + h - 2 * SS), (px - 14 * SS, y0 + h + 30 * SS)], fill=(255, 255, 255))
    d.line([(px - 18 * SS, y0 + h), (px - 14 * SS, y0 + h + 30 * SS), (px + 6 * SS, y0 + h)], fill=(30, 30, 30), width=4 * SS)
    d.text((px, y0 + h / 2), s, font=f, fill=(30, 30, 30), anchor="mm")

def hud(d, t):
    """Rangée de 10 étapes en haut : allumées au passage, croix rouge à l'échec."""
    a = attempt_of(t)
    lit = set(); fail = None; old = set()
    if a is None:
        lit = {k for k in range(1, 11) if t >= badge_time(k)}
        label = "LE PARCOURS"
    else:
        label = f"ESSAI {a + 1}/3"
        if a == 2 and t < T3C: label = "ESSAI 3/3 : UN RÉGLAGE"
        if a >= 1: old.add(4)
        if a == 2: old.add(9)
        st = ball_state(t)
        if st not in (None, "held"):
            for ts, k in station_times(a):
                if ts <= t: lit.add(k)
            _, rel, path, dur = ATT[a]
            ft = [rel + sg["t0"] for sg in path if sg["tag"] == "fail"]
            if ft and t >= ft[0]: fail = 4 if a == 0 else 9
    y = 250 * SS; gap = 92 * SS; x0 = W * SS / 2 - gap * 4.5
    text(d, label, W * SS / 2, 150 * SS, 58 * SS, (255, 255, 255))
    for k in range(1, 11):
        x = x0 + (k - 1) * gap; r = 34 * SS
        col = (70, 200, 90) if k in lit else (255, 255, 255)
        if k == 10 and k in lit: col = (255, 210, 40)
        if fail == k: col = (230, 50, 50)
        d.ellipse([x - r, y - r, x + r, y + r], fill=col, outline=(25, 25, 35), width=5 * SS)
        if fail == k:
            d.line([(x - r * .5, y - r * .5), (x + r * .5, y + r * .5)], fill=(255, 255, 255), width=8 * SS)
            d.line([(x - r * .5, y + r * .5), (x + r * .5, y - r * .5)], fill=(255, 255, 255), width=8 * SS)
        else:
            text(d, str(k), x, y + 1 * SS, 30 * SS, (25, 25, 35) if col != (255, 255, 255) else (40, 40, 50), stroke=col, sw=0)
        if k in old and a is not None:
            d.polygon([(x - 14 * SS, y + r + 26 * SS), (x + 14 * SS, y + r + 26 * SS), (x, y + r + 8 * SS)], fill=(230, 50, 50))

def frame(i):
    t = i / FPS
    cam = CAM[min(i, len(CAM) - 1)]
    img = Image.new("RGB", (W * SS, H * SS))
    img.paste(SKYIMG, (0, 0))
    draw_sky(img, cam)
    c = Ctx(img, cam); d = c.d
    draw_world(c, t, cam)
    draw_seesaw(c, t)
    st = ball_state(t)
    inside = st not in (None, "held") and st[1]["tag"] in ("fallin", "inside") and (st[1]["tag"] == "inside" or st[2] > 0.35)
    draw_can_back(c, t)
    if inside: draw_ball(c, *st[0], st[0][0] / R)
    draw_can_front(c, t)
    laugh, bpos = draw_bird(c, t)
    draw_hero(c, t, st == "held")
    if st not in (None, "held"):
        (x, y), sg, u, g = st
        if g: draw_ball(c, *g, 0, ghost=True)
        if not inside: draw_ball(c, x, y, x / R)
    # présentation : trajectoire en pointillés + numéros
    if t < T_INTRO + 0.3:
        for k in range(1, 11):
            if t >= badge_time(k):
                sx, sy = STATIONS[k]
                pop = min(1, (t - badge_time(k)) / 0.15)
                px, py = c.P(sx, sy - 34)
                r = 26 * SS * (0.6 + 0.4 * pop)
                d.ellipse([px - r, py - r, px + r, py + r], fill=(255, 220, 50), outline=(30, 30, 30), width=4 * SS)
                text(d, str(k), px, py, 30 * SS, (30, 30, 30), sw=0)
                text(d, NAMES[k], px, py - 52 * SS, 28 * SS)
        if t < T_INTRO:
            text(d, "MÉMORISE LE PARCOURS", W * SS / 2, 1620 * SS, 66 * SS, (255, 230, 60))
            text(d, "10 rebonds jusqu'à la poubelle", W * SS / 2, 1710 * SS, 44 * SS)
    # titres d'essai
    for k, (ts, rel, _, _) in enumerate(ATT):
        t_title = ts if k < 2 else T3
        if t_title <= t < t_title + 0.9:
            u = (t - t_title) / 0.9; s = 1 + 0.25 * max(0, 1 - u * 6)
            text(d, f"ESSAI {k + 1}", W * SS / 2, 900 * SS, int(150 * SS * s), (255, 255, 255) if k < 2 else (255, 220, 50))
    if T_PUSH0 <= t < T3C:
        pv, _ = seesaw_state(t)
        ax0, ay = c.P(1478, 900); ax1, _ = c.P(pv + 2, 900)
        d.line([(ax0, ay), (ax1 + 40 * SS, ay)], fill=(255, 255, 255), width=8 * SS)
        d.polygon([(ax1 + 40 * SS, ay - 16 * SS), (ax1 + 70 * SS, ay), (ax1 + 40 * SS, ay + 16 * SS)], fill=(255, 255, 255))
        text(d, "+2 cm", ax1 + 20 * SS, ay + 70 * SS, 64 * SS, (255, 230, 60))
    # bulles
    x, f, p, bub, _, dy = hero_state(t)
    if bub and attempt_of(t) is not None:
        bubble(c, d, x + 48, GY - 150 + dy, bub, 56 if bub != "OUIII !" else 64)
    if laugh: bubble(c, d, bpos[0] + 30, bpos[1] - 20, "HI HI HI !", 44)
    # onomatopées
    def ono(tt, s, wx, wy, col=(255, 255, 255), sz=90, dur=0.6):
        if tt <= t < tt + dur:
            u = (t - tt) / dur; px, py = c.P(wx, wy)
            text(d, s, px, py - 30 * SS * u, int(sz * SS * (1.15 - 0.15 * min(1, u * 4))), col)
    ono(REL1 + [sg for sg in FAIL1 if sg["snd"] == "poc"][0]["t0"], "POC", 520, 820)
    ono(T_CLAC, "CLAC !", 1640, 690, (255, 230, 60), 110, 0.9)
    seg_slow = st[1]["tag"] if st not in (None, "held") else None
    if seg_slow in ("slow4", "slow9") or (seg_slow == "slam" and attempt_of(t) == 2):
        text(d, "RALENTI", W * SS / 2, 1650 * SS, 50 * SS, (255, 255, 255))
        text(d, "étape 4 : là où il avait raté" if seg_slow == "slow4" else "étape 9 : là où il avait raté", W * SS / 2, 1730 * SS, 40 * SS, (255, 120, 110))
    if seg_slow == "teeter": text(d, "...", W * SS / 2, 1650 * SS, 120 * SS)
    # confettis
    if t >= T_JUMP:
        rnd = random.Random(7); tj = t - T_JUMP
        for _ in range(140):
            x0 = rnd.uniform(-60, 460); vy = rnd.uniform(-420, -180); vx = rnd.uniform(-120, 120)
            col = rnd.choice([(255, 80, 80), (255, 210, 50), (80, 200, 255), (120, 230, 100), (240, 120, 255)])
            px = x0 + vx * tj; py = GY - 40 + vy * tj + 300 * tj * tj
            if py < GY:
                cx_, cy_ = c.P(px, py); s = 7 * SS
                d.polygon([(cx_ - s, cy_), (cx_, cy_ - s * .6), (cx_ + s, cy_), (cx_, cy_ + s * .6)], fill=col)
        if tj > 1.2: text(d, "3ᵉ ESSAI : DEDANS !", W * SS / 2, 1640 * SS, 74 * SS, (255, 230, 60))
    hud(d, t)
    out = img.reduce(SS)
    return out.tobytes()

def init():
    global CAM, SKYIMG
    CAM = build_cam()
    sky = np.zeros((H * SS, 1, 3), np.float32)
    v = np.linspace(0, 1, H * SS)[:, None]
    sky[:, 0] = np.array(SKY0) * (1 - v) + np.array(SKY1) * v
    SKYIMG = Image.fromarray(np.repeat(sky, W * SS, 1).astype(np.uint8))

if __name__ == "__main__":
    init()
    prev = os.environ.get("PREVIEW")
    if prev:
        for ts in prev.split(","):
            Image.frombytes("RGB", (W, H), frame(int(float(ts) * FPS))).save(f"{OUT}_{ts}.png")
        sys.exit()
    aud = build_audio()
    wav = OUT + ".wav"
    import wave
    with wave.open(wav, "wb") as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes(aud.tobytes())
    n = int(TOTAL * FPS)
    print(f"durée {TOTAL:.1f} s, {n} images ; essais : {DUR1:.2f} / {DUR2:.2f} / {DUR3:.2f} s", flush=True)
    ff = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS),
                           "-i", "-", "-i", wav, "-c:v", "libx264", "-preset", "medium", "-profile:v", "high", "-pix_fmt", "yuv420p",
                           "-crf", "18", "-c:a", "aac", "-b:a", "256k", "-shortest", "-movflags", "+faststart", OUT], stdin=subprocess.PIPE)
    with Pool(4, initializer=init) as pool:
        for k0 in range(0, n, 32):   # par paquets : la mémoire reste bornée
            for b in pool.map(frame, range(k0, min(n, k0 + 32)), chunksize=4): ff.stdin.write(b)
            if k0 % (FPS * 5) < 32: print(f"  {k0 / FPS:.0f} s", flush=True)
    ff.stdin.close(); ff.wait(); os.remove(wav)
    print("ok", OUT)
