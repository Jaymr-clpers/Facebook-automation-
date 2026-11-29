// node render.mjs <outdir> "<frames>" [worker] [nworkers]   frames: "0-100" or "5,40,99"
import { chromium } from 'playwright';
import http from 'http'; import fs from 'fs'; import path from 'path';
const [out, spec, wi = '0', wn = '1'] = process.argv.slice(2);
const root = path.resolve('web');
let frames = [];
for (const part of spec.split(',')) { if (part.includes('-')) { const [a, b] = part.split('-').map(Number); for (let i = a; i <= b; i++) frames.push(i); } else frames.push(Number(part)); }
frames = frames.filter((f, i) => i % Number(wn) === Number(wi));
fs.mkdirSync(out, { recursive: true });
if (process.env.RESUME) frames = frames.filter(f => !fs.existsSync(path.join(out, `f${String(f).padStart(4, '0')}.jpg`)));
const types = { '.js': 'text/javascript', '.html': 'text/html' };
const srv = http.createServer((q, r) => { const p = path.join(root, decodeURIComponent(q.url.split('?')[0])); fs.readFile(p, (e, d) => { if (e) { r.writeHead(404); r.end(); return; } r.writeHead(200, { 'Content-Type': types[path.extname(p)] || 'application/octet-stream' }); r.end(d); }); }).listen(0);
const port = srv.address().port;
const b = await chromium.launch({ args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist', '--enable-webgl'] });
const p = await b.newPage({ viewport: { width: 1080, height: 1920 } });
p.on('pageerror', e => { console.log('PAGEERROR', e.message); });
p.on('console', m => { if (m.type() === 'error' || m.type() === 'warning') console.log('console', m.type(), m.text().slice(0, 300)); });
await p.goto(`http://localhost:${port}/index.html`);
await p.waitForFunction('window.ready === true', null, { timeout: 60000 });
const t0 = Date.now(); let n = 0;
for (const f of frames) {
  const data = await p.evaluate(f => { window.renderFrame(f); return document.querySelector('canvas').toDataURL('image/jpeg', 0.95); }, f);
  fs.writeFileSync(path.join(out, `f${String(f).padStart(4, '0')}.jpg`), Buffer.from(data.split(',')[1], 'base64'));
  n++; if (n % 10 === 0 || n === frames.length) console.log(`w${wi} ${n}/${frames.length} frame ${f} ${((Date.now() - t0) / n / 1000).toFixed(2)}s/f`);
}
await b.close(); srv.close(); console.log(`w${wi} DONE`);
