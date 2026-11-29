// Painted canvas textures: flat colour with dark seams, slight noise.
import * as THREE from './three.module.js';

let seed = 7;
export function rnd() { seed = (seed * 16807) % 2147483647; return (seed - 1) / 2147483646; }
export function rseed(s) { seed = s; }

function cv(w, h) { const c = document.createElement('canvas'); c.width = w; c.height = h; return c; }
function tex(c, rep = true) {
  const t = new THREE.CanvasTexture(c);
  t.colorSpace = THREE.SRGBColorSpace;
  if (rep) { t.wrapS = t.wrapT = THREE.RepeatWrapping; }
  t.anisotropy = 4;
  return t;
}
function speckle(g, w, h, n, cols, smin = 1, smax = 3) {
  for (let i = 0; i < n; i++) {
    g.fillStyle = cols[(rnd() * cols.length) | 0];
    const s = smin + rnd() * (smax - smin);
    g.globalAlpha = 0.25 + rnd() * 0.35;
    g.fillRect(rnd() * w, rnd() * h, s, s);
  }
  g.globalAlpha = 1;
}

export function planks(base = '#9a6a3f', seam = '#4a2c18', n = 6, vertical = false) {
  const c = cv(256, 256), g = c.getContext('2d');
  g.fillStyle = base; g.fillRect(0, 0, 256, 256);
  const pw = 256 / n;
  for (let i = 0; i < n; i++) {
    const l = (rnd() - 0.5) * 30;
    g.fillStyle = `hsl(28,40%,${38 + l / 3}%)`;
    g.globalAlpha = 0.35;
    if (vertical) g.fillRect(i * pw, 0, pw, 256); else g.fillRect(0, i * pw, 256, pw);
    g.globalAlpha = 1;
    g.fillStyle = seam;
    if (vertical) g.fillRect(i * pw, 0, 3, 256); else g.fillRect(0, i * pw, 256, 3);
    // butt joints
    const j = rnd() * 256;
    if (vertical) g.fillRect(i * pw, j, pw, 3); else g.fillRect(j, i * pw, 3, pw);
    // grain
    g.strokeStyle = seam; g.globalAlpha = 0.25; g.lineWidth = 1.2;
    for (let k = 0; k < 4; k++) {
      g.beginPath();
      if (vertical) { const x = i * pw + rnd() * pw; g.moveTo(x, 0); g.bezierCurveTo(x + 4, 80, x - 4, 170, x, 256); }
      else { const y = i * pw + rnd() * pw; g.moveTo(0, y); g.bezierCurveTo(80, y + 4, 170, y - 4, 256, y); }
      g.stroke();
    }
    g.globalAlpha = 1;
  }
  return tex(c);
}

export function bamboo(base = '#c9a861') {
  // woven bamboo wall (sawali)
  const c = cv(256, 256), g = c.getContext('2d');
  g.fillStyle = base; g.fillRect(0, 0, 256, 256);
  const s = 32;
  for (let y = 0; y < 256; y += s) for (let x = 0; x < 256; x += s) {
    const odd = ((x + y) / s) % 2;
    g.fillStyle = odd ? '#b8954c' : '#d9bb74';
    g.fillRect(x + 2, y + 2, s - 4, s - 4);
    g.strokeStyle = '#7a5a2a'; g.lineWidth = 1.5;
    for (let k = 1; k < 4; k++) {
      g.beginPath();
      if (odd) { g.moveTo(x + k * s / 4, y + 3); g.lineTo(x + k * s / 4, y + s - 3); }
      else { g.moveTo(x + 3, y + k * s / 4); g.lineTo(x + s - 3, y + k * s / 4); }
      g.stroke();
    }
  }
  g.strokeStyle = '#5e4320'; g.lineWidth = 3;
  for (let i = 0; i <= 256; i += s) { g.beginPath(); g.moveTo(i, 0); g.lineTo(i, 256); g.stroke(); g.beginPath(); g.moveTo(0, i); g.lineTo(256, i); g.stroke(); }
  return tex(c);
}

export function thatch(base = '#a88a4a') {
  const c = cv(256, 256), g = c.getContext('2d');
  g.fillStyle = base; g.fillRect(0, 0, 256, 256);
  for (let row = 0; row < 8; row++) {
    const y = row * 32;
    g.fillStyle = row % 2 ? '#9a7c3e' : '#b39550';
    g.fillRect(0, y, 256, 32);
    g.strokeStyle = '#5c4520'; g.lineWidth = 1.4;
    for (let i = 0; i < 70; i++) {
      const x = rnd() * 256;
      g.globalAlpha = 0.5;
      g.beginPath(); g.moveTo(x, y); g.lineTo(x + (rnd() - 0.5) * 6, y + 30); g.stroke();
    }
    g.globalAlpha = 1;
    g.fillStyle = '#4a3618'; g.fillRect(0, y + 29, 256, 3);
  }
  return tex(c);
}

export function plaster(base = '#e8dcc0', dirt = '#b9a27a') {
  const c = cv(256, 256), g = c.getContext('2d');
  g.fillStyle = base; g.fillRect(0, 0, 256, 256);
  for (let i = 0; i < 14; i++) {
    g.globalAlpha = 0.12; g.fillStyle = dirt;
    g.beginPath(); g.ellipse(rnd() * 256, rnd() * 256, 20 + rnd() * 40, 10 + rnd() * 20, rnd() * 3, 0, 7); g.fill();
  }
  g.globalAlpha = 1;
  speckle(g, 256, 256, 400, [dirt, '#fff8e8'], 1, 3);
  // cracks
  g.strokeStyle = '#8a7350'; g.lineWidth = 1.2; g.globalAlpha = 0.5;
  for (let i = 0; i < 3; i++) { let x = rnd() * 256, y = rnd() * 256; g.beginPath(); g.moveTo(x, y); for (let k = 0; k < 5; k++) { x += (rnd() - 0.5) * 30; y += rnd() * 20; g.lineTo(x, y); } g.stroke(); }
  g.globalAlpha = 1;
  return tex(c);
}

export function stone(base = '#a59c8c', seam = '#5a5348', tile = false) {
  const c = cv(256, 256), g = c.getContext('2d');
  g.fillStyle = seam; g.fillRect(0, 0, 256, 256);
  const rows = tile ? 4 : 6, rh = 256 / rows;
  for (let r = 0; r < rows; r++) {
    let x = tile ? 0 : -rnd() * 40;
    const cw = tile ? 64 : 0;
    while (x < 256) {
      const w = tile ? cw : 36 + rnd() * 40;
      const l = (rnd() - 0.5) * 14;
      g.fillStyle = shade(base, l);
      g.fillRect(x + 2, r * rh + 2, w - 4, rh - 4);
      g.fillStyle = 'rgba(255,255,255,0.12)'; g.fillRect(x + 2, r * rh + 2, w - 4, 4);
      x += w;
    }
  }
  speckle(g, 256, 256, 300, [seam, '#d8d0c0'], 1, 2);
  return tex(c);
}

export function ground(base = '#b08a58', spots = ['#94703f', '#c9a571', '#7d5d34']) {
  const c = cv(256, 256), g = c.getContext('2d');
  g.fillStyle = base; g.fillRect(0, 0, 256, 256);
  for (let i = 0; i < 40; i++) { g.globalAlpha = 0.18; g.fillStyle = spots[i % spots.length]; g.beginPath(); g.ellipse(rnd() * 256, rnd() * 256, 10 + rnd() * 30, 6 + rnd() * 16, rnd() * 3, 0, 7); g.fill(); }
  g.globalAlpha = 1;
  speckle(g, 256, 256, 500, spots, 1, 3);
  return tex(c);
}

export function grass(base = '#6aa84f') {
  const c = cv(256, 256), g = c.getContext('2d');
  g.fillStyle = base; g.fillRect(0, 0, 256, 256);
  for (let i = 0; i < 30; i++) { g.globalAlpha = 0.2; g.fillStyle = i % 2 ? '#5b9442' : '#7dbb5e'; g.beginPath(); g.ellipse(rnd() * 256, rnd() * 256, 20 + rnd() * 30, 10 + rnd() * 20, 0, 0, 7); g.fill(); }
  g.globalAlpha = 0.7; g.strokeStyle = '#4b7f36'; g.lineWidth = 1.5;
  for (let i = 0; i < 300; i++) { const x = rnd() * 256, y = rnd() * 256; g.beginPath(); g.moveTo(x, y); g.lineTo(x + (rnd() - 0.5) * 4, y - 5 - rnd() * 5); g.stroke(); }
  g.globalAlpha = 1;
  return tex(c);
}

export function water(base = '#3c8db0') {
  const c = cv(256, 256), g = c.getContext('2d');
  g.fillStyle = base; g.fillRect(0, 0, 256, 256);
  g.strokeStyle = '#8fd0e6'; g.lineWidth = 3; g.lineCap = 'round';
  for (let i = 0; i < 26; i++) { const x = rnd() * 256, y = rnd() * 256, w = 14 + rnd() * 24; g.globalAlpha = 0.6; g.beginPath(); g.moveTo(x, y); g.quadraticCurveTo(x + w / 2, y - 5, x + w, y); g.stroke(); }
  g.globalAlpha = 1;
  return tex(c);
}

export function shade(hex, l) {
  const n = parseInt(hex.slice(1), 16);
  let r = (n >> 16) & 255, gg = (n >> 8) & 255, b = n & 255;
  const k = 1 + l / 100;
  r = Math.max(0, Math.min(255, r * k)); gg = Math.max(0, Math.min(255, gg * k)); b = Math.max(0, Math.min(255, b * k));
  return `rgb(${r | 0},${gg | 0},${b | 0})`;
}

// --- one-off painted panels (not repeating) ---
export function panel(w, h, fn) { const c = cv(w, h), g = c.getContext('2d'); fn(g, w, h); return tex(c, false); }

export function kkkFlag() {
  return panel(512, 320, (g, w, h) => {
    g.fillStyle = '#c8202a'; g.fillRect(0, 0, w, h);
    g.fillStyle = '#a3161f'; for (let i = 0; i < 6; i++) g.fillRect(0, i * 56 + 20, w, 3);
    g.fillStyle = '#fff7ea'; g.font = 'bold 150px "DejaVu Serif", serif'; g.textAlign = 'center'; g.textBaseline = 'middle';
    g.fillText('K', w * 0.25, h * 0.53); g.fillText('K', w * 0.5, h * 0.53); g.fillText('K', w * 0.75, h * 0.53);
  });
}
export function phFlag() {
  return panel(256, 128, (g, w, h) => {
    g.fillStyle = '#0038a8'; g.fillRect(0, 0, w, h / 2);
    g.fillStyle = '#ce1126'; g.fillRect(0, h / 2, w, h / 2);
    g.fillStyle = '#fff'; g.beginPath(); g.moveTo(0, 0); g.lineTo(h * 0.866, h / 2); g.lineTo(0, h); g.fill();
    g.fillStyle = '#fcd116'; g.beginPath(); g.arc(h * 0.3, h / 2, 12, 0, 7); g.fill();
    for (let i = 0; i < 8; i++) { const a = i * Math.PI / 4; g.save(); g.translate(h * 0.3, h / 2); g.rotate(a); g.fillRect(14, -2.5, 10, 5); g.restore(); }
  });
}
export function sign(text, sub) {
  return panel(512, 256, (g, w, h) => {
    g.fillStyle = '#8b5a2b'; g.fillRect(0, 0, w, h);
    g.fillStyle = '#6e441f'; for (let i = 0; i < 4; i++) g.fillRect(0, i * 64, w, 4);
    g.strokeStyle = '#3b220f'; g.lineWidth = 14; g.strokeRect(7, 7, w - 14, h - 14);
    g.fillStyle = '#2d1708'; g.font = 'bold 110px "DejaVu Serif", serif'; g.textAlign = 'center'; g.textBaseline = 'middle';
    g.fillText(text, w / 2, sub ? h * 0.4 : h / 2);
    if (sub) { g.font = 'bold 64px "DejaVu Serif", serif'; g.fillText(sub, w / 2, h * 0.78); }
  });
}
export function windowView(night) {
  return panel(256, 320, (g, w, h) => {
    const gr = g.createLinearGradient(0, 0, 0, h);
    if (night) { gr.addColorStop(0, '#0b1a3d'); gr.addColorStop(1, '#2b3f7a'); } else { gr.addColorStop(0, '#7cc3ee'); gr.addColorStop(1, '#d6eefa'); }
    g.fillStyle = gr; g.fillRect(0, 0, w, h);
    if (night) {
      g.fillStyle = '#fff';
      for (let i = 0; i < 40; i++) { const s = rnd() * 2.5 + 1; g.globalAlpha = 0.5 + rnd() * 0.5; g.fillRect(rnd() * w, rnd() * h * 0.7, s, s); }
      g.globalAlpha = 1; g.fillStyle = '#fdf3c4'; g.beginPath(); g.arc(w * 0.7, h * 0.25, 22, 0, 7); g.fill();
      g.fillStyle = '#0b1a3d'; g.beginPath(); g.arc(w * 0.7 + 10, h * 0.25 - 6, 20, 0, 7); g.fill();
    } else {
      g.fillStyle = '#fff'; g.beginPath(); g.ellipse(w * 0.3, h * 0.3, 50, 18, 0, 0, 7); g.ellipse(w * 0.45, h * 0.27, 40, 22, 0, 0, 7); g.fill();
    }
    // rooftops silhouette
    g.fillStyle = night ? '#101a33' : '#7a8f5a';
    g.beginPath(); g.moveTo(0, h); g.lineTo(0, h * 0.82); g.lineTo(40, h * 0.72); g.lineTo(80, h * 0.82); g.lineTo(130, h * 0.75); g.lineTo(190, h * 0.84); g.lineTo(256, h * 0.78); g.lineTo(256, h); g.fill();
    // frame + mullions
    g.fillStyle = '#4a2c18'; g.fillRect(0, 0, w, 12); g.fillRect(0, h - 12, w, 12); g.fillRect(0, 0, 12, h); g.fillRect(w - 12, 0, 12, h);
    g.fillRect(w / 2 - 5, 0, 10, h); g.fillRect(0, h / 2 - 5, w, 10);
  });
}
export function bookCover(kind) {
  return panel(256, 340, (g, w, h) => {
    if (kind === 'tricolor') {
      g.fillStyle = '#20408f'; g.fillRect(0, 0, w / 3, h); g.fillStyle = '#f4efe2'; g.fillRect(w / 3, 0, w / 3, h); g.fillStyle = '#c42630'; g.fillRect(2 * w / 3, 0, w / 3, h);
      // liberty cap
      g.fillStyle = '#b01e28'; g.strokeStyle = '#3d1e3a'; g.lineWidth = 6;
      g.beginPath(); g.moveTo(80, 220); g.quadraticCurveTo(90, 110, 170, 120); g.quadraticCurveTo(150, 150, 180, 220); g.closePath(); g.fill(); g.stroke();
      g.fillStyle = '#f4efe2'; g.fillRect(74, 215, 112, 18); g.strokeRect(74, 215, 112, 18);
    } else if (kind === 'rising') {
      g.fillStyle = '#8a2a1e'; g.fillRect(0, 0, w, h);
      g.fillStyle = '#f2b544'; g.beginPath(); g.arc(w / 2, h * 0.55, 70, Math.PI, 0); g.fill();
      for (let i = 0; i < 12; i++) { const a = Math.PI + i * Math.PI / 11; g.fillRect(w / 2 + Math.cos(a) * 80 - 3, h * 0.55 + Math.sin(a) * 80 - 3, 6, 6); }
      g.fillStyle = '#2a0e0a';
      for (let i = 0; i < 7; i++) { const x = 20 + i * 34; g.beginPath(); g.arc(x, h * 0.62, 14, 0, 7); g.fill(); g.fillRect(x - 14, h * 0.64, 28, 80); g.fillRect(x + 6, h * 0.42 - (i % 2) * 20, 8, 60); g.beginPath(); g.arc(x + 10, h * 0.42 - (i % 2) * 20, 9, 0, 7); g.fill(); }
    } else {
      g.fillStyle = kind || '#6a4a2a'; g.fillRect(0, 0, w, h);
      g.strokeStyle = '#e8d29a'; g.lineWidth = 6; g.strokeRect(20, 20, w - 40, h - 40);
    }
    g.strokeStyle = '#2a1510'; g.lineWidth = 10; g.strokeRect(0, 0, w, h);
  });
}
export function buildingWindows(lit) {
  const c = cv(256, 256), g = c.getContext('2d');
  g.fillStyle = '#5f6b84'; g.fillRect(0, 0, 256, 256);
  for (let y = 0; y < 4; y++) for (let x = 0; x < 4; x++) {
    const on = lit && rnd() < 0.7;
    g.fillStyle = on ? (rnd() < 0.5 ? '#ffd98a' : '#ffe9b8') : '#2c3448';
    g.fillRect(x * 64 + 14, y * 64 + 12, 36, 40);
    g.fillStyle = '#3d4458'; g.fillRect(x * 64 + 14, y * 64 + 50, 36, 4);
  }
  return tex(c);
}
export function radial(inner = 'rgba(0,0,0,0.55)', outer = 'rgba(0,0,0,0)') {
  return panel(128, 128, (g, w, h) => { const gr = g.createRadialGradient(64, 64, 0, 64, 64, 64); gr.addColorStop(0, inner); gr.addColorStop(1, outer); g.fillStyle = gr; g.fillRect(0, 0, w, h); });
}
export function cloud() {
  return panel(512, 256, (g, w, h) => {
    g.fillStyle = '#ffffff';
    const blobs = [[140, 170, 80], [220, 140, 95], [310, 150, 85], [380, 175, 60], [90, 190, 50], [260, 190, 70]];
    g.strokeStyle = '#c9c2d6'; g.lineWidth = 0;
    for (const [x, y, r] of blobs) { g.beginPath(); g.arc(x, y, r, 0, 7); g.fill(); }
    g.fillStyle = 'rgba(180,170,200,0.35)'; g.fillRect(60, 200, 380, 40);
    g.globalCompositeOperation = 'destination-out'; g.fillRect(0, 225, w, 40); g.globalCompositeOperation = 'source-over';
  });
}
