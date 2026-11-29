// "What If You Were Born As Andrés Bonifacio?" — all functions are pure in frame f.
import { camFromKeys, idle, blinkAt, bobs, action, spring, prog, ss, sst, easeOut, lerp, clamp, walk, noise1 } from './motion.js';

export const N = 1971;

// ---------- lights ----------
export const LIGHTS = {
  hallWarm: { az: 30, el: 40, sun: '#ffe0b0', sunI: 1.6, amb: 1.15, sky: '#fff2dc', gnd: '#8a6a4a', skyTop: '#7cc3ee', hor: '#cfe8f5', card: '#fff2e2', sat: 1.15, gain: [1.05, 1.0, 0.94], vig: 0.4 },
  hallDay: { az: 25, el: 45, sun: '#fff2dc', sunI: 1.7, amb: 1.2, sky: '#fff6e8', gnd: '#8a6a4a', skyTop: '#7cc3ee', hor: '#cfe8f5', card: '#fff8ee', sat: 1.12, vig: 0.35 },
  cold: { az: -40, el: 50, sun: '#9fb4d8', sunI: 0.95, amb: 0.85, sky: '#8aa0c8', gnd: '#3a3a50', skyTop: '#3a4a6a', hor: '#8a9ab8', card: '#b4c0da', sat: 0.72, gain: [0.88, 0.92, 1.06], lift: [0, 0.004, 0.018], vig: 0.6 },
  colder: { az: -40, el: 50, sun: '#8aa0c8', sunI: 0.7, amb: 0.7, sky: '#7a8ab8', gnd: '#2a2a40', skyTop: '#2a3a5a', hor: '#7a8aa8', card: '#9aa6c4', sat: 0.55, gain: [0.82, 0.88, 1.04], lift: [0, 0.004, 0.02], vig: 0.75 },
  tondoDay: { az: 40, el: 38, sun: '#fff0d0', sunI: 2.3, amb: 1.0, sky: '#cfe6ff', gnd: '#a08660', skyTop: '#3f95dd', hor: '#cfe9f7', card: '#ffffff', sat: 1.18, fogN: 80, fogF: 600, sunSize: 0.02 },
  golden: { az: 65, el: 12, sun: '#ffb060', sunI: 2.4, amb: 0.8, sky: '#ffd9a8', gnd: '#7a5a3a', skyTop: '#5a78c0', hor: '#ffc58a', card: '#ffe0bc', sunSize: 0.035, gain: [1.08, 1.0, 0.9], sat: 1.1, fogN: 70, fogF: 520 },
  candle: { az: -60, el: 30, sun: '#4a5f9a', sunI: 0.35, amb: 0.5, sky: '#3a4a7a', gnd: '#2a1a14', card: '#ffc68e', skyTop: '#0b1a3d', hor: '#2b3f7a', sat: 1.05, vig: 0.6, candle: 7 },
  roomDay: { az: 20, el: 42, sun: '#fff0d8', sunI: 1.5, amb: 1.15, sky: '#fff4e0', gnd: '#8a6a4a', skyTop: '#7cc3ee', hor: '#cfe8f5', card: '#fff6ea', sat: 1.1, vig: 0.4 },
  roomNight: { az: -60, el: 30, sun: '#5a70b0', sunI: 0.5, amb: 0.5, sky: '#3a4a8a', gnd: '#1a1420', card: '#c6bce0', skyTop: '#0b1a3d', hor: '#2b3f7a', sat: 1.0, vig: 0.6, candle: 4 },
  dusk: { az: 180, el: 6, sun: '#ff8a50', sunI: 2.0, amb: 0.8, sky: '#ffb08a', gnd: '#4a3a5a', skyTop: '#3a3f8a', hor: '#ff9a6a', card: '#ffd2b4', sunSize: 0.05, sat: 1.15, fogN: 100, fogF: 900 },
  night: { az: -30, el: 40, sun: '#6a80c0', sunI: 0.5, amb: 0.5, sky: '#40508a', gnd: '#141a2a', skyTop: '#040818', hor: '#1a2a5a', card: '#8a9ac8', stars: 1, fogN: 120, fogF: 1100, sat: 1.0, vig: 0.5, sunSize: 0 },
  hillsDay: { az: 30, el: 48, sun: '#fff3d6', sunI: 2.4, amb: 1.05, sky: '#d6ecff', gnd: '#6a8a4a', skyTop: '#2f86dd', hor: '#d6eefa', card: '#ffffff', sat: 1.2, fogN: 120, fogF: 1100, sunSize: 0.02 },
  duskSad: { az: 200, el: 5, sun: '#ff9a70', sunI: 1.4, amb: 0.6, sky: '#c890a0', gnd: '#3a2a4a', skyTop: '#2a2a6a', hor: '#e08a7a', card: '#e6c0b8', sat: 0.8, vig: 0.65, fogN: 100, fogF: 1000, sunSize: 0.05 },
  festive: { az: 20, el: 40, sun: '#8a9ad8', sunI: 0.7, amb: 0.65, sky: '#5a6aaa', gnd: '#2a2030', skyTop: '#060a24', hor: '#2a2a6a', card: '#d2d0ee', stars: 0.5, sat: 1.15, vig: 0.45, fogN: 100, fogF: 500, sunSize: 0 },
};
function hx(c) { const n = parseInt(c.slice(1), 16); return [(n >> 16) & 255, (n >> 8) & 255, n & 255]; }
function mixC(a, b, t) { const A = hx(a), B = hx(b); return '#' + A.map((v, i) => Math.round(lerp(v, B[i], t)).toString(16).padStart(2, '0')).join(''); }
function mixL(a, b, t) {
  if (t <= 0) return a; if (t >= 1) return b;
  const o = {};
  for (const k of new Set([...Object.keys(a), ...Object.keys(b)])) {
    const va = a[k] ?? b[k], vb = b[k] ?? a[k];
    if (typeof va === 'string') o[k] = mixC(va, vb, t);
    else if (Array.isArray(va)) o[k] = va.map((v, i) => lerp(v, vb[i], t));
    else o[k] = lerp(va ?? 0, vb ?? 0, t);
  }
  return o;
}
const D = { stars: 0, candle: 0, sunSize: 0.02, fogN: 60, fogF: 420, gain: [1, 1, 1], lift: [0, 0, 0], vig: 0.35, sat: 1.1 };
for (const k in LIGHTS) LIGHTS[k] = { ...D, ...LIGHTS[k] };

// ---------- shots ----------
const HALL = 0, TONDO = 300, ROOM = 600, PIER = 900, HILL = 1200, MOD = 1500;
export const SHOTS = [
  { f0: 0, f1: 104, name: 'hook', focus: [0, 1, -4], light: [[0, 'hallWarm'], [44, 'hallWarm'], [62, 'cold']],
    cam: [{ f: 0, p: [0.15, 1.95, -0.4], t: [0, 1.95, -4.6], fov: 38 }, { f: 42, p: [0.05, 1.95, -0.9], t: [0, 1.95, -4.6], fov: 38 }, { f: 92, p: [0.4, 1.95, 1.2], t: [0, 1.45, -4.6], fov: 44, roll: 3, ease: 'out' }, { f: 104, p: [0.42, 1.95, 1.0], t: [0, 1.45, -4.6], fov: 44, roll: 3.4 }],
    kicks: [{ f: 68, a: 0.05 }], dof: { cInf: 10, target: [0, 1.7, -4.6] } },
  { f0: 105, f1: 300, name: 'tondo', focus: [TONDO, 0, -3], light: [[105, 'tondoDay'], [245, 'tondoDay'], [275, 'golden']],
    cam: [{ f: 105, p: [TONDO - 1, 8.5, 9.5], t: [TONDO - 2, 1.5, -5], fov: 44 }, { f: 148, p: [TONDO - 4.5, 2.6, 8.5], t: [TONDO - 5.6, 1.6, 2.6], fov: 42 },
      { f: 186, p: [TONDO - 5.4, 1.9, 6.4], t: [TONDO - 6, 1.7, 2.6], fov: 40 }, { f: 212, p: [TONDO + 0.1, 1.45, 4.2], t: [TONDO + 0.05, 1.0, -3], fov: 42 },
      { f: 250, p: [TONDO + 0.05, 1.42, 3.8], t: [TONDO + 0.05, 1.0, -3], fov: 42 }, { f: 296, p: [TONDO - 0.1, 1.55, 0.6], t: [TONDO - 0.6, 1.9, -5.4], fov: 40 }],
    dof: { cInf: 0 } },
  { f0: 301, f1: 450, name: 'stall', focus: [TONDO + 7, 0, -1], light: [[301, 'tondoDay']],
    cam: [{ f: 301, p: [TONDO + 6.75, 1.55, 2.4], t: [TONDO + 6.45, 1.35, -0.6], fov: 38 }, { f: 340, p: [TONDO + 6.75, 1.6, 2.7], t: [TONDO + 6.45, 1.35, -0.6], fov: 38 },
      { f: 370, p: [TONDO + 7.05, 1.75, 5.2], t: [TONDO + 7.05, 1.25, -0.6], fov: 42 }, { f: 395, p: [TONDO + 7.05, 1.75, 5.0], t: [TONDO + 7.05, 1.25, -0.6], fov: 42 },
      { f: 430, p: [TONDO + 5.75, 1.3, 3.4], t: [TONDO + 5.6, 0.95, 0.1], fov: 40 }, { f: 450, p: [TONDO + 5.7, 1.3, 3.2], t: [TONDO + 5.6, 0.95, 0.1], fov: 40 }],
    dof: { cInf: 9 } },
  { f0: 451, f1: 665, name: 'reading', focus: [ROOM, 0, -1.5], light: [[451, 'candle']],
    cam: [{ f: 451, p: [ROOM - 0.85, 1.55, 1.8], t: [ROOM - 1.1, 1.25, -1.8], fov: 40 }, { f: 552, p: [ROOM - 0.95, 1.5, 1.1], t: [ROOM - 1.15, 1.2, -1.8], fov: 40 },
      { f: 566, p: [ROOM - 0.55, 2.1, -1.5], t: [ROOM - 0.55, 0.87, -2.05], fov: 34, ease: 'out' }, { f: 608, p: [ROOM - 0.5, 2.02, -1.52], t: [ROOM - 0.52, 0.87, -2.05], fov: 34 },
      { f: 622, p: [ROOM - 0.1, 2.05, -1.5], t: [ROOM - 0.1, 0.87, -2.0], fov: 34 }, { f: 645, p: [ROOM - 0.1, 1.98, -1.52], t: [ROOM - 0.1, 0.87, -2.0], fov: 34 },
      { f: 665, p: [ROOM - 0.95, 1.7, 0.6], t: [ROOM - 1.2, 1.55, -1.5], fov: 38 }],
    dof: { cInf: 10 } },
  { f0: 666, f1: 785, name: 'clerk', focus: [ROOM, 0, -2], light: [[666, 'roomDay'], [716, 'roomDay'], [730, 'roomNight']],
    cam: [{ f: 666, p: [ROOM - 0.1, 1.75, 1.6], t: [ROOM - 0.1, 1.45, -2.6], fov: 40 }, { f: 716, p: [ROOM + 0.0, 1.72, 1.2], t: [ROOM - 0.1, 1.45, -2.6], fov: 40 },
      { f: 785, p: [ROOM + 0.75, 1.95, 1.9], t: [ROOM + 0.75, 1.95, -2.8], fov: 42 }],
    dof: { cInf: 6 } },
  { f0: 786, f1: 945, name: 'pier', focus: [PIER, 0, -4], light: [[786, 'dusk']],
    cam: [{ f: 786, p: [PIER - 1.6, 1.8, 11.2], t: [PIER + 0.4, 1.2, -5], fov: 42 }, { f: 850, p: [PIER - 1.5, 1.85, 10.9], t: [PIER + 0.5, 1.2, -5], fov: 42 },
      { f: 900, p: [PIER - 1.4, 2.3, 10.9], t: [PIER + 2.5, 1.8, -10], fov: 42 }, { f: 945, p: [PIER - 2.15, 1.75, 10.9], t: [PIER - 1.65, 1.65, 8.6], fov: 38 }],
    dof: { cInf: 0, target: [PIER - 1.65, 1.7, 8.6] } },
  { f0: 946, f1: 1110, name: 'oath', focus: [ROOM, 0, -2], light: [[946, 'candle']],
    cam: [{ f: 946, p: [ROOM + 0.1, 1.85, 2.4], t: [ROOM - 0.1, 1.45, -2.2], fov: 42 }, { f: 1030, p: [ROOM + 0.05, 1.75, 1.3], t: [ROOM - 0.1, 1.45, -2.2], fov: 42 },
      { f: 1046, p: [ROOM + 0.17, 1.72, -1.45], t: [ROOM + 0.15, 0.85, -2.05], fov: 36, ease: 'out' }, { f: 1110, p: [ROOM + 0.16, 1.62, -1.55], t: [ROOM + 0.15, 0.85, -2.05], fov: 36 }],
    dof: { cInf: 9 } },
  { f0: 1111, f1: 1176, name: 'lanterns', focus: [HILL, 0, -4], light: [[1111, 'night']],
    cam: [{ f: 1111, p: [HILL, 1.9, 6], t: [HILL, 0.5, -40], fov: 46 }, { f: 1176, p: [HILL, 7.5, 15], t: [HILL, -3, -70], fov: 50 }],
    dof: { cInf: 0 } },
  { f0: 1177, f1: 1305, name: 'cry', focus: [HILL, 0, -2], light: [[1177, 'hillsDay']],
    cam: [{ f: 1177, p: [HILL + 0.3, 1.1, 6.5], t: [HILL, 1.7, -3], fov: 42 }, { f: 1212, p: [HILL + 0.2, 1.3, 5.0], t: [HILL, 1.7, -3], fov: 42 },
      { f: 1236, p: [HILL + 0.1, 1.75, 1.9], t: [HILL, 1.7, -1], fov: 40, ease: 'out' }, { f: 1262, p: [HILL + 0.05, 1.75, 1.7], t: [HILL, 1.7, -1], fov: 40 },
      { f: 1290, p: [HILL + 0.8, 3.4, 9.5], t: [HILL, 1.6, -3], fov: 44, roll: -3, ease: 'out' }, { f: 1305, p: [HILL + 0.85, 3.5, 9.8], t: [HILL, 1.6, -3], fov: 44, roll: -3 }],
    kicks: [{ f: 1266, a: 0.06 }], dof: { cInf: 0 } },
  { f0: 1306, f1: 1532, name: 'vote', focus: [0, 0, -3], light: [[1306, 'hallDay'], [1470, 'hallDay'], [1500, 'cold']],
    cam: [{ f: 1306, p: [0.6, 2.3, 4.6], t: [0, 1.5, -3.6], fov: 44 }, { f: 1340, p: [0.5, 2.2, 3.6], t: [0.4, 1.6, -3.6], fov: 44 },
      { f: 1356, p: [2.6, 2.4, -2.9], t: [3.6, 2.45, -6], fov: 34, ease: 'out' }, { f: 1388, p: [2.65, 2.4, -3.0], t: [3.6, 2.45, -6], fov: 34 },
      { f: 1404, p: [0.75, 1.75, -1.3], t: [1.25, 1.65, -4.5], fov: 36, ease: 'out' }, { f: 1482, p: [0.85, 1.74, -1.7], t: [1.3, 1.65, -4.5], fov: 36 },
      { f: 1497, p: [-3.3, 1.8, 1.1], t: [-0.6, 1.68, -3.0], fov: 40, ease: 'out' }, { f: 1532, p: [-3.1, 1.78, 0.6], t: [-1.6, 1.7, -1.4], fov: 38 }],
    kicks: [{ f: 1499, a: 0.04 }], dof: { cInf: 9, rack: [[1404, 'off'], [1484, 'off'], [1500, 'and']] } },
  { f0: 1533, f1: 1575, name: 'stormout', focus: [-3, 0, -1], light: [[1533, 'cold']],
    cam: [{ f: 1533, p: [-3.0, 1.8, 0.8], t: [-2.2, 1.65, -1.3], fov: 40 }, { f: 1560, p: [-2.5, 1.8, 2.6], t: [-6.9, 1.3, -0.5], fov: 44 }, { f: 1575, p: [-2.7, 1.8, 2.4], t: [-6.9, 1.3, -0.5], fov: 44 }],
    kicks: [{ f: 1571, a: 0.06 }], dof: { cInf: 0 } },
  { f0: 1576, f1: 1700, name: 'arrest', focus: [0, 0, -2.5], light: [[1576, 'cold']],
    cam: [{ f: 1576, p: [0.5, 2.0, 3.8], t: [0, 1.5, -3], fov: 42 }, { f: 1700, p: [0.25, 1.8, 0.9], t: [0, 1.6, -3.4], fov: 42 }],
    kicks: [{ f: 1621, a: 0.05 }], dof: { cInf: 6, target: [0, 1.7, -1.6] } },
  { f0: 1701, f1: 1778, name: 'sentence', focus: [0, 0, -2.5], light: [[1701, 'cold'], [1740, 'cold'], [1762, 'colder']],
    cam: [{ f: 1701, p: [0.85, 1.72, 0.9], t: [0.1, 1.72, -2.4], fov: 38 }, { f: 1756, p: [0.75, 1.72, 0.5], t: [0.05, 1.72, -2.4], fov: 38 },
      { f: 1778, p: [0.2, 1.74, -0.45], t: [0.0, 1.72, -1.6], fov: 34, roll: 4, ease: 'out' }],
    kicks: [{ f: 1758, a: 0.06 }], dof: { cInf: 10, target: [0, 1.72, -1.6] } },
  { f0: 1779, f1: 1816, name: 'emptyhill', focus: [HILL + 4, 0, -4], light: [[1779, 'duskSad']],
    cam: [{ f: 1779, p: [HILL - 1.5, 1.4, 6], t: [HILL + 4.5, 2.2, -6], fov: 42 }, { f: 1816, p: [HILL - 0.6, 1.5, 3.8], t: [HILL + 4.8, 2.4, -6], fov: 40 }],
    dof: { cInf: 0 } },
  { f0: 1817, f1: 1971, name: 'today', focus: [MOD, 0, -4], light: [[1817, 'festive']],
    cam: [{ f: 1817, p: [MOD + 0.3, 1.35, 6.5], t: [MOD, 2.4, -6], fov: 46 }, { f: 1842, p: [MOD + 0.25, 1.5, 5.6], t: [MOD, 2.8, -6], fov: 46 },
      { f: 1905, p: [MOD + 0.1, 5.9, -1.4], t: [MOD, 6.7, -7], fov: 38, via: [[MOD + 0.2, 3.0, 3.0]] }, { f: 1935, p: [MOD + 0.1, 6.0, -1.6], t: [MOD, 6.8, -7], fov: 38 },
      { f: 1971, p: [MOD + 0.4, 4.6, 4.5], t: [MOD, 6.3, -7], fov: 48, ease: 'out' }],
    kicks: [{ f: 1950, a: 0.03 }], dof: { cInf: 0 } },
];
export function shotAt(f) { for (const s of SHOTS) if (f >= s.f0 && f <= s.f1) return s; return SHOTS[SHOTS.length - 1]; }
export function camAt(f) { const s = shotAt(f); return camFromKeys(s.cam, f, { kicks: s.kicks || [] }); }
export function lightFor(f) {
  const s = shotAt(f), L = s.light;
  let a = L[0], b = L[0];
  for (let i = 0; i < L.length; i++) if (L[i][0] <= f) { a = L[i]; b = L[i + 1] || L[i]; }
  const t = a === b ? 0 : ss((f - a[0]) / (b[0] - a[0]));
  return mixL(LIGHTS[a[1]], LIGHTS[b[1]], t);
}
const dist = (a, b) => Math.hypot(a[0] - b[0], a[1] - b[1], a[2] - b[2]);
export function dofAt(f, cam) {
  const s = shotAt(f), d = s.dof || { cInf: 0 };
  let cInf = d.cInf, target = d.target || cam.t;
  if (s.name === 'pier') { cInf = lerp(0, 8, ss(prog(f, 905, 935))); }
  if (s.name === 'vote') {
    // rack between official (1.4,-4.5) and Andrés (-2.2,-1.2)
    const off = [1.4, 1.7, -4.5], and = [-2.2, 1.7, -1.2];
    if (f < 1404) { cInf = f > 1350 && f < 1395 ? 0 : 6; target = cam.t; }
    else if (f < 1484) { return { focus: dist(cam.p, off), cInf: 6 }; } else { const t = ss(prog(f, 1486, 1500)); const dOff = dist(cam.p, off), dAnd = dist(cam.p, and); return { focus: lerp(dOff, dAnd, t), cInf: 10 }; }
  }
  return { focus: Math.max(0.3, dist(cam.p, target)), cInf };
}

// ---------- post (flashes) ----------
const FLASH = [105, 451, 666, 786, 946, 1111, 1177, 1306, 1576, 1817];
const DIP = [1779];
export function postAt(f) {
  let flash = 0, fade = 0;
  for (const c of FLASH) { if (f >= c - 2 && f < c) flash = Math.max(flash, (f - c + 3) / 3 * 0.85); if (f >= c && f < c + 6) flash = Math.max(flash, 1 - (f - c) / 6); }
  for (const c of DIP) { if (f >= c - 4 && f < c) fade = Math.max(fade, (f - c + 5) / 5); if (f >= c && f < c + 8) fade = Math.max(fade, 1 - (f - c) / 8); }
  if (f >= 1966) fade = Math.max(fade, (f - 1965) / 6 * 0.0);
  // firework light flashes
  const o = { flash, fade };
  return o;
}

// ---------- actors ----------
let SEED = {};
function sid(id) { if (!(id in SEED)) SEED[id] = Object.keys(SEED).length * 1.37 + 0.5; return SEED[id]; }
function A(f, id, cast, x, z, o = {}) {
  const sd = sid(id); const s = o.s ?? 1;
  const I = o.still ? { dy: 0, rot: 0, tilt: 0 } : idle(f, sd);
  let sc = 1;
  if (o.pop !== undefined) { if (f < o.pop) return null; sc = Math.max(0.001, action(f, o.pop, 10)); }
  const st = { pose: o.pose || 'hang', arms: o.arms, expr: o.expr || 'neutral', prop: o.prop, propL: o.propL, look: o.look || 0, lookY: o.lookY || 0,
    tilt: (o.tilt || 0) + I.tilt, blink: o.still ? false : (o.blink ?? blinkAt(f, sd * 10)), walk: o.walk || 0, wph: o.wph || 0 };
  return { id, cast, x, y: o.y || 0, z, s: s * sc, sy: o.sy || 1, dy: (I.dy + (o.dy || 0)) * s, rot: I.rot + (o.rot || 0), st, flip: o.flip, noBlob: o.noBlob, statue: o.statue };
}
// interpolate arm poses
function blendPose(p1, p2, t) { return [[lerp(p1[0][0], p2[0][0], t), lerp(p1[0][1], p2[0][1], t)], [lerp(p1[1][0], p2[1][0], t), lerp(p1[1][1], p2[1][1], t)]]; }
import { POSES } from './toon.js';
function poseT(a, b, t) { return blendPose(POSES[a], POSES[b], clamp(t, -0.2, 1.3)); }
const laughT = (f, s = 0) => Math.sin(f * 0.9 + s) * 5;
const laughB = (f, s = 0) => Math.abs(Math.sin(f * 0.45 + s)) * 0.03;

export function actorsAt(f) {
  const s = shotAt(f); const L = [];
  const push = a => { if (a) L.push(a); };
  switch (s.name) {
    case 'hook': {
      const up = action(f, 12, 12);
      const drop = ss(prog(f, 64, 74));
      const arms = blendPose(poseT('hang', 'fist', up), POSES.hangTight, drop);
      const expr = f < 14 ? 'determined' : f < 62 ? 'shout' : f < 66 ? 'determined' : 'shock';
      push(A(f, 'andres', 'andresKKK', 0, -4.6, { arms, expr: f >= 30 && f < 62 ? 'proud' : expr, dy: bobs(f, [17, 56]) }));
      for (const [id, cast, side] of [['sold1', 'soldier1', -1], ['sold2', 'soldier2', 1]]) {
        const w = walk(f, 48, 22, 4); if (f < 46) continue;
        const x = lerp(side * 3.2, side * 0.95, w.t);
        push(A(f, id, cast, x, -4.4, { arms: f > 64 ? poseT('rifle', 'grab', action(f, 64, 8)) : POSES.rifle, prop: f > 64 ? null : 'rifle', expr: 'angry', walk: w.on, wph: w.ph, flip: side > 0 }));
      }
      break;
    }
    case 'tondo': {
      const X = TONDO;
      const kids = [['sib5', 0.5], ['sib4', 0.56], ['sib3', 0.62], ['sib2', 0.68], ['sib1', 0.74]];
      const sad = f > 262;
      kids.forEach(([c, sc], i) => push(A(f, c, c, X - 1.15 + i * 0.46, -2.6 + (i % 2) * 0.25, { s: sc, pop: 199 + i * 4, expr: sad ? 'sad' : 'smile', lookY: sad ? -1 : 0, look: sad ? -0.4 : 0 })));
      const teen = f >= 258;
      const sc = teen ? lerp(0.6, 0.86, action(f, 258, 10)) : 0.82;
      push(A(f, 'andres', teen ? 'andresTeen' : 'andresKid', X + 1.2, -2.8, { s: sc, pop: 219, expr: sad ? 'sad' : 'proud', pose: sad ? 'hang' : 'hip', lookY: sad ? -1 : 0 }));
      // passers-by early on
      const w = walk(f, 105, 140, 14);
      push(A(f, 'vendor', 'vendor', lerp(X - 14, X - 4, w.t), 1.2, { walk: 1, wph: w.ph, pose: 'hang' }));
      break;
    }
    case 'stall': {
      const X = TONDO + 7;
      const canes = f < 341;
      const offer = f >= 345 ? action(f, 345, 12) : 0;
      push(A(f, 'andres', 'andresTeen', X - 0.55, -0.6, { s: 0.9, pose: canes ? 'canes' : null, arms: canes ? null : poseT('hang', 'sell', offer), prop: canes ? 'canes' : 'fan', expr: f > 380 ? 'smile' : 'determined', look: f > 345 && f < 400 ? 0.8 : 0, dy: bobs(f, [321, 343]) }));
      const pay = f >= 367 ? action(f, 367, 12) : 0;
      push(A(f, 'cust', 'customer', X + 0.65, 0.2, { arms: poseT('hang', 'reachR', pay), prop: f >= 367 && f < 392 ? 'coin' : null, expr: 'smile', look: -0.8, flip: true }));
      const fed = f >= 400;
      push(A(f, 'sib1', 'sib1', X - 1.45, 0.35, { s: 0.74, pose: fed ? 'holdR' : 'hang', prop: fed ? 'bowl' : null, expr: fed ? 'smile' : 'worried', pop: fed ? undefined : undefined }));
      push(A(f, 'sib2', 'sib2', X - 1.95, 0.15, { s: 0.68, pose: fed ? 'holdR' : 'hang', prop: fed ? 'bowl' : null, expr: fed ? 'laugh' : 'neutral' }));
      push(A(f, 'sib5', 'sib5', X - 1.0, 0.75, { s: 0.5, pose: fed ? 'holdR' : 'hang', prop: fed ? 'bowl' : null, expr: fed ? 'smile' : 'neutral' }));
      break;
    }
    case 'reading': {
      const X = ROOM;
      const slate = f < 497;
      const readUp = f >= 499 ? action(f, 499, 12) : 0;
      const lower = ss(prog(f, 478, 492));
      push(A(f, 'andres', 'andresTeen', X - 1.2, -1.45, { s: 0.92, arms: slate ? blendPose(POSES.holdR, POSES.hang, lower) : poseT('hang', 'read', readUp), prop: slate ? 'slate' : (f >= 499 ? 'book' : null),
        expr: f < 497 ? 'sad' : f < 640 ? 'determined' : 'shock', lookY: f >= 503 && f < 640 ? 0.6 : 0, dy: bobs(f, [474, 532, 637]) }));
      break;
    }
    case 'clerk': {
      const X = ROOM;
      const night = f >= 722;
      const ph = ((f - 674) % 10 + 10) % 10; const stamping = f >= 674 && f < 714;
      const down = stamping ? (ph < 5 ? ss(ph / 5) : 1 - ss((ph - 5) / 5)) : 0;
      const st1 = stamping && ph >= 4 && ph <= 6, st2 = false;
      push(A(f, 'andres', 'andresClerk', X - 0.15, -2.78, { arms: night ? POSES.hang : poseT('stamp', 'stampDown', down), prop: night ? null : 'stamp', expr: night ? 'smile' : 'neutral', look: night ? 1 : 0, lookY: night ? -0.6 : 0, tilt: night ? 6 : 0, dy: (st1 || st2) ? -0.01 : 0 }));
      break;
    }
    case 'pier': {
      const X = PIER;
      // Rizal + guard walk the pier, board, vanish
      const w = walk(f, 790, 82, 10);
      const b = prog(f, 872, 896);
      {
        const sp = sst(prog(f, 898, 1000)) * 0.6; const sx = 904.2 + sp * 30, sz = -11 - sp * 70;
        const bx = lerp(X, sx - 1.3, ss(b)), bz = lerp(-8.6, sz + 2.2, ss(b)), by = lerp(0.1, 1.38, ss(b));
        const z = f < 872 ? lerp(1.2, -8.6, w.t) : bz, x = f < 872 ? X : bx;
        const moving = f < 896 ? 1 : 0;
        push(A(f, 'rizal', 'rizal', x, z, { y: f < 872 ? 0.1 : by, walk: moving, wph: f * 0.25, expr: 'worried', pose: f > 905 ? 'wave' : 'hang', look: f > 905 ? -0.6 : 0, noBlob: f >= 872 }));
        push(A(f, 'guard', 'guard', x + 0.6, z + 0.35, { y: f < 872 ? 0.1 : by, walk: moving, wph: f * 0.25 + 1.5, expr: 'angry', pose: 'rifle', prop: 'rifle', noBlob: f >= 872 }));
      }
      const mad = f >= 912;
      push(A(f, 'andres', 'andres', X - 1.58, 8.6, { y: 0, pose: mad ? 'fist' : 'hang', arms: mad ? poseT('hang', 'hip', action(f, 912, 10)) : null, expr: f < 848 ? 'worried' : mad ? 'angry' : 'sad', look: 0.3, lookY: 0.2, flip: false }));
      break;
    }
    case 'oath': {
      const X = ROOM;
      const cheer = f >= 1004;
      const raise = f >= 998 ? action(f, 998, 12) : 0;
      push(A(f, 'andres', 'andres', X - 0.35, -0.85, { arms: poseT('hang', 'fist', raise), expr: f < 996 ? 'determined' : 'shout', dy: bobs(f, [1006]) }));
      const mem = [['m1', 'kkk1', X - 1.85, -1.75], ['m2', 'kkk2', X + 0.95, -1.35], ['m3', 'kkk3', X + 1.75, -1.95], ['m4', 'kkk4', X - 0.65, -2.85], ['m5', 'kkk2', X + 0.55, -2.85]];
      mem.forEach(([id, c, x, z], i) => push(A(f, id, c, x, z, { pose: cheer && f > 1010 + i * 3 ? 'up' : 'hang', expr: cheer ? 'laugh' : 'determined', dy: cheer ? laughB(f, i) : 0, tilt: cheer ? laughT(f, i) : 0 })));
      break;
    }
    case 'lanterns': break;
    case 'cry': {
      const X = HILL;
      const tear = f >= 1221 ? action(f, 1221, 9) : 0;
      const shout = f >= 1264;
      const armsA = shout ? poseT('tearOpen', 'fist', action(f, 1264, 10)) : poseT('read', 'tearOpen', tear);
      push(A(f, 'andres', 'andresKKK', X, -1.0, { arms: armsA, prop: shout ? 'bolo' : (tear > 0.3 ? 'halfR' : 'paper'), propL: !shout && tear > 0.3 ? 'halfL' : null, expr: f < 1215 ? 'determined' : shout ? 'shout' : 'angry', dy: bobs(f, [1221, 1266]) }));
      const crowd = [['c1', 'kkk1', X - 1.7, -2.6], ['c2', 'kkk3', X + 1.6, -2.4], ['c3', 'kkk4', X - 3.0, -3.6], ['c4', 'kkk2', X + 2.9, -3.8], ['c5', 'soldier1', X - 0.7, -4.4], ['c6', 'kkk1', X + 0.9, -4.8], ['c7', 'kkk3', X - 2.2, -5.6], ['c8', 'kkk4', X + 2.2, -5.9]];
      crowd.forEach(([id, c, x, z], i) => {
        const t0 = 1230 + i * 3; const t = f >= t0 ? action(f, t0, 9) : 0; const sh = f >= 1266 + i;
        const isFlag = id === 'c4';
        push(A(f, id, c, x, z, { arms: sh ? (isFlag ? POSES.flagHold : POSES.cheer) : (isFlag ? POSES.flagHold : poseT('read', 'tearOpen', t)), prop: isFlag ? 'flagKKK' : (sh ? (i % 2 ? 'bolo' : null) : (t > 0.3 ? 'halfR' : 'paper')), propL: !isFlag && !sh && t > 0.3 ? 'halfL' : null, expr: sh ? 'shout' : 'angry', dy: sh ? laughB(f, i) : 0 }));
      });
      break;
    }
    case 'vote': {
      const offPoint = f >= 1404 ? action(f, 1404, 12) : 0;
      const laughing = f >= 1490;
      push(A(f, 'off1', 'official1', 1.4, -4.5, { arms: laughing ? POSES.laugh : poseT('hang', 'point', offPoint), expr: laughing ? 'laugh' : f >= 1404 ? 'smile' : 'neutral', look: f >= 1404 ? -1 : 0, tilt: laughing ? laughT(f) : 0, dy: (laughing ? laughB(f) : 0) + bobs(f, [1415, 1438, 1461]) }));
      push(A(f, 'off2', 'official2', -1.4, -4.5, { pose: laughing ? 'belly' : 'hang', expr: laughing ? 'laugh' : 'neutral', tilt: laughing ? laughT(f, 1) : 0, dy: laughing ? laughB(f, 1) : 0 }));
      push(A(f, 'off3', 'official3', 0, -4.7, { pose: laughing ? 'belly' : 'hip', expr: laughing ? 'laugh' : 'neutral', tilt: laughing ? laughT(f, 2) : 0, dy: laughing ? laughB(f, 2) : 0 }));
      push(A(f, 'del1', 'kkk1', 3.6, -1.0, { expr: f > 1376 ? 'worried' : 'neutral', look: -1 }));
      push(A(f, 'del2', 'kkk3', 4.7, -1.8, { expr: laughing ? 'laugh' : 'neutral', look: -1, pose: laughing ? 'belly' : 'hang', dy: laughing ? laughB(f, 3) : 0 }));
      const ex = f < 1360 ? 'determined' : f < 1415 ? 'worried' : f < 1494 ? 'shock' : 'angry';
      push(A(f, 'andres', 'andresKKK', -2.2, -1.2, { expr: ex, pose: f >= 1494 ? 'hangTight' : 'hang', look: 0.7, sy: f >= 1494 ? 1 - 0.03 * ss(prog(f, 1494, 1502)) : 1 }));
      break;
    }
    case 'stormout': {
      const w = walk(f, 1538, 30, 7);
      if (f < 1569) push(A(f, 'andres', 'andresKKK', lerp(-2.2, -7.9, w.t), lerp(-1.2, -0.5, w.t), { expr: 'angry', pose: 'hangTight', walk: w.on, wph: w.ph, dy: bobs(f, [1542, 1551]) }));
      push(A(f, 'off1', 'official1', 1.4, -4.5, { pose: 'laugh', expr: 'laugh', tilt: laughT(f), dy: laughB(f) }));
      push(A(f, 'off2', 'official2', -1.4, -4.5, { pose: 'belly', expr: 'smile' }));
      break;
    }
    case 'arrest': {
      const grab = f >= 1621 ? action(f, 1621, 10) : 0;
      push(A(f, 'andres', 'andresKKK', 0, -1.6, { arms: poseT('hang', 'hangTight', grab), expr: f < 1615 ? 'worried' : 'shock', sy: 1 - 0.03 * grab, dy: bobs(f, [1621]) }));
      for (const [id, cast, side] of [['sold1', 'soldier1', -1], ['sold2', 'soldier2', 1]]) {
        const w = walk(f, 1596, 26, 5);
        push(A(f, id, cast, lerp(side * 3.4, side * 0.95, w.t), lerp(-0.8, -1.45, w.t), { arms: f >= 1618 ? poseT('rifle', 'grab', action(f, 1618, 8)) : POSES.rifle, prop: f >= 1618 ? null : 'rifle', expr: 'angry', walk: w.on, wph: w.ph, flip: side > 0 }));
      }
      const judgeUp = f >= 1663;
      push(A(f, 'j1', 'judge1', 1.4, -4.5, { expr: 'angry', pose: judgeUp ? 'point' : 'hang', flip: true }));
      push(A(f, 'j2', 'judge2', 0, -4.55, { expr: 'angry' }));
      push(A(f, 'j3', 'judge3', -1.4, -4.5, { expr: 'neutral' }));
      break;
    }
    case 'sentence': {
      push(A(f, 'andres', 'andresKKK', 0, -1.6, { pose: 'hangTight', sy: 0.97, expr: f < 1758 ? 'shock' : 'sad', tilt: f > 1760 ? -6 * ss(prog(f, 1760, 1775)) : 0, blink: (f > 1768 && f < 1776) || undefined }));
      for (const [id, cast, side] of [['sold1', 'soldier1', -1], ['sold2', 'soldier2', 1]]) push(A(f, id, cast, side * 0.95, -1.45, { pose: 'grab', expr: 'angry', flip: side > 0 }));
      const sp = f >= 1744 ? (f < 1758 ? -ss(prog(f, 1744, 1756)) * 0.2 : 1) : 0;
      push(A(f, 'j1', 'judge1', 1.4, -4.5, { arms: f < 1740 ? POSES.stampDown : f < 1756 ? poseT('stampDown', 'stamp', action(f, 1740, 10)) : poseT('stamp', 'stampDown', ss(prog(f, 1756, 1759))), prop: 'stamp', expr: 'angry', flip: true }));
      push(A(f, 'j2', 'judge2', 0.1, -4.55, { expr: 'angry' }));
      break;
    }
    case 'emptyhill': break;
    case 'today': {
      const X = MOD;
      push(A(f, 'statue', 'statue', X, -7, { y: 4.33, s: 1.45, still: true, arms: POSES.statue, prop: 'bolo', expr: 'determined', noBlob: true, statue: true }));
      const cheer = f >= 1916;
      const crowd = [['p1', 'modern1', X - 1.6, 2.0], ['p2', 'modern2', X + 1.5, 1.6], ['p3', 'modern3', X - 2.8, 0.4], ['p4', 'modern4', X + 0.4, 2.6, 0.7], ['p5', 'modern5', X + 2.7, 0.2], ['p6', 'modern2', X - 0.6, -0.6], ['p7', 'modern3', X + 1.3, -1.2], ['p8', 'modern1', X - 3.6, -1.8], ['p9', 'modern5', X + 3.8, -1.6]];
      crowd.forEach(([id, c, x, z, sc], i) => {
        const wave = Math.sin(f * 0.25 + i) * 15;
        const arms = cheer ? (i % 3 === 0 ? POSES.cheer : [[8, 6], [150 + wave, 20]]) : [[8, 6], [60 + wave * 0.5, 60]];
        push(A(f, id, c, x, z, { s: sc || 1, arms, prop: i % 3 === 0 && cheer ? null : 'phflag', expr: cheer ? 'laugh' : 'smile', lookY: -0.8, dy: cheer ? laughB(f, i) : 0 }));
      });
      break;
    }
  }
  return L;
}

// ---------- world state ----------
function rand(i) { const s = Math.sin(i * 91.7 + 13.1) * 43758.5; return s - Math.floor(s); }
export function worldAt(f) {
  const s = shotAt(f); const ws = { fx: [] };
  const n = s.name;
  ws.table = !(n === 'hook');
  ws.ballot = n === 'vote';
  ws.tally = n === 'vote' || n === 'stormout';
  if (ws.tally) { const t = prog(f, 1324, 1380); ws.tallyA = Math.round(lerp(0, 8, Math.min(1, t * 1.6))); ws.tallyB = Math.round(lerp(0, 19, t)); }
  ws.door = n === 'stormout' ? (f < 1552 ? 0 : f < 1567 ? -1.4 * easeOut(prog(f, 1552, 1560)) : -1.4 * (1 - easeOut(prog(f, 1567, 1571)))) : 0;
  ws.hand = n === 'oath' ? handAt(f) : null;
  ws.hallFlagTint = n === 'hook' ? mixC('#ffffff', '#8a90b0', ss(prog(f, 46, 70))) : (n === 'arrest' || n === 'sentence') ? '#9aa0c0' : '#ffffff';
  ws.night = n === 'reading' || n === 'oath' || (n === 'clerk' && f >= 724);
  ws.roomFlag = n === 'oath';
  ws.books = n === 'reading' || n === 'clerk';
  ws.oath = n === 'oath';
  ws.oathN = n === 'oath' ? [1054, 1063, 1073, 1082, 1089, 1096].filter(x => f >= x).length : 0;
  ws.floorBooks = n === 'reading' ? Math.round(lerp(2, 18, prog(f, 506, 545))) : 18;
  ws.dream = n === 'clerk' ? clamp(action(f, 744, 12), 0, 1.15) : 0;
  const L = lightFor(f); ws.candle = L.candle || 0;
  ws.ship = n === 'pier' ? sst(prog(f, 898, 1000)) * 0.6 : 0;
  ws.lanterns = n === 'lanterns' ? lerp(3, 250, ss(prog(f, 1118, 1166))) : 0;
  if (n === 'today') { ws.fill2 = 30; ws.fill2Pos = [MOD, 3, -2]; ws.fill2Col = '#ffcf8a'; }
  if (n === 'hook' || n === 'vote' || n === 'arrest' || n === 'sentence' || n === 'stormout') { ws.fill2 = 0; }
  // ---- fx ----
  if (n === 'tondo' && f > 250) for (let i = 0; i < 10; i++) { const t0 = 250 + i * 5; const t = (f - t0) / 30; if (t < 0) continue; ws.fx.push({ k: 'leaves', x: TONDO - 2.5 + rand(i) * 4 + Math.sin(t * 2 + i) * 0.4, y: 3.8 - t * 0.9, z: -2 + rand(i + 9) * 2, r: [t * 3 + i, t * 2, t * 4] }); }
  if (n === 'emptyhill') for (let i = 0; i < 14; i++) { const t = (f - 1779 + i * 7) / 30; ws.fx.push({ k: 'leaves', x: HILL + 5.5 - 2 + t * 1.8 + rand(i) * 2, y: 4.5 - t * 0.8 - rand(i + 3) * 1.5, z: -6 + rand(i + 5) * 3 + t * 0.5, r: [t * 3 + i, t * 2, t * 4], c: '#c8783a' }); }
  if (n === 'cry' && f >= 1222) {
    const srcs = [[HILL, 1.45, -1.0, 1222]]; for (let i = 0; i < 8; i++) srcs.push([HILL + [-1.7, 1.6, -3.0, 2.9, -0.7, 0.9, -2.2, 2.2][i], 1.45, [-2.6, -2.4, -3.6, -3.8, -4.4, -4.8, -5.6, -5.9][i], 1231 + i * 3]);
    srcs.forEach(([x0, y0, z0, t0], si) => { if (si === 4) return; for (let k = 0; k < 7; k++) { const t = (f - t0) / 30; if (t < 0) continue; const id = si * 7 + k; const vx = (rand(id) - 0.5) * 2.6, vy = 2.2 + rand(id + 1) * 2.4, vz = 0.6 + rand(id + 2) * 1.8; const fl = Math.sin(t * 6 + id) * 0.15; ws.fx.push({ k: 'scraps', x: x0 + vx * t + fl, y: Math.max(0.03, y0 + vy * t - 2.2 * t * t * 0.5 * 2), z: z0 + vz * t, r: [t * 7 + id, t * 5, t * 3 + id] }); } });
  }
  if (n === 'stormout' && f >= 1571) for (let i = 0; i < 8; i++) { const t = (f - 1571) / 30; ws.fx.push({ k: 'dust', x: -6.8 + t * (0.5 + rand(i)), y: 0.3 + rand(i + 1) * 1.8 + t * 0.3, z: -1.2 + rand(i + 2) * 1.6, s: 0.6 + t * 1.5, o: Math.max(0, 0.7 - t * 1.2) }); }
  if (n === 'sentence' && f >= 1758) for (let i = 0; i < 6; i++) { const t = (f - 1758) / 30; ws.fx.push({ k: 'dust', x: 1.3 + (rand(i) - 0.5) * 0.8 * (1 + t * 3), y: 0.98 + t * 0.3, z: -3.4 + (rand(i + 4) - 0.5) * 0.4, s: 0.25 + t * 0.8, o: Math.max(0, 0.6 - t * 1.0) }); }
  if (n === 'today') {
    const bursts = [[1892, MOD - 14, 26, -40, '#ffd23f'], [1904, MOD + 16, 30, -46, '#ff5a6a'], [1919, MOD - 6, 32, -36, '#7ad0ff'], [1928, MOD + 9, 24, -34, '#ffffff'], [1937, MOD - 18, 22, -44, '#9aff7a'], [1946, MOD + 1, 30, -30, '#ffd23f'], [1949, MOD - 9, 28, -32, '#ff5a6a'], [1952, MOD + 11, 33, -38, '#7ad0ff'], [1958, MOD - 3, 36, -45, '#ffffff']];
    for (const [t0, bx, by, bz, c] of bursts) {
      const t = (f - t0) / 30; if (t < -0.5 || t > 1.6) continue;
      if (t < 0) { ws.fx.push({ k: 'sparks', x: bx, y: by + t * 30, z: bz, s: 0.8, c: '#ffd9a0', o: 1 }); continue; }
      const nS = 44;
      for (let k = 0; k < nS; k++) { const a = k / nS * Math.PI * 2, e = (rand(k + t0) - 0.5) * 2.4; const sp = 11 * (1 - Math.exp(-t * 3.5)); ws.fx.push({ k: 'sparks', x: bx + Math.cos(a) * Math.cos(e) * sp, y: by + Math.sin(e) * sp - t * t * 3, z: bz + Math.sin(a) * Math.cos(e) * sp * 0.6, s: 2.4 * (1 - t / 1.8), c, o: Math.max(0, 1 - t / 1.5) }); }
    }
  }
  return ws;
}

// thumb-press hand over the oath paper (canvas coords of the paper, 256x340)
const PRINTS = [[60, 230], [128, 240], [196, 228], [80, 292], [160, 296], [210, 286]];
const PT_T = [1054, 1063, 1073, 1082, 1089, 1096];
function handAt(f) {
  if (f < 1042 || f > 1108) return null;
  let pos, lift = 1;
  const start = [128, 470], end = [150, 480];
  if (f < PT_T[0] - 2) { const t = sst(prog(f, 1042, PT_T[0] - 2)); pos = [lerp(start[0], PRINTS[0][0], t), lerp(start[1], PRINTS[0][1], t)]; }
  else if (f > PT_T[5] + 2) { const t = sst(prog(f, PT_T[5] + 2, 1106)); pos = [lerp(PRINTS[5][0], end[0], t), lerp(PRINTS[5][1], end[1], t)]; }
  else {
    let i = 0; for (let k = 0; k < 6; k++) if (f >= PT_T[k] - 2) i = k;
    if (f <= PT_T[i] + 2) { pos = PRINTS[i]; lift = Math.abs(f - PT_T[i]) / 2; }
    else { const t = sst(prog(f, PT_T[i] + 2, PT_T[i + 1] - 2)); pos = [lerp(PRINTS[i][0], PRINTS[i + 1][0], t), lerp(PRINTS[i][1], PRINTS[i + 1][1], t)]; }
  }
  return { u: pos[0], v: pos[1], lift: clamp(lift) };
}
