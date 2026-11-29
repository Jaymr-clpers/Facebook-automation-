// Motion helpers: all pure functions of frame.
export const clamp = (x, a = 0, b = 1) => Math.max(a, Math.min(b, x));
export const lerp = (a, b, t) => a + (b - a) * t;
export const ss = t => { t = clamp(t); return t * t * (3 - 2 * t); };
export const sst = t => { t = clamp(t); return t * t * t * (t * (t * 6 - 15) + 10); }; // smootherstep
export const easeOut = t => { t = clamp(t); return 1 - Math.pow(1 - t, 3); };
export const easeIn = t => { t = clamp(t); return t * t * t; };
export const prog = (f, a, b) => clamp((f - a) / (b - a));
export const lerp3 = (a, b, t) => [lerp(a[0], b[0], t), lerp(a[1], b[1], t), lerp(a[2], b[2], t)];
function hash(n) { const s = Math.sin(n * 127.1 + 311.7) * 43758.5453; return s - Math.floor(s); }
export function noise1(x) { const i = Math.floor(x), f = x - i; const u = f * f * (3 - 2 * f); return lerp(hash(i), hash(i + 1), u) * 2 - 1; }

// anticipation -> overshoot -> spring settle, 0..1 (can exceed)
export function action(f, start, dur = 12) {
  const t = (f - start) / dur;
  if (t <= 0) return 0;
  if (t < 0.18) return -0.08 * Math.sin(t / 0.18 * Math.PI); // anticipate
  const u = (t - 0.18) / 0.82;
  if (u >= 3) return 1;
  return 1 - Math.exp(-5 * u) * Math.cos(u * 7.5);
}
export function spring(f, start, k = 6, w = 9) {
  const t = (f - start) / 30;
  if (t <= 0) return 0;
  return 1 - Math.exp(-k * t) * Math.cos(w * t);
}

export function idle(f, seed = 0) {
  const t = f / 30;
  return {
    dy: Math.sin(t * 2.2 + seed * 1.7) * 0.012 + noise1(t * 0.7 + seed * 9) * 0.006,
    rot: noise1(t * 0.5 + seed * 3.3) * 0.02,
    tilt: noise1(t * 0.4 + seed * 5.1) * 4,
  };
}
export function blinkAt(f, seed = 0) {
  const period = 95 + (seed * 37) % 50;
  const ph = (f + seed * 23) % period;
  return ph < 4;
}
// head bob on stressed word frames list
export function bobs(f, frames, amp = 0.025) {
  let b = 0;
  for (const s of frames) { const t = (f - s) / 8; if (t > 0 && t < 1) b += Math.sin(t * Math.PI) * amp; }
  return b;
}

// Catmull-Rom on array of [x,y,z]
export function catmull(pts, t) {
  const n = pts.length - 1;
  const s = clamp(t) * n; const i = Math.min(n - 1, Math.floor(s)); const u = s - i;
  const p0 = pts[Math.max(0, i - 1)], p1 = pts[i], p2 = pts[i + 1], p3 = pts[Math.min(n, i + 2)];
  const r = [];
  for (let k = 0; k < 3; k++) {
    r[k] = 0.5 * ((2 * p1[k]) + (-p0[k] + p2[k]) * u + (2 * p0[k] - 5 * p1[k] + 4 * p2[k] - p3[k]) * u * u + (-p0[k] + 3 * p1[k] - 3 * p2[k] + p3[k]) * u * u * u);
  }
  return r;
}

// keys: [{f, p, t, fov, roll, ease, via:[...]}]; returns {p,t,fov,roll}
export function camFromKeys(keys, f, opt = {}) {
  let a = keys[0], b = keys[0];
  for (let i = 0; i < keys.length; i++) { if (keys[i].f <= f) { a = keys[i]; b = keys[i + 1] || keys[i]; } }
  if (f < keys[0].f) { a = b = keys[0]; }
  let t = a === b ? 0 : (f - a.f) / (b.f - a.f);
  const e = b.ease || 'sst';
  t = e === 'out' ? easeOut(t) : e === 'lin' ? clamp(t) : e === 'in' ? easeIn(t) : sst(t);
  let p = b.via ? catmull([a.p, ...b.via, b.p], t) : lerp3(a.p, b.p, t);
  const tg = lerp3(a.t, b.t, t);
  const fov = lerp(a.fov ?? 40, b.fov ?? 40, t);
  let roll = lerp(a.roll ?? 0, b.roll ?? 0, t);
  // creep: never fully static
  const c = opt.creep ?? 0.025;
  const tt = f / 30;
  p = [p[0] + noise1(tt * 0.35 + 1) * c, p[1] + noise1(tt * 0.3 + 7) * c * 0.7, p[2] + noise1(tt * 0.33 + 13) * c];
  // kicks (impact shakes)
  for (const k of (opt.kicks || [])) {
    const d = f - k.f;
    if (d >= 0 && d < 7) { const amp = (k.a || 0.05) * (1 - d / 7); const s = d % 2 ? -1 : 1; p = [p[0] + s * amp, p[1] - s * amp * 0.6, p[2]]; roll += s * amp * 20; }
  }
  return { p, t: tg, fov, roll };
}

// walk: returns distance progress (0..1) and step phase
export function walk(f, start, dur, steps = 6) {
  const t = clamp((f - start) / dur);
  const moving = f >= start && f <= start + dur;
  return { t: ss(t), ph: t * steps * Math.PI, on: moving ? 1 : 0 };
}
