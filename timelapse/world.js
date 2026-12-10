// Génération du monde voxel : un manoir « cerisier » sur une île-diorama ronde.
// Chaque bloc reçoit une phase (étape du timelapse) et une clé de tri `k`
// qui décide de l'ordre de pose à l'intérieur de l'étape.

export function mulberry32(a) {
  return function () {
    a |= 0; a = (a + 0x6d2b79f5) | 0;
    let t = Math.imul(a ^ (a >>> 15), 1 | a);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

export const PHASES = [
  { id: 'terrain', label: 'LE TERRAIN', dur: 4 },
  { id: 'plan', label: 'LE PLAN', dur: 4 },
  { id: 'murs', label: 'LES MURS', dur: 5 },
  { id: 'interieur', label: "L'INTÉRIEUR", dur: 4.5 },
  { id: 'etage', label: "L'ÉTAGE", dur: 5 },
  { id: 'toits', label: 'LES TOITS', dur: 7 },
  { id: 'jardin', label: 'LE JARDIN', dur: 6 },
];

const FLOOR_H = 4;

export function buildWorld(seed = 7) {
  const rng = mulberry32(seed);
  const map = new Map();
  const key = (x, y, z) => `${x},${y},${z}`;
  const set = (x, y, z, type, phase, k) =>
    map.set(key(x, y, z), { x, y, z, type, phase, k: k ?? y * 1000 + x + z * 0.01 });
  const del = (x, y, z) => map.delete(key(x, y, z));

  // ---------- Terrain : île ronde, douve, bord en coupe ----------
  const R = 50, M0 = 39, M1 = 45;
  for (let x = -R; x <= R; x++) for (let z = -R; z <= R; z++) {
    const r = Math.hypot(x, z);
    if (r > R + 0.5) continue;
    const moat = r >= M0 && r < M1;
    const edge = r > R - 1.2;
    if (moat) {
      set(x, -1, z, 'water', 'terrain', 100 + r);
      set(x, -2, z, 'water', 'terrain', 100 + r);
      set(x, -3, z, 'dirt', 'terrain', r);
    } else {
      set(x, 0, z, 'grass', 'terrain', r);
      const bank = (r >= M0 - 1.3 && r < M0) || (r >= M1 && r < M1 + 1.3);
      const depth = edge ? 6 : bank ? 3 : 0;
      for (let y = -1; y >= -depth; y--) set(x, y, z, y < -4 ? 'stone' : 'dirt', 'terrain', r);
    }
  }
  // allée de gravier jusqu'au pont
  for (let z = 16; z < M0; z++) for (let x = -2; x <= 2; x++) set(x, 0, z, 'gravel', 'terrain', Math.hypot(x, z));

  // ---------- Bâtiments ----------
  function wing(x0, x1, z0, z1, floors) {
    const top = 1 + FLOOR_H * floors;
    for (let x = x0; x <= x1; x++) for (let z = z0; z <= z1; z++) {
      const per = x === x0 || x === x1 || z === z0 || z === z1;
      const corner = (x === x0 || x === x1) && (z === z0 || z === z1);
      set(x, 1, z, per ? 'stonebrick' : 'floor', 'plan', z * 100 + x);
      for (let f = 0; f < floors; f++) {
        const yb = 2 + FLOOR_H * f;
        if (f > 0) set(x, yb - 1, z, per ? 'crimson' : 'floor', 'etage');
        if (!per) continue;
        const onZ = z === z0 || z === z1;
        const along = onZ ? x - x0 : z - z0;
        for (let y = yb; y < yb + 3; y++) {
          const ph = f === 0 ? 'murs' : 'etage';
          let t = 'pink';
          if (corner) t = 'crimson';
          else if (along % 4 === 0) t = 'pinkwhite';
          else if (along % 4 === 2 && y > yb) t = 'glass';
          else if (f === 0 && y === yb) t = 'stonebrick';
          set(x, y, z, t, ph);
        }
      }
      if (per) set(x, top, z, 'crimson', 'etage');
    }
  }

  function gable(x0, x1, z0, z1, yBase, axis, { trimBack = false } = {}) {
    // axis 'x' : faîte parallèle à x, pentes vers ±z
    const A = axis === 'x' ? [z0 - 1, z1 + 1] : [x0 - 1, x1 + 1];
    const Bn = axis === 'x' ? [x0 - 1, x1 + 1] : [trimBack ? z0 : z0 - 1, z1 + 1];
    const planes = axis === 'x' ? [x0, x1] : [z0, z1];
    const put = (a, b, y, t) => (axis === 'x' ? set(b, y, a, t, 'toits') : set(a, y, b, t, 'toits'));
    const mid = (A[0] + A[1]) / 2;
    for (let k = 0; A[0] + k <= A[1] - k; k++) {
      const y = yBase + k, lo = A[0] + k, hi = A[1] - k;
      for (let b = Bn[0]; b <= Bn[1]; b++) {
        for (const a of lo === hi ? [lo] : [lo, hi]) {
          const trim = k === 0 || b === Bn[0] || b === Bn[1] || hi - lo <= 1;
          put(a, b, y, trim ? 'crimson' : 'roof');
        }
      }
      for (let a = lo + 1; a <= hi - 1; a++) for (const b of planes) {
        if (trimBack && b === planes[0] && axis === 'z') continue;
        const win = Math.abs(a - mid) < 1 && k >= 1 && k <= 3;
        put(a, b, y, win ? 'glass' : 'pinkwhite');
      }
    }
  }

  // plan : aile principale, deux ailes latérales, aile avant (piscine)
  wing(-14, 14, -9, 3, 2);
  wing(-4, 4, 3, 15, 1);
  wing(-22, -14, -11, 9, 2);
  wing(14, 22, -11, 9, 2);

  // portes
  for (let y = 2; y <= 3; y++) for (let x = -1; x <= 1; x++) { del(x, y, 15); del(x, y, 3); }
  for (const s of [-1, 1]) for (let y = 2; y <= 3; y++) del(18 * s, y, 9);
  for (const s of [-1, 1]) for (let y = 2; y <= 3; y++) del(14 * s, y, -3); // passage vers les ailes

  // ---------- Intérieur ----------
  for (let x = -12; x <= 12; x++) for (let z = -4; z <= -2; z++) set(x, 1, z, 'carpet', 'interieur', x + 20);
  for (let x = -13; x <= 13; x++) if (x % 4 !== 0) for (let y = 2; y <= 3; y++) set(x, y, -8, 'books', 'interieur', x + 20 + y);
  for (const x of [-12, -6, 6, 12]) set(x, 2, 0, 'lantern', 'interieur', 40);
  // piscine
  for (let x = -3; x <= 3; x++) for (let z = 5; z <= 13; z++) {
    const rim = x === -3 || x === 3 || z === 5 || z === 13;
    set(x, 1, z, rim ? 'quartz' : 'water', 'interieur', 50 + z);
  }
  // ailes : carrelage en damier, bibliothèques, tables
  for (const s of [-1, 1]) {
    for (let x = 16; x <= 20; x++) for (let z = -6; z <= 5; z++)
      set(s * x, 1, z, (x + z) % 2 ? 'wool_purple' : 'wool_yellow', 'interieur', 70 + z);
    for (let x = 15; x <= 21; x++) for (let y = 2; y <= 3; y++) set(s * x, y, -10, 'books', 'interieur', 90 + x);
    for (let z = -4; z <= 3; z += 1) set(s * 18, 2, z, 'floor', 'interieur', 95 + z);
    set(s * 16, 2, 7, 'lantern', 'interieur', 99);
    set(s * 20, 2, 7, 'lantern', 'interieur', 99);
  }

  // ---------- Toits ----------
  gable(-4, 4, 3, 15, 6, 'z', { trimBack: true });
  gable(-14, 14, -9, 3, 10, 'x');
  gable(-22, -14, -11, 9, 10, 'z');
  gable(14, 22, -11, 9, 10, 'z');
  for (let y = 10; y <= 20; y++) for (const [cx, cz] of [[8, -6], [-8, -6]]) set(cx, y, cz, 'stonebrick', 'toits', y * 1000 + 99);

  // ---------- Jardin ----------
  let tree = 0;
  function cherry(cx, cz, h) {
    const i = tree++;
    const lean = [rng() < 0.5 ? -1 : 1, rng() < 0.5 ? -1 : 1];
    let x = cx, z = cz;
    for (let y = 1; y <= h; y++) {
      if (y === h - 1) { x += lean[0]; }
      set(x, y, z, 'log', 'jardin', i * 1000 + y);
    }
    const rx = 3.6 + rng() * 1.2, ry = 2.4;
    const cy = h + 1;
    for (let dx = -5; dx <= 5; dx++) for (let dz = -5; dz <= 5; dz++) for (let dy = -2; dy <= 3; dy++) {
      const d = (dx / rx) ** 2 + (dy / ry) ** 2 + (dz / rx) ** 2;
      if (d > 1) continue;
      if (rng() < (d > 0.65 ? 0.35 : 0.02)) continue;
      set(x + dx, cy + dy, z + dz, 'leaves', 'jardin', i * 1000 + 100 + cy + dy + d);
    }
    for (let n = 0; n < 6; n++) { // pétales qui pendent
      const a = rng() * Math.PI * 2, rr = rx - 0.5;
      const lx = Math.round(x + Math.cos(a) * rr), lz = Math.round(z + Math.sin(a) * rr);
      set(lx, cy - 3, lz, 'leaves', 'jardin', i * 1000 + 200);
    }
  }
  const ring = 12;
  for (let n = 0; n < ring; n++) {
    const a = (n / ring) * Math.PI * 2 + 0.2;
    if (Math.abs(Math.sin(a) - 1) < 0.05) continue;
    const r = 47 + rng() * 1.5;
    cherry(Math.round(Math.cos(a) * r), Math.round(Math.sin(a) * r), 5 + Math.floor(rng() * 3));
  }
  for (const [x, z] of [[-30, 12], [30, 12], [-29, -22], [29, -22], [-13, 29], [13, 29], [0, -27]])
    cherry(x, z, 5 + Math.floor(rng() * 2));

  // haies, lanternes, massifs de fleurs, pont
  for (let z = 18; z < M0 - 1; z++) for (const s of [-1, 1]) {
    if ((z - 18) % 6 === 0) {
      set(s * 3, 1, z, 'crimson', 'jardin', 50000 + z); set(s * 3, 2, z, 'lantern', 'jardin', 50000 + z + 0.5);
    } else set(s * 3, 1, z, 'hedge', 'jardin', 50000 + z);
  }
  for (const s of [-1, 1]) {
    for (let x = 5; x <= 13; x++) set(s * x, 1, 16, 'flowers', 'jardin', 60000 + x);
    for (let x = 14; x <= 23; x++) if (Math.abs(x - 18) > 1) set(s * x, 1, 10, 'flowers', 'jardin', 60000 + x);
  }
  for (let z = M0 - 1; z <= M1; z++) {
    for (let x = -2; x <= 2; x++) set(x, 0, z, 'floor', 'jardin', 70000 + z);
    for (const s of [-1, 1]) set(s * 3, 1, z, 'crimson', 'jardin', 70000 + z + 0.5);
  }
  for (const s of [-1, 1]) for (const z of [M0 - 1, M1]) set(s * 3, 2, z, 'lantern', 'jardin', 79999);

  return [...map.values()];
}
