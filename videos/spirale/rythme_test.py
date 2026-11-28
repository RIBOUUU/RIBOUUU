"""Test rapide du rythme : 1 appui = 1 plaque qui rejoue son groupe de notes (main droite, mesures 1-5)."""
import numpy as np, wave, librosa, os, subprocess, tempfile, math
from PIL import Image, ImageDraw
SR, FPS, W, H, TRI, T0 = 48000, 30, 540, 960, 0.4876, 0.5
G = [["G#3","C#4","E4"]]*8 + [["A3","C#4","E4"]]*2 + [["A3","D4","F#4"]]*2 + \
    [["G#3","C4","F#4"],["G#3","C#4","E4"],["G#3","C#4","D#4"],["F#3","C4","D#4"]] + [["G#3","C#4","E4"]]*4
# appuis : (indice du 1er groupe, nombre de groupes rejoues)
PRESS = [(0,4),(4,4),(8,2),(10,2),(12,1),(13,1),(14,1),(15,1),(16,4)]
MEL = [(16*3+9, "G#4", 0.0), (16*3+9, "G#4", 0.75)]          # appui melodie : sol# long puis sol# court
def piano(f, d=2.6, v=1.0):
    t = np.arange(int(d*SR))/SR
    s = sum(np.sin(2*np.pi*f*k*t)*np.exp(-t*(0.9+0.8*k))/k**1.4 for k in range(1,9)) + 0.3*np.sin(2*np.pi*f*t)*np.exp(-t*0.35)
    return v*s*np.minimum(1,t/0.003)
dur = T0 + 20*3*TRI + 3; y = np.zeros(int(dur*SR))
def put(x, ts): a=int(ts*SR); m=min(len(x),len(y)-a); y[a:a+m]+=x[:m]
notes = []                                                   # (temps, appui, note)
for p,(g0,ng) in enumerate(PRESS):
    for gi in range(g0, g0+ng):
        for k,n in enumerate(G[gi]):
            ts = T0+(gi*3+k)*TRI; notes.append((ts,p,n)); put(piano(librosa.note_to_hz(n),v=0.55), ts)
tm = T0+(16*3+9)*TRI
put(piano(librosa.note_to_hz("G#4"),3.5,1.0), tm); put(piano(librosa.note_to_hz("G#4"),3.5,0.9), tm+0.75*3*TRI)
y/=np.abs(y).max()/0.9
tmp=tempfile.mkdtemp(); aw=os.path.join(tmp,"a.wav"); st=np.stack([y,y],1)
w=wave.open(aw,"wb"); w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((st*32767).astype(np.int16).tobytes()); w.close()
press_t = [T0+g0*3*TRI for g0,_ in PRESS] + [tm]
GAP = 170; ground = 700
def man_x(t):                                                # il arrive sur chaque plaque pile a l'appui
    if t <= press_t[0]: return -GAP*0.6 + (t/press_t[0])*GAP*0.6
    for i in range(len(press_t)-1):
        if t < press_t[i+1]: u=(t-press_t[i])/(press_t[i+1]-press_t[i]); u=u*u*(3-2*u); return (i+u)*GAP
    return (len(press_t)-1)*GAP
NN = {"G#3":"sol#","C#4":"do#","E4":"mi","A3":"la","D4":"ré","F#4":"fa#","C4":"si#","D#4":"ré#","F#3":"fa#","G#4":"sol#"}
for f in range(int((dur-1.5)*FPS)):
    t=f/FPS; mx=man_x(t); cam=mx-W*0.45
    im=Image.new("RGB",(W,H),(0,0,0)); d=ImageDraw.Draw(im)
    d.line([(0,ground+20),(W,ground+20)],fill=(30,40,110),width=2)
    for i,pt in enumerate(press_t):                          # plaques
        x=i*GAP-cam+30
        if x<-80 or x>W+80: continue
        mel = i==len(press_t)-1
        lit = [ts for ts,p,n in notes if p==i and 0<=t-ts<0.35]
        act = t>=pt; k = 1.0 if lit or (mel and 0<=t-tm<0.8) else (0.35 if act else 0.12)
        col=(int(255*k),int(120*k),int(200*k)) if mel else (int(60*k),int(210*k),int(255*k))
        d.rounded_rectangle([x-55,ground+8,x+55,ground+24],radius=8,outline=col,width=4)
        if lit:
            n = NN[[nn for ts,p,nn in notes if p==i and 0<=t-ts<0.35][-1]]
            d.text((x-12,ground+40),n,fill=col)
            r=20+60*(t-lit[-1])/0.35; d.ellipse([x-r,ground+16-r*0.25,x+r,ground+16+r*0.25],outline=col,width=2)
        if act: d.text((x-30,ground+70),f"x{PRESS[i][1]}" if i<len(PRESS) else "melodie",fill=(90,90,140))
    # bonhomme tres simple (baton) : un petit saut a chaque appui
    hop = max([max(0,1-abs(t-pt)/0.15) for pt in press_t])*12
    x0=mx-cam+30; yb=ground-hop
    c=(90,120,255); d.ellipse([x0-22,yb-200,x0+22,yb-156],outline=c,width=6)
    d.line([(x0,yb-156),(x0,yb-70)],fill=c,width=8)
    sw=math.sin(t*6)*25
    d.line([(x0,yb-70),(x0+sw,yb)],fill=c,width=8); d.line([(x0,yb-70),(x0-sw,yb)],fill=c,width=8)
    d.line([(x0,yb-140),(x0+20,yb-95)],fill=c,width=7); d.line([(x0,yb-140),(x0-20,yb-95)],fill=c,width=7)
    im.save(os.path.join(tmp,f"{f:04d}.png"))
out="/tmp/claude-0/-home-user-RIBOUUU/5162f0d7-7d44-5368-ace5-263dfdd34baf/scratchpad/rythme_test.mp4"
subprocess.run(["ffmpeg","-v","error","-y","-framerate",str(FPS),"-i",os.path.join(tmp,"%04d.png"),"-i",aw,"-vf","scale=1080:1920:flags=neighbor","-c:v","libx264","-preset","veryfast","-crf","20","-pix_fmt","yuv420p","-c:a","aac","-shortest",out],check=True)
print("ok", out)
