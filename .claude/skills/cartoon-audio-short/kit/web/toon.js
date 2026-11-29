// Bean-head cartoon cards. Design canvas 600x1000, soles at y=975.
// drawPerson(g, spec, st): spec = look (outfit), st = state (pose/expr/blink/look/tilt/walk/prop).
export const PLUM = '#3b1d3a';
export const DW = 600, DH = 1000, SOLE = 975;
const LW = 9;

const PROPS = {
  adult: { headY: 215, rx: 112, ry: 124, shY: 388, shX: 80, hipY: 690, tw: 84, bw: 76, l1: 138, l2: 122, legX: 36, legW: 46, handR: 26 },
  kid: { headY: 285, rx: 128, ry: 136, shY: 470, shX: 66, hipY: 730, tw: 70, bw: 66, l1: 112, l2: 100, legX: 32, legW: 42, handR: 24 },
};

export const POSES = {
  hang: [[8, 6], [8, 6]],
  hangTight: [[4, 4], [4, 4]],
  wave: [[8, 6], [150, 25]],
  point: [[8, 6], [88, 2]],
  up: [[160, 12], [160, 12]],
  fist: [[8, 6], [168, -8]],
  hip: [[42, -105], [42, -105]],
  hold: [[22, -95], [22, -95]],     // both hands in front of chest
  holdR: [[8, 6], [24, -100]],      // right hand at chest
  lift: [[60, 70], [60, 70]],       // both hands raised to sides, holding
  liftR: [[8, 6], [62, 72]],
  reach: [[70, 4], [70, 4]],
  reachR: [[8, 6], [72, 4]],
  cheek: [[26, -150], [26, -150]],  // hands on cheeks
  tear: [[38, -78], [38, -78]],     // tearing paper in front
  tearOpen: [[52, -62], [52, -62]], // ripped apart
  shrug: [[50, -60], [50, -60]],
  sell: [[8, 6], [55, 60]],         // offering fan up/right
  rifle: [[30, -100], [20, -60]],
  grabbedL: [[60, 10], [8, 6]],
  grabbedB: [[55, 10], [55, 10]],
  stamp: [[8, 6], [95, 45]],
  stampDown: [[8, 6], [35, -30]],
  grab: [[8, 6], [62, -12]],
  canes: [[8, 6], [28, -25]],
  read: [[30, -120], [30, -120]],
  flagUp: [[8, 6], [150, 10]],
  flagHold: [[8, 6], [40, -80]],
  statue: [[8, 6], [120, 30]],
  cheer: [[150, 20], [150, 20]],
  laugh: [[42, -105], [40, -130]],
  belly: [[30, -110], [30, -110]],
};

function P(g, fill, fn, lw = LW) {
  g.beginPath(); fn(); g.closePath();
  if (fill) { g.fillStyle = fill; g.fill(); }
  g.lineWidth = lw; g.strokeStyle = PLUM; g.lineJoin = 'round'; g.lineCap = 'round'; g.stroke();
}
function rr(g, x, y, w, h, r) { g.moveTo(x + r, y); g.arcTo(x + w, y, x + w, y + h, r); g.arcTo(x + w, y + h, x, y + h, r); g.arcTo(x, y + h, x, y, r); g.arcTo(x, y, x + w, y, r); }
const rad = d => d * Math.PI / 180;

function limb(g, x0, y0, x1, y1, x2, y2, w, col) {
  g.lineCap = 'round'; g.lineJoin = 'round';
  g.strokeStyle = PLUM; g.lineWidth = w + LW * 2;
  g.beginPath(); g.moveTo(x0, y0); g.lineTo(x1, y1); g.lineTo(x2, y2); g.stroke();
  g.strokeStyle = col; g.lineWidth = w;
  g.beginPath(); g.moveTo(x0, y0); g.lineTo(x1, y1); g.lineTo(x2, y2); g.stroke();
}
function seg(g, x0, y0, x1, y1, w, col) {
  g.lineCap = 'round';
  g.strokeStyle = PLUM; g.lineWidth = w + LW * 2; g.beginPath(); g.moveTo(x0, y0); g.lineTo(x1, y1); g.stroke();
  g.strokeStyle = col; g.lineWidth = w; g.beginPath(); g.moveTo(x0, y0); g.lineTo(x1, y1); g.stroke();
}

export function drawPerson(g, spec, st) {
  const k = PROPS[spec.kid ? 'kid' : 'adult'];
  const cx = 300;
  const skin = spec.skin || '#c98b5e';
  g.save();
  if (spec.bronze) g.filter = 'grayscale(1) sepia(1) saturate(2.4) hue-rotate(-18deg) brightness(0.62) contrast(1.25)';
  const walk = st.walk || 0, wph = st.wph || 0;
  const liftL = walk * Math.max(0, Math.sin(wph)) * 26, liftR = walk * Math.max(0, -Math.sin(wph)) * 26;

  // ---- arms angles
  let pose = st.arms || POSES[st.pose || 'hang'] || POSES.hang;
  if (typeof pose === 'string') pose = POSES[pose];
  const armPts = side => {
    const s = side === 'L' ? -1 : 1;
    const [a, e] = side === 'L' ? pose[0] : pose[1];
    const sx = cx + s * k.shX, sy = k.shY + 8;
    const ex = sx + s * Math.sin(rad(a)) * k.l1, ey = sy + Math.cos(rad(a)) * k.l1;
    const a2 = a + e;
    const hx = ex + s * Math.sin(rad(a2)) * k.l2, hy = ey + Math.cos(rad(a2)) * k.l2;
    return { sx, sy, ex, ey, hx, hy, ang: Math.atan2(hy - ey, hx - ex) };
  };
  const AL = armPts('L'), AR = armPts('R');

  // ---- long hair behind head
  const hy = k.headY + (st.dy || 0);
  const top = hy - k.ry;
  const hair = spec.hairCol || '#22140f';
  if (spec.hair === 'long') P(g, hair, () => rr(g, cx - k.rx * 1.08, hy - 40, k.rx * 2.16, k.ry * 1.6, 50));
  if (spec.hair === 'bun') P(g, hair, () => g.arc(cx, top - 10, 48, 0, 7));

  // ---- legs
  const pants = spec.pants || '#3a3550', shoe = spec.shoes || (spec.barefoot ? skin : '#3b2a22');
  const legTop = k.hipY - 20, footY = 952;
  for (const s of [-1, 1]) {
    const lift = s < 0 ? liftL : liftR;
    const lx = cx + s * k.legX;
    const fy = footY - lift;
    if (spec.shorts) {
      seg(g, lx, legTop, lx, fy - 10, k.legW - 6, skin);
      P(g, pants, () => rr(g, lx - k.legW / 2 - 6, legTop - 10, k.legW + 12, 120, 14));
    } else {
      P(g, pants, () => rr(g, lx - k.legW / 2, legTop - 10, k.legW, fy - legTop + 6, 16));
    }
    P(g, shoe, () => g.ellipse(lx + s * 12, fy + 6, 38, 20, 0, 0, 7));
  }

  // ---- skirt
  if (spec.skirt) {
    P(g, spec.skirt, () => { g.moveTo(cx - k.bw, k.hipY - 60); g.lineTo(cx + k.bw, k.hipY - 60); g.lineTo(cx + k.bw + 70, 935); g.quadraticCurveTo(cx, 955, cx - k.bw - 70, 935); });
    g.strokeStyle = PLUM; g.lineWidth = 4; g.globalAlpha = 0.5;
    for (const dx of [-40, 0, 40]) { g.beginPath(); g.moveTo(cx + dx * 0.6, k.hipY - 40); g.lineTo(cx + dx * 1.4, 925); g.stroke(); }
    g.globalAlpha = 1;
  }

  // ---- coat tails (behind arms, over legs)
  const shirt = spec.shirt || '#f1ead8';
  if (spec.coat) P(g, spec.coat, () => { g.moveTo(cx - k.tw - 6, k.shY - 6); g.lineTo(cx + k.tw + 6, k.shY - 6); g.lineTo(cx + k.bw + 26, k.hipY + 120); g.lineTo(cx - k.bw - 26, k.hipY + 120); });

  // ---- torso
  P(g, spec.coat || shirt, () => { g.moveTo(cx - k.tw, k.shY - 14); g.quadraticCurveTo(cx, k.shY - 34, cx + k.tw, k.shY - 14); g.quadraticCurveTo(cx + k.tw + 10, k.shY + 40, cx + k.bw, k.hipY); g.lineTo(cx - k.bw, k.hipY); g.quadraticCurveTo(cx - k.tw - 10, k.shY + 40, cx - k.tw, k.shY - 14); });
  if (spec.coat) {
    // shirt front + lapels
    P(g, shirt, () => { g.moveTo(cx - 34, k.shY - 24); g.lineTo(cx + 34, k.shY - 24); g.lineTo(cx + 14, k.shY + 150); g.lineTo(cx - 14, k.shY + 150); });
    if (spec.tie) P(g, spec.tie, () => { g.moveTo(cx - 10, k.shY - 18); g.lineTo(cx + 10, k.shY - 18); g.lineTo(cx + 14, k.shY + 90); g.lineTo(cx, k.shY + 110); g.lineTo(cx - 14, k.shY + 90); });
    g.strokeStyle = PLUM; g.lineWidth = 6;
    g.beginPath(); g.moveTo(cx - 36, k.shY - 22); g.lineTo(cx - 6, k.shY + 160); g.moveTo(cx + 36, k.shY - 22); g.lineTo(cx + 6, k.shY + 160); g.stroke();
    for (let i = 0; i < 2; i++) { g.fillStyle = PLUM; g.beginPath(); g.arc(cx + 22, k.shY + 200 + i * 60, 7, 0, 7); g.fill(); }
  } else {
    // collar + placket
    g.strokeStyle = PLUM; g.lineWidth = 6; g.lineCap = 'round';
    g.beginPath(); g.moveTo(cx - 30, k.shY - 26); g.lineTo(cx, k.shY + 18); g.lineTo(cx + 30, k.shY - 26); g.stroke();
    if (!spec.tshirt) {
      g.beginPath(); g.moveTo(cx, k.shY + 18); g.lineTo(cx, k.hipY - 20); g.stroke();
      g.fillStyle = PLUM; for (let i = 0; i < 4; i++) { g.beginPath(); g.arc(cx + 12, k.shY + 50 + i * 62, 5, 0, 7); g.fill(); }
    }
    if (spec.print) { g.fillStyle = spec.print; g.beginPath(); g.arc(cx, k.shY + 130, 34, 0, 7); g.fill(); }
  }
  if (spec.vest) {
    for (const s of [-1, 1]) P(g, spec.vest, () => { g.moveTo(cx + s * 26, k.shY - 22); g.lineTo(cx + s * k.tw, k.shY - 12); g.quadraticCurveTo(cx + s * (k.tw + 8), k.shY + 60, cx + s * k.bw, k.hipY - 4); g.lineTo(cx + s * 16, k.hipY - 4); g.lineTo(cx + s * 8, k.shY + 60); });
  }
  if (spec.sash) P(g, spec.sash, () => rr(g, cx - k.bw - 4, k.hipY - 70, (k.bw + 4) * 2, 44, 10));
  if (spec.belt) P(g, spec.belt, () => rr(g, cx - k.bw - 2, k.hipY - 40, (k.bw + 2) * 2, 26, 6));

  // ---- props held (behind hands)
  const sleeve = spec.coat || shirt;
  const drawProp = (A, prop, side) => { if (prop) PROP[prop] && PROP[prop](g, A, side, spec); };
  // arms
  for (const [A, side] of [[AL, 'L'], [AR, 'R']]) {
    const short = spec.tshirt;
    if (short) {
      const mx = A.sx + (A.ex - A.sx) * 0.55, my = A.sy + (A.ey - A.sy) * 0.55;
      limb(g, A.sx, A.sy, A.ex, A.ey, A.hx, A.hy, 30, skin);
      seg(g, A.sx, A.sy, mx, my, 46, sleeve);
    } else {
      limb(g, A.sx, A.sy, A.ex, A.ey, A.hx, A.hy, 44, sleeve);
    }
    const prop = side === 'R' ? st.prop : st.propL;
    drawProp(A, prop, side);
    P(g, skin, () => g.arc(A.hx, A.hy, k.handR, 0, 7));
    if (prop && PROP_FRONT[prop]) PROP_FRONT[prop](g, A, side, spec);
  }

  // ---- head (tilt around neck)
  g.save();
  const tilt = rad(st.tilt || 0);
  g.translate(cx, k.shY - 20); g.rotate(tilt); g.translate(-cx, -(k.shY - 20));
  P(g, skin, () => rr(g, cx - 30, hy + k.ry * 0.6, 60, k.shY - (hy + k.ry * 0.6) - 4, 12));
  for (const s of [-1, 1]) P(g, skin, () => g.ellipse(cx + s * k.rx * 0.98, hy + 14, 22, 30, 0, 0, 7));
  P(g, skin, () => {
    g.moveTo(cx, top);
    g.bezierCurveTo(cx + k.rx * 1.06, top, cx + k.rx * 1.1, hy + k.ry * 0.35, cx + k.rx * 0.78, hy + k.ry * 0.8);
    g.bezierCurveTo(cx + k.rx * 0.5, hy + k.ry * 1.04, cx - k.rx * 0.5, hy + k.ry * 1.04, cx - k.rx * 0.78, hy + k.ry * 0.8);
    g.bezierCurveTo(cx - k.rx * 1.1, hy + k.ry * 0.35, cx - k.rx * 1.06, top, cx, top);
  });
  drawHair(g, spec, cx, hy, top, k);
  drawFace(g, spec, st, cx, hy, k);
  drawHat(g, spec, cx, hy, top, k);
  g.restore();
  g.restore();
}

function drawHair(g, spec, cx, hy, top, k) {
  const hair = spec.hairCol || '#22140f';
  const h = spec.hair || 'short';
  if (h === 'none') return;
  if (h === 'balding') {
    for (const s of [-1, 1]) P(g, hair, () => { g.ellipse(cx + s * k.rx * 0.9, hy - 10, 30, 52, s * 0.3, 0, 7); });
    return;
  }
  P(g, hair, () => {
    g.moveTo(cx - k.rx * 1.05, hy + 6);
    g.bezierCurveTo(cx - k.rx * 1.16, top - k.ry * 0.14, cx + k.rx * 1.16, top - k.ry * 0.14, cx + k.rx * 1.05, hy + 6);
    g.lineTo(cx + k.rx * 0.92, hy - k.ry * 0.22);
    if (h === 'slick') {
      g.quadraticCurveTo(cx + k.rx * 0.4, hy - k.ry * 0.62, cx - k.rx * 0.3, hy - k.ry * 0.5);
      g.quadraticCurveTo(cx - k.rx * 0.8, hy - k.ry * 0.42, cx - k.rx * 0.95, hy - k.ry * 0.05);
    } else {
      g.quadraticCurveTo(cx + k.rx * 0.55, hy - k.ry * 0.3, cx + k.rx * 0.22, hy - k.ry * 0.56);
      g.quadraticCurveTo(cx - k.rx * 0.15, hy - k.ry * 0.3, cx - k.rx * 0.55, hy - k.ry * 0.46);
      g.quadraticCurveTo(cx - k.rx * 0.85, hy - k.ry * 0.3, cx - k.rx * 0.95, hy - k.ry * 0.05);
    }
  });
  if (h === 'tuft') for (const dx of [-30, 0, 32]) P(g, hair, () => { g.moveTo(cx + dx - 22, top + 12); g.lineTo(cx + dx + 4, top - 38 - (dx === 0 ? 14 : 0)); g.lineTo(cx + dx + 22, top + 14); });
  if (h === 'slick') { g.strokeStyle = '#4a3328'; g.lineWidth = 5; g.beginPath(); g.moveTo(cx - k.rx * 0.35, top + 6); g.quadraticCurveTo(cx - k.rx * 0.3, hy - k.ry * 0.5, cx - k.rx * 0.32, hy - k.ry * 0.48); g.stroke(); }
  if (h === 'long') for (const s of [-1, 1]) P(g, hair, () => rr(g, cx + s * k.rx * 0.9 - 26, hy - 30, 52, k.ry * 1.25, 24));
  if (spec.grey) { g.globalAlpha = 0.0; }
}

function drawHat(g, spec, cx, hy, top, k) {
  if (spec.bandana) {
    P(g, spec.bandana, () => { g.moveTo(cx - k.rx * 1.07, hy - k.ry * 0.28); g.quadraticCurveTo(cx, hy - k.ry * 0.5, cx + k.rx * 1.07, hy - k.ry * 0.28); g.lineTo(cx + k.rx * 1.05, hy - k.ry * 0.05); g.quadraticCurveTo(cx, hy - k.ry * 0.28, cx - k.rx * 1.05, hy - k.ry * 0.05); });
    P(g, spec.bandana, () => { g.moveTo(cx + k.rx * 1.0, hy - k.ry * 0.2); g.lineTo(cx + k.rx * 1.45, hy - k.ry * 0.05); g.lineTo(cx + k.rx * 1.3, hy + k.ry * 0.2); });
  }
  if (spec.hat === 'salakot') P(g, '#d9b25e', () => { g.moveTo(cx - k.rx * 1.6, hy - k.ry * 0.38); g.quadraticCurveTo(cx, top - k.ry * 0.9, cx + k.rx * 1.6, hy - k.ry * 0.38); g.quadraticCurveTo(cx, hy - k.ry * 0.55, cx - k.rx * 1.6, hy - k.ry * 0.38); });
  if (spec.hat === 'kepi') {
    P(g, spec.hatCol || '#2d3e6e', () => { g.moveTo(cx - k.rx * 0.85, hy - k.ry * 0.35); g.lineTo(cx - k.rx * 0.75, top - k.ry * 0.35); g.lineTo(cx + k.rx * 0.75, top - k.ry * 0.35); g.lineTo(cx + k.rx * 0.85, hy - k.ry * 0.35); });
    P(g, '#1b1b22', () => { g.ellipse(cx, hy - k.ry * 0.33, k.rx * 1.0, 18, 0, 0, Math.PI); });
    P(g, '#e0b84a', () => g.arc(cx, top + 4, 12, 0, 7));
  }
  if (spec.hat === 'cap') {
    P(g, spec.hatCol || '#d23c3c', () => { g.moveTo(cx - k.rx * 1.02, hy - k.ry * 0.25); g.bezierCurveTo(cx - k.rx * 1.05, top - 30, cx + k.rx * 1.05, top - 30, cx + k.rx * 1.02, hy - k.ry * 0.25); });
    P(g, spec.hatCol || '#d23c3c', () => g.ellipse(cx + k.rx * 0.6, hy - k.ry * 0.25, k.rx * 0.8, 16, 0, 0, 7));
  }
}

function drawFace(g, spec, st, cx, hy, k) {
  const ex = k.rx * 0.36, ey = hy + k.ry * 0.0;
  const ex2 = st.expr || 'neutral';
  const lx = (st.look || 0) * 10, ly = (st.lookY || 0) * 8;
  const big = ex2 === 'shock' ? 1.25 : 1;
  // eyes
  for (const s of [-1, 1]) {
    const x = cx + s * ex + lx, y = ey + ly;
    if (st.blink || ex2 === 'laugh' || ex2 === 'proud') {
      g.strokeStyle = PLUM; g.lineWidth = 8; g.lineCap = 'round';
      g.beginPath();
      if (ex2 === 'laugh' || ex2 === 'proud') g.arc(x, y + 6, 16, Math.PI * 1.15, Math.PI * 1.85);
      else g.arc(x, y - 4, 15, Math.PI * 0.15, Math.PI * 0.85);
      g.stroke();
    } else if (ex2 === 'squint' || ex2 === 'angry') {
      g.fillStyle = PLUM; g.beginPath(); g.ellipse(x, y + 4, 15, 10, 0, 0, 7); g.fill();
    } else {
      g.fillStyle = PLUM; g.beginPath(); g.ellipse(x, y, 14 * big, 21 * big, 0, 0, 7); g.fill();
      g.fillStyle = '#fff'; g.beginPath(); g.arc(x + 4, y - 7, 5, 0, 7); g.fill();
    }
  }
  // brows
  const browY = ey - 44 - (ex2 === 'shock' ? 14 : 0);
  let tilt = 0; // + = inner ends up (sad), - = inner ends down (angry)
  if (ex2 === 'sad' || ex2 === 'worried') tilt = 12; if (ex2 === 'angry') tilt = -16; if (ex2 === 'determined' || ex2 === 'shout') tilt = -9;
  g.strokeStyle = spec.hairCol || '#22140f'; g.lineWidth = 11; g.lineCap = 'round';
  for (const s of [-1, 1]) {
    const x = cx + s * ex;
    g.beginPath(); g.moveTo(x - s * 22, browY + tilt * 0.2 + 4 * (ex2 === 'smile' ? -1 : 0)); g.lineTo(x + s * 22, browY + 6 - tilt + 4 * (ex2 === 'smile' ? -1 : 0) + tilt * 0.2);
    // from inner (x - s*22) to outer
    g.stroke();
  }
  // nose
  g.strokeStyle = PLUM; g.lineWidth = 6;
  g.beginPath(); g.moveTo(cx - 6 + lx * 0.5, hy + k.ry * 0.2); g.quadraticCurveTo(cx + 12 + lx * 0.5, hy + k.ry * 0.3, cx - 4 + lx * 0.5, hy + k.ry * 0.36); g.stroke();
  if (spec.mustache) P(g, spec.hairCol || '#22140f', () => { g.moveTo(cx, hy + k.ry * 0.42); g.quadraticCurveTo(cx - 40, hy + k.ry * 0.36, cx - 58, hy + k.ry * 0.56); g.quadraticCurveTo(cx - 24, hy + k.ry * 0.52, cx, hy + k.ry * 0.5); g.quadraticCurveTo(cx + 24, hy + k.ry * 0.52, cx + 58, hy + k.ry * 0.56); g.quadraticCurveTo(cx + 40, hy + k.ry * 0.36, cx, hy + k.ry * 0.42); }, 6);
  // cheeks
  if (spec.kid || ex2 === 'smile' || ex2 === 'laugh' || ex2 === 'proud') { g.fillStyle = 'rgba(230,110,110,0.35)'; for (const s of [-1, 1]) { g.beginPath(); g.ellipse(cx + s * k.rx * 0.6, hy + k.ry * 0.36, 20, 12, 0, 0, 7); g.fill(); } }
  // mouth
  const my = hy + k.ry * 0.6 + (spec.mustache ? 8 : 0);
  g.strokeStyle = PLUM; g.lineWidth = 8; g.lineCap = 'round';
  const m = ex2;
  if (m === 'smile' || m === 'proud') { g.beginPath(); g.moveTo(cx - 36, my - 6); g.quadraticCurveTo(cx, my + 24, cx + 36, my - 6); g.stroke(); }
  else if (m === 'laugh' || m === 'shout' || m === 'grin') {
    const w = m === 'shout' ? 34 : 44, h = m === 'shout' ? 48 : 38;
    P(g, '#5a1a2a', () => { if (m === 'shout') g.ellipse(cx, my + 8, w, h * 0.7, 0, 0, 7); else { g.moveTo(cx - w, my - 8); g.lineTo(cx + w, my - 8); g.quadraticCurveTo(cx + w, my + h, cx, my + h); g.quadraticCurveTo(cx - w, my + h, cx - w, my - 8); } }, 7);
    g.fillStyle = '#e0707a'; g.beginPath(); g.ellipse(cx, my + (m === 'shout' ? 26 : 22), w * 0.5, 10, 0, 0, 7); g.fill();
    if (m !== 'shout') { g.fillStyle = '#fff'; g.fillRect(cx - w + 8, my - 5, (w - 8) * 2, 9); }
  }
  else if (m === 'sad') { g.beginPath(); g.moveTo(cx - 28, my + 12); g.quadraticCurveTo(cx, my - 10, cx + 28, my + 12); g.stroke(); }
  else if (m === 'shock') { P(g, '#5a1a2a', () => g.ellipse(cx, my + 8, 16, 22, 0, 0, 7), 7); }
  else if (m === 'angry') { g.beginPath(); g.moveTo(cx - 30, my + 10); g.lineTo(cx - 10, my + 2); g.lineTo(cx + 10, my + 2); g.lineTo(cx + 30, my + 10); g.stroke(); }
  else if (m === 'worried') { g.beginPath(); g.moveTo(cx - 28, my + 4); g.quadraticCurveTo(cx - 14, my - 6, cx, my + 4); g.quadraticCurveTo(cx + 14, my + 12, cx + 28, my + 2); g.stroke(); }
  else if (m === 'determined') { g.beginPath(); g.moveTo(cx - 26, my + 2); g.quadraticCurveTo(cx, my + 8, cx + 26, my); g.stroke(); }
  else { g.beginPath(); g.moveTo(cx - 22, my); g.quadraticCurveTo(cx, my + 10, cx + 22, my); g.stroke(); }
}

// ---- props: drawn at hand; A = {hx,hy,ang}
const PROP = {
  canes(g, A) { for (let i = -2; i <= 2; i++) { seg(g, A.hx + i * 12, A.hy + 70, A.hx + i * 14 + 4, A.hy - 230, 10, i % 2 ? '#8a5a2b' : '#a8743a'); } P(g, '#8a5a2b', () => { g.arc(A.hx - 6, A.hy - 236, 22, Math.PI, 0); }, 7); },
  fan(g, A) {
    const cx = A.hx, cy = A.hy - 20;
    const cols = ['#e0483a', '#f2c14e', '#e0483a', '#f2c14e', '#e0483a', '#f2c14e'];
    for (let i = 0; i < 6; i++) { const a0 = Math.PI * (1.1 + i * 0.13), a1 = a0 + 0.13; P(g, cols[i], () => { g.moveTo(cx, cy); g.arc(cx, cy, 120, a0, a1); }, 5); }
  },
  bolo(g, A) { seg(g, A.hx, A.hy + 30, A.hx + 6, A.hy - 40, 18, '#6b3e1f'); P(g, '#d8dde6', () => { g.moveTo(A.hx - 8, A.hy - 40); g.quadraticCurveTo(A.hx - 26, A.hy - 130, A.hx + 14, A.hy - 195); g.quadraticCurveTo(A.hx + 30, A.hy - 115, A.hx + 18, A.hy - 40); }, 7); },
  flagKKK(g, A) {
    seg(g, A.hx, A.hy + 120, A.hx, A.hy - 420, 12, '#7a4a22');
    P(g, '#c8202a', () => { g.moveTo(A.hx + 6, A.hy - 415); g.quadraticCurveTo(A.hx + 110, A.hy - 440, A.hx + 230, A.hy - 410); g.lineTo(A.hx + 230, A.hy - 270); g.quadraticCurveTo(A.hx + 110, A.hy - 300, A.hx + 6, A.hy - 275); });
    g.fillStyle = '#fff7ea'; g.font = 'bold 52px "DejaVu Serif", serif'; g.textAlign = 'center'; g.textBaseline = 'middle';
    g.fillText('K K K', A.hx + 118, A.hy - 344);
  },
  phflag(g, A) {
    seg(g, A.hx, A.hy + 40, A.hx, A.hy - 200, 8, '#7a4a22');
    P(g, '#0038a8', () => rr(g, A.hx + 4, A.hy - 200, 130, 40, 2), 5);
    P(g, '#ce1126', () => rr(g, A.hx + 4, A.hy - 160, 130, 40, 2), 5);
    P(g, '#ffffff', () => { g.moveTo(A.hx + 4, A.hy - 200); g.lineTo(A.hx + 72, A.hy - 160); g.lineTo(A.hx + 4, A.hy - 120); }, 5);
    g.fillStyle = '#fcd116'; g.beginPath(); g.arc(A.hx + 26, A.hy - 160, 9, 0, 7); g.fill();
  },
  rifle(g, A, side) { const s = side === 'L' ? -1 : 1; seg(g, A.hx - s * 40, A.hy + 140, A.hx + s * 30, A.hy - 220, 16, '#5a3a22'); seg(g, A.hx + s * 10, A.hy - 100, A.hx + s * 32, A.hy - 230, 9, '#2b2b33'); },
  slate(g, A) { P(g, '#7a4a22', () => rr(g, A.hx - 70, A.hy - 120, 140, 110, 8)); P(g, '#2f3a36', () => rr(g, A.hx - 56, A.hy - 106, 112, 82, 4), 5); g.strokeStyle = '#ddd'; g.lineWidth = 4; g.beginPath(); g.moveTo(A.hx - 40, A.hy - 80); g.lineTo(A.hx + 20, A.hy - 80); g.moveTo(A.hx - 40, A.hy - 56); g.lineTo(A.hx + 34, A.hy - 56); g.stroke(); },
  stamp(g, A) { P(g, '#8a5a2b', () => rr(g, A.hx - 14, A.hy - 60, 28, 70, 10)); P(g, '#5a3a22', () => rr(g, A.hx - 40, A.hy + 8, 80, 30, 6)); },
  bowl(g, A) { P(g, '#f6f2e6', () => g.ellipse(A.hx, A.hy - 36, 52, 34, 0, Math.PI, 0)); P(g, '#5aa0c8', () => { g.moveTo(A.hx - 56, A.hy - 36); g.lineTo(A.hx + 56, A.hy - 36); g.quadraticCurveTo(A.hx + 50, A.hy + 20, A.hx, A.hy + 22); g.quadraticCurveTo(A.hx - 50, A.hy + 20, A.hx - 56, A.hy - 36); }); },
  book(g, A) { P(g, '#8a2a1e', () => rr(g, A.hx - 80, A.hy - 110, 160, 110, 6)); P(g, '#f4ecd6', () => { g.moveTo(A.hx - 72, A.hy - 104); g.lineTo(A.hx, A.hy - 96); g.lineTo(A.hx + 72, A.hy - 104); g.lineTo(A.hx + 72, A.hy - 12); g.lineTo(A.hx, A.hy - 6); g.lineTo(A.hx - 72, A.hy - 12); }, 6); g.strokeStyle = '#9a8a6a'; g.lineWidth = 3; for (let i = 0; i < 4; i++) { g.beginPath(); g.moveTo(A.hx - 60, A.hy - 84 + i * 18); g.lineTo(A.hx - 12, A.hy - 80 + i * 18); g.moveTo(A.hx + 12, A.hy - 80 + i * 18); g.lineTo(A.hx + 60, A.hy - 84 + i * 18); g.stroke(); } },
  paper(g, A) { P(g, '#f4ecd6', () => rr(g, A.hx - 50, A.hy - 140, 100, 130, 4), 6); g.strokeStyle = '#9a8a6a'; g.lineWidth = 4; for (let i = 0; i < 5; i++) { g.beginPath(); g.moveTo(A.hx - 36, A.hy - 116 + i * 20); g.lineTo(A.hx + 36, A.hy - 116 + i * 20); g.stroke(); } },
  halfL(g, A) { P(g, '#f4ecd6', () => { g.moveTo(A.hx - 50, A.hy - 140); g.lineTo(A.hx + 10, A.hy - 140); g.lineTo(A.hx - 4, A.hy - 110); g.lineTo(A.hx + 14, A.hy - 80); g.lineTo(A.hx - 2, A.hy - 40); g.lineTo(A.hx + 8, A.hy - 10); g.lineTo(A.hx - 50, A.hy - 10); }, 6); },
  halfR(g, A) { P(g, '#f4ecd6', () => { g.moveTo(A.hx + 50, A.hy - 140); g.lineTo(A.hx - 10, A.hy - 140); g.lineTo(A.hx + 4, A.hy - 110); g.lineTo(A.hx - 14, A.hy - 80); g.lineTo(A.hx + 2, A.hy - 40); g.lineTo(A.hx - 8, A.hy - 10); g.lineTo(A.hx + 50, A.hy - 10); }, 6); },
  lantern(g, A) { seg(g, A.hx, A.hy, A.hx, A.hy + 40, 5, '#3b2a22'); P(g, '#ffcf5a', () => rr(g, A.hx - 26, A.hy + 40, 52, 66, 12)); },
  coin(g, A) { P(g, '#f2c14e', () => g.arc(A.hx, A.hy - 30, 18, 0, 7), 6); },
};
const PROP_FRONT = {};
