// Rendu du timelapse : scène three.js + surcouche texte (canvas 2D).
// Expose window.DURATION et window.renderFrame(t) -> dataURL JPEG.
import * as THREE from './node_modules/three/build/three.module.js';
import { buildWorld, PHASES, mulberry32 } from './world.js';

const P = new URLSearchParams(location.search);
const W = +P.get('w') || 1080, H = +P.get('h') || 1920;
const CHANNEL = P.get('channel') || '@MaChaine';
const TITLE = (P.get('title') || 'MANOIR CERISIER').toUpperCase();
const S = W / 1080; // échelle des textes

// ---------- Timeline ----------
const TEASER = 2.5, FINAL = 6.5, OUTRO = 3.5;
let acc = TEASER;
for (const ph of PHASES) { ph.start = acc; ph.end = acc + ph.dur; acc = ph.end; }
const BUILD_END = acc;
const DURATION = BUILD_END + FINAL + OUTRO;
const phaseById = Object.fromEntries(PHASES.map((p) => [p.id, p]));

// ---------- Textures procédurales (16×16, rendu « pixel ») ----------
const hex = (h) => [(h >> 16) & 255, (h >> 8) & 255, h & 255];
let texSeed = 1;
function tex(kind, base, extra = {}) {
  const c = document.createElement('canvas'); c.width = c.height = 16;
  const g = c.getContext('2d'); const img = g.createImageData(16, 16);
  const r = mulberry32(texSeed++ * 977);
  const [R, G, B] = hex(base);
  for (let y = 0; y < 16; y++) for (let x = 0; x < 16; x++) {
    let f = 1 + (r() - 0.5) * 0.12, a = 255, col = [R, G, B];
    const row = y >> 2;
    switch (kind) {
      case 'planks': f *= [1, 0.93, 1.04, 0.96][row]; if (y % 4 === 3) f *= 0.8; if (x === (row * 7 + 3) % 16 && y % 4 !== 3) f *= 0.82; break;
      case 'bricks': if (y % 4 === 3 || (x + (row % 2) * 4) % 8 === 7) f *= 0.72; break;
      case 'smooth': f = 1 + (r() - 0.5) * 0.05; if (x === 0 || y === 0 || x === 15 || y === 15) f *= 0.9; break;
      case 'leaves': f *= r() < 0.22 ? 0.82 : r() < 0.15 ? 1.12 : 1; break;
      case 'log': f *= x % 4 === 0 ? 0.75 : x % 4 === 2 ? 1.1 : 1; break;
      case 'grass_side': {
        const lim = 3 + ((x * 7) % 3 === 0 ? 1 : 0);
        if (y < lim) col = hex(extra.top); break;
      }
      case 'glass': {
        const border = x === 0 || y === 0 || x === 15 || y === 15;
        const streak = (x + y === 10 || x + y === 11) && x > 2 && x < 9;
        if (border) { col = [235, 245, 255]; a = 235; } else if (streak) { col = [255, 255, 255]; a = 150; } else a = 55;
        f = 1; break;
      }
      case 'books': {
        if (y < 2 || y > 13 || y === 7 || y === 8) { col = hex(0xa0703f); if (y === 7) f *= 0.8; }
        else { const sp = [0x9b2d30, 0x2f5f9b, 0x3c8a3a, 0xc9a23b, 0x6b3a8a][(x + (y > 8 ? 3 : 0)) % 5]; col = hex(sp); if (x % 3 === 2) f *= 0.7; }
        break;
      }
      case 'flowers': {
        const p = r(); if (p < 0.12) col = [230, 60, 80]; else if (p < 0.2) col = [250, 220, 70]; else if (p < 0.26) col = [250, 250, 250]; else f *= r() < 0.3 ? 0.8 : 1;
        break;
      }
      case 'water': f = 0.92 + 0.1 * Math.sin(x * 0.8 + y * 0.4) + (r() - 0.5) * 0.06; a = 200; break;
      case 'lantern': {
        const frame = x < 2 || x > 13 || y < 2 || y > 13 || x === 7 || x === 8;
        if (frame) col = [60, 45, 40]; f = frame ? 1 : 0.95 + r() * 0.1; break;
      }
      default: break;
    }
    const i = (y * 16 + x) * 4;
    img.data[i] = Math.min(255, col[0] * f); img.data[i + 1] = Math.min(255, col[1] * f);
    img.data[i + 2] = Math.min(255, col[2] * f); img.data[i + 3] = a;
  }
  g.putImageData(img, 0, 0);
  const t = new THREE.CanvasTexture(c);
  t.magFilter = THREE.NearestFilter; t.minFilter = THREE.NearestMipmapLinearFilter;
  t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 4;
  return t;
}
const lam = (map, o = {}) => new THREE.MeshLambertMaterial({ map, ...o });

const DIRT = 0x8a5d3b;
const MATS = {
  grass: (() => {
    const side = lam(tex('grass_side', DIRT, { top: 0x6ea83c }));
    return [side, side, lam(tex('leaves', 0x6ea83c)), lam(tex('noise', DIRT)), side, side];
  })(),
  dirt: lam(tex('noise', DIRT)),
  stone: lam(tex('noise', 0x7d7d7d)),
  gravel: lam(tex('leaves', 0xa79c92)),
  stonebrick: lam(tex('bricks', 0x8c8c8f)),
  pink: lam(tex('planks', 0xeab4bb)),
  pinkwhite: lam(tex('smooth', 0xf6e2e2)),
  crimson: lam(tex('planks', 0x8e2b45)),
  roof: lam(tex('bricks', 0xd9899b)),
  quartz: lam(tex('smooth', 0xefeae3)),
  floor: lam(tex('planks', 0xb88b58)),
  carpet: lam(tex('noise', 0xb8302e)),
  wool_purple: lam(tex('noise', 0x8044b0)),
  wool_yellow: lam(tex('noise', 0xf1c43c)),
  books: lam(tex('books', 0xa0703f)),
  leaves: lam(tex('leaves', 0xf4a9c6)),
  log: lam(tex('log', 0x4a2a30)),
  hedge: lam(tex('leaves', 0x3f7f30)),
  flowers: lam(tex('flowers', 0x4f8f35)),
  glass: lam(tex('glass', 0xffffff), { transparent: true, depthWrite: false }),
  water: lam(tex('water', 0x3d74e0), { transparent: true, opacity: 0.85, depthWrite: false }),
  lantern: new THREE.MeshBasicMaterial({ map: tex('lantern', 0xffd27a) }),
};
const TRANSPARENT = new Set(['glass', 'water']);

// ---------- Scène ----------
const canvas3d = document.createElement('canvas');
const renderer = new THREE.WebGLRenderer({ canvas: canvas3d, antialias: true, preserveDrawingBuffer: true });
renderer.setSize(W, H, false);
renderer.shadowMap.enabled = true;
renderer.shadowMap.type = THREE.PCFSoftShadowMap;
renderer.outputColorSpace = THREE.SRGBColorSpace;

const scene = new THREE.Scene();
{
  const c = document.createElement('canvas'); c.width = 2; c.height = 256;
  const g = c.getContext('2d'); const gr = g.createLinearGradient(0, 0, 0, 256);
  gr.addColorStop(0, '#5ea4f2'); gr.addColorStop(0.6, '#a9d3ff'); gr.addColorStop(1, '#e8f4ff');
  g.fillStyle = gr; g.fillRect(0, 0, 2, 256);
  const bg = new THREE.CanvasTexture(c); bg.colorSpace = THREE.SRGBColorSpace; scene.background = bg;
}
scene.fog = new THREE.Fog(0xcfe6ff, 260, 650);
scene.add(new THREE.HemisphereLight(0xe8f2ff, 0x7c8f5a, 1.5));
const sun = new THREE.DirectionalLight(0xfff1dc, 2.6);
sun.position.set(60, 110, 45);
sun.castShadow = true;
sun.shadow.mapSize.set(2048, 2048);
Object.assign(sun.shadow.camera, { left: -62, right: 62, top: 62, bottom: -62, near: 10, far: 300 });
sun.shadow.bias = -0.0004; sun.shadow.normalBias = 0.04;
scene.add(sun);

const camera = new THREE.PerspectiveCamera(50, W / H, 1, 1200);

// ---------- Blocs ----------
const blocks = buildWorld(7);
const byPhase = {};
for (const b of blocks) (byPhase[b.phase] ||= []).push(b);
for (const [id, list] of Object.entries(byPhase)) {
  const ph = phaseById[id];
  list.sort((a, b) => a.k - b.k);
  const span = ph.dur * 0.9;
  list.forEach((b, i) => { b.t = ph.start + (i / list.length) * span; });
}
const TOTAL = blocks.length;
const ANIM = 0.35;
const geom = new THREE.BoxGeometry(1, 1, 1);
const meshes = [];
const byType = {};
for (const b of blocks) (byType[b.type] ||= []).push(b);
const m4 = new THREE.Matrix4(), q = new THREE.Quaternion(), v = new THREE.Vector3(), sc = new THREE.Vector3();
for (const [type, list] of Object.entries(byType)) {
  list.sort((a, b) => a.t - b.t);
  const mesh = new THREE.InstancedMesh(geom, MATS[type], list.length);
  mesh.frustumCulled = false;
  mesh.castShadow = !TRANSPARENT.has(type);
  mesh.receiveShadow = true;
  if (TRANSPARENT.has(type)) mesh.renderOrder = type === 'water' ? 1 : 2;
  list.forEach((b, i) => { m4.makeTranslation(b.x, b.y, b.z); mesh.setMatrixAt(i, m4); });
  mesh.userData = { list, times: Float64Array.from(list.map((b) => b.t)), dirty: [0, 0] };
  scene.add(mesh); meshes.push(mesh);
}
const upper = (arr, t) => { let lo = 0, hi = arr.length; while (lo < hi) { const m = (lo + hi) >> 1; if (arr[m] <= t) lo = m + 1; else hi = m; } return lo; };
const easeOutBack = (x) => 1 + 2.2 * (x - 1) ** 3 + 1.2 * (x - 1) ** 2;

function updateBlocks(t) {
  let placed = 0;
  for (const mesh of meshes) {
    const { list, times, dirty } = mesh.userData;
    for (let i = dirty[0]; i < dirty[1]; i++) { m4.makeTranslation(list[i].x, list[i].y, list[i].z); mesh.setMatrixAt(i, m4); }
    const n = upper(times, t), lo = upper(times, t - ANIM);
    for (let i = lo; i < n; i++) {
      const b = list[i], e = Math.min(1, (t - b.t) / ANIM), k = easeOutBack(e);
      v.set(b.x, b.y + (1 - Math.min(1, e * 1.4)) * 2.2, b.z); const s = 0.35 + 0.65 * Math.min(1.08, k);
      sc.set(s, s, s); m4.compose(v, q, sc); mesh.setMatrixAt(i, m4);
    }
    mesh.userData.dirty = [lo, n];
    mesh.count = n; mesh.instanceMatrix.needsUpdate = true;
    placed += n;
  }
  return placed;
}

// ---------- Caméra : un plan par étape, coupes franches comme un timelapse ----------
const SHOTS = [
  { a: 0, b: TEASER, from: [0, 7, 0, 112, -38, 27], to: [0, 7, 0, 96, -22, 27] },
  { id: 'terrain', from: [0, -2, 0, 190, 0, 74], to: [0, -2, 0, 172, 25, 72] },
  { id: 'plan', from: [0, 0, 3, 105, 12, 76], to: [0, 0, 3, 94, 26, 76] },
  { id: 'murs', from: [0, 2, 0, 92, 32, 50], to: [0, 2, 0, 82, 12, 48] },
  { id: 'interieur', from: [0, 0, 1, 72, -6, 70], to: [0, 0, 1, 62, 12, 68] },
  { id: 'etage', from: [0, 5, 0, 92, -24, 44], to: [0, 5, 0, 84, -40, 42] },
  { id: 'toits', from: [0, 9, 0, 98, 42, 38], to: [0, 9, 0, 86, 14, 36] },
  { id: 'jardin', from: [0, 3, 8, 128, -16, 50], to: [0, 3, 8, 112, 16, 48] },
  { a: BUILD_END, b: BUILD_END + FINAL, from: [0, 7, 0, 125, 16, 26], to: [0, 7, 0, 102, 78, 24] },
  { a: BUILD_END + FINAL, b: DURATION, from: [0, 7, 0, 102, 78, 24], to: [0, 7, 0, 98, 92, 24] },
].map((s) => (s.id ? { ...s, a: phaseById[s.id].start, b: phaseById[s.id].end } : s));
const smooth = (x) => x * x * (3 - 2 * x);
function placeCamera(t) {
  const s = SHOTS.find((s) => t >= s.a && t < s.b) || SHOTS[SHOTS.length - 1];
  const u = smooth(Math.min(1, Math.max(0, (t - s.a) / (s.b - s.a))));
  const p = s.from.map((f, i) => f + (s.to[i] - f) * u);
  const [tx, ty, tz, dist, yaw, pitch] = p;
  const yr = (yaw * Math.PI) / 180, pr = (pitch * Math.PI) / 180;
  camera.position.set(tx + dist * Math.cos(pr) * Math.sin(yr), ty + dist * Math.sin(pr), tz + dist * Math.cos(pr) * Math.cos(yr));
  camera.lookAt(tx, ty, tz);
}

// ---------- Surcouche texte ----------
const out = document.createElement('canvas'); out.width = W; out.height = H;
const ctx = out.getContext('2d');
const FONT = 'Montserrat Black';
function popScale(dt) { if (dt < 0) return 0; if (dt > 0.3) return 1; return easeOutBack(dt / 0.3); }
function text(str, x, y, size, { color = '#fff', stroke = 10, scale = 1, font = FONT } = {}) {
  if (scale <= 0) return;
  ctx.save(); ctx.translate(x, y); ctx.scale(scale, scale);
  ctx.font = `${size * S}px "${font}"`; ctx.textAlign = 'center'; ctx.textBaseline = 'middle';
  ctx.lineJoin = 'round'; ctx.lineWidth = stroke * S; ctx.strokeStyle = 'rgba(0,0,0,0.85)';
  ctx.strokeText(str, 0, 0); ctx.fillStyle = color; ctx.fillText(str, 0, 0); ctx.restore();
}
function pill(str, x, y, size, bg, scale = 1, fg = '#fff') {
  if (scale <= 0) return;
  ctx.save(); ctx.translate(x, y); ctx.scale(scale, scale);
  ctx.font = `${size * S}px "${FONT}"`; const w = ctx.measureText(str).width + 56 * S, h = size * S * 1.7;
  ctx.fillStyle = 'rgba(0,0,0,0.25)'; ctx.beginPath(); ctx.roundRect(-w / 2 + 6 * S, -h / 2 + 8 * S, w, h, h / 2); ctx.fill();
  ctx.fillStyle = bg; ctx.beginPath(); ctx.roundRect(-w / 2, -h / 2, w, h, h / 2); ctx.fill();
  ctx.fillStyle = fg; ctx.textAlign = 'center'; ctx.textBaseline = 'middle'; ctx.fillText(str, 0, 2 * S); ctx.restore();
}
const PINK = '#ff5c93';
function overlay(t, placed) {
  const cx = W / 2, top = H * 0.17;
  if (t < TEASER) {
    pill('DE 0 À ÇA', cx, top - 40 * S, 52, PINK, popScale(t - 0.1));
    text(TITLE, cx, top + 70 * S, 92, { scale: popScale(t - 0.3) });
  } else if (t < BUILD_END) {
    const i = PHASES.findIndex((p) => t >= p.start && t < p.end), ph = PHASES[i];
    pill(`ÉTAPE ${i + 1}/${PHASES.length}`, cx, top - 40 * S, 44, PINK, popScale(t - ph.start));
    text(ph.label, cx, top + 60 * S, 96, { scale: popScale(t - ph.start - 0.08) });
    const prog = (t - TEASER) / (BUILD_END - TEASER); // barre de progression
    ctx.fillStyle = 'rgba(0,0,0,0.35)'; ctx.fillRect(0, 0, W, 12 * S);
    ctx.fillStyle = PINK; ctx.fillRect(0, 0, W * prog, 12 * S);
  } else if (t < BUILD_END + FINAL) {
    pill('RÉSULTAT FINAL', cx, top, 60, PINK, popScale(t - BUILD_END));
  }
  if (t >= TEASER) {
    ctx.save(); ctx.font = `${40 * S}px "${FONT}"`; ctx.textAlign = 'left'; ctx.textBaseline = 'middle';
    ctx.lineWidth = 8 * S; ctx.strokeStyle = 'rgba(0,0,0,0.8)'; ctx.lineJoin = 'round';
    const s = `${placed.toLocaleString('fr-FR')} BLOCS`;
    ctx.strokeText(s, 48 * S, H - 300 * S); ctx.fillStyle = '#fff'; ctx.fillText(s, 48 * S, H - 300 * S); ctx.restore();
  }
  if (t >= BUILD_END + FINAL) {
    const d = t - BUILD_END - FINAL;
    ctx.fillStyle = `rgba(10,5,15,${Math.min(0.6, d * 1.5)})`; ctx.fillRect(0, 0, W, H);
    text(CHANNEL, cx, H * 0.44, 96, { scale: popScale(d - 0.15) });
    pill('ABONNE-TOI', cx, H * 0.53, 64, PINK, popScale(d - 0.35));
    text('pour le prochain build', cx, H * 0.61, 46, { stroke: 8, scale: popScale(d - 0.55), font: 'Montserrat ExtraBold' });
  } else {
    ctx.save(); ctx.globalAlpha = 0.75; ctx.font = `${34 * S}px "${FONT}"`; ctx.textAlign = 'right';
    ctx.lineWidth = 6 * S; ctx.strokeStyle = 'rgba(0,0,0,0.7)'; ctx.lineJoin = 'round';
    ctx.strokeText(CHANNEL, W - 44 * S, H - 300 * S); ctx.fillStyle = '#fff'; ctx.fillText(CHANNEL, W - 44 * S, H - 300 * S); ctx.restore();
  }
}

function renderFrame(t, quality = 0.92) {
  const placed = updateBlocks(t < TEASER ? Infinity : t);
  placeCamera(t);
  renderer.render(scene, camera);
  ctx.drawImage(canvas3d, 0, 0, W, H);
  overlay(t, Math.min(placed, TOTAL));
  return out.toDataURL('image/jpeg', quality);
}

(async () => {
  for (const [fam, file] of [['Montserrat Black', 'Montserrat-Black.otf'], ['Montserrat ExtraBold', 'Montserrat-ExtraBold.otf']]) {
    const f = new FontFace(fam, `url(../assets/fonts/${file})`); await f.load(); document.fonts.add(f);
  }
  Object.assign(window, { DURATION, TOTAL, renderFrame, ready: true });
})().catch((e) => { window.loadError = String(e); });
