// Fabrique la vidéo finale : node render.js [voix.mp3]
// - si une voix est fournie : cale les 7 paragraphes sur les pauses de la voix (ffmpeg silencedetect)
// - rend l'animation image par image (30 i/s, 1080x1920) depuis video.html
// - ajoute les bruitages et la voix, exporte un MP4 prêt pour TikTok / Shorts
const { chromium } = require('playwright');
const { spawn, execFileSync } = require('child_process');
const http = require('http'), fs = require('fs'), path = require('path');

const DIR = __dirname, OUT = path.join(DIR, '..', 'pourquoi-on-dit-poser-un-lapin.mp4');
const VOICE = process.argv[2] ? path.resolve(process.argv[2]) : null;
const WORDS_FILE = process.argv[3] || 'mots_hugo.json';   // minutage mot à mot
const MUSIC = process.argv[4] ? path.resolve(process.argv[4]) : null; // beat de fond (atténué sous la voix)
const FPS = 30;
const CHARS = [76, 118, 47, 172, 137, 159, 125]; // longueur des 7 paragraphes (pour retrouver les coupures)

function duration(f) { return Number(execFileSync('ffprobe', ['-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', f]).toString().trim()); }

function voiceTimings(f, total) {
  const err = spawnSyncStderr(f);
  const sil = []; let s = null;
  for (const line of err.split('\n')) {
    const a = /silence_start: ([\d.]+)/.exec(line); if (a) s = Number(a[1]);
    const b = /silence_end: ([\d.]+)/.exec(line); if (b && s !== null) { sil.push([s, Number(b[1])]); s = null; }
  }
  const speechStart = sil.length && sil[0][0] < 0.05 ? sil[0][1] : 0;
  const lastSil = sil.length && sil[sil.length - 1][1] >= total - 0.05 ? sil[sil.length - 1][0] : total;
  const inner = sil.filter(x => x[0] > speechStart + 0.3 && x[1] < lastSil - 0.3);
  // coupure attendue k = fraction cumulée des caractères ; on prend la pause la plus proche (dans l'ordre)
  const sum = CHARS.reduce((a, b) => a + b, 0); let acc = 0, from = 0; const cuts = [];
  for (let k = 0; k < CHARS.length - 1; k++) {
    acc += CHARS[k]; const target = speechStart + (lastSil - speechStart) * acc / sum;
    let best = -1, bd = 1e9;
    for (let j = from; j < inner.length - (CHARS.length - 2 - k); j++) { const m = (inner[j][0] + inner[j][1]) / 2, dd = Math.abs(m - target) - (inner[j][1] - inner[j][0]) * 2; if (dd < bd) { bd = dd; best = j; } }
    if (best < 0) return null;
    cuts.push(inner[best]); from = best + 1;
  }
  const T = []; let st = speechStart;
  for (const c of cuts) { T.push([st, c[0]]); st = c[1]; }
  T.push([st, lastSil]);
  return T;
}
function spawnSyncStderr(f) {
  const r = require('child_process').spawnSync('ffmpeg', ['-hide_banner', '-i', f, '-af', 'silencedetect=noise=-35dB:d=0.25', '-f', 'null', '-']);
  return r.stderr.toString();
}

// bruitages synthétiques
const SFX = {
  whoosh: 'anoisesrc=d=0.45:c=pink:a=0.5,bandpass=f=1800:w=1600,afade=t=in:d=0.25,afade=t=out:st=0.25:d=0.2,volume=0.55',
  swoosh: 'anoisesrc=d=0.8:c=pink:a=0.4,lowpass=f=2500,afade=t=in:d=0.4,afade=t=out:st=0.4:d=0.4,volume=0.4',
  impact: 'sine=f=52:d=0.6,afade=t=out:d=0.6,volume=1.6',
  stamp: 'anoisesrc=d=0.14:c=brown:a=0.9,lowpass=f=1400,afade=t=out:d=0.14,volume=1.4',
  pop: 'sine=f=880:d=0.09,afade=t=out:d=0.09,volume=0.45',
  tick: 'sine=f=1900:d=0.035,afade=t=out:d=0.035,volume=0.35',
  notif: 'sine=f=1046:d=0.12,afade=t=out:d=0.12,volume=0.45',
};

(async () => {
  let total = 46, timings = null;
  if (VOICE) {
    total = Math.ceil((duration(VOICE) + 0.6) * 10) / 10;
    timings = voiceTimings(VOICE, duration(VOICE));
    console.log('minutage', JSON.stringify(timings && timings.map(r => r.map(x => +x.toFixed(2)))));
    if (!timings) console.log('pauses introuvables : minutage estimé');
  }
  // petit serveur local pour la page
  const srv = http.createServer((q, r) => { const f = path.join(DIR, decodeURIComponent(q.url.split('?')[0])); fs.readFile(f, (e, d) => { if (e) { r.writeHead(404); r.end(); } else { r.writeHead(200, { 'Content-Type': f.endsWith('.svg') ? 'image/svg+xml' : 'text/html' }); r.end(d); } }); }).listen(0);
  const port = srv.address().port;
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: 1080, height: 1920 } });
  const useWords = VOICE && fs.existsSync(path.join(DIR, WORDS_FILE)); // minutage mot à mot (transcription ElevenLabs)
  const q = `total=${total}` + (useWords ? `&words=${encodeURIComponent(WORDS_FILE)}` : timings ? `&timings=${encodeURIComponent(JSON.stringify(timings))}` : '');
  if (useWords) console.log('calage mot à mot :', WORDS_FILE);
  await page.goto(`http://localhost:${port}/video.html?${q}`);
  await page.evaluate(() => window.ready);
  const events = await page.evaluate(() => window.EVENTS);

  const silent = path.join(DIR, 'video_sans_son.mp4');
  const ff = spawn('ffmpeg', ['-y', '-loglevel', 'error', '-f', 'image2pipe', '-framerate', String(FPS), '-c:v', 'mjpeg', '-i', '-',
    '-c:v', 'libx264', '-preset', 'medium', '-crf', '21', '-pix_fmt', 'yuv420p', silent], { stdio: ['pipe', 'inherit', 'inherit'] });
  const n = Math.round(total * FPS);
  for (let i = 0; i < n; i++) {
    const b64 = await page.evaluate(t => window.frameJpeg(t), i / FPS);
    if (!ff.stdin.write(Buffer.from(b64, 'base64'))) await new Promise(r => ff.stdin.once('drain', r));
    if (i % 150 === 0) console.log(`image ${i}/${n}`);
  }
  ff.stdin.end(); await new Promise(r => ff.on('close', r));
  await browser.close(); srv.close();

  // mixage : voix + bruitages
  const args = ['-y', '-loglevel', 'error', '-i', silent];
  const filters = []; const labels = []; let idx = 1;
  if (VOICE && MUSIC) {
    args.push('-i', VOICE, '-i', MUSIC);
    filters.push(`[${idx}:a]aresample=48000,aformat=channel_layouts=stereo,asplit=2[v][vk]`);
    filters.push(`[${idx + 1}:a]aresample=48000,aformat=channel_layouts=stereo,volume=0.32[m0]`);
    filters.push(`[m0][vk]sidechaincompress=threshold=0.03:ratio=6:attack=15:release=250[m]`);
    labels.push('[v]', '[m]'); idx += 2;
  } else if (VOICE) { args.push('-i', VOICE); filters.push(`[${idx}:a]aresample=48000,volume=1.0[v]`); labels.push('[v]'); idx++; }
  events.forEach((e, j) => {
    args.push('-f', 'lavfi', '-i', SFX[e.k]);
    const ms = Math.max(0, Math.round(e.t * 1000));
    filters.push(`[${idx}:a]aresample=48000,aformat=channel_layouts=stereo,adelay=${ms}|${ms}[s${j}]`); labels.push(`[s${j}]`); idx++;
  });
  filters.push(`${labels.join('')}amix=inputs=${labels.length}:normalize=0,loudnorm=I=-14:TP=-1.5:LRA=11,aresample=48000,apad[a]`);
  args.push('-filter_complex', filters.join(';'), '-map', '0:v', '-map', '[a]', '-t', String(total), '-c:v', 'copy', '-c:a', 'aac', '-b:a', '192k', '-movflags', '+faststart', OUT);
  execFileSync('ffmpeg', args, { stdio: 'inherit' });
  fs.unlinkSync(silent);
  console.log('OK', OUT);
})();
