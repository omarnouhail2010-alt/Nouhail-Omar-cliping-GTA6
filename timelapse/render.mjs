#!/usr/bin/env node
// Rend timelapse/index.html image par image dans Chromium (headless) et encode en MP4 9:16.
//   node render.mjs --channel @MaChaine --out ../clips/manoir_timelapse.mp4 [--music son.mp3]
//   node render.mjs --preview 3,12,30   (images de contrôle en .jpg)
import http from 'node:http';
import fs from 'node:fs';
import path from 'node:path';
import { spawn } from 'node:child_process';
import { fileURLToPath } from 'node:url';
import { createRequire } from 'node:module';
const { chromium } = createRequire(import.meta.url)('playwright');

const HERE = path.dirname(fileURLToPath(import.meta.url));
const ROOT = path.resolve(HERE, '..');
const arg = (n, d) => { const i = process.argv.indexOf(`--${n}`); return i > 0 ? process.argv[i + 1] : d; };
const channel = arg('channel', '@MaChaine');
const title = arg('title', 'Manoir cerisier');
const fps = +arg('fps', 30);
const [w, h] = arg('size', '1080x1920').split('x').map(Number);
const outFile = path.resolve(arg('out', path.join(ROOT, 'clips', 'manoir_timelapse.mp4')));
const music = arg('music');
const preview = arg('preview');

const TYPES = { '.html': 'text/html', '.js': 'text/javascript', '.otf': 'font/otf' };
const server = http.createServer((req, res) => {
  const p = path.join(ROOT, decodeURIComponent(new URL(req.url, 'http://x').pathname));
  if (!p.startsWith(ROOT) || !fs.existsSync(p) || fs.statSync(p).isDirectory()) { res.writeHead(404); return res.end(); }
  res.writeHead(200, { 'Content-Type': TYPES[path.extname(p)] || 'application/octet-stream' });
  fs.createReadStream(p).pipe(res);
});
await new Promise((r) => server.listen(0, '127.0.0.1', r));
const url = `http://127.0.0.1:${server.address().port}/timelapse/index.html?` +
  new URLSearchParams({ w, h, channel, title });

const browser = await chromium.launch({ args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
const page = await browser.newPage();
page.on('pageerror', (e) => console.error('page:', e.message));
await page.goto(url);
await page.waitForFunction(() => window.ready || window.loadError, null, { timeout: 120000 });
const err = await page.evaluate(() => window.loadError);
if (err) throw new Error(err);
const { DURATION, TOTAL } = await page.evaluate(() => ({ DURATION: window.DURATION, TOTAL: window.TOTAL }));
console.log(`Monde : ${TOTAL} blocs · durée ${DURATION.toFixed(1)} s · ${w}x${h} @ ${fps} fps`);

const grab = async (t) => Buffer.from((await page.evaluate((t) => window.renderFrame(t), t)).split(',')[1], 'base64');

if (preview) {
  for (const t of preview.split(',').map(Number)) {
    const f = path.join(path.dirname(outFile), `preview_${t}.jpg`);
    fs.mkdirSync(path.dirname(f), { recursive: true }); fs.writeFileSync(f, await grab(t)); console.log(f);
  }
} else {
  fs.mkdirSync(path.dirname(outFile), { recursive: true });
  const audio = music
    ? ['-i', music, '-filter_complex', `[1:a]atrim=0:${DURATION},afade=t=out:st=${DURATION - 1.5}:d=1.5[a]`, '-map', '0:v', '-map', '[a]']
    : ['-f', 'lavfi', '-i', 'anullsrc=r=44100:cl=stereo', '-map', '0:v', '-map', '1:a'];
  const ff = spawn('ffmpeg', ['-y', '-v', 'error', '-f', 'image2pipe', '-framerate', String(fps), '-c:v', 'mjpeg', '-i', '-',
    ...audio, '-c:v', 'libx264', '-preset', 'medium', '-crf', '18', '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '160k',
    '-shortest', '-movflags', '+faststart', outFile], { stdio: ['pipe', 'inherit', 'inherit'] });
  const n = Math.round(DURATION * fps), t0 = Date.now();
  for (let i = 0; i < n; i++) {
    if (!ff.stdin.write(await grab(i / fps))) await new Promise((r) => ff.stdin.once('drain', r));
    if (i % fps === 0) process.stdout.write(`\r  image ${i}/${n} · ${((Date.now() - t0) / 1000).toFixed(0)} s`);
  }
  ff.stdin.end();
  await new Promise((r, j) => ff.on('close', (c) => (c ? j(new Error(`ffmpeg ${c}`)) : r())));
  console.log(`\nVidéo : ${outFile}`);
}
await browser.close(); server.close();
