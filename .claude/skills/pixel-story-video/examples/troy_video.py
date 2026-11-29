import math, random, os, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from cast import *

W, H, FPS, SCALE = 384, 216, 30, 5
DUR = 90.75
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
         "night": sky_grad((10, 12, 34), (40, 44, 90)), "dark": sky_grad((6, 4, 8), (16, 10, 12))}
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

# ---------- scenes ----------
TROY_X = 140          # gate world x
def S_siege(img, t, T):
    camx = -40 + t * 3; backdrop(img, "day", camx, T); d = ImageDraw.Draw(img); ground(d, "day", camx, beach_from=330)
    put_prop(img, lambda dd: wall_gate(dd, 90, 130, w=176), 180, 134, TROY_X - camx, 181, ax=90, ay=130)
    for gx, gy in [(-34, 85), (34, 85), (60, 103)]:
        put(img, trojan_guard, 'idle', 0, TROY_X + gx - camx, gy, flip=True)
    d = ImageDraw.Draw(img)
    # greek army wave: advance and get pushed back
    for i in range(9):
        cyc = (t * .35 + i * .13) % 1
        x = 360 - 120 * math.sin(cyc * math.pi) - i * 3 + (i % 3) * 14; y = 186 + (i % 3) * 7
        pose = "walk"
        fn = greek_captain if i == 4 else greek_soldier
        put(img, fn, pose, int(T * 6 + i) % 2, x - camx + camx, y, flip=True)
    d = ImageDraw.Draw(img)
    # arrows
    for k in range(6):
        u = (T * .9 + k * .17) % 1; ax = TROY_X + 30 + u * 220 - camx; ay = 110 + 70 * u * u - 10 * math.sin(u * math.pi)
        d.line([ax, ay, ax + 5, ay + 2], fill=(60, 40, 30))
    year = min(10, 1 + int(t / .33))
    tag(d, 330, 60, f"YEAR {year}", "bad" if year < 10 else "bad", t * 3)
    if T > 3.93: caption(d, "10 YEARS.", (T - 3.93) * 3, y=12)
    if T > 8.8:
        tag(d, 320, 150, "GREEKS", "lock", (T - 8.8) * 3); tag(d, TROY_X - camx, 150, "TROY", "done", (T - 9.4) * 3)

def S_dawn(img, t, T):
    camx = lerp(40, 230, ease((t - 1.6) / 3.2)); backdrop(img, "dawn", camx, T); d = ImageDraw.Draw(img)
    ground(d, "dawn", camx, beach_from=280, sea_from=560)
    put_prop(img, lambda dd: wall_gate(dd, 90, 130, w=176), 180, 134, TROY_X - camx, 181, ax=90, ay=130, tint=(.85, (255, 160, 120)))
    put(img, trojan_guard, "idle", 0, TROY_X + 40 - camx, 85, flip=False, s=1)
    d = ImageDraw.Draw(img)
    if T > 13.58: bubble(d, TROY_X + 40 - camx, 52, "...?", (T - 13.58) * 3)
    if T > 15.24: caption(d, "GONE.", (T - 15.24) * 3, y=40)
    tents(d, 340 - camx, 182, T)

def S_empty(img, t, T):
    camx = 280 + t * 6; backdrop(img, "day", camx, T); d = ImageDraw.Draw(img)
    ground(d, "day", camx, beach_from=200, sea_from=520)
    tents(d, 330 - camx, 182, T)
    for k in range(3):
        u = t / 4.0; sx = 560 + k * 46 + u * 60 - camx; sy = 160 - k * 6
        put_prop(img, lambda dd, kk=k: ship(dd, 55, 54, int(T * 10)), 110, 62, sx, sy + 6, ax=55, ay=54, tint=(.55, (170, 200, 230)))
    d = ImageDraw.Draw(img)
    if T > 17.16: tag(d, 400 - camx, 140, "CAMPS: EMPTY", "done", (T - 17.16) * 3)
    if T > 18.55: tag(d, 640 - camx, 90, "SHIPS: GONE", "done", (T - 18.55) * 3)

def S_horse(img, t, T):
    camx = lerp(330, 380, ease(t / 3)); backdrop(img, "day", camx, T); d = ImageDraw.Draw(img)
    ground(d, "day", camx, beach_from=200, sea_from=740)
    s = 2
    put_prop(img, lambda dd: horse(dd, 50, 96), 100, 100, 470 - camx, 196, s=s, ax=50, ay=96)
    d = ImageDraw.Draw(img)
    for i in range(10):  # sparkles
        a = T * 2 + i; sx = 470 - camx + 60 * math.cos(a * .7 + i) ; sy = 110 + 40 * math.sin(a * .9 + i * 2)
        if int(T * 8 + i) % 3 == 0: d.point((sx, sy), fill=(255, 250, 200))
    if T > 20.6: caption(d, "A GIANT WOODEN HORSE", (T - 20.6) * 3, y=18)
    if T > 24.28:
        for k, gx in enumerate([-120, -96, -76]):
            fn = [trojan_guard, citizen, citizen_woman][k]
            put(img, fn, "idle", 0, 470 + gx - camx, 196, s=2)
        d = ImageDraw.Draw(img)
        for k, gx in enumerate([-120, -96, -76]):
            if T > 24.4 + k * .2: bubble(d, 470 + gx - camx, 108 - k * 2, "?", (T - 24.4 - k * .2) * 4)

def S_offering(img, t, T):
    camx = 380; backdrop(img, "day", camx, T); d = ImageDraw.Draw(img)
    ground(d, "day", camx, beach_from=200, sea_from=740)
    rays = Image.new("RGBA", (W, H), (0, 0, 0, 0)); rd = ImageDraw.Draw(rays)
    for k in range(5):
        x0 = 30 + k * 26 + 3 * math.sin(T + k); rd.polygon([(x0 + 40, 0), (x0 + 52, 0), (x0 + 70, 190), (x0 + 40, 190)], fill=(255, 246, 190, 30))
    img.alpha_composite(rays)
    put_prop(img, lambda dd: horse(dd, 50, 96), 100, 100, 100, 190, s=2, ax=50, ay=96)
    crowd = [(trojan_guard, 220), (citizen, 250), (citizen_woman, 278), (trojan_guard, 306), (citizen, 336)]
    for k, (fn, x) in enumerate(crowd):
        pose = "celebrate" if T > 29.65 else "idle"
        put(img, fn, pose, int(T * 4 + k) % 2, x, 196, s=1, flip=True)
    d = ImageDraw.Draw(img)
    if T > 26.93: tag(d, 270, 120, "AN OFFERING TO THE GODS", "done", (T - 26.93) * 3)
    if T > 29.65: tag(d, 270, 140, "THE GREEKS GAVE UP!", "done", (T - 29.65) * 3)

def S_pull(img, t, T):
    # horse pulled left into gate
    hx = lerp(420, 168, ease((T - 33.71) / 5.0)) if T > 33.71 else 420
    camx = hx - 230; camx = max(camx, -40)
    backdrop(img, "day", camx, T); d = ImageDraw.Draw(img); ground(d, "day", camx, beach_from=300)
    gate_open = ease((T - 32.6) / 1.0)
    put_prop(img, lambda dd: wall_gate(dd, 90, 130, w=176, open_=gate_open), 180, 134, TROY_X - camx, 181, ax=90, ay=130)
    put_prop(img, lambda dd: horse(dd, 50, 96), 100, 100, hx - camx, 192, s=1, ax=50, ay=96)
    d = ImageDraw.Draw(img)
    pullers = [(trojan_guard, 0), (citizen, 1), (trojan_guard, 2), (citizen_woman, 3)]
    for k, (fn, i) in enumerate(pullers):
        px = hx - 70 - i * 16 + 30
        d.line([hx - 30 - camx, 166, px - camx + 3, 176], fill=(200, 170, 110))
        put(img, fn, "walk", int(T * 6 + k) % 2, px - camx, 194 + (k % 2) * 3, flip=True)
    d = ImageDraw.Draw(img)
    if T < 33.71: caption(d, "SO WHAT DO THEY DO?", (T - 32.41) * 3, y=40)
    else: caption(d, "THEY PULL IT INSIDE.", (T - 33.71) * 3, y=40)
    if T > 35.27: tag(d, TROY_X - camx, 20, "THE SAME GATES. 10 YEARS.", "bad", (T - 35.27) * 3)

LANTERN_COLS = [(255, 90, 90), (255, 210, 80), (120, 220, 255), (200, 120, 255)]
def city(img, T, quiet=0.0, camx=0):
    backdrop(img, "night", camx, T); d = ImageDraw.Draw(img)
    # houses
    for i, hx in enumerate(range(-20, 420, 62)):
        hh = 46 + (i * 17) % 24; c = (150, 128, 104) if i % 2 else (170, 146, 112)
        c = mixc(c, (40, 40, 80), .55)
        d.rectangle([hx, 180 - hh, hx + 50, 180], fill=(20, 18, 30)); d.rectangle([hx + 1, 181 - hh, hx + 49, 180], fill=c)
        d.rectangle([hx - 3, 178 - hh, hx + 53, 182 - hh], fill=mixc((150, 70, 50), (40, 40, 80), .5))
        for wx in (hx + 10, hx + 32):
            lit = (255, 200, 110) if (quiet < .5 or (i + wx) % 3 == 0) else (50, 46, 70)
            d.rectangle([wx, 190 - hh, wx + 7, 199 - hh], fill=lit)
    d.rectangle([0, 180, W, H], fill=(64, 58, 76)); d.rectangle([0, 180, W, 182], fill=(90, 84, 100))
    for xx in range(0, W, 14): d.line([xx, 182, xx - 6, H], fill=(56, 50, 68))
    # lantern strings
    if quiet < 1:
        for s in range(3):
            x0, x1 = 20 + s * 130, 140 + s * 130
            pts = [(x0 + (x1 - x0) * k / 10, 96 + 14 * math.sin(math.pi * k / 10)) for k in range(11)]
            d.line(pts, fill=(30, 26, 30))
            for k, (lx, ly) in enumerate(pts[1:-1]):
                c = LANTERN_COLS[(k + s) % 4]; c = mixc(c, (40, 40, 60), quiet)
                d.rectangle([lx - 1, ly + 1, lx + 2, ly + 5], fill=c)
    # torches
    for tx in (30, 180, 330):
        d.rectangle([tx, 150, tx + 2, 180], fill=(80, 56, 36))
        if quiet < .9:
            fl = int(2 * math.sin(T * 20 + tx))
            d.polygon([(tx - 3, 150), (tx + 1, 140 + fl), (tx + 5, 150)], fill=(255, 150, 40)); d.polygon([(tx - 1, 150), (tx + 1, 144 + fl), (tx + 3, 150)], fill=(255, 236, 120))
            glow = Image.new("RGBA", (W, H), (0, 0, 0, 0)); gd = ImageDraw.Draw(glow)
            gd.ellipse([tx - 28, 120, tx + 30, 178], fill=(255, 170, 60, int(36 * (1 - quiet))))
            img.alpha_composite(glow); d = ImageDraw.Draw(img)
        else:
            d.point((tx + 1, 146 - int(T * 8) % 6), fill=(120, 120, 130))
    return d

def S_party(img, t, T):
    d = city(img, T)
    put_prop(img, lambda dd: horse(dd, 50, 96), 100, 100, 200, 186, s=1, ax=50, ay=96, tint=(.75, (60, 50, 100)))
    people = [(citizen, 60, 0), (citizen_woman, 84, 1), (trojan_guard, 110, 0), (citizen, 270, 1), (citizen_woman, 296, 0), (trojan_guard, 322, 1), (citizen, 350, 0), (citizen_woman, 140, 1)]
    for k, (fn, x, fl) in enumerate(people):
        hug = T > 44.75 and k in (3, 4)
        x2 = x + (6 if (hug and k == 3) else -6 if (hug and k == 4) else 0)
        put(img, fn, "celebrate", int(T * 5 + k) % 2, x2, 196 + (k % 2) * 5, flip=bool(fl))
    d = ImageDraw.Draw(img)
    for k in range(10):  # music notes
        u = (T * .5 + k * .1) % 1; nx = 40 + k * 34 + 8 * math.sin(T * 2 + k); ny = 170 - u * 90
        c = LANTERN_COLS[k % 4]; d.rectangle([nx, ny, nx + 2, ny + 2], fill=c); d.line([nx + 2, ny, nx + 2, ny - 5], fill=c); d.line([nx + 2, ny - 5, nx + 4, ny - 4], fill=c)
    if T < 42.62: caption(d, "THE WHOLE CITY CELEBRATES", (T - 40.0) * 3, y=22)
    if T > 42.62: tag(d, 80, 30, "MUSIC", "night", (T - 42.62) * 3);
    if T > 43.5: tag(d, 300, 30, "WINE", "night", (T - 43.5) * 3)
    if T > 44.75: tag(d, 309, 132, "HUGS", "night", (T - 44.75) * 3)
    if T > 48.3: bubble(d, 110, 150, "WE SURVIVED!", (T - 48.3) * 3); bubble(d, 296, 150, "IT'S OVER!", (T - 48.6) * 3)

def S_inside(img, t, T):
    shake = (random.Random(int(T * 30)).uniform(-1, 1) if T > 60.6 else 0)
    img.alpha_composite(SKIES["dark"]); d = ImageDraw.Draw(img)
    for yy in range(0, H, 12):
        d.rectangle([0, yy, W, yy + 11], fill=(36, 24, 18)); d.line([0, yy + 11, W, yy + 11], fill=(16, 10, 8))
        for xx in range((yy * 7) % 40, W, 40): d.point((xx, yy + 4), fill=(60, 40, 28))
    # light slits with party glow
    glow = Image.new("RGBA", (W, H), (0, 0, 0, 0)); gd = ImageDraw.Draw(glow)
    for k, sx in enumerate((60, 190, 320)):
        flick = .7 + .3 * math.sin(T * 9 + k) if T < 63 else .3
        gd.polygon([(sx, 24), (sx + 4, 24), (sx + 30, 216), (sx - 22, 216)], fill=(255, 180, 90, int(40 * flick)))
        d.rectangle([sx, 22, sx + 4, 26], fill=(255, 210, 130))
    img.alpha_composite(glow)
    for k, x in enumerate((70, 140, 230, 300)):
        fn = greek_captain if k == 1 else greek_soldier
        put(img, fn, "crouch", 0, x + shake, 208, s=2, tint=(.55, (40, 26, 30)))
    d = ImageDraw.Draw(img)
    # glints of eyes
    if T < 57.9:
        for k in range(6):  # muffled sound waves from outside
            u = (T * .8 + k / 6) % 1; r = 6 + u * 30
            d.arc([190 - r, 24 - r * .4, 194 + r, 24 + r * .4], 0, 180, fill=(int(200 * (1 - u)), int(150 * (1 - u)), int(90 * (1 - u))))
    if T < 55.3: caption(d, "IN COMPLETE DARKNESS", (T - 51.5) * 3, y=30, col=(220, 220, 230))
    elif T < 57.9: caption(d, "HA HA HA!", (T - 55.3) * 3, y=30, col=(255, 190, 120));
    elif T < 59.31: caption(d, "DON'T MOVE.", (T - 57.92) * 3, y=30, col=(255, 90, 80))
    elif T < 60.61: caption(d, "DON'T COUGH.", (T - 59.31) * 3, y=30, col=(255, 90, 80))
    else:
        caption(d, "ONE SOUND...", (T - 60.61) * 3, y=30, col=(255, 60, 60))
        v = Image.new("RGBA", (W, H), (120, 0, 0, int(40 + 30 * math.sin(T * 12)))); img.alpha_composite(v)

def S_quiet(img, t, T):
    q = ease((T - 63.2) / 2.0); d = city(img, T, quiet=q)
    put_prop(img, lambda dd: horse(dd, 50, 96), 100, 100, 200, 186, s=1, ax=50, ay=96, tint=(.6, (30, 30, 70)))
    if q < .5:
        for k, (fn, x) in enumerate([(citizen, 70), (citizen_woman, 100), (trojan_guard, 300), (citizen, 330)]):
            put(img, fn, "idle", 0, x, 196)
    else:
        for k, (fn, x) in enumerate([(citizen, 60), (citizen_woman, 100), (trojan_guard, 290), (citizen, 330)]):
            put(img, fn, "idle", 0, x, 200, rot=90 if k % 2 else -90, tint=(.7, (30, 30, 70)))
        d = ImageDraw.Draw(img)
        for k, x in enumerate((60, 100, 290, 330)):
            u = (T * .6 + k * .3) % 1; d.text((x + 6 + u * 6, 180 - u * 18), "z", font=F8, fill=(200, 200, 255))
    d = ImageDraw.Draw(img)
    if T < 65.48: caption(d, "THE MUSIC STOPS", (T - 63.2) * 3, y=26, col=(200, 200, 230))
    else: caption(d, "SILENCE.", (T - 65.48) * 3, y=26, col=(200, 200, 230))

def S_open(img, t, T):
    d = city(img, T, quiet=1)
    op = ease((T - 68.28) / 1.0)
    put_prop(img, lambda dd: horse(dd, 50, 96, open_=op), 100, 100, 200, 210, s=2, ax=50, ay=96, tint=(.65, (30, 30, 70)))
    d = ImageDraw.Draw(img)
    if T > 67.23: caption(d, "AND THEN...", (T - 67.23) * 3, y=20, col=(220, 220, 240))
    if T > 68.6:
        for k in range(8):
            r = random.Random(k); px = 190 + r.uniform(-14, 14); py = 150 + ((T - 68.6) * 30 + r.uniform(0, 20)) % 60
            d.point((px, py), fill=(170, 150, 120))

def S_sneak(img, t, T):
    # inside the walls: gate on left, horse on right, soldiers sneak left
    camx = 0
    backdrop(img, "night", camx, T); d = ImageDraw.Draw(img)
    d.rectangle([0, 180, W, H], fill=(64, 58, 76)); d.rectangle([0, 180, W, 182], fill=(90, 84, 100))
    gop = ease((T - 73.55) / 1.0)
    put_prop(img, lambda dd: wall_gate(dd, 90, 130, w=176, open_=gop), 180, 134, 80, 181, ax=90, ay=130, tint=(.6, (30, 30, 70)))
    put_prop(img, lambda dd: horse(dd, 50, 96, open_=1), 100, 100, 330, 186, ax=50, ay=96, tint=(.6, (30, 30, 70)))
    for k, x in enumerate((200, 250)):
        put(img, citizen if k else trojan_guard, "idle", 0, x, 202, rot=90, tint=(.6, (30, 30, 70)))
    for k in range(5):
        st = 70.03 + k * .45
        if T < st: continue
        u = T - st
        if u < .7: x, y, pose = 326, 162 + u * 30, "idle"
        else:
            x = 326 - (u - .7) * 52; x = max(x, 104 + k * 12); y = 194 + (k % 2) * 4; pose = "walk" if x > 104 + k * 12 else "idle"
        fn = greek_captain if k == 0 else greek_soldier
        put(img, fn, pose, int(T * 6 + k) % 2, x, y, flip=True, tint=(.8, (30, 30, 70)))
    d = ImageDraw.Draw(img)
    if T > 71.59: tag(d, 230, 60, "SLEEPING CITY", "night", (T - 71.59) * 3)
    if T > 73.55: caption(d, "OPEN THE GATES.", (T - 73.55) * 3, y=22, col=(255, 90, 80))

def S_ships(img, t, T):
    camx = 0; backdrop(img, "night", camx, T); d = ImageDraw.Draw(img)
    d.rectangle([0, 150, W, H], fill=(16, 24, 60))
    for yy in range(150, H, 5):
        for xx in range(0, W, 12): d.line([xx + (yy * 3 + int(T * 8)) % 12, yy, xx + (yy * 3 + int(T * 8)) % 12 + 4, yy], fill=(50, 60, 110))
    # headland
    d.polygon([(W, 150), (W - 120, 150), (W - 90, 110), (W - 40, 96), (W, 100)], fill=(20, 26, 40))
    for k in range(4):
        st = 75.6 + k * .6; u = ease((T - st) / 4.0)
        sx = W + 40 - u * (170 + k * 30); sy = 170 + k * 10
        put_prop(img, lambda dd: ship(dd, 55, 54, int(T * 10)), 110, 62, sx, sy, s=1, ax=55, ay=54, tint=(.6, (20, 26, 60)))
    d = ImageDraw.Draw(img)
    if T < 78.3: caption(d, "REMEMBER THOSE SHIPS?", (T - 75.3) * 3, y=26, col=(220, 220, 240))
    else: caption(d, "THEY NEVER LEFT.", (T - 78.3) * 3, y=26, col=(255, 90, 80))

def S_invade(img, t, T):
    camx = 0; backdrop(img, "night", camx, T); d = ImageDraw.Draw(img); ground(d, "night", camx, beach_from=240)
    glow = Image.new("RGBA", (W, H), (0, 0, 0, 0)); gd = ImageDraw.Draw(glow)
    gd.ellipse([20, 60, 260, 240], fill=(255, 80, 40, int(50 * ease((T - 81) / 3))))
    img.alpha_composite(glow)
    put_prop(img, lambda dd: wall_gate(dd, 90, 130, w=176, open_=1), 180, 134, 140, 181, ax=90, ay=130, tint=(.6, (40, 30, 70)))
    for i in range(16):
        u = (T - 80.12) * .25 + i * .08
        x = 400 - (u % 1.2) * 240; y = 190 + (i % 3) * 6
        if x < 150: continue
        put(img, greek_captain if i == 0 else greek_soldier, "walk", int(T * 7 + i) % 2, x, y, flip=True, tint=(.75, (40, 30, 70)))
    d = ImageDraw.Draw(img)
    if T > 82.49: caption(d, "TOO LATE.", (T - 82.49) * 3, y=26, col=(255, 90, 80))

def S_end(img, t, T):
    camx = 0; backdrop(img, "dawn", camx, T); d = ImageDraw.Draw(img); ground(d, "dawn", camx, beach_from=300)
    put_prop(img, lambda dd: wall_gate(dd, 90, 130, w=176, open_=1), 180, 134, 192, 181, s=1, ax=90, ay=130, tint=(.85, (255, 140, 100)))
    for k in range(10):  # smoke columns from city
        u = (T * .25 + k * .1) % 1; sx = 140 + (k % 4) * 30 + u * 20; sy = 100 - u * 80; r = 4 + u * 10
        g = int(90 + u * 80); d.ellipse([sx - r, sy - r, sx + r, sy + r], fill=(g, g - 6, g + 4))
    if T > 84.94: caption(d, "10 YEARS, THE WALLS HELD.", (T - 84.94) * 3, y=22, col=(255, 214, 70))
    if T > 87.44: caption(d, "THEN TROY OPENED THE DOOR.", (T - 87.44) * 3, y=176, col=(255, 90, 80))

SCENES = [(0, S_siege), (11.27, S_dawn), (16.43, S_empty), (20.38, S_horse), (26.93, S_offering), (32.41, S_pull),
          (39.61, S_party), (50.64, S_inside), (63.0, S_quiet), (67.0, S_open), (70.03, S_sneak), (75.21, S_ships),
          (80.12, S_invade), (84.94, S_end)]

def frame(n):
    T = n / FPS
    idx = max(i for i, (s, _) in enumerate(SCENES) if T >= s)
    s0, fn = SCENES[idx]; s1 = SCENES[idx + 1][0] if idx + 1 < len(SCENES) else DUR
    random.seed(n)
    img = Image.new("RGBA", (W, H)); fn(img, T - s0, T)
    out = img.convert("RGB")
    a = 0
    if T - s0 < .2 and idx > 0: a = 1 - (T - s0) / .2
    if s1 - T < .15 and idx + 1 < len(SCENES): a = max(a, 1 - (s1 - T) / .15)
    if T < .4: a = max(a, 1 - T / .4)
    if DUR - T < 1: a = max(a, 1 - (DUR - T))
    if a > 0: out = Image.blend(out, Image.new("RGB", (W, H)), min(1, a))
    return out.resize((W * SCALE, H * SCALE), Image.NEAREST)

def work(rng):
    for n in rng: frame(n).save(f"frames/{n:05d}.png")

if __name__ == "__main__":
    os.makedirs("frames", exist_ok=True)
    if len(sys.argv) > 1 and sys.argv[1] == "stills":
        ts = [float(x) for x in sys.argv[2:]]
        ims = [frame(int(t * FPS)).resize((640, 360)) for t in ts]
        cols = 4; rows = (len(ims) + cols - 1) // cols
        sheet = Image.new("RGB", (640 * cols, 360 * rows))
        for i, im in enumerate(ims): sheet.paste(im, ((i % cols) * 640, (i // cols) * 360))
        sheet.save("stills.png"); raise SystemExit
    from multiprocessing import Pool
    N = int(DUR * FPS); P = os.cpu_count() or 4
    with Pool(P) as p: p.map(work, [range(i, N, P) for i in range(P)])
