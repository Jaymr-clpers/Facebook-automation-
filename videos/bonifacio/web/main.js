import * as THREE from './three.module.js';
import * as PT from './paint.js';
import { drawPerson, DW, DH } from './toon.js';
import { CAST } from './cast.js';
import * as S from './story.js';
import { lerp, clamp } from './motion.js';

const W = 1080, H = 1920;
const canvas = document.createElement('canvas'); canvas.width = W; canvas.height = H; document.body.appendChild(canvas);
const renderer = new THREE.WebGLRenderer({ canvas, antialias: false, preserveDrawingBuffer: true, powerPreference: 'high-performance' });
renderer.setPixelRatio(1); renderer.setSize(W, H, false);
renderer.outputColorSpace = THREE.SRGBColorSpace;
renderer.shadowMap.enabled = true; renderer.shadowMap.type = THREE.PCFSoftShadowMap;
const scene = new THREE.Scene();
const camera = new THREE.PerspectiveCamera(40, W / H, 0.1, 2000);

// ---------- toon materials ----------
const grad = new THREE.DataTexture(new Uint8Array([110, 110, 110, 255, 255, 255, 255, 255]), 2, 1, THREE.RGBAFormat);
grad.minFilter = grad.magFilter = THREE.NearestFilter; grad.needsUpdate = true;
const M = (map, color = '#ffffff', o = {}) => new THREE.MeshToonMaterial({ map, color, gradientMap: grad, ...o });
const C = (color, o = {}) => new THREE.MeshToonMaterial({ color, gradientMap: grad, ...o });
const Basic = (o) => new THREE.MeshBasicMaterial(o);

// ---------- ink contract (normal+depth pass) ----------
const ndWorld = new THREE.ShaderMaterial({
  side: THREE.DoubleSide,
  uniforms: { uFlat: { value: 0 } },
  vertexShader: `varying vec3 vN; varying float vD; uniform float uFlat;
    void main(){ vec3 n = mix(normal, vec3(0.,1.,0.), uFlat); vN = normalize(normalMatrix*n); vec4 mv = modelViewMatrix*vec4(position,1.); vD=-mv.z; gl_Position=projectionMatrix*mv; }`,
  fragmentShader: `varying vec3 vN; varying float vD;
    void main(){ vec3 n = normalize(vN); if(!gl_FrontFacing) n=-n; gl_FragColor=vec4(n*0.5+0.5, vD/1000.); }`,
});
const ndFlat = ndWorld.clone(); ndFlat.uniforms = { uFlat: { value: 1 } };
function ndCardMat(map) {
  return new THREE.ShaderMaterial({
    side: THREE.DoubleSide, uniforms: { map: { value: map } },
    vertexShader: `varying vec2 vUv; varying float vD; void main(){ vUv=uv; vec4 mv=modelViewMatrix*vec4(position,1.); vD=-mv.z; gl_Position=projectionMatrix*mv; }`,
    fragmentShader: `uniform sampler2D map; varying vec2 vUv; varying float vD; void main(){ if(texture2D(map,vUv).a<0.5) discard; gl_FragColor=vec4(0.,0.,0.,vD/1000.); }`,
  });
}

// ---------- add / tbox ----------
function tbox(w, h, d, mat, dens = 1) {
  const g = new THREE.BoxGeometry(w, h, d);
  const uv = g.attributes.uv;
  const dims = [[d, h], [d, h], [w, d], [w, d], [w, h], [w, h]];
  for (let f = 0; f < 6; f++) for (let v = 0; v < 4; v++) {
    const i = f * 4 + v; uv.setXY(i, uv.getX(i) * dims[f][0] / dens, uv.getY(i) * dims[f][1] / dens);
  }
  return new THREE.Mesh(g, mat);
}
function add(o, parent, x = 0, y = 0, z = 0, opt = {}) {
  o.position.set(x, y, z);
  o.traverse(m => { if (m.isMesh) { m.castShadow = opt.cast ?? true; m.receiveShadow = opt.recv ?? true; } });
  (parent || scene).add(o); return o;
}
function plane(w, h, mat, dens) {
  const g = new THREE.PlaneGeometry(w, h);
  if (dens) { const uv = g.attributes.uv; for (let i = 0; i < uv.count; i++) uv.setXY(i, uv.getX(i) * w / dens, uv.getY(i) * h / dens); }
  return new THREE.Mesh(g, mat);
}
const cyl = (r0, r1, h, mat, seg = 10) => new THREE.Mesh(new THREE.CylinderGeometry(r0, r1, h, seg), mat);
const sph = (r, mat, a = 16, b = 12) => new THREE.Mesh(new THREE.SphereGeometry(r, a, b), mat);
const cone = (r, h, mat, seg = 12) => new THREE.Mesh(new THREE.ConeGeometry(r, h, seg), mat);

// ---------- sky ----------
const skyMat = new THREE.ShaderMaterial({
  side: THREE.BackSide, depthWrite: false, fog: false,
  uniforms: { top: { value: new THREE.Color() }, hor: { value: new THREE.Color() }, bot: { value: new THREE.Color() }, sunDir: { value: new THREE.Vector3(0, 1, 0) }, sunCol: { value: new THREE.Color() }, sunSize: { value: 0 } },
  vertexShader: `varying vec3 vW; void main(){ vW = normalize(position); gl_Position = projectionMatrix*modelViewMatrix*vec4(position,1.); }`,
  fragmentShader: `uniform vec3 top,hor,bot,sunCol,sunDir; uniform float sunSize; varying vec3 vW;
    void main(){ float y=vW.y; vec3 c = y>0. ? mix(hor, top, pow(clamp(y,0.,1.),0.6)) : mix(hor, bot, clamp(-y*4.,0.,1.));
      float s = dot(normalize(vW), normalize(sunDir)); c = mix(c, sunCol, smoothstep(1.-sunSize*0.6, 1.-sunSize*0.5, s)); c += sunCol*0.25*smoothstep(0.9,1.,s)*sunSize*10.;
      gl_FragColor=vec4(c,1.); }`,
});
const sky = new THREE.Mesh(new THREE.SphereGeometry(1500, 32, 16), skyMat); sky.renderOrder = -10; sky.userData.noND = true; scene.add(sky);

// ---------- lights ----------
const hemi = new THREE.HemisphereLight('#ffffff', '#886644', 1); scene.add(hemi);
const sun = new THREE.DirectionalLight('#ffffff', 2); sun.castShadow = true;
sun.shadow.mapSize.set(2048, 2048); sun.shadow.bias = -0.0006; sun.shadow.normalBias = 0.03;
const sc = sun.shadow.camera; sc.left = -16; sc.right = 16; sc.top = 16; sc.bottom = -16; sc.near = 1; sc.far = 260;
scene.add(sun); scene.add(sun.target);
const candle = new THREE.PointLight('#ffb35c', 0, 9, 1.6); scene.add(candle);
const fill2 = new THREE.PointLight('#ffd9a0', 0, 30, 1.2); scene.add(fill2);
scene.fog = new THREE.Fog('#ffffff', 60, 400);

// ---------- world ----------
PT.rseed(11);
const T = {
  planks: PT.planks(), plDark: PT.planks('#6e4a2c', '#2e1a0e'), plV: PT.planks('#8a5e38', '#3a2414', 5, true),
  bamboo: PT.bamboo(), thatch: PT.thatch(), plaster: PT.plaster(), stone: PT.stone(), tiles: PT.stone('#c9bfae', '#8a8070', true),
  dirt: PT.ground(), grass: PT.grass(), water: PT.water(), sand: PT.ground('#d8c08a', ['#c9ad74', '#e6d3a4']),
  win: PT.buildingWindows(true), win2: PT.buildingWindows(true), conc: PT.plaster('#b8b2a8', '#8a8478'),
};
const mat = {
  planks: M(T.planks), plDark: M(T.plDark), plV: M(T.plV), bamboo: M(T.bamboo), thatch: M(T.thatch), plaster: M(T.plaster),
  stone: M(T.stone), tiles: M(T.tiles), dirt: M(T.dirt), grass: M(T.grass), sand: M(T.sand),
  water: M(T.water, '#ffffff'), wood: C('#7a4a26'), woodL: C('#a8743a'), dark: C('#2a2230'), cloth: C('#3f6b4a'),
  white: C('#f3ecda'), red: C('#c8202a'), metal: C('#5a5a66'), leaf: C('#3f8f3a'), leaf2: C('#5aa54a'), trunk: C('#8a6a44'),
  win: M(T.win), win2: M(T.win2), conc: M(T.conc), bronzeStone: C('#7a746c'),
};
const W_ = {}; // handles for set pieces

function tree(x, z, s = 1, parent) {
  const g = new THREE.Group();
  add(cyl(0.18 * s, 0.28 * s, 3 * s, mat.trunk, 7), g, 0, 1.5 * s, 0);
  for (const [dx, dy, dz, r] of [[0, 3.6, 0, 1.5], [0.9, 3.2, 0.3, 1.1], [-0.9, 3.3, -0.2, 1.1], [0.2, 4.3, -0.3, 1.0]]) add(sph(r * s, mat.leaf, 9, 7), g, dx * s, dy * s, dz * s);
  return add(g, parent, x, 0, z);
}
function palm(x, z, s = 1, lean = 0.15, parent) {
  const g = new THREE.Group();
  let px = 0, py = 0;
  for (let i = 0; i < 6; i++) { const seg = cyl(0.16 * s, 0.2 * s, 1.1 * s, mat.trunk, 7); const a = lean * (i / 5); px += Math.sin(a) * 1.05 * s; py += Math.cos(a) * 1.05 * s; seg.position.set(px, py - 0.5 * s, 0); seg.rotation.z = -a; seg.castShadow = true; g.add(seg); }
  for (let i = 0; i < 8; i++) {
    const fr = cone(0.35 * s, 2.6 * s, mat.leaf2, 4); fr.scale.set(1, 1, 0.25);
    const a = i / 8 * Math.PI * 2;
    fr.position.set(px + Math.cos(a) * 1.1 * s, py + 0.1 * s, Math.sin(a) * 1.1 * s);
    fr.rotation.set(Math.sin(a) * 1.9, 0, -Math.cos(a) * 1.9); fr.castShadow = true; g.add(fr);
  }
  add(sph(0.3 * s, mat.trunk, 6, 5), g, px, py, 0);
  return add(g, parent, x, 0, z);
}
function hill(x, z, r, y0, m = mat.grass, parent) { const h = sph(r, m, 24, 14); h.scale.y = 0.55; return add(h, parent, x, y0, z, { cast: false }); }
function mountain(x, z, r, h, parent) {
  const g = new THREE.Group();
  add(cone(r, h, C('#6f8fa8'), 9), g, 0, h / 2, 0, { cast: false });
  return add(g, parent, x, 0, z);
}

// HALL (x=0)
(function hall() {
  const g = new THREE.Group(); W_.hall = g;
  add(tbox(14, 0.2, 12, mat.planks, 1.2), g, 0, -0.1, 0);
  add(tbox(14, 5, 0.3, mat.plaster, 2.5), g, 0, 2.5, -6.15);
  add(tbox(14, 0.4, 0.34, mat.plDark), g, 0, 0.2, -6.0);
  // left wall with door opening z -1.2..0.2
  add(tbox(0.3, 5, 5.8, mat.plaster, 2.5), g, -7, 2.5, -3.1);
  add(tbox(0.3, 5, 5.8, mat.plaster, 2.5), g, -7, 2.5, 3.1 + 0.2);
  add(tbox(0.3, 2.4, 1.6, mat.plaster, 2.5), g, -7, 3.8, -0.5);
  const door = new THREE.Group(); add(tbox(0.08, 2.6, 1.4, mat.plV, 1), door, 0, 1.3, 0.7); W_.door = add(door, g, -6.9, 0, -1.2);
  add(tbox(14, 0.3, 12, mat.plDark), g, 0, 5.1, 0, { cast: false });
  add(tbox(24, 0.2, 30, mat.dirt, 2), g, -19.15, -0.1, 0);
  for (const z of [-5, 3, 9]) tree(-14, z, 1, g);
  // right wall
  add(tbox(0.3, 5, 12, mat.plaster, 2.5), g, 7, 2.5, 0);
  // back windows
  for (const x of [-4.6, 4.6]) {
    const wv = plane(1.3, 1.7, Basic({ map: PT.windowView(false) })); add(wv, g, x, 2.7, -5.98, { cast: false });
    add(tbox(1.6, 0.14, 0.2, mat.plDark), g, x, 1.8, -5.95);
    W_['hallWin' + (x > 0 ? 'R' : 'L')] = wv;
  }
  // beams
  for (const z of [-4, 0, 4]) add(tbox(14, 0.35, 0.35, mat.plDark), g, 0, 4.8, z, { cast: false });
  // flag (cloth)
  const fg = new THREE.PlaneGeometry(2.8, 1.75, 16, 8);
  const flag = new THREE.Mesh(fg, M(PT.kkkFlag(), '#ffffff', { side: THREE.DoubleSide }));
  flag.userData.cloth = { base: fg.attributes.position.array.slice(), amp: 0.04 };
  W_.hallFlag = add(flag, g, 0, 3.0, -5.9, { cast: false });
  add(cyl(0.04, 0.04, 3.2, mat.wood, 6), g, 0, 3.92, -5.88).rotation.z = Math.PI / 2;
  // table
  const tb = new THREE.Group(); W_.table = tb;
  add(tbox(5, 0.12, 1.3, mat.plDark), tb, 0, 0.9, 0);
  add(tbox(5, 0.8, 0.06, C('#2f5a3e')), tb, 0, 0.5, 0.64);
  for (const x of [-2.3, 2.3]) for (const z of [-0.5, 0.5]) add(tbox(0.1, 0.9, 0.1, mat.wood), tb, x, 0.45, z);
  W_.ballot = add(tbox(0.5, 0.42, 0.4, mat.woodL), tb, -1.2, 1.17, 0);
  add(tbox(0.25, 0.02, 0.06, C('#1a1a1a')), W_.ballot, 0, 0.22, 0, { cast: false });
  W_.papers = add(tbox(0.4, 0.04, 0.3, mat.white), tb, 1.0, 0.98, 0.1);
  W_.inkwell = add(cyl(0.06, 0.07, 0.1, mat.dark, 8), tb, 1.5, 1.01, 0.1);
  add(tb, g, 0, 0, -3.6);
  // tally board
  const tc = document.createElement('canvas'); tc.width = 256; tc.height = 192;
  W_.tallyCanvas = tc; W_.tallyTex = new THREE.CanvasTexture(tc); W_.tallyTex.colorSpace = THREE.SRGBColorSpace;
  W_.tally = add(plane(1.6, 1.2, M(W_.tallyTex)), g, 3.6, 2.5, -5.97, { cast: false });
  add(tbox(1.75, 1.35, 0.06, mat.plDark), g, 3.6, 2.5, -6.0);
  // hanging lamps
  for (const x of [-3, 3]) { add(cyl(0.01, 0.01, 1.2, mat.dark, 4), g, x, 4.1, -1); W_['lamp' + x] = add(sph(0.18, Basic({ color: '#ffd27a' }), 10, 8), g, x, 3.45, -1, { cast: false }); }
  // benches
  for (const x of [-4.5, 4.5]) { add(tbox(2.6, 0.1, 0.5, mat.plDark), g, x, 0.5, 2.5); add(tbox(0.1, 0.5, 0.4, mat.wood), g, x - 1.1, 0.25, 2.5); add(tbox(0.1, 0.5, 0.4, mat.wood), g, x + 1.1, 0.25, 2.5); }
  scene.add(g);
})();
export function drawTally(a, b) {
  const g = W_.tallyCanvas.getContext('2d');
  g.fillStyle = '#2f3a36'; g.fillRect(0, 0, 256, 192);
  g.strokeStyle = '#e8e4d8'; g.lineWidth = 5; g.lineCap = 'round';
  g.beginPath(); g.moveTo(128, 18); g.lineTo(128, 176); g.stroke();
  const marks = (n, x0) => { for (let i = 0; i < n; i++) { const grp = Math.floor(i / 5), k = i % 5; const x = x0 + (grp % 2) * 52 + k * 9, y = 30 + Math.floor(grp / 2) * 42; g.beginPath(); if (k < 4) { g.moveTo(x, y); g.lineTo(x, y + 30); } else { g.moveTo(x - 40, y + 26); g.lineTo(x - 2, y + 4); } g.stroke(); } };
  marks(a, 14); marks(b, 142);
  W_.tallyTex.needsUpdate = true;
}

// TONDO (x=300)
function nipaHut(x, z, ry = 0, parent, w = 4, d = 3.2) {
  const g = new THREE.Group();
  for (const sx of [-1, 1]) for (const sz of [-1, 1]) add(cyl(0.09, 0.11, 1.3, mat.woodL, 6), g, sx * (w / 2 - 0.2), 0.65, sz * (d / 2 - 0.2));
  add(tbox(w + 0.3, 0.15, d + 0.3, mat.planks), g, 0, 1.3, 0);
  add(tbox(w, 2.2, d, mat.bamboo, 1), g, 0, 2.45, 0);
  const roof = cone(Math.max(w, d) * 0.85, 2.3, mat.thatch, 4); roof.rotation.y = Math.PI / 4; roof.scale.set(1.05, 1, d / w * 1.1);
  add(roof, g, 0, 4.65, 0);
  // door + window
  add(plane(0.9, 1.6, Basic({ color: '#24160e' })), g, -0.6, 2.2, d / 2 + 0.012, { cast: false });
  add(plane(0.9, 0.7, Basic({ color: '#24160e' })), g, 1.0, 2.6, d / 2 + 0.012, { cast: false });
  add(tbox(1.1, 0.1, 0.1, mat.woodL), g, 1.0, 2.2, d / 2 + 0.05);
  // ladder
  const L = new THREE.Group();
  for (const s of [-1, 1]) { const r = cyl(0.04, 0.04, 1.7, mat.woodL, 5); r.position.set(s * 0.3, 0.75, 0); r.rotation.x = -0.45; L.add(r); }
  for (let i = 0; i < 4; i++) { const r = cyl(0.03, 0.03, 0.6, mat.woodL, 5); r.rotation.z = Math.PI / 2; r.position.set(0, 0.25 + i * 0.32, 0.3 - i * 0.14); L.add(r); }
  add(L, g, -0.6, 0, d / 2 + 0.55);
  g.rotation.y = ry;
  return add(g, parent, x, 0, z);
}
(function tondo() {
  const g = new THREE.Group(); const X = 300;
  add(plane(500, 500, mat.grass, 6), g, X, 0, 0, { cast: false }).rotation.x = -Math.PI / 2;
  add(tbox(90, 0.04, 5, mat.dirt, 3), g, X, 0.02, 0.5, { cast: false });
  add(plane(600, 300, mat.water, 6), g, X, -0.15, -190, { cast: false }).rotation.x = -Math.PI / 2;
  W_.bayWater = g.children[g.children.length - 1];
  add(tbox(120, 0.3, 8, mat.sand, 3), g, X, -0.1, -42, { cast: false });
  W_.hutA = nipaHut(X, -7, 0, g);
  nipaHut(X - 8.5, -8.5, 0.1, g); nipaHut(X + 9, -7.5, -0.12, g, 3.6, 3); nipaHut(X - 17, -9, 0.05, g); nipaHut(X + 18, -9, -0.1, g, 3.8, 3);
  nipaHut(X - 1, 12.5, Math.PI, g, 3.6, 3); nipaHut(X + 6, 12, Math.PI + 0.1, g); nipaHut(X - 13, 12, Math.PI - 0.1, g);
  palm(X - 4.2, -5.2, 1.1, 0.25, g); palm(X + 4.6, -4.6, 1, -0.2, g); palm(X - 12, -4, 1.2, 0.2, g); palm(X + 14, -4.2, 1.15, -0.15, g); palm(X + 22, 4, 1, 0.2, g); palm(X - 22, 5, 1.1, -0.2, g);
  for (let i = 0; i < 14; i++) palm(X - 60 + i * 9 + (i % 3) * 2, -36 - (i % 4) * 2, 1 + (i % 3) * 0.15, (i % 2 ? 0.2 : -0.2), g);
  for (let i = 0; i < 8; i++) hill(X - 160 + i * 45, -420, 70 + (i % 3) * 20, -10, C('#5d8f6a'), g);
  // sign
  add(cyl(0.07, 0.07, 2.2, mat.wood, 6), g, X - 6.9, 1.1, 2.6); add(cyl(0.07, 0.07, 2.2, mat.wood, 6), g, X - 5.1, 1.1, 2.6);
  W_.sign = add(plane(2.0, 1.0, M(PT.sign('TONDO', '1863'))), g, X - 6, 1.7, 2.66, { cast: false });
  add(tbox(2.08, 1.08, 0.06, mat.plDark), g, X - 6, 1.7, 2.6);
  // stall
  const st = new THREE.Group();
  add(tbox(2.6, 0.1, 1.0, mat.planks), st, 0, 0.9, 0); add(tbox(2.6, 0.8, 0.05, mat.bamboo), st, 0, 0.45, 0.48);
  for (const sx of [-1.2, 1.2]) for (const sz of [-0.45, 0.45]) add(cyl(0.05, 0.05, 2.5, mat.woodL, 5), st, sx, 1.25, sz);
  const can = tbox(3.0, 0.08, 1.6, mat.thatch); can.rotation.x = 0.2; add(can, st, 0, 2.55, 0.1);
  add(cyl(0.3, 0.26, 0.7, mat.woodL, 10), st, 1.7, 0.35, 0.4);
  for (let i = 0; i < 9; i++) { const c = cyl(0.025, 0.025, 1.3, i % 2 ? mat.wood : mat.woodL, 5); c.rotation.z = (i - 4) * 0.05; add(c, st, 1.7 + (i % 3 - 1) * 0.1, 0.95, 0.4 + (Math.floor(i / 3) - 1) * 0.1); }
  // fans hanging
  const fanTex = PT.panel(128, 72, (q, w, h) => { const cols = ['#e0483a', '#f2c14e']; for (let i = 0; i < 6; i++) { q.fillStyle = cols[i % 2]; q.beginPath(); q.moveTo(64, 70); q.arc(64, 70, 62, Math.PI * (1 + i / 6), Math.PI * (1 + (i + 1) / 6)); q.closePath(); q.fill(); q.strokeStyle = '#3b1d3a'; q.lineWidth = 3; q.stroke(); } });
  for (let i = 0; i < 4; i++) { const fp = plane(0.45, 0.25, Basic({ map: fanTex, transparent: true, alphaTest: 0.4, side: THREE.DoubleSide })); add(fp, st, -0.9 + i * 0.55, 2.05, 0.5, { cast: false }); }
  for (let i = 0; i < 5; i++) { const fp = plane(0.35, 0.2, Basic({ map: fanTex, transparent: true, alphaTest: 0.4, side: THREE.DoubleSide })); fp.rotation.x = -1.2; add(fp, st, -0.9 + i * 0.4, 0.97, 0.1, { cast: false }); }
  W_.stall = add(st, g, X + 7, 0, -2.2);
  // fence
  for (let i = 0; i < 10; i++) add(cyl(0.04, 0.04, 0.9, mat.woodL, 5), g, X - 3 + i * 0.6, 0.45, -3.8);
  add(tbox(5.6, 0.06, 0.06, mat.woodL), g, X - 0.3, 0.7, -3.8);
  scene.add(g);
})();

// ROOM (x=600)
(function room() {
  const g = new THREE.Group(); const X = 600;
  add(tbox(7, 0.2, 7, mat.planks, 1.2), g, X, -0.1, 0);
  add(tbox(7, 3.6, 0.2, mat.plV, 1.5), g, X, 1.8, -3.1);
  add(tbox(0.2, 3.6, 7, mat.plV, 1.5), g, X - 3.5, 1.8, 0);
  add(tbox(0.2, 3.6, 7, mat.plV, 1.5), g, X + 3.5, 1.8, 0);
  add(tbox(7, 0.2, 7, mat.plDark), g, X, 3.7, 0, { cast: false });
  // window in back wall
  W_.roomWinDay = PT.windowView(false); W_.roomWinNight = PT.windowView(true);
  W_.roomWin = add(plane(1.3, 1.6, Basic({ map: W_.roomWinDay })), g, X + 1.6, 1.85, -2.99, { cast: false });
  add(tbox(1.6, 0.12, 0.25, mat.plDark), g, X + 1.6, 0.98, -2.9);
  // desk
  const dk = new THREE.Group();
  add(tbox(2.4, 0.08, 1.0, mat.plDark), dk, 0, 0.8, 0);
  for (const sx of [-1.1, 1.1]) for (const sz of [-0.42, 0.42]) add(tbox(0.08, 0.8, 0.08, mat.wood), dk, sx, 0.4, sz);
  W_.desk = add(dk, g, X - 0.2, 0, -2.2);
  // candle
  const cd = new THREE.Group();
  add(cyl(0.11, 0.13, 0.04, C('#c9a24a'), 10), cd, 0, 0.02, 0); add(cyl(0.04, 0.04, 0.22, mat.white, 8), cd, 0, 0.15, 0);
  W_.flame = add(sph(0.035, Basic({ color: '#ffd77a' }), 8, 6), cd, 0, 0.3, 0, { cast: false }); W_.flame.scale.y = 1.8;
  W_.candle = add(cd, g, X - 1.05, 0.84, -2.35);
  // books on desk
  const bcols = ['#6a4a2a', '#2f5a6e', '#7a2e2e', '#4a5a2e', '#5a3a6a'];
  for (let i = 0; i < 4; i++) add(tbox(0.42, 0.07, 0.3, C(bcols[i])), g, X + 0.75, 0.88 + i * 0.075, -2.45).rotation.y = (i - 2) * 0.12;
  const bookMat = (kind) => [C('#e8dcc0'), C('#e8dcc0'), M(PT.bookCover(kind)), C('#2a1510'), C('#e8dcc0'), C('#e8dcc0')];
  W_.book1 = add(new THREE.Mesh(new THREE.BoxGeometry(0.34, 0.05, 0.45), bookMat('tricolor')), g, X - 0.55, 0.865, -2.05);
  W_.book2 = add(new THREE.Mesh(new THREE.BoxGeometry(0.34, 0.05, 0.45), bookMat('rising')), g, X - 0.1, 0.865, -2.0);
  W_.book1.rotation.y = 0.08; W_.book2.rotation.y = -0.1;
  // oath paper
  const pc = document.createElement('canvas'); pc.width = 256; pc.height = 340; W_.oathCanvas = pc;
  W_.oathTex = new THREE.CanvasTexture(pc); W_.oathTex.colorSpace = THREE.SRGBColorSpace;
  const op = plane(0.42, 0.56, M(W_.oathTex)); op.rotation.x = -Math.PI / 2; op.rotation.z = 0.12;
  W_.oath = add(op, g, X + 0.15, 0.846, -2.05, { cast: false });
  const ht = PT.panel(128, 400, (q, w, h) => {
    q.lineJoin = 'round'; q.strokeStyle = '#3b1d3a'; q.lineWidth = 7;
    q.fillStyle = '#f3ecda'; q.beginPath(); q.rect(26, 250, 76, 150); q.fill(); q.stroke();
    q.fillStyle = '#c98b5e'; q.beginPath(); q.ellipse(64, 205, 46, 58, 0, 0, 7); q.fill(); q.stroke();
    q.beginPath(); q.moveTo(46, 175); q.lineTo(44, 40); q.quadraticCurveTo(64, 10, 84, 40); q.lineTo(82, 175); q.closePath(); q.fill(); q.stroke();
    q.strokeStyle = 'rgba(59,29,58,0.6)'; q.lineWidth = 4; for (const y of [215, 238]) { q.beginPath(); q.moveTo(30, y); q.lineTo(98, y); q.stroke(); }
  });
  const hg = new THREE.PlaneGeometry(0.075, 0.235); hg.translate(0, -0.235 / 2 + 0.012, 0);
  W_.hand = new THREE.Mesh(hg, Basic({ map: ht, transparent: true, alphaTest: 0.5, side: THREE.DoubleSide }));
  W_.hand.userData.noND = true; W_.hand.visible = false; op.add(W_.hand);
  // floor book stacks
  W_.floorBooks = [];
  for (let s = 0; s < 3; s++) for (let i = 0; i < 6; i++) { const b = add(tbox(0.45, 0.09, 0.32, C(bcols[(i + s) % 5])), g, X - 2.7 + s * 0.6, 0.05 + i * 0.095, -2.5 + s * 0.15); b.rotation.y = ((i * 7 + s) % 5 - 2) * 0.1; W_.floorBooks.push(b); }
  // shelf
  add(tbox(0.4, 0.06, 2.0, mat.plDark), g, X + 3.2, 1.6, -1.2); add(tbox(0.4, 0.06, 2.0, mat.plDark), g, X + 3.2, 2.2, -1.2);
  for (let i = 0; i < 7; i++) add(tbox(0.3, 0.42, 0.1, C(bcols[i % 5])), g, X + 3.15, 1.84, -2.0 + i * 0.22);
  // flag on wall (for oath)
  const fg = new THREE.PlaneGeometry(1.6, 1.0, 12, 6);
  const fl = new THREE.Mesh(fg, M(PT.kkkFlag(), '#ffffff', { side: THREE.DoubleSide }));
  fl.userData.cloth = { base: fg.attributes.position.array.slice(), amp: 0.03 };
  W_.roomFlag = add(fl, g, X - 1.7, 2.3, -2.97, { cast: false });
  // stool + mat
  add(cyl(0.22, 0.2, 0.5, mat.woodL, 10), g, X - 0.9, 0.25, -1.3);
  add(plane(2.2, 1.6, C('#b8a070')), g, X - 0.3, 0.01, -0.6, { cast: false }).rotation.x = -Math.PI / 2;
  // dream bubble (card-like)
  const db = PT.panel(512, 420, (q, w, h) => {
    q.fillStyle = '#ffffff'; q.strokeStyle = '#3b1d3a'; q.lineWidth = 10;
    q.beginPath(); q.ellipse(256, 180, 230, 160, 0, 0, 7); q.fill(); q.stroke();
    q.save(); q.beginPath(); q.ellipse(256, 180, 215, 145, 0, 0, 7); q.clip();
    const gr = q.createLinearGradient(0, 40, 0, 330); gr.addColorStop(0, '#ffb35c'); gr.addColorStop(1, '#ffe39a'); q.fillStyle = gr; q.fillRect(0, 0, w, h);
    q.fillStyle = '#ffd23f'; q.beginPath(); q.arc(256, 230, 70, Math.PI, 0); q.fill();
    q.strokeStyle = '#ffd23f'; q.lineWidth = 10; for (let i = 0; i < 9; i++) { const a = Math.PI + (i + 0.5) * Math.PI / 9; q.beginPath(); q.moveTo(256 + Math.cos(a) * 90, 230 + Math.sin(a) * 90); q.lineTo(256 + Math.cos(a) * 125, 230 + Math.sin(a) * 125); q.stroke(); }
    q.fillStyle = '#3c8db0'; q.fillRect(0, 230, w, 120);
    q.fillStyle = '#5aa54a'; q.strokeStyle = '#3b1d3a'; q.lineWidth = 6;
    for (const [x, y, rx] of [[150, 262, 60], [300, 280, 80], [390, 255, 40]]) { q.beginPath(); q.ellipse(x, y, rx, 22, 0, Math.PI, 0); q.fill(); q.stroke(); }
    q.restore();
    q.fillStyle = '#fff'; q.strokeStyle = '#3b1d3a'; q.lineWidth = 8;
    for (const [x, y, r] of [[120, 360, 26], [70, 400, 14]]) { q.beginPath(); q.arc(x, y, r, 0, 7); q.fill(); q.stroke(); }
  });
  W_.dream = add(plane(1.3, 1.05, Basic({ map: db, transparent: true, alphaTest: 0.5, side: THREE.DoubleSide })), g, X + 0.9, 2.6, -2.4, { cast: false });
  W_.dream.userData.noND = true;
  scene.add(g);
})();
export function drawOath(n) {
  const g = W_.oathCanvas.getContext('2d');
  g.fillStyle = '#f1e6c8'; g.fillRect(0, 0, 256, 340);
  g.strokeStyle = '#a8946a'; g.lineWidth = 4;
  for (let i = 0; i < 7; i++) { g.beginPath(); g.moveTo(28, 40 + i * 24); g.lineTo(228 - (i === 6 ? 80 : 0), 40 + i * 24); g.stroke(); }
  const spots = [[60, 230], [128, 240], [196, 228], [80, 292], [160, 296], [210, 286]];
  for (let i = 0; i < Math.min(n, spots.length); i++) {
    const [x, y] = spots[i];
    g.fillStyle = '#a3161f'; g.beginPath(); g.ellipse(x, y, 17, 22, 0.2, 0, 7); g.fill();
    g.strokeStyle = 'rgba(241,230,200,0.7)'; g.lineWidth = 2.2;
    for (let k = 1; k < 5; k++) { g.beginPath(); g.ellipse(x, y, k * 4, k * 5, 0.2, 0, 7); g.stroke(); }
  }
  W_.oathTex.needsUpdate = true;
}

// PIER (x=900)
(function pier() {
  const g = new THREE.Group(); const X = 900;
  W_.pierWater = add(plane(400, 900, mat.water, 5), g, X, -0.4, -300, { cast: false }); W_.pierWater.rotation.x = -Math.PI / 2; W_.pierWater.userData.flat = true;
  add(tbox(60, 1.0, 16, mat.stone, 2), g, X, -0.5, 13);
  add(tbox(3, 0.2, 22, mat.planks, 1), g, X, 0.0, -5);
  for (let i = 0; i < 8; i++) for (const s of [-1, 1]) add(cyl(0.12, 0.12, 2, mat.wood, 6), g, X + s * 1.4, -0.6, 5 - i * 3);
  for (const z of [3, -3, -9]) { add(cyl(0.05, 0.05, 2.6, mat.dark, 6), g, X + 1.35, 1.3, z); W_['pl' + z] = add(sph(0.16, Basic({ color: '#ffd27a' }), 8, 6), g, X + 1.35, 2.7, z, { cast: false }); }
  // ship
  const sh = new THREE.Group();
  add(tbox(3.2, 1.8, 11, C('#5a3a22')), sh, 0, 0.3, 0);
  add(tbox(3.3, 0.25, 11.1, C('#2a1d14')), sh, 0, 1.25, 0);
  const bow = cone(1.6, 3.4, C('#5a3a22'), 4); bow.rotation.x = -Math.PI / 2; bow.rotation.y = Math.PI / 4; bow.scale.set(1.0, 1, 0.6); add(bow, sh, 0, 0.5, -7.1);
  add(tbox(2.4, 1.2, 2.6, mat.plDark), sh, 0, 1.9, 3.5);
  for (const [z, h] of [[-2.5, 10], [2.0, 8.5]]) {
    add(cyl(0.1, 0.13, h, mat.wood, 7), sh, 0, 1.3 + h / 2, z);
    const sg = new THREE.PlaneGeometry(3.6, h * 0.42, 6, 4); const sp = sg.attributes.position; for (let i = 0; i < sp.count; i++) sp.setZ(i, -0.35 * Math.cos(sp.getX(i) / 1.8 * Math.PI / 2));
    sg.computeVertexNormals();
    const sail = new THREE.Mesh(sg, C('#efe6d2', { side: THREE.DoubleSide })); sail.rotation.y = Math.PI / 2; add(sail, sh, 0, 1.3 + h * 0.6, z + 0.15);
  }
  const sf = plane(1.0, 0.6, C('#c8b030', { side: THREE.DoubleSide })); add(sf, sh, 0.5, 12.0, -2.5, { cast: false });
  W_.ship = add(sh, g, X + 4.2, 0, -11);
  // gangplank
  W_.plank = add(tbox(2.2, 0.08, 0.7, mat.planks), g, X + 2.4, 0.35, -9);
  W_.plank.rotation.z = -0.25;
  // far shore mountains & city
  for (let i = 0; i < 7; i++) mountain(X - 300 + i * 100, -520, 90 + (i % 3) * 30, 60 + (i % 2) * 40, g);
  // city on land behind
  for (let i = 0; i < 8; i++) add(tbox(5, 4 + (i % 3) * 2, 5, mat.plaster, 2), g, X - 22 + i * 6, 2, 22);
  const church = new THREE.Group(); add(tbox(5, 9, 5, mat.stone, 2), church, 0, 4.5, 0); add(cone(2.6, 4, C('#8a4a3a'), 4), church, 0, 11, 0).rotation.y = Math.PI / 4;
  add(church, g, X + 14, 0, 18);
  scene.add(g);
})();

// HILLS (x=1200)
(function hills() {
  const g = new THREE.Group(); const X = 1200;
  add(plane(500, 1400, mat.grass, 8), g, X, -8, -300, { cast: false }).rotation.x = -Math.PI / 2;
  add(cyl(16, 34, 8, mat.grass, 40), g, X, -4, 0, { cast: false });
  add(new THREE.Mesh(new THREE.CircleGeometry(16, 40), mat.grass), g, X, 0.001, 0, { cast: false }).rotation.x = -Math.PI / 2;
  const hs = [[-60, -110, 55], [40, -140, 70], [130, -90, 50], [-130, -170, 80], [0, -260, 110], [100, -250, 90], [-90, -330, 120]];
  W_.hillDefs = [];
  for (const [dx, dz, r] of hs) { const y0 = -8 - r * 0.15; hill(X + dx, dz, r, y0, mat.grass, g); W_.hillDefs.push([X + dx, y0, dz, r]); }
  for (let i = 0; i < 6; i++) mountain(X - 450 + i * 180, -700, 160, 140 + (i % 2) * 60, g);
  W_.loneTree = tree(X + 5.5, -6, 1.15, g);
  for (const [dx, dz] of [[-9, -7], [-12, 3], [10, 5]]) tree(X + dx, dz, 0.9, g);
  // lanterns on hills
  PT.rseed(77);
  const lpos = [];
  for (let i = 0; i < 900 && lpos.length < 230; i++) {
    const [hx, hy, hz, r] = W_.hillDefs[(PT.rnd() * W_.hillDefs.length) | 0];
    const a = PT.rnd() * Math.PI * 2, e = 0.25 + PT.rnd() * 0.6;
    const dir = new THREE.Vector3(Math.cos(a) * Math.cos(e), Math.sin(e), Math.sin(a) * Math.cos(e));
    if (dir.z < 0.25) continue;
    lpos.push(new THREE.Vector3(hx + dir.x * r, hy + dir.y * r * 0.55 + 1.2, hz + dir.z * r));
  }
  for (let i = 0; i < 30; i++) { const a = PT.rnd() * 6.28, rr = 4 + PT.rnd() * 10; lpos.push(new THREE.Vector3(X + Math.cos(a) * rr * 2.5, -6 + PT.rnd() * 2, -18 - PT.rnd() * 40)); }
  lpos.sort((a, b) => PT.rnd() - 0.5);
  W_.lanterns = lpos.map(p => { const m = sph(0.9, Basic({ color: '#ffcf5a' }), 8, 6); m.position.copy(p); m.scale.setScalar(1.1); m.userData.noND = true; m.visible = false; g.add(m); const gl = new THREE.Sprite(new THREE.SpriteMaterial({ map: PT.radial('rgba(255,200,90,0.9)', 'rgba(255,160,60,0)'), blending: THREE.AdditiveBlending, depthWrite: false })); gl.scale.set(6, 6, 1); gl.position.copy(p); gl.position.y += 1.2; gl.userData.noND = true; gl.visible = false; g.add(gl); return [m, gl]; });
  // flagpole on hill (for revolution)
  scene.add(g);
})();

// MODERN (x=1500)
(function modern() {
  const g = new THREE.Group(); const X = 1500;
  add(plane(300, 300, mat.tiles, 2), g, X, 0, 0, { cast: false }).rotation.x = -Math.PI / 2;
  const mon = new THREE.Group();
  add(tbox(5, 0.5, 5, mat.stone, 1.5), mon, 0, 0.25, 0); add(tbox(3.8, 0.6, 3.8, mat.stone, 1.5), mon, 0, 0.8, 0); add(tbox(2.2, 3.0, 2.2, mat.bronzeStone, 1.5), mon, 0, 2.6, 0);
  add(tbox(2.5, 0.25, 2.5, mat.stone), mon, 0, 4.2, 0);
  W_.monument = add(mon, g, X, 0, -7);
  for (let i = 0; i < 9; i++) { const h = 14 + (i * 7) % 20; add(tbox(12, h, 10, i % 2 ? mat.win : mat.win2, 4), g, X - 50 + i * 12.5, h / 2, -38 - (i % 3) * 8, { cast: false }); }
  for (let i = 0; i < 6; i++) { const h = 10 + (i * 5) % 12; add(tbox(10, h, 10, mat.win2, 4), g, X - 40 + i * 16, h / 2, 26, { cast: false }); }
  for (const s of [-1, 1]) for (let i = 0; i < 3; i++) { add(cyl(0.08, 0.1, 5, mat.metal, 6), g, X + s * 9, 2.5, -14 + i * 9); W_['ml' + s + i] = add(sph(0.3, Basic({ color: '#fff1c4' }), 8, 6), g, X + s * 9, 5.1, -14 + i * 9, { cast: false }); }
  // bunting
  const bcols = ['#0038a8', '#ce1126', '#fcd116', '#ffffff'];
  for (let line = 0; line < 2; line++) {
    const z = -16 - line * 5, y = 8.5;
    for (let i = 0; i < 18; i++) {
      const t = i / 17, x = X - 9 + t * 18, sag = Math.sin(t * Math.PI) * 1.1;
      const tri = new THREE.Mesh(new THREE.ConeGeometry(0.22, 0.45, 3), C(bcols[(i + line) % 4]));
      tri.rotation.x = Math.PI; add(tri, g, x, y - sag - 0.25, z, { cast: false });
    }
  }
  for (const [dx, dz] of [[-14, -4], [14, -4], [-14, 6], [14, 6]]) tree(X + dx, dz, 0.9, g);
  scene.add(g);
})();

// stars
(function stars() {
  const n = 500, pos = new Float32Array(n * 3); PT.rseed(5);
  for (let i = 0; i < n; i++) { const a = PT.rnd() * 6.28, e = 0.08 + PT.rnd() * 1.4; pos[i * 3] = Math.cos(a) * Math.cos(e) * 1200; pos[i * 3 + 1] = Math.sin(e) * 1200; pos[i * 3 + 2] = Math.sin(a) * Math.cos(e) * 1200; }
  const gg = new THREE.BufferGeometry(); gg.setAttribute('position', new THREE.BufferAttribute(pos, 3));
  W_.stars = new THREE.Points(gg, new THREE.PointsMaterial({ color: '#ffffff', size: 3.2, sizeAttenuation: false, transparent: true, opacity: 0, fog: false, depthWrite: false }));
  W_.stars.userData.noND = true; W_.stars.renderOrder = -5; scene.add(W_.stars);
})();

// FX pools
const FX = {};
(function fx() {
  const paperMat = C('#f4ecd6', { side: THREE.DoubleSide });
  FX.scraps = []; for (let i = 0; i < 60; i++) { const m = new THREE.Mesh(new THREE.PlaneGeometry(0.16, 0.12), paperMat); m.visible = false; m.castShadow = true; scene.add(m); FX.scraps.push(m); }
  const dot = PT.radial('rgba(255,255,255,1)', 'rgba(255,255,255,0)');
  FX.sparks = []; for (let i = 0; i < 420; i++) { const s = new THREE.Sprite(new THREE.SpriteMaterial({ map: dot, blending: THREE.AdditiveBlending, depthWrite: false, fog: false, transparent: true })); s.visible = false; s.userData.noND = true; scene.add(s); FX.sparks.push(s); }
  FX.dust = []; const dtex = PT.radial('rgba(230,210,170,0.8)', 'rgba(230,210,170,0)'); for (let i = 0; i < 30; i++) { const s = new THREE.Sprite(new THREE.SpriteMaterial({ map: dtex, depthWrite: false, transparent: true })); s.visible = false; s.userData.noND = true; scene.add(s); FX.dust.push(s); }
  FX.leaves = []; for (let i = 0; i < 24; i++) { const m = new THREE.Mesh(new THREE.PlaneGeometry(0.12, 0.07), C('#6a9a3a', { side: THREE.DoubleSide })); m.visible = false; scene.add(m); FX.leaves.push(m); }
})();
function applyFx(list) {
  const used = { scraps: 0, sparks: 0, dust: 0, leaves: 0 };
  for (const p of list) {
    const pool = FX[p.k]; const i = used[p.k]++; if (!pool || i >= pool.length) continue;
    const o = pool[i]; o.visible = true; o.position.set(p.x, p.y, p.z);
    if (p.r) o.rotation.set(p.r[0], p.r[1], p.r[2]);
    if (p.s) o.scale.set(p.s, p.s, p.s);
    if (o.material.color && p.c) o.material.color.set(p.c);
    if (p.o !== undefined) o.material.opacity = p.o;
  }
  for (const k in FX) for (let i = used[k] || 0; i < FX[k].length; i++) FX[k][i].visible = false;
}

// ---------- cards ----------
const CS = 1.5; // canvas scale
const cards = {};
const blobTex = PT.radial('rgba(30,15,30,0.55)', 'rgba(30,15,30,0)');
const cardGeo = new THREE.PlaneGeometry(1.35, 2.25); cardGeo.translate(0, 1.125 - 0.05625, 0);
function getCard(id) {
  if (cards[id]) return cards[id];
  const c = document.createElement('canvas'); c.width = DW * CS; c.height = DH * CS;
  const ctx = c.getContext('2d');
  const tex = new THREE.CanvasTexture(c); tex.colorSpace = THREE.SRGBColorSpace; tex.anisotropy = 4;
  const m = new THREE.MeshBasicMaterial({ map: tex, alphaTest: 0.5, side: THREE.DoubleSide, alphaToCoverage: true });
  const mesh = new THREE.Mesh(cardGeo, m); mesh.castShadow = true; mesh.receiveShadow = false;
  mesh.customDepthMaterial = new THREE.MeshDepthMaterial({ depthPacking: THREE.RGBADepthPacking, map: tex, alphaTest: 0.5 });
  mesh.userData.ndMat = ndCardMat(tex);
  const blob = new THREE.Mesh(new THREE.PlaneGeometry(1, 1), new THREE.MeshBasicMaterial({ map: blobTex, transparent: true, depthWrite: false }));
  blob.rotation.x = -Math.PI / 2; blob.userData.noND = true; blob.renderOrder = 1;
  scene.add(mesh); scene.add(blob);
  return (cards[id] = { mesh, blob, ctx, tex, key: '' });
}
const q = (v, s = 2) => Math.round(v / s) * s;
function drawActors(list, tint) {
  const seen = new Set();
  for (const a of list) {
    const cd = getCard(a.id); seen.add(a.id);
    const st = a.st || {};
    let arms = st.arms; if (arms) arms = arms.map(p => [q(p[0]), q(p[1])]);
    const key = JSON.stringify([a.cast, st.pose, arms, st.expr, !!st.blink, q((st.look || 0) * 10, 1), q(st.tilt || 0), st.prop, st.propL, q((st.walk || 0) * 10, 1), q(st.wph || 0, 0.3)]);
    if (key !== cd.key) {
      cd.key = key; const g = cd.ctx; g.setTransform(1, 0, 0, 1, 0, 0); g.clearRect(0, 0, DW * CS, DH * CS); g.setTransform(CS, 0, 0, CS, 0, 0);
      drawPerson(g, CAST[a.cast], { ...st, arms }); cd.tex.needsUpdate = true;
    }
    const m = cd.mesh; m.visible = true;
    m.position.set(a.x, (a.y || 0) + (a.dy || 0), a.z);
    const s = a.s || 1;
    m.rotation.set(0, Math.atan2(camera.position.x - a.x, camera.position.z - a.z), a.rot || 0);
    m.scale.set(s * (a.flip ? -1 : 1) * (a.sx || 1), s * (a.sy || 1), s);
    m.material.color.copy(tint).multiplyScalar(a.bright || 1);
    if (a.statue) m.material.color.multiply(new THREE.Color(0.8, 0.58, 0.36));
    cd.blob.visible = !a.noBlob; cd.blob.position.set(a.x, (a.y || 0) + 0.015, a.z); cd.blob.scale.set(1.1 * s, 0.6 * s, 1);
  }
  for (const id in cards) if (!seen.has(id)) { cards[id].mesh.visible = false; cards[id].blob.visible = false; }
}

// ---------- render targets / post ----------
const rtColor = new THREE.WebGLRenderTarget(W, H, { type: THREE.HalfFloatType, samples: 4 });
const rtND = new THREE.WebGLRenderTarget(W, H, { type: THREE.HalfFloatType });
const rtComp = new THREE.WebGLRenderTarget(W, H, { type: THREE.HalfFloatType });
const quadCam = new THREE.OrthographicCamera(-1, 1, 1, -1, 0, 1);
const quadGeo = new THREE.PlaneGeometry(2, 2);
const inkMat = new THREE.ShaderMaterial({
  uniforms: { tC: { value: rtColor.texture }, tN: { value: rtND.texture }, res: { value: new THREE.Vector2(W, H) }, inkR: { value: 2.5 }, inkCol: { value: new THREE.Color('#1a0f1c') },
    sat: { value: 1.1 }, gain: { value: new THREE.Vector3(1, 1, 1) }, lift: { value: new THREE.Vector3(0, 0, 0) }, vig: { value: 0.35 }, flash: { value: 0 }, fade: { value: 0 } },
  vertexShader: `varying vec2 vUv; void main(){ vUv=uv; gl_Position=vec4(position.xy,0.,1.); }`,
  fragmentShader: `uniform sampler2D tC,tN; uniform vec2 res; uniform float inkR,sat,vig,flash,fade; uniform vec3 inkCol,gain,lift; varying vec2 vUv;
  bool isCard(vec4 q){ return (q.r+q.g+q.b)<0.01; }
  void main(){
    vec4 nd=texture2D(tN,vUv); float d=nd.a*1000.; float ink=0.;
    if(!isCard(nd) && nd.a<0.99){
      vec3 n=nd.rgb*2.-1.;
      for(int i=0;i<8;i++){ float a=float(i)*0.785398; vec2 o=vec2(cos(a),sin(a))*inkR/res; vec4 qq=texture2D(tN,vUv+o); if(isCard(qq)) continue;
        float dq=qq.a*1000.; float dd=dq-d; if(dd>0.035*d+0.08) ink=1.;
        vec3 qn=qq.rgb*2.-1.; if(dot(n,qn)<0.7 && abs(dd)<0.2*d+0.3) ink=max(ink,0.85); }
      ink*=1.-smoothstep(140.,520.,d);
    }
    vec3 c=texture2D(tC,vUv).rgb;
    float l=dot(c,vec3(0.2126,0.7152,0.0722)); c=mix(vec3(l),c,sat); c=c*gain+lift;
    vec2 v=vUv-0.5; v.x*=0.5625; c*=1.-vig*pow(length(v)*1.6,2.2);
    c=mix(c,inkCol,ink*0.92);
    c=mix(c,vec3(1.),flash); c=mix(c,vec3(0.),fade);
    gl_FragColor=vec4(max(c,0.), nd.a);
  }`,
});
const dofMat = new THREE.ShaderMaterial({
  uniforms: { tC: { value: rtComp.texture }, res: { value: new THREE.Vector2(W, H) }, focus: { value: 5 }, cInf: { value: 0 }, cMax: { value: 14 } },
  vertexShader: `varying vec2 vUv; void main(){ vUv=uv; gl_Position=vec4(position.xy,0.,1.); }`,
  fragmentShader: `uniform sampler2D tC; uniform vec2 res; uniform float focus,cInf,cMax; varying vec2 vUv;
  float coc(float a){ float d=max(a*1000.,0.01); return min(cInf*abs(1.-focus/d), cMax); }
  void main(){
    vec4 c0=texture2D(tC,vUv); vec3 col=c0.rgb;
    if(cInf>0.3){
      float r0=coc(c0.a); vec3 acc=c0.rgb; float wsum=1.;
      for(int i=0;i<48;i++){ float fi=float(i); float r=sqrt((fi+0.5)/48.)*cMax; float a=fi*2.39996;
        vec2 o=vec2(cos(a),sin(a))*r/res; vec4 s=texture2D(tC,vUv+o); float rs=coc(s.a);
        if(s.a>c0.a) rs=min(rs,r0*1.5+0.5);
        float w=smoothstep(r-1.,r+0.5,rs); acc+=s.rgb*w; wsum+=w; }
      col=acc/wsum;
    }
    gl_FragColor=linearToOutputTexel(vec4(col,1.));
  }`,
});
const inkQuad = new THREE.Mesh(quadGeo, inkMat), dofQuad = new THREE.Mesh(quadGeo, dofMat);
const postScene1 = new THREE.Scene(); postScene1.add(inkQuad);
const postScene2 = new THREE.Scene(); postScene2.add(dofQuad);

// ---------- light ----------
const tint = new THREE.Color();
function applyLight(L, center) {
  const az = L.az * Math.PI / 180, el = L.el * Math.PI / 180;
  const dir = new THREE.Vector3(Math.cos(el) * Math.sin(az), Math.sin(el), Math.cos(el) * Math.cos(az));
  sun.position.copy(center).addScaledVector(dir, 100); sun.target.position.copy(center); sun.target.updateMatrixWorld();
  sun.color.set(L.sun); sun.intensity = L.sunI;
  hemi.color.set(L.sky); hemi.groundColor.set(L.gnd); hemi.intensity = L.amb;
  skyMat.uniforms.top.value.set(L.skyTop); skyMat.uniforms.hor.value.set(L.hor); skyMat.uniforms.bot.value.set(L.hor);
  skyMat.uniforms.sunDir.value.copy(dir); skyMat.uniforms.sunCol.value.set(L.sunDisc || L.sun); skyMat.uniforms.sunSize.value = L.sunSize ?? 0.02;
  scene.fog.color.set(L.fog || L.hor); scene.fog.near = L.fogN ?? 60; scene.fog.far = L.fogF ?? 420;
  tint.set(L.card || '#ffffff');
  inkMat.uniforms.sat.value = L.sat ?? 1.1;
  inkMat.uniforms.gain.value.set(...(L.gain || [1, 1, 1]));
  inkMat.uniforms.lift.value.set(...(L.lift || [0, 0, 0]));
  inkMat.uniforms.vig.value = L.vig ?? 0.35;
  W_.stars.material.opacity = L.stars || 0;
  renderer.toneMappingExposure = 1;
}

// ---------- world state ----------
function cloth(mesh, f, amp) {
  const g = mesh.geometry, p = g.attributes.position, b = mesh.userData.cloth.base;
  for (let i = 0; i < p.count; i++) { const x = b[i * 3], y = b[i * 3 + 1]; const w = (x - b[0]) ; p.setZ(i, Math.sin(x * 2.2 - f * 0.12) * amp * (0.4 + (x + 1.4) * 0.4) + Math.sin(y * 3 + f * 0.07) * amp * 0.3); }
  p.needsUpdate = true; g.computeVertexNormals();
}
let lastTally = '', lastOath = -1;
function worldState(f, ws) {
  cloth(W_.hallFlag, f, W_.hallFlag.userData.cloth.amp * (ws.flagWind || 1));
  cloth(W_.roomFlag, f, W_.roomFlag.userData.cloth.amp);
  W_.hallFlag.material.color.set(ws.hallFlagTint || '#ffffff');
  W_.table.visible = ws.table !== false;
  W_.door.rotation.y = ws.door || 0;
  W_.ballot.visible = !!ws.ballot; W_.tally.visible = !!ws.tally;
  const tk = (ws.tallyA || 0) + ',' + (ws.tallyB || 0); if (tk !== lastTally) { drawTally(ws.tallyA || 0, ws.tallyB || 0); lastTally = tk; }
  W_.roomWin.material.map = ws.night ? W_.roomWinNight : W_.roomWinDay;
  W_.roomFlag.visible = !!ws.roomFlag;
  W_.book1.visible = W_.book2.visible = ws.books !== false;
  W_.oath.visible = !!ws.oath;
  if ((ws.oathN || 0) !== lastOath) { drawOath(ws.oathN || 0); lastOath = ws.oathN || 0; }
  W_.floorBooks.forEach((b, i) => b.visible = i < (ws.floorBooks ?? 18));
  W_.dream.visible = (ws.dream || 0) > 0.01; const ds = Math.max(0.001, ws.dream || 0); W_.dream.scale.set(ds, ds, 1);
  W_.dream.position.y = 2.6 + Math.sin(f * 0.06) * 0.04;
  W_.candle.visible = true;
  const fl = 1 + Math.sin(f * 0.9) * 0.08 + Math.sin(f * 2.3) * 0.05; W_.flame.scale.set(fl, 1.8 * fl, fl);
  candle.position.set(W_.candle.position.x, 1.3, W_.candle.position.z + 0.2); candle.intensity = (ws.candle || 0) * fl;
  fill2.intensity = ws.fill2 || 0; if (ws.fill2Pos) fill2.position.set(...ws.fill2Pos); if (ws.fill2Col) fill2.color.set(ws.fill2Col);
  // ship
  const sp = ws.ship || 0; W_.ship.position.set(904.2 + sp * 30, Math.sin(f * 0.05) * 0.06, -11 - sp * 70); W_.ship.rotation.z = Math.sin(f * 0.04) * 0.015; W_.ship.rotation.y = sp * 0.25;
  W_.plank.visible = sp < 0.01;
  T.water.offset.set(f * 0.0015, f * 0.001);
  // lanterns
  const ln = ws.lanterns || 0;
  W_.lanterns.forEach(([m, g], i) => { const k = clamp((ln - i) / 6); const v = k > 0.001; m.visible = g.visible = v; if (v) { const tw = (0.8 + 0.2 * Math.sin(f * 0.3 + i)) * k; g.material.opacity = tw; m.scale.setScalar(1.1 * k); g.scale.set(6 * k, 6 * k, 1); } });
  if (ws.hand) { const h = ws.hand; W_.hand.visible = true; W_.hand.position.set((h.u / 256 - 0.5) * 0.42, (0.5 - h.v / 340) * 0.56, 0.004 + h.lift * 0.05); const sc = 1 + h.lift * 0.12; W_.hand.scale.set(sc, sc, 1); } else W_.hand.visible = false;
  applyFx(ws.fx || []);
}

// ---------- swap for normal/depth ----------
const swapped = [];
function swapForNd(on) {
  if (on) {
    scene.traverse(o => {
      if (o.isSky) return;
      if ((o.isMesh || o.isPoints || o.isSprite) && o.visible) {
        if (o.userData.noND || o === sky) { o.visible = false; swapped.push([o, null]); return; }
        swapped.push([o, o.material]);
        o.material = o.userData.ndMat || (o.userData.flat ? ndFlat : ndWorld);
      }
    });
  } else {
    for (const [o, m] of swapped) { if (m) o.material = m; else o.visible = true; }
    swapped.length = 0;
  }
}

// ---------- render ----------
const center = new THREE.Vector3();
window.renderFrame = function (f) {
  const shot = S.shotAt(f);
  const L = S.lightFor(f);
  center.set(...shot.focus);
  applyLight(L, center);
  const cam = S.camAt(f);
  camera.position.set(...cam.p); camera.up.set(0, 1, 0); camera.lookAt(...cam.t);
  if (cam.roll) camera.rotateZ(cam.roll * Math.PI / 180);
  camera.fov = cam.fov; camera.updateProjectionMatrix(); camera.updateMatrixWorld();
  sky.position.copy(camera.position); W_.stars.position.copy(camera.position);
  const ws = S.worldAt(f);
  worldState(f, ws);
  drawActors(S.actorsAt(f), tint);
  const post = S.postAt(f);
  inkMat.uniforms.flash.value = post.flash || 0; inkMat.uniforms.fade.value = post.fade || 0;
  if (post.sat !== undefined) inkMat.uniforms.sat.value = post.sat;
  const dof = S.dofAt(f, cam);
  dofMat.uniforms.focus.value = dof.focus; dofMat.uniforms.cInf.value = dof.cInf;
  // pass 1 colour
  renderer.shadowMap.autoUpdate = true;
  renderer.setRenderTarget(rtColor); renderer.setClearColor(0x000000, 1); renderer.clear(); renderer.render(scene, camera);
  // pass 2 normal+depth
  renderer.shadowMap.autoUpdate = false;
  const fog = scene.fog; scene.fog = null;
  swapForNd(true);
  renderer.setRenderTarget(rtND); renderer.setClearColor(new THREE.Color(0.5, 0.5, 1.0), 1); renderer.clear(); renderer.render(scene, camera);
  swapForNd(false); scene.fog = fog;
  // pass 3 ink + grade
  renderer.setRenderTarget(rtComp); renderer.render(postScene1, quadCam);
  // pass 4 dof -> screen
  renderer.setRenderTarget(null); renderer.render(postScene2, quadCam);
  return true;
};
window.ready = true;
