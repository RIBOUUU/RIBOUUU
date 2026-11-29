# Prépare une voix pour le rendu :
#  1. recale le minutage mot à mot (transcription ElevenLabs) sur les vraies pauses du MP3
#  2. raccourcit les pauses et accélère légèrement la voix (sans changer la hauteur)
#  3. écrit la voix prête + le minutage correspondant
# usage : python3 prep_voix.py voix.mp3 mots_brut.json voix_prete.mp3 mots_prets.json [pause_max=0.12] [tempo=1.06]
import sys, re, json, subprocess
src, wjson, out_mp3, out_json = sys.argv[1:5]
MAXGAP = float(sys.argv[5]) if len(sys.argv) > 5 else 0.12
TEMPO = float(sys.argv[6]) if len(sys.argv) > 6 else 1.06

def dur(f): return float(subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', f], capture_output=True, text=True).stdout)
def silences(f, d):
    err = subprocess.run(['ffmpeg', '-hide_banner', '-i', f, '-af', f'silencedetect=noise=-38dB:d={d}', '-f', 'null', '-'], capture_output=True, text=True).stderr
    st = [float(x) for x in re.findall(r'silence_start: ([\d.]+)', err)]; en = [float(x) for x in re.findall(r'silence_end: ([\d.]+)', err)]
    return list(zip(st, en))

D = dur(src); P = json.load(open(wjson)); words = [w for p in P for w in p]
# 1. ancrages : chaque mot qui suit une pause dans l'alignement est recalé sur la fin de pause réelle la plus proche
sil = silences(src, 0.15); anchors = [(0.0, 0.0)]
for a, b in zip(words, words[1:]):
    if b['s'] - a['e'] > 0.15:
        near = min(sil, key=lambda x: abs(x[1] - b['s']), default=None)
        if near and abs(near[1] - b['s']) < 0.45 and near[1] > anchors[-1][1] and b['s'] > anchors[-1][0]: anchors.append((b['s'], near[1]))
last = words[-1]['e']; anchors.append((max(last, anchors[-1][0] + .01), min(D, max(anchors[-1][1] + .01, D - 0.05))))
def fix(t):
    for (a0, b0), (a1, b1) in zip(anchors, anchors[1:]):
        if t <= a1: return b0 + (b1 - b0) * (t - a0) / (a1 - a0)
    return anchors[-1][1]
# 2. pauses raccourcies + accélération
sil = silences(src, MAXGAP); keep = []; t = 0.0
for a, b in sil:
    if a > t: keep.append((t, a))
    keep.append((a, min(b, a + MAXGAP))); t = b
if t < D: keep.append((t, D))
maps = []; nt = 0.0
for a, b in keep: maps.append((a, b, nt)); nt += b - a
def m(x):
    for a, b, n in maps:
        if x <= b: return (n + max(0, x - a)) / TEMPO
    return nt / TEMPO
flt = ''.join(f"[0:a]atrim={a:.4f}:{b:.4f},asetpts=PTS-STARTPTS[p{i}];" for i, (a, b) in enumerate(keep))
flt += ''.join(f"[p{i}]" for i in range(len(keep))) + f"concat=n={len(keep)}:v=0:a=1,atempo={TEMPO}[o]"
subprocess.run(['ffmpeg', '-loglevel', 'error', '-y', '-i', src, '-filter_complex', flt, '-map', '[o]', '-c:a', 'libmp3lame', '-q:a', '2', out_mp3], check=True)
Q = [[{'w': w['w'], 's': round(m(fix(w['s'])), 3), 'e': round(m(fix(w['e'])), 3)} for w in p] for p in P]
json.dump(Q, open(out_json, 'w'), ensure_ascii=False)
print(f'{len(anchors)} ancrages ; voix {D:.2f}s -> {dur(out_mp3):.2f}s ; dernier mot fini à {Q[-1][-1]["e"]:.2f}s')
