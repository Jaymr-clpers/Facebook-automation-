"""Shared pixel-art video engine: 384x216 canvas, upscaled x5 to 1920x1080 (nearest).
Helpers: put (characters), put_prop (props), tag (pop-in labels), caption (big title text),
bubble (speech), backdrop/ground (skies, clouds, hills, beach, sea), ease/lerp/mixc.
Add run_video() at the bottom for frame rendering."""
import math, random, os, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont

W, H, FPS, SCALE = 216, 384, 30, 5
FB = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
F8 = ImageFont.truetype(FB, 8); F16 = ImageFont.truetype(FB, 16); F20 = ImageFont.truetype(FB, 20)
GRASS, GRASS_D, GRASS_L = (88, 176, 64), (58, 130, 52), (150, 220, 90)

def ease(x): x = max(0., min(1., x)); return x * x * (3 - 2 * x)
def lerp(a, b, k): return a + (b - a) * k
def mixc(a, b, k): return tuple(int(a[i] + (b[i] - a[i]) * k) for i in range(3))
def clampc(c): return tuple(max(0, min(255, int(v))) for v in c)

# ---------- character placement ----------
def put(img, fn, pose, fr, x, y, s=1, flip=False, rot=0, tint=None):
    c = Image.new("RGBA", (40, 56), (0, 0, 0, 0)); fn(ImageDraw.Draw(c), 20, 52, pose, fr)
    if flip: c = c.transpose(Image.FLIP_LEFT_RIGHT)
    if rot: c = c.rotate(rot, expand=True)
    if tint is not None:
        a = np.asarray(c).astype(float); a[..., :3] = a[..., :3] * tint[0] + np.array(tint[1]) * (1 - tint[0]); c = Image.fromarray(a.astype(np.uint8))
    if s != 1: c = c.resize((c.width * s, c.height * s), Image.NEAREST)
    if rot: img.alpha_composite(c, (int(x - c.width / 2), int(y - c.height + 6 * s))); return
    img.alpha_composite(c, (int(x - 20 * s), int(y - 52 * s)))

def put_prop(img, drawfn, w, h, x, y, s=1, ax=None, ay=None, tint=None):
    c = Image.new("RGBA", (w, h), (0, 0, 0, 0)); drawfn(ImageDraw.Draw(c))
    if tint is not None:
        a = np.asarray(c).astype(float); a[..., :3] = a[..., :3] * tint[0] + np.array(tint[1]) * (1 - tint[0]); c = Image.fromarray(a.astype(np.uint8))
    if s != 1: c = c.resize((w * s, h * s), Image.NEAREST)
    img.alpha_composite(c, (int(x - (ax if ax is not None else w / 2) * s), int(y - (ay if ay is not None else h) * s)))

# ---------- UI ----------
def tag(d, x, y, text, kind, pop, font=F8):
    if pop <= 0.05: return
    p = ease(pop); oy = (1 - p) * 8
    tw = int(d.textlength(text, font=font)) + (17 if kind != "plain" else 10)
    th = 11 if font == F8 else 20
    bg, fg, ic = {"lock": ((240, 236, 214), (44, 40, 36), (170, 140, 50)), "done": ((236, 250, 222), (30, 74, 30), (60, 170, 60)),
                  "bad": ((196, 36, 40), (255, 255, 255), (255, 206, 40)), "plain": ((240, 236, 214), (44, 40, 36), None),
                  "night": ((40, 36, 60), (255, 230, 150), (255, 206, 40))}[kind]
    x0, y0 = int(x - tw / 2), int(y - th / 2 + oy)
    d.rectangle([x0 - 1, y0 - 1, x0 + tw + 1, y0 + th + 1], fill=(24, 20, 28))
    d.rectangle([x0, y0, x0 + tw, y0 + th], fill=bg)
    d.line([x0, y0 + th, x0 + tw, y0 + th], fill=clampc(tuple(c * .75 for c in bg)))
    if kind not in ("bad", "night"):
        d.rectangle([x0, y0 - 3, x0 + tw, y0], fill=GRASS); d.line([x0, y0 - 3, x0 + tw, y0 - 3], fill=GRASS_L)
        for gx in range(x0 + 2, x0 + tw, 4): d.point((gx, y0 - 4), fill=GRASS_L)
    tx = x0 + 5
    if kind == "done":
        d.rectangle([x0 + 3, y0 + 2, x0 + 10, y0 + 9], fill=ic); d.line([x0 + 4, y0 + 6, x0 + 6, y0 + 8, x0 + 9, y0 + 3], fill=(255, 255, 255)); tx = x0 + 13
    elif kind in ("bad", "night"):
        d.polygon([(x0 + 6, y0 + 1), (x0 + 2, y0 + 9), (x0 + 10, y0 + 9)], fill=ic); d.line([x0 + 6, y0 + 4, x0 + 6, y0 + 6], fill=(40, 20, 20)); tx = x0 + 13
    elif kind == "lock":
        d.rectangle([x0 + 3, y0 + 5, x0 + 9, y0 + 9], fill=ic); d.arc([x0 + 4, y0 + 1, x0 + 8, y0 + 7], 180, 360, fill=ic); tx = x0 + 13
    d.text((tx, y0 + 1), text, font=font, fill=fg)

def caption(d, text, pop, y=176, col=(255, 214, 70), font=F16):
    if pop <= 0.02: return
    p = ease(pop); tw = d.textlength(text, font=font); x0 = int((W - tw) / 2); y0 = int(y + (1 - p) * 10)
    for ox in range(-2, 3):
        for oy in range(-2, 4): d.text((x0 + ox, y0 + oy), text, font=font, fill=(26, 20, 30))
    d.text((x0, y0), text, font=font, fill=col)
    d.text((x0, y0 - 1), text, font=font, fill=clampc(tuple(c * 1.15 + 20 for c in col)))
    d.text((x0, y0 + 1), text, font=font, fill=col)

def bubble(d, x, y, text, pop):
    if pop <= .05: return
    p = ease(pop); tw = int(d.textlength(text, font=F8)) + 8; y = int(y + (1 - p) * 4)
    d.rectangle([x - tw / 2 - 1, y - 13, x + tw / 2 + 1, y + 1], fill=(24, 20, 28)); d.rectangle([x - tw / 2, y - 12, x + tw / 2, y], fill=(255, 255, 255))
    d.polygon([(x - 3, y), (x + 3, y), (x, y + 4)], fill=(255, 255, 255)); d.text((x - tw / 2 + 4, y - 11), text, font=F8, fill=(30, 30, 40))

# ---------- environments ----------
BAY = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) / 16.
def sky_grad(top, bot, bands=9):
    y = np.arange(H)[:, None] / H; x = np.arange(W)[None, :]
    k = np.floor((y + BAY[np.arange(H)[:, None] % 4, x % 4] * .12) * bands) / bands
    arr = np.array(top)[None, None] * (1 - k[..., None]) + np.array(bot)[None, None] * k[..., None]
    return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8)).convert("RGBA")
SKIES = {"day": sky_grad((58, 118, 214), (176, 220, 246)), "dawn": sky_grad((90, 110, 190), (255, 190, 140)),
         "night": sky_grad((10, 12, 34), (40, 44, 90)), "dark": sky_grad((6, 4, 8), (16, 10, 12)), "dusk": sky_grad((50, 40, 96), (250, 150, 96)), "red": sky_grad((90, 20, 30), (250, 120, 70))}
R0 = random.Random(5)
STARS = [(R0.uniform(0, W), R0.uniform(0, 120), R0.random()) for _ in range(70)]

def cloud_sprite(r, seed, night=False):
    rng = random.Random(seed); w, h = int(r * 4.2), int(r * 2.4)
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    blobs = [(w * .5, h * .55, r)] + [(w * .5 + rng.uniform(-1.4, 1.4) * r, h * .62 + rng.uniform(-.3, .2) * r, r * rng.uniform(.5, .8)) for _ in range(5)]
    base, sh, hi = ((60, 64, 100), (40, 42, 74), (90, 94, 130)) if night else ((236, 242, 252), (176, 196, 228), (255, 255, 255))
    for x, y, rr in blobs: d.ellipse([x - rr, y - rr + 3, x + rr, y + rr + 3], fill=sh + (255,))
    for x, y, rr in blobs: d.ellipse([x - rr, y - rr, x + rr, y + rr], fill=base + (255,))
    for x, y, rr in blobs: d.ellipse([x - rr * .7, y - rr * .9, x + rr * .4, y - rr * .2], fill=hi + (255,))
    d.rectangle([0, h * .78, w, h], fill=(0, 0, 0, 0)); return im
CL_DAY = [(R0.uniform(0, 700), R0.uniform(5, 80), cloud_sprite(R0.uniform(8, 16), i)) for i in range(8)]
CL_NIGHT = [(R0.uniform(0, 700), R0.uniform(10, 70), cloud_sprite(R0.uniform(8, 14), i, True)) for i in range(5)]

def backdrop(img, mood, camx, t):
    img.alpha_composite(SKIES[mood])
    d = ImageDraw.Draw(img)
    if mood in ("night",):
        for x, y, b in STARS:
            if (math.sin(t * 3 + x) + 1) / 2 > .3 * b: d.point((x, y), fill=(255, 255, 220))
        d.ellipse([300, 20, 320, 40], fill=(250, 244, 210)); d.ellipse([306, 18, 324, 36], fill=(26, 28, 60))
    if mood == "dawn":
        d.ellipse([290, 120, 340, 170], fill=(255, 220, 150))
    if mood in ("day", "dawn"):
        for x, y, c in CL_DAY: img.alpha_composite(c, (int((x - camx * .2 + t * 3) % 760 - 180), int(y)))
    elif mood == "night":
        for x, y, c in CL_NIGHT: img.alpha_composite(c, (int((x - camx * .2 + t * 2) % 760 - 180), int(y)))
    # distant hills
    col = {"day": (130, 170, 140), "dawn": (150, 120, 140), "night": (30, 36, 64)}.get(mood)
    if col:
        pts = [(0, H)] + [(x, 150 - 14 * abs(math.sin((x + camx * .3) * .012)) - 6 * math.sin((x + camx * .3) * .05)) for x in range(0, W + 6, 6)] + [(W, H)]
        d.polygon(pts, fill=col)

def tents(d, x, y, t, empty=True):
    for i, tx in enumerate([x, x + 46, x + 96, x + 140]):
        c = [(236, 226, 196), (220, 200, 160)][i % 2]
        d.polygon([(tx - 17, y), (tx, y - 22), (tx + 17, y)], fill=(26, 22, 30)); d.polygon([(tx - 15, y - 1), (tx, y - 20), (tx + 15, y - 1)], fill=c)
        d.polygon([(tx, y - 20), (tx + 15, y - 1), (tx + 4, y - 1)], fill=mixc(c, (120, 100, 80), .4))
        flap = int(3 * math.sin(t * 6 + i))
        d.polygon([(tx - 3, y - 1), (tx, y - 10), (tx + 3 + flap, y - 1)], fill=(50, 40, 40))
        d.line([tx, y - 20, tx, y - 26], fill=(100, 70, 44)); d.polygon([(tx, y - 26), (tx + 6 + flap, y - 24), (tx, y - 22)], fill=(40, 70, 150))
    for fx in (x + 22, x + 120):  # cold campfires
        d.rectangle([fx - 4, y - 2, fx + 4, y], fill=(60, 50, 50)); d.point((fx, y - 4 - int(t * 6) % 5), fill=(150, 150, 150))

def ground(d, mood, camx, beach_from=None, sea_from=None, gy=180):
    gcol = {"day": ((88, 176, 64), (58, 130, 52)), "dawn": ((120, 150, 70), (80, 110, 56)), "night": ((34, 60, 50), (24, 42, 40))}[mood]
    sand = {"day": (232, 206, 140), "dawn": (236, 190, 140), "night": (70, 70, 96)}[mood]
    sea = {"day": ((50, 120, 200), (90, 160, 230)), "dawn": ((80, 90, 170), (230, 160, 140)), "night": ((16, 24, 60), (50, 60, 110))}[mood]
    d.rectangle([0, gy, W, H], fill=gcol[1]); d.rectangle([0, gy, W, gy + 3], fill=gcol[0])
    if beach_from is not None:
        bx = max(beach_from - camx, 0)
        if bx < W: d.rectangle([bx, gy, W, H], fill=sand)
        for i in range(0, W, 7): d.point(((i * 13) % W + 0, gy + 8 + (i * 7) % 26), fill=clampc(tuple(c * .9 for c in sand)))
    if sea_from is not None:
        sx = max(sea_from - camx, 0)
        if sx < W: d.rectangle([sx, gy - 4, W, H], fill=sea[0])
        for yy in range(gy - 4, H, 5):
            for xx in range(int(max(sx, 0)), W, 12):
                d.line([xx + (yy * 3) % 12, yy, xx + (yy * 3) % 12 + 4, yy], fill=sea[1])
    return gcol, sand



# ---------- generic renderer ----------
def run_video(SCENES, DUR, argv=None, out_dir="frames"):
    """SCENES = [(start_seconds, scene_fn), ...]; scene_fn(img, local_t, global_T) draws onto an RGBA 384x216 image.
    `python video.py stills 4 12.5 30` -> stills.png contact sheet; `python video.py` -> frames/00000.png ..."""
    argv = argv if argv is not None else sys.argv
    def frame(n):
        T = n / FPS
        idx = max(i for i, (s, _) in enumerate(SCENES) if T >= s)
        s0, fn = SCENES[idx]; s1 = SCENES[idx + 1][0] if idx + 1 < len(SCENES) else DUR
        random.seed(n)
        img = Image.new("RGBA", (W, H), (0, 0, 0, 255)); fn(img, T - s0, T)
        out = img.convert("RGB"); a = 0
        if T - s0 < .15 and idx > 0: a = 1 - (T - s0) / .15
        if s1 - T < .12 and idx + 1 < len(SCENES): a = max(a, 1 - (s1 - T) / .12)
        if T < .4: a = max(a, 1 - T / .4)
        if DUR - T < 1.2: a = max(a, 1 - (DUR - T) / 1.2)
        if a > 0: out = Image.blend(out, Image.new("RGB", (W, H)), min(1, a))
        return out.resize((W * SCALE, H * SCALE), Image.NEAREST)
    os.makedirs(out_dir, exist_ok=True)
    if len(argv) > 1 and argv[1] == "stills":
        ts = [float(x) for x in argv[2:] if not x.endswith(".png")]
        tw, th = W * 5 // 4, H * 5 // 4
        ims = [frame(int(t * FPS)).resize((tw, th)) for t in ts]
        cols = 6; rows = (len(ims) + cols - 1) // cols
        sheet = Image.new("RGB", (tw * cols, th * rows))
        for i, im in enumerate(ims): sheet.paste(im, ((i % cols) * tw, (i // cols) * th))
        out = argv[-1] if argv[-1].endswith(".png") else "stills.png"; sheet.save(out); print("wrote", out); return
    N = int(DUR * FPS)
    global _FRAME; _FRAME = frame
    import multiprocessing as mp
    try: ctx = mp.get_context("fork")          # Linux/macOS: parallel
    except ValueError: ctx = None              # Windows: render serially
    if ctx:
        P = os.cpu_count() or 4
        with ctx.Pool(P) as p: p.map(_work, [(range(i, N, P), out_dir) for i in range(P)])
    else: _work((range(N), out_dir))
    print(f"rendered {N} frames to {out_dir}/")

_FRAME = None
def _work(args):
    rng, out_dir = args
    for n in rng: _FRAME(n).save(f"{out_dir}/{n:05d}.png")
