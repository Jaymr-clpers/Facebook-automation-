"""Gregorio del Pilar — 9:16 pixel story video (216x384 canvas -> 1080x1920)."""
import math, random, sys, os
import numpy as np
from PIL import Image, ImageDraw
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from engine import W, H, FPS, ease, lerp, mixc, clampc, put, put_prop, tag, caption, bubble, SKIES, STARS, CL_DAY, CL_NIGHT, F8, F16, F20
from cast import *

DUR = 158.27
YEL, RED_C, GRN_C, WHT = (255, 214, 70), (255, 90, 80), (140, 230, 120), (250, 246, 236)
def after(T, t0, k=3): return (T - t0) * k if T > t0 else 0
def cap(d, text, t0, T, y=34, col=YEL, font=F16):
    for i, line in enumerate(text.split("\n")):
        caption(d, line, after(T, t0 + i * .12), y=y + i * (22 if font == F16 else 26), col=col, font=font)
def wf(T, k=6): return int(T * k) % 2
NIGHT_T = (.45, (20, 24, 70)); DUSK_T = (.7, (120, 60, 70)); SIL = (.12, (24, 16, 30)); DAWN_T = (.8, (160, 110, 120))

# ---------- environments ----------
def sky(img, mood, t, clouds=True):
    img.alpha_composite(SKIES[mood]); d = ImageDraw.Draw(img)
    if mood == "night":
        for x, y, b in STARS:
            if (math.sin(t * 3 + x) + 1) / 2 > .3 * b: d.point((x * W / 384, y), fill=(255, 255, 220))
        d.ellipse([160, 24, 178, 42], fill=(250, 244, 210)); d.ellipse([166, 22, 182, 38], fill=(14, 16, 40))
    if mood in ("dawn", "dusk", "red"):
        d.ellipse([130, 150, 190, 210], fill=(255, 214, 150))
    if clouds and mood in ("day", "dawn", "dusk"):
        for x, y, c in CL_DAY: img.alpha_composite(c, (int((x + t * 4) % 560 - 180), int(y * .8 + 6)))
    elif clouds and mood == "night":
        for x, y, c in CL_NIGHT: img.alpha_composite(c, (int((x + t * 3) % 560 - 180), int(y)))
    return ImageDraw.Draw(img)

def peaks(d, base, col, seed, amp=50, camx=0):
    rng = random.Random(seed); pts = [(0, H)]; x = -20
    while x < W + 30:
        pts.append((x - camx % 40, base - rng.uniform(.3, 1) * amp)); x += rng.uniform(14, 30); pts.append((x - camx % 40, base - rng.uniform(0, .25) * amp)); x += rng.uniform(8, 16)
    pts.append((W, H)); d.polygon(pts, fill=col)
    for (x0, y0) in pts[1:-1:2]: d.polygon([(x0, y0), (x0 - 5, y0 + 7), (x0 + 5, y0 + 7)], fill=mixc(col, (250, 250, 255), .55))

def cloud_sea(img, y, t, mood="day"):
    d = ImageDraw.Draw(img); base = {"day": (236, 242, 252), "dawn": (250, 214, 200), "dusk": (240, 180, 170), "night": (60, 64, 100)}[mood]
    sh = mixc(base, (120, 130, 170), .35)
    d.rectangle([0, y + 8, W, H], fill=base)
    for i in range(14):
        cx = (i * 37 + t * 5) % (W + 60) - 30; r = 10 + (i * 7) % 9
        d.ellipse([cx - r * 1.6, y - r + 8, cx + r * 1.6, y + r + 8], fill=sh); d.ellipse([cx - r * 1.5, y - r + 6, cx + r * 1.5, y + r + 4], fill=base)

ROCK = [(0, 120), (90, 120), (216, 205), (216, H), (0, H)]
TRAIL = [(206, 384), (30, 344), (190, 296), (40, 252), (168, 202), (80, 140), (64, 122)]
def path_pt(pts, u):
    L = [math.dist(pts[i], pts[i + 1]) for i in range(len(pts) - 1)]; s = max(0, min(1, u)) * sum(L)
    for i, l in enumerate(L):
        if s <= l or i == len(L) - 1:
            k = s / l if l else 0; k = min(k, 1)
            return lerp(pts[i][0], pts[i + 1][0], k), lerp(pts[i][1], pts[i + 1][1], k), pts[i + 1][0] < pts[i][0]
        s -= l

def tirad(img, T, mood="day", sea=True, walls=0., trail=True):
    d = sky(img, mood, T)
    tm = {"day": 1, "dawn": .85, "dusk": .8, "night": .45, "red": .8}[mood]
    peaks(d, 175, clampc(mixc((110, 130, 170), (40, 44, 80), 1 - tm)), 3, 70)
    peaks(d, 200, clampc(mixc((80, 110, 110), (30, 34, 60), 1 - tm)), 9, 50)
    if sea: cloud_sea(img, 175, T, mood if mood != "red" else "dusk"); d = ImageDraw.Draw(img)
    rock, rock_d, grass = [clampc(tuple(c * tm + (1 - tm) * 30 for c in col)) for col in ((132, 112, 92), (104, 86, 72), (92, 150, 66))]
    d.polygon(ROCK, fill=rock)
    for k in range(8): d.line([(0, 150 + k * 30), (W, 230 + k * 30)], fill=rock_d)
    d.line([(0, 120), (90, 120), (216, 205)], fill=grass, width=3)
    if trail:
        tc = clampc(tuple(c * tm for c in (190, 166, 120)))
        d.line(TRAIL, fill=K, width=7); d.line(TRAIL, fill=tc, width=5)
    if walls > 0:
        for i, (wx, wy) in enumerate([(70, 126), (150, 214), (70, 262)]):
            if walls * 3 > i: put_prop(img, lambda dd: stone_wall(dd, 40, 10), 40, 10, wx, wy, ax=20, ay=10, tint=None if tm == 1 else (tm, (40, 30, 60)))
    if sea: front_clouds(img, T, mood)
    return ImageDraw.Draw(img)

def front_clouds(img, T, mood):
    base = {"day": (240, 244, 252), "dawn": (250, 220, 206), "dusk": (240, 186, 176), "night": (64, 68, 104), "red": (240, 186, 176)}[mood]
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(ov)
    for i in range(9):
        cx = (i * 41 + T * 7) % (W + 80) - 40; r = 12 + (i * 5) % 10; cy = 352 + (i % 3) * 6
        d.ellipse([cx - r * 1.8, cy - r, cx + r * 1.8, cy + r], fill=base + (235,))
    d.rectangle([0, 360, W, H], fill=base + (235,))
    img.alpha_composite(ov)

def climbers(img, T, n, u0, u1, speed=.02, fn=us_soldier, tint=None, s=1, halt=None):
    for i in range(n):
        u = u0 + ((i / n) * (u1 - u0) + T * speed) % (u1 - u0)
        if halt is not None: u = min(u, halt - i * .01)
        x, y, left = path_pt(TRAIL, u)
        put(img, fn, "walk", wf(T + i * .3), x + (i % 3 - 1) * 3, y + 3, s=s, flip=left, tint=tint)

def flash(img, x, y, T, seed):
    if (int(T * 10) + seed) % 7 == 0:
        d = ImageDraw.Draw(img); d.ellipse([x - 3, y - 3, x + 3, y + 3], fill=(255, 240, 120)); d.point((x, y), fill=WHT)
        d.ellipse([x + 3, y - 5, x + 9, y + 1], fill=(220, 220, 220))

def ground(d, y, col=(88, 160, 64), dirt=(120, 96, 64)):
    d.rectangle([0, y, W, H], fill=dirt); d.rectangle([0, y, W, y + 4], fill=col); d.line([0, y, W, y], fill=mixc(col, (255, 255, 255), .3))
    for i in range(40): d.point(((i * 53) % W, y + 8 + (i * 29) % (H - y - 10)), fill=mixc(dirt, (0, 0, 0), .2))

def parchment(img):
    d = ImageDraw.Draw(img); d.rectangle([0, 0, W, H], fill=(60, 40, 30))
    d.rectangle([10, 10, W - 10, H - 10], fill=(30, 20, 16)); d.rectangle([12, 12, W - 12, H - 12], fill=(228, 206, 160))
    r = random.Random(4)
    for i in range(300): d.point((r.uniform(12, W - 12), r.uniform(12, H - 12)), fill=(206, 182, 136))
    return d

def ll(lon, lat): return ((lon - 119.6) * 44 + 4, (18.9 - lat) * 46 + 50)
LUZON = [ll(*p) for p in [(120.6, 18.5), (121.2, 18.6), (122.2, 18.5), (122.2, 17.4), (122.5, 16.6), (121.6, 15.8), (121.6, 14.9), (121.9, 14.2),
                           (122.7, 14.2), (123.3, 13.8), (123.9, 13.5), (124.2, 13.0), (123.8, 12.6), (123.2, 13.1), (122.6, 13.5), (122.0, 13.8),
                           (121.3, 13.6), (120.7, 13.9), (120.6, 14.4), (120.95, 14.55), (121.0, 14.75), (120.6, 14.85), (120.4, 14.5), (120.1, 14.8),
                           (119.8, 16.0), (120.3, 16.3), (120.4, 17.5), (120.6, 18.5)]]
PLACES = {"manila": ll(121.0, 14.6), "bulacan": ll(120.88, 14.85), "tirad": ll(120.75, 17.0), "palanan": ll(122.35, 17.06)}
def luzon_map(img, T):
    d = parchment(img)
    for yy in range(12, H - 12, 6): d.line([12, yy, W - 12, yy], fill=(214, 194, 150)) if (yy // 6) % 3 == 0 else None
    d.polygon([(x + 2, y + 2) for x, y in LUZON], fill=(170, 146, 100)); d.polygon(LUZON, fill=(150, 176, 100))
    d.line(LUZON, fill=(80, 100, 60), width=1)
    for mx, my in [(ll(121.0, 17.6)), (ll(121.1, 16.8)), (ll(121.3, 17.2)), (ll(121.0, 16.3)), (ll(121.9, 16.6))]:
        d.polygon([(mx - 5, my + 3), (mx, my - 5), (mx + 5, my + 3)], fill=(120, 110, 80))
    d.text((150, 26), "N", font=F8, fill=(90, 70, 50)); d.line([153, 36, 153, 46], fill=(90, 70, 50))
    return d

def dot(d, p, col=(200, 30, 40), r=3):
    x, y = p; d.ellipse([x - r - 1, y - r - 1, x + r + 1, y + r + 1], fill=K); d.ellipse([x - r, y - r, x + r, y + r], fill=col)

def dotted(d, pts, k, col=(200, 30, 40)):
    L = [math.dist(pts[i], pts[i + 1]) for i in range(len(pts) - 1)]; tot = sum(L)
    n = int(tot / 4)
    for i in range(int(n * max(0, min(1, k)))):
        x, y, _ = path_pt(pts, i / n)
        if i % 2 == 0: d.rectangle([x - 1, y - 1, x + 1, y + 1], fill=col)

def village(img, T, mood="day"):
    d = sky(img, mood, T)
    peaks(d, 250, (110, 150, 120) if mood == "day" else (40, 44, 80), 2, 40)
    ground(d, 270)
    for hx, s in ((40, 1), (176, 1)): put_prop(img, lambda dd: nipa_hut(dd, 24, 38), 48, 40, hx, 272, s=s, ax=24, ay=38, tint=None if mood == "day" else NIGHT_T)
    for px in (8, 98, 208):  # palms
        d.line([px, 272, px + 3, 200], fill=(110, 80, 50), width=3)
        for a in range(5): d.line([px + 3, 200, px + 3 + math.cos(a * 1.25) * 16, 200 + math.sin(a * 1.25) * 8 + 4], fill=(60, 130, 60), width=2)
    return ImageDraw.Draw(img)

def lie(img, fn, x, y, s=1, tint=None):
    put(img, fn, "idle", 0, x, y + 12 * s, s=s, rot=90, tint=tint)

def red_flash(img, k):
    if k > 0: img.alpha_composite(Image.new("RGBA", (W, H), (200, 0, 0, int(140 * k))))

def darken(img, k, col=(0, 0, 0)):
    if k > 0: img.alpha_composite(Image.new("RGBA", (W, H), col + (int(255 * k),)))

def ship(img, x, y, t, pax=(), s=2):
    bob = math.sin(t * 2) * 1.5
    d = ImageDraw.Draw(img)
    for k in range(4): d.ellipse([x - 2 * s - k * 6 * s, y - 40 * s - k * 6 * s, x + 4 * s - k * 6 * s, y - 34 * s - k * 6 * s], fill=(200, 200, 210))
    for i, fn in enumerate(pax): put(img, fn, "idle", 0, x - 26 * s + i * 11 * s, y - 20 * s + bob, s=s)
    put_prop(img, lambda dd: steamship(dd, 46, 34), 92, 36, x, y + bob, s=s, ax=46, ay=34)

def sea(d, y, t, col=(50, 110, 190)):
    d.rectangle([0, y, W, H], fill=col)
    for yy in range(y + 3, H, 6):
        for xx in range(0, W, 16): d.line([(xx + yy * 3 + t * 8) % W, yy, (xx + yy * 3 + t * 8) % W + 5, yy], fill=lt(col, 50))

# ================= SCENES =================
def s_intro(img, t, T):
    d = tirad(img, T, "day")
    put(img, goyo, "idle", 0, 40, 122, s=2)
    for i, x in enumerate((76, 92)): put(img, filipino_soldier, "idle", 0, x, 122)
    d = ImageDraw.Draw(img)
    tag(d, 40, 50, "AGE 24", "plain", after(T, .32))
    cap(d, "ABOVE THE\nCLOUDS", 3.81, T, y=170)

def s_below(img, t, T):
    d = tirad(img, T, "day")
    climbers(img, T, 16, 0, .6, .012)
    put(img, goyo, "idle", 0, 40, 122, s=2)
    d = ImageDraw.Draw(img)
    n = int(min(1, max(0, (T - 5.74) / 1.2)) * 300)
    if T > 5.74: tag(d, 150, 160, f"{n}+ U.S. SOLDIERS", "bad", after(T, 5.74))
    cap(d, "CLIMBING", 7.67, T, y=30, col=RED_C)

def s_beside(img, t, T):
    d = tirad(img, T, "day", walls=1, sea=False)
    climbers(img, T, 10, 0, .35, .012)
    for i in range(7): put(img, filipino_soldier, "idle", 0, 62 + i * 9, 122 - (i % 2) * 2)
    put(img, goyo, "idle", 0, 34, 122, s=2)
    d = ImageDraw.Draw(img)
    tag(d, 100, 66, "~60 MEN", "done", after(T, 9.62))
    cap(d, "BESIDE YOU", 8.47, T, y=26)

def s_orders(img, t, T):
    d = parchment(img)
    d.text((40, 50), "ORDERS", font=F20, fill=(90, 40, 30)); d.line([40, 76, 176, 76], fill=(90, 40, 30))
    lines = ["HOLD THEM", "BACK"]
    for i, ln in enumerate(lines):
        if T > 12.37 + i * .4: d.text((40, 96 + i * 24), ln, font=F16, fill=(40, 30, 30))
    put(img, aguinaldo, "walk", wf(T), 108 + t * 10, 280, s=2)
    d = ImageDraw.Draw(img)
    tag(d, 108, 316, "YOUR PRESIDENT", "plain", after(T, 13.56))
    cap(d, "ESCAPE", 14.31, T, y=190, col=GRN_C)
    if T > 13.0: d.ellipse([150, 140, 190, 180], outline=(170, 30, 30), width=2); d.text((158, 152), "SEAL", font=F8, fill=(170, 30, 30))

def s_ends(img, t, T):
    d = tirad(img, T, "dusk")
    put(img, goyo, "idle", 0, 108, 300, s=3, tint=SIL)
    cap(d, "YOU ALREADY KNOW", 15.83, T, y=40, col=WHT); cap(d, "HOW THIS ENDS.", 16.33, T, y=64, col=RED_C)

def s_born(img, t, T):
    d = village(img, T)
    put(img, katipunero, "idle", 0, 80, 300, s=2); put(img, filipino_soldier, "idle", 0, 140, 300, s=2, flip=True)
    put(img, dalaga, "idle", 0, 110, 302, s=2)
    d = ImageDraw.Draw(img)
    d.ellipse([112, 268, 126, 278], fill=K); d.ellipse([113, 269, 125, 277], fill=(250, 246, 236)); d.rectangle([119, 270, 123, 273], fill=SKIN_F)
    tag(d, 60, 60, "1875", "lock", after(T, 18.24)); tag(d, 130, 90, "BULAKAN, BULACAN", "plain", after(T, 19.55))
    cap(d, "A FAMILY OF\nFIGHTERS", 20.0, T, y=130)

def s_uncle(img, t, T):
    d = sky(img, "day", T, clouds=False)
    d.rectangle([0, 0, W, H], fill=(90, 60, 50))
    for yy in range(0, 270, 12): d.line([0, yy, W, yy], fill=(80, 52, 44))
    d.rectangle([20, 120, 90, 200], fill=K); d.rectangle([22, 122, 88, 198], fill=(236, 226, 196))
    d.text((28, 128), "LA", font=F8, fill=(40, 30, 30)); d.text((28, 138), "SOLIDARIDAD", font=F8, fill=(40, 30, 30))
    for k in range(6): d.line([28, 154 + k * 7, 82, 154 + k * 7], fill=(140, 130, 120))
    ground(d, 270, col=(140, 90, 60), dirt=(100, 64, 44))
    put(img, marcelo, "action", 0, 120, 300, s=3)
    d = ImageDraw.Draw(img)
    for i in range(4):
        k = (t * .6 + i * .25) % 1; x = 160 + i * 12 + k * 30; y = 220 - k * 160
        d.rectangle([x - 4, y - 3, x + 4, y + 3], fill=K); d.rectangle([x - 3, y - 2, x + 3, y + 2], fill=(236, 232, 220))
    tag(d, 60, 40, "YOUR UNCLE", "plain", after(T, 21.60)); tag(d, 108, 64, "MARCELO H. DEL PILAR", "done", after(T, 22.25))
    tag(d, 70, 230, "LOUDEST VOICE", "plain", after(T, 23.88)) if T < 25.6 else tag(d, 70, 230, "REFORM MOVEMENT", "done", after(T, 25.79))

def s_student(img, t, T):
    d = sky(img, "night", T)
    for bx in (0, 70, 150):
        d.rectangle([bx, 150, bx + 66, 272], fill=(70, 60, 80)); d.rectangle([bx - 4, 142, bx + 70, 152], fill=(110, 50, 50))
        for wx in range(bx + 8, bx + 60, 18): d.rectangle([wx, 170, wx + 8, 186], fill=(250, 210, 120) if (wx + bx) % 3 else (40, 36, 60))
    ground(d, 272, col=(70, 70, 80), dirt=(50, 50, 60))
    d.line([180, 272, 180, 200], fill=K, width=3); d.ellipse([174, 190, 186, 202], fill=(255, 230, 150))
    put(img, goyo_student, "walk" if T < 28.5 else "action", wf(T), 50 + min(t, 2) * 20, 302, s=2, tint=(.75, (40, 40, 90)))
    put(img, guide, "idle", 0, 140, 302, s=2, flip=True, tint=(.7, (40, 40, 90)))
    put(img, spanish_soldier, "walk", wf(T), 230 - t * 12, 300, flip=True, tint=NIGHT_T)
    d = ImageDraw.Draw(img)
    tag(d, 60, 50, "MANILA", "night", after(T, 27.29))
    caption(d, "SECRETLY", after(T, 27.88), y=90, col=WHT); tag(d, 120, 120, "BANNED WRITINGS", "bad", after(T, 29.15))

def s_ateneo(img, t, T):
    d = sky(img, "day", T); ground(d, 270)
    put_prop(img, lambda dd: ateneo(dd, 56, 74), 112, 76, 108, 272, s=1, ax=56, ay=74)
    put(img, goyo_student, "idle", 0, 108, 316, s=3)
    d = ImageDraw.Draw(img)
    if T > 31.19: put_prop(img, lambda dd: diploma(dd, 16, 8), 32, 10, 150, 250 - ease(after(T, 31.19, 2)) * 10, s=2, ax=16, ay=8)
    d = ImageDraw.Draw(img)
    tag(d, 70, 60, "DEGREE", "done", after(T, 31.19)); tag(d, 150, 84, "ATENEO", "plain", after(T, 33.1)); tag(d, 108, 112, "1896", "lock", after(T, 34.62))

def s_revolution(img, t, T):
    d = sky(img, "red", T, clouds=False); peaks(d, 250, (90, 40, 50), 5, 40); ground(d, 272, col=(110, 80, 50), dirt=(80, 56, 40))
    for i in range(5): put(img, katipunero, "action" if wf(T + i, 3) else "idle", 0, 20 + i * 44, 268, flip=i % 2 == 1, tint=(.6, (90, 20, 30)))
    up = T > 39.45
    put(img, goyo_katipunero if up else goyo_student, "action" if up else "idle", 0, 108, 320, s=3)
    d = ImageDraw.Draw(img)
    if T > 39.45: put_prop(img, lambda dd: diploma(dd, 16, 8), 32, 10, 60, 340 + min(20, (T - 39.45) * 40), ax=16, ay=8)
    d = ImageDraw.Draw(img)
    cap(d, "REVOLUTION!", 37.26, T, y=40, col=RED_C)
    tag(d, 60, 100, "WEAPON", "done", after(T, 39.45)); tag(d, 156, 120, "CAREER", "bad", after(T, 40.68))

def s_traits(img, t, T):
    camx = t * 60; d = sky(img, "day", T); peaks(d, 260, (110, 150, 120), 7, 40, camx * .3); ground(d, 290)
    for i in range(8):
        x = (i * 41 - camx) % (W + 40) - 20; d.line([x, 292, x + 2, 288], fill=(150, 220, 90))
    put(img, goyo_katipunero, "walk", wf(T, 12), 90, 320, s=3)
    d = ImageDraw.Draw(img)
    for k in range(3): d.line([30 - k * 8, 250 + k * 14, 56 - k * 8, 250 + k * 14], fill=WHT)
    tag(d, 60, 50, "FEARLESS", "done", after(T, 41.69)); tag(d, 150, 80, "FAST", "done", after(T, 42.50)); tag(d, 100, 110, "VERY YOUNG", "done", after(T, 43.48))

def s_raids(img, t, T):
    d = sky(img, "day", T); ground(d, 270)
    won = T > 46.98
    put_prop(img, lambda dd: fort(dd, 64, 70, flag="ph" if won else "spain"), 128, 72, 130, 272, ax=64, ay=70)
    for i in range(3):
        x = 150 + i * 22 + (t - 1.5) * 30 * (1 if T > 46.2 else 0)
        put(img, spanish_soldier, "walk" if T > 46.2 else "idle", wf(T + i), x, 290 + i * 6)
    for i in range(4): put(img, katipunero, "walk", wf(T + i * .4), 10 + i * 16 + t * 14, 300 + (i % 2) * 6)
    put(img, goyo_katipunero, "action", 0, 70 + t * 10, 330, s=2)
    d = ImageDraw.Draw(img)
    tag(d, 108, 60, "RAIDS", "plain", after(T, 45.03)); tag(d, 108, 86, "SPANISH GARRISONS", "lock", after(T, 45.64))
    cap(d, "AND WIN!", 46.98, T, y=120, col=GRN_C)

def s_exile(img, t, T):
    d = sky(img, "dusk", T); sea(d, 260, T, (60, 80, 150))
    ship(img, 100 + t * 4, 290, T, pax=(goyo, aguinaldo))
    d = ImageDraw.Draw(img)
    tag(d, 70, 50, "TRUCE", "plain", after(T, 48.95)); tag(d, 140, 76, "EXILE", "night", after(T, 50.13))
    cap(d, "HONG KONG", 50.82, T, y=110)

def s_return(img, t, T):
    d = village(img, T)
    for i in range(3): put(img, spanish_soldier, "walk", wf(T + i), 140 + i * 18 + max(0, T - 54.85) * 30, 300, s=1)
    for i in range(3): put(img, filipino_soldier, "walk", wf(T + i * .3), 20 + i * 14 + t * 6, 304)
    put(img, goyo_flag, "walk" if T < 55 else "idle", wf(T), 80 + min(t, 2.5) * 8, 320, s=2)
    d = ImageDraw.Draw(img)
    tag(d, 60, 50, "1898", "lock", after(T, 53.48)); tag(d, 140, 76, "RETURN", "done", after(T, 52.88))
    cap(d, "SPANISH OUT", 55.98, T, y=110, col=GRN_C)
    tag(d, 108, 150, "BULACAN", "done", after(T, 56.64))

def s_general(img, t, T):
    d = sky(img, "day", T)
    for r in range(8):
        a = r * math.pi / 4 + t * .4; d.polygon([(108, 230), (108 + math.cos(a) * 300, 230 + math.sin(a) * 300), (108 + math.cos(a + .3) * 300, 230 + math.sin(a + .3) * 300)], fill=(250, 220, 140))
    ground(d, 300, col=(88, 160, 64))
    put(img, goyo, "action", 0, 108, 320, s=3)
    d = ImageDraw.Draw(img)
    tag(d, 108, 50, "EARLY 20s", "plain", after(T, 57.87))
    for i in range(3):
        if T > 59.17 + i * .15:
            cx = 78 + i * 30; cy = 90
            pts = [(cx + math.cos(a * math.pi / 5 - math.pi / 2) * (7 if a % 2 == 0 else 3), cy + math.sin(a * math.pi / 5 - math.pi / 2) * (7 if a % 2 == 0 else 3)) for a in range(10)]
            d.polygon(pts, fill=(250, 210, 60), outline=K)
    cap(d, "GENERAL", 59.17, T, y=110)

def s_boygen(img, t, T):
    d = village(img, T)
    for i in range(6):
        fn = [katipunero, dalaga, filipino_soldier, guide, dalaga, katipunero][i]
        put(img, fn, "action" if wf(T + i * .2, 4) else "idle", 0, 14 + i * 38, 290 + (i % 2) * 8, flip=i >= 3)
    put(img, goyo, "idle", 0, 108, 330, s=3)
    d = ImageDraw.Draw(img)
    caption(d, "PEOPLE CALL YOU", after(T, 60.0), y=40, col=WHT)
    cap(d, "THE BOY\nGENERAL", 61.11, T, y=70, font=F20)

def s_charm(img, t, T):
    d = sky(img, "dusk", T); ground(d, 290, col=(90, 140, 80))
    put(img, goyo_poet, "action" if T > 64.55 else "idle", 0, 70, 330, s=3)
    for i, x in enumerate((150, 186)): put(img, dalaga, "idle", 0, x, 318, s=2, flip=True)
    d = ImageDraw.Draw(img)
    for i in range(8):
        k = (t * .35 + i / 8) % 1; x = 120 + math.sin(i * 2 + t * 2) * 30 + i * 6; y = 290 - k * 160
        (broken_heart if T > 67.08 and i % 2 else heart)(d, x, y)
    cap(d, "MORE THAN\nBATTLES", 63.15, T, y=30) if T < 64.43 else None
    if T >= 64.43:
        tag(d, 60, 40, "CHARMING", "done", after(T, 64.55)); tag(d, 150, 64, "POEMS", "done", after(T, 65.75))
        tag(d, 90, 92, "HEARTBREAKER", "bad", after(T, 67.08)); tag(d, 160, 118, "ALL OF LUZON", "plain", after(T, 68.0))

def s_byron(img, t, T):
    d = sky(img, "night", T)
    d.rectangle([38, 70, 178, 270], fill=K); d.rectangle([40, 72, 176, 268], fill=(120, 40, 40)); d.rectangle([46, 78, 170, 262], outline=(230, 190, 90))
    d.rectangle([40, 72, 48, 268], fill=(90, 30, 30))
    for i, ln in enumerate(["THE", "BYRON", "OF", "BULACAN"]):
        if T > 70.37 + i * .2:
            f = F20 if ln in ("BYRON", "BULACAN") else F16; tw = d.textlength(ln, font=f)
            d.text((110 - tw / 2, 100 + i * 34), ln, font=f, fill=(250, 220, 130))
    d.line([90, 240, 130, 240], fill=(230, 190, 90)); put(img, goyo_poet, "idle", 0, 190, 330, s=2, flip=True)
    d = ImageDraw.Draw(img); tag(d, 60, 40, "ONE WRITER", "plain", after(T, 69.09))

def s_notover(img, t, T):
    d = sky(img, "day", T); sea(d, 250, T); ground(d, 300, col=(200, 180, 120), dirt=(200, 180, 120))
    put_prop(img, lambda dd: fort(dd, 64, 70, flag="ph"), 128, 72, 60, 300, ax=64, ay=70)
    ship(img, 250 - t * 40, 280, T, s=1)
    d = ImageDraw.Draw(img)
    cap(d, "THE WAR DOESN'T", 72.58, T, y=40, col=WHT); cap(d, "END WITH SPAIN", 73.45, T, y=64, col=RED_C)
    tag(d, 160, 200, "AMERICA", "bad", after(T, 73.6))

def s_americans(img, t, T):
    d = sky(img, "day", T); ground(d, 300, col=(200, 180, 120), dirt=(196, 170, 110))
    sea(d, 250, T); d.rectangle([0, 272, W, H], fill=(210, 190, 130)); d.line([0, 272, W, 272], fill=WHT)
    n = int(min(12, max(0, (T - 78.5) * 8)))
    for i in range(n): put_prop(img, lambda dd: supply_crate(dd, 8, 11), 16, 12, 160 + (i % 4) * 14, 300 - (i // 4) * 11, ax=8, ay=11)
    for i in range(5): put(img, us_soldier, "action" if T > 77.72 and i % 2 else "walk", wf(T + i * .3), 200 - i * 22 - t * 6, 296 + (i % 2) * 8, flip=True)
    put(img, us_officer, "idle", 0, 60, 340, s=2, flip=True)
    d = ImageDraw.Draw(img)
    tag(d, 60, 50, "1899", "lock", after(T, 74.87)); cap(d, "THE AMERICANS", 76.24, T, y=74, col=WHT)
    tag(d, 108, 120, "MODERN RIFLES", "bad", after(T, 77.72)); tag(d, 108, 146, "ENDLESS SUPPLIES", "bad", after(T, 78.89))

TOWNS = [ll(*p) for p in [(120.98, 14.6), (120.88, 14.85), (120.75, 15.1), (120.6, 15.45), (120.55, 15.8), (120.4, 16.1), (121.1, 15.3), (120.6, 16.5)]]
def s_towns(img, t, T):
    d = luzon_map(img, T)
    for i, p in enumerate(TOWNS): dot(d, p, (200, 30, 40) if T > 79.9 + i * .22 else (60, 110, 200))
    cap(d, "TOWN AFTER TOWN", 79.82, T, y=20, col=WHT); cap(d, "FALLS", 81.08, T, y=290, col=RED_C, font=F20)

def s_chase(img, t, T):
    if T < 84.0:
        d = luzon_map(img, T)
        route = [PLACES["bulacan"], ll(120.6, 15.6), ll(120.4, 16.4), ll(120.6, 16.9), ll(121.0, 17.6)]
        dotted(d, route, (T - 82.0) / 1.8, (40, 60, 160))
        x, y, _ = path_pt(route, min(1, (T - 82.0) / 1.8)); dot(d, (x, y), (240, 200, 40), 4)
        tag(d, 160, 40, "NOVEMBER", "lock", after(T, 82.04)); tag(d, 150, 330, "AGUINALDO", "plain", after(T, 82.6))
        return
    camx = t * 40; d = sky(img, "dusk", T); peaks(d, 230, (90, 70, 110), 4, 70, camx * .2); peaks(d, 270, (60, 60, 90), 8, 50, camx * .5)
    ground(d, 290, col=(70, 100, 70), dirt=(70, 60, 60))
    put(img, aguinaldo, "walk", wf(T, 10), 150, 320, s=2)
    for i in range(2): put(img, filipino_soldier, "walk", wf(T + i * .3, 10), 110 - i * 20, 318)
    for i in range(3): put(img, us_soldier, "walk", wf(T + i * .5, 10), -10 + (T - 84) * 8 + i * 14, 322, tint=DUSK_T)
    d = ImageDraw.Draw(img)
    tag(d, 108, 60, "THE NORTH", "plain", after(T, 84.84)); cap(d, "RIGHT BEHIND HIM", 86.33, T, y=100, col=RED_C)

def s_stay(img, t, T):
    d = tirad(img, T, "dusk", sea=True)
    for i in range(3):
        fn = aguinaldo if i == 0 else filipino_soldier
        put(img, fn, "walk", wf(T + i * .4), 150 + i * 12 + t * 4, 210 - t * 3, tint=(.8, (80, 50, 70)))
    put(img, goyo, "idle", 0, 70, 330, s=3, flip=T < 89.72)
    d = ImageDraw.Draw(img)
    if T < 89.72: cap(d, "SOMEONE HAS TO\nSTAY BEHIND", 88.15, T, y=40, col=WHT)
    else: cap(d, "THAT SOMEONE", 89.96, T, y=40, col=WHT); cap(d, "IS YOU.", 90.91, T, y=64, col=YEL, font=F20)

def s_date(img, t, T):
    d = luzon_map(img, T)
    k = ease(after(T, 92.0, 2))
    d.rectangle([108 - 40, 40 + (1 - k) * 10, 108 + 40, 130 + (1 - k) * 10], fill=K)
    if k > 0:
        d.rectangle([69, 41, 147, 129], fill=(250, 246, 236)); d.rectangle([69, 41, 147, 62], fill=(190, 40, 40))
        d.text((90, 44), "DEC", font=F16, fill=WHT); tw = d.textlength("2", font=F20); d.text((108 - tw / 2, 76), "2", font=F20, fill=K)
    tag(d, 108, 144, "1899", "lock", after(T, 93.15))
    p = PLACES["tirad"]
    if T > 94.52:
        r = 6 + 3 * math.sin(T * 6); d.ellipse([p[0] - r, p[1] - r, p[0] + r, p[1] + r], outline=(200, 30, 40), width=2); dot(d, p)
    tag(d, 150, 210, "TIRAD PASS", "bad", after(T, 94.52)); tag(d, 150, 236, "ILOCOS SUR", "plain", after(T, 95.25))

def s_steep(img, t, T):
    d = tirad(img, T, "day")
    climbers(img, T, 18, 0, .55, .006)
    for i in range(3): put(img, filipino_soldier, "idle", 0, 22 + i * 14, 122)
    d = ImageDraw.Draw(img)
    tag(d, 150, 150, "STEEP", "bad", after(T, 97.98))
    cap(d, "A HANDFUL", 98.74, T, y=30, col=GRN_C); cap(d, "CAN STOP AN ARMY", 99.92, T, y=54, col=WHT)

def s_walls(img, t, T):
    d = tirad(img, T, "dusk", walls=max(0, (T - 101.6) / 1.4))
    for i in range(4): put(img, filipino_soldier, "action" if T < 103 and i % 2 else "idle", 0, 20 + i * 12, 122)
    put(img, goyo, "idle", 0, 100, 122, s=1)
    d = ImageDraw.Draw(img)
    tag(d, 120, 60, "STONE WALLS", "done", after(T, 101.98)); cap(d, "...AND WAIT", 103.28, T, y=160, col=WHT)

def s_dawn(img, t, T):
    d = tirad(img, T, "dawn", walls=1)
    climbers(img, T, 14, 0, .6, .02, tint=DAWN_T)
    for i in range(5): put(img, filipino_soldier, "action", 0, 16 + i * 10, 124, tint=DAWN_T)
    d = ImageDraw.Draw(img)
    tag(d, 160, 60, "DAWN", "plain", after(T, 104.22)); cap(d, "ATTACK!", 105.54, T, y=150, col=RED_C, font=F20)

def s_hold(img, t, T):
    d = tirad(img, T, "day", walls=1)
    climbers(img, T, 14, 0, .6, .0, halt=.5)
    for i in range(5):
        put(img, filipino_soldier, "action", 0, 16 + i * 10, 124); flash(img, 34 + i * 10, 112, T, i * 3)
    put(img, goyo, "action", 0, 70, 124)
    for i in range(6): x, y, _ = path_pt(TRAIL, i * .09); flash(img, x - 6, y - 14, T, i * 5 + 2)
    d = ImageDraw.Draw(img)
    tag(d, 150, 60, "FIRE DOWN", "plain", after(T, 106.78))
    hrs = 1 + int(min(4, max(0, (T - 108.4) * 3)))
    if T > 108.73: tag(d, 60, 160, f"HOUR {hrs}", "lock", after(T, 108.73))
    cap(d, "THE PASS HOLDS", 109.79, T, y=186, col=GRN_C)

def s_thermo(img, t, T):
    d = tirad(img, T, "dusk", walls=1)
    put(img, goyo, "idle", 0, 40, 122, s=2, tint=SIL)
    for i in range(4): put(img, filipino_soldier, "idle", 0, 70 + i * 9, 124, tint=SIL)
    d = ImageDraw.Draw(img)
    tag(d, 150, 40, "HISTORIANS CALL IT", "plain", after(T, 110.58))
    cap(d, "THE PHILIPPINE", 112.19, T, y=160, col=WHT); cap(d, "THERMOPYLAE", 112.4, T, y=184, font=F20)

def s_guide(img, t, T):
    d = sky(img, "day", T); peaks(d, 230, (110, 130, 170), 3, 70); peaks(d, 262, (80, 110, 110), 9, 50)
    d.polygon([(0, 150), (216, 110), (216, H), (0, H)], fill=(110, 130, 80))
    for i in range(30): d.point(((i * 47) % W, 170 + (i * 31) % 200), fill=(90, 110, 64))
    if T > 116.27: dotted(d, [(60, 320), (30, 240), (100, 190), (60, 140), (150, 118), (200, 112)], (T - 116.27) / 1.0)
    put(img, guide, "action" if T > 115.16 else "idle", 0, 70, 330, s=2)
    put(img, us_officer, "idle", 0, 120, 334, s=2, flip=True); put(img, us_soldier, "idle", 0, 160, 330, s=2, flip=True)
    d = ImageDraw.Draw(img)
    tag(d, 70, 260, "LOCAL GUIDE", "plain", after(T, 114.81)); cap(d, "A HIDDEN TRAIL", 116.27, T, y=40, col=RED_C)

def s_above(img, t, T):
    d = tirad(img, T, "day", walls=1)
    d.polygon([(0, 40), (130, 36), (110, 70), (0, 78)], fill=(118, 100, 84)); d.line([(0, 40), (130, 36)], fill=(92, 150, 66), width=3)
    for i in range(5):
        k = ease(after(T, 117.84 + i * .2, 1.5))
        if k > 0: put(img, us_soldier, "action", 0, 14 + i * 20, 40 + (1 - k) * 8, flip=False)
    for i in range(5): put(img, filipino_soldier, "action", 0, 16 + i * 10, 124)
    put(img, goyo, "idle", 0, 70, 124)
    d = ImageDraw.Draw(img)
    tag(d, 160, 90, "ABOVE YOU", "bad", after(T, 118.54))

def s_falling(img, t, T):
    d = tirad(img, T, "dusk", walls=1, sea=False)
    for i in range(6):
        tf = 120.18 + i * .25 + (0 if i < 3 else (121.5 - 120.93))
        x = 20 + i * 14
        if T < tf: put(img, filipino_soldier, "action", 0, x, 124, tint=DUSK_T)
        else: lie(img, filipino_soldier, x, 124, tint=(max(.25, 1 - (T - tf)), (60, 20, 30)))
        if abs(T - tf) < .12: red_flash(img, .5)
    put(img, goyo, "action", 0, 110, 124, tint=DUSK_T)
    d = ImageDraw.Draw(img)
    cap(d, "ONE BY ONE", 120.95, T, y=170, col=RED_C)

def s_rally(img, t, T):
    hit = T > 123.77
    d = tirad(img, T, "dusk", walls=1, sea=True)
    for i in range(3): put(img, filipino_soldier, "action", 0, 150 + i * 16, 220 - i * 6, tint=DUSK_T)
    if T < 124.9: put(img, goyo, "action", 0, 90, 300, s=3, tint=None if not hit else (.75, (160, 40, 40)))
    else: lie(img, goyo, 90, 300, s=3, tint=(.6, (60, 20, 30)))
    d = ImageDraw.Draw(img)
    bubble(d, 120, 160, "HOLD THE LINE!", after(T, 122.42) if T < 123.6 else 0)
    if hit: red_flash(img, max(0, 1 - (T - 123.77) * 2)); darken(img, min(.45, (T - 124.0) * .4))

def s_die(img, t, T):
    d = tirad(img, T, "night", walls=1)
    lie(img, goyo, 70, 122, s=2, tint=(.5, (30, 30, 60)))
    darken(img, .25)
    d = ImageDraw.Draw(img)
    cap(d, "ON THAT MOUNTAIN", 126.16, T, y=170, col=WHT); tag(d, 108, 220, "AGE 24", "night", after(T, 127.22))

def s_strip(img, t, T):
    d = tirad(img, T, "night", walls=1, sea=True)
    lie(img, goyo, 108, 300, s=3, tint=(.4, (20, 20, 50)))
    d = ImageDraw.Draw(img)
    items = [(130.49, "BOOTS", lambda dd: boots_prop(dd, 8, 10)), (131.25, "UNIFORM", None), (132.21, "DIARY", lambda dd: diary(dd, 8, 10))]
    for i, (tw, name, fn) in enumerate(items):
        k = ease(after(T, tw, 1.5)); x = 50 + i * 58; y = 230 - k * 60
        if k > 0:
            if fn: put_prop(img, fn, 18, 12, x, y, s=2, ax=9, ay=12)
            else:
                dd = ImageDraw.Draw(img); R(dd, x - 9, y - 16, x + 9, y, RAYA)
                for sx in range(x - 8, x + 9, 2): dd.line([sx, y - 16, sx, y], fill=RAYA_S)
            tag(ImageDraw.Draw(img), x, y - 34, name, "bad", k * 2)
    d = ImageDraw.Draw(img); cap(d, "STRIPPED", 129.44, T, y=40, col=RED_C)

def s_burial(img, t, T):
    d = sky(img, "dawn", T); peaks(d, 250, (130, 110, 140), 3, 60); ground(d, 290, col=(110, 140, 80), dirt=(110, 90, 70))
    if T > 135.4: put_prop(img, lambda dd: grave(dd, 20, 36, sign=False), 40, 42, 130, 330, s=2, ax=20, ay=36)
    put(img, us_officer, "idle" if T < 135.0 else "kneel", 0, 60, 330, s=3)
    d = ImageDraw.Draw(img)
    tag(d, 108, 50, "AN AMERICAN OFFICER", "plain", after(T, 133.86)); cap(d, "A PROPER BURIAL", 135.27, T, y=90, col=WHT)

def s_sign(img, t, T):
    d = sky(img, "dawn", T); ground(d, 330, col=(110, 140, 80), dirt=(110, 90, 70))
    d.rectangle([104, 200, 112, 340], fill=K); d.rectangle([105, 201, 111, 340], fill=(150, 110, 70))
    d.rectangle([20, 100, 196, 220], fill=K); d.rectangle([22, 102, 194, 218], fill=(236, 222, 180))
    for k in range(5): d.line([24, 110 + k * 24, 192, 110 + k * 24], fill=(220, 204, 160))
    full = ["AN OFFICER", "AND A", "GENTLEMAN"]; t0 = 138.1; n = int(max(0, T - t0) * 22)
    for i, ln in enumerate(full):
        seg = ln[:max(0, n)]; n -= len(ln)
        tw = d.textlength(ln, font=F20 if i != 1 else F16)
        d.text((108 - tw / 2, 114 + i * 32), seg, font=F20 if i != 1 else F16, fill=(60, 40, 30))
    d.rectangle([60, 330, 156, 350], fill=(120, 90, 60))
    tag(d, 108, 60, "ON YOUR GRAVE", "plain", after(T, 136.68))

def s_time(img, t, T):
    d = sky(img, "night", T)
    cx, cy = 108, 200
    d.polygon([(cx - 40, cy - 70), (cx + 40, cy - 70), (cx, cy), (cx + 40, cy + 70), (cx - 40, cy + 70), (cx, cy)], fill=K)
    d.polygon([(cx - 36, cy - 66), (cx + 36, cy - 66), (cx, cy - 2), (cx + 36, cy + 66), (cx - 36, cy + 66), (cx, cy + 2)], fill=(200, 220, 240))
    k = min(1, t / 3); top = cy - 66 + int(64 * k)
    d.polygon([(cx - 36 * (cy - top) / 64, top), (cx + 36 * (cy - top) / 64, top), (cx, cy - 2)], fill=(230, 190, 90))
    hb = int(60 * k); d.polygon([(cx - 36 * hb / 60, cy + 66 - hb), (cx + 36 * hb / 60, cy + 66 - hb), (cx + 36, cy + 66), (cx - 36, cy + 66)], fill=(230, 190, 90))
    d.line([cx, cy, cx, cy + 60], fill=(230, 190, 90))
    R(d, cx - 46, cy - 76, cx + 46, cy - 70, (120, 80, 40)); R(d, cx - 46, cy + 70, cx + 46, cy + 76, (120, 80, 40))
    cap(d, "YOUR STAND", 140.56, T, y=40, col=WHT); cap(d, "BUYS TIME", 141.14, T, y=64, col=GRN_C)

def s_escape(img, t, T):
    camx = t * 30; d = sky(img, "dawn", T); peaks(d, 230, (130, 110, 140), 4, 70, camx * .2); peaks(d, 270, (90, 100, 110), 8, 50, camx * .5)
    ground(d, 290, col=(90, 130, 80), dirt=(90, 80, 70))
    put(img, aguinaldo, "walk", wf(T, 8), 70 + t * 20, 330, s=3)
    d = ImageDraw.Draw(img)
    cap(d, "AGUINALDO", 142.0, T, y=40, col=WHT); tag(d, 108, 90, "ESCAPES", "done", after(T, 142.94))

def s_captured(img, t, T):
    d = luzon_map(img, T)
    p = PLACES["palanan"]; dot(d, p, (200, 30, 40), 4)
    put(img, us_soldier, "idle", 0, 60, 330, s=2); put(img, aguinaldo, "idle", 0, 108, 334, s=2); put(img, us_soldier, "idle", 0, 156, 330, s=2, flip=True)
    d = ImageDraw.Draw(img)
    cap(d, "16 MONTHS LATER", 143.84, T, y=30, col=WHT)
    tag(d, p[0] - 40, p[1] + 20, "MARCH 1901", "lock", after(T, 144.73))
    if T > 145.48: d.rectangle([40, 250, 176, 274], fill=K); d.rectangle([42, 252, 174, 272], fill=(196, 36, 40)); tw = d.textlength("CAPTURED", font=F16); d.text((108 - tw / 2, 253), "CAPTURED", font=F16, fill=WHT)

def s_gave(img, t, T):
    d = tirad(img, T, "dusk", walls=1)
    put(img, goyo_flag, "idle", wf(T, 3), 90, 330, s=3)
    d = ImageDraw.Draw(img)
    tag(d, 60, 40, "YOUR YOUTH", "plain", after(T, 147.87)); tag(d, 150, 66, "YOUR LIFE", "bad", after(T, 149.68))
    cap(d, "A FEW MORE DAYS", 151.47, T, y=150, col=WHT); cap(d, "OF FREEDOM", 152.48, T, y=174, col=GRN_C)

def s_final(img, t, T):
    d = tirad(img, T, "dusk", walls=1)
    put(img, goyo, "idle", 0, 40, 122, s=2)
    darken(img, min(.35, t * .1), (30, 10, 30))
    d = ImageDraw.Draw(img)
    cap(d, "KNOWING THE COST", 153.85, T, y=170, col=WHT)
    cap(d, "WOULD YOU", 154.89, T, y=200, col=YEL); cap(d, "STILL CHOOSE?", 155.58, T, y=224, col=YEL, font=F20)
    tag(d, 108, 286, "GREGORIO DEL PILAR", "done", after(T, 156.75))

SCENES = [(0.0, s_intro), (5.12, s_below), (8.47, s_beside), (10.80, s_orders), (15.17, s_ends), (17.48, s_born), (21.15, s_uncle),
          (26.40, s_student), (30.23, s_ateneo), (36.11, s_revolution), (41.57, s_traits), (44.67, s_raids), (47.79, s_exile),
          (52.69, s_return), (57.29, s_general), (60.0, s_boygen), (62.25, s_charm), (68.89, s_byron), (72.44, s_notover),
          (74.72, s_americans), (79.82, s_towns), (81.91, s_chase), (87.63, s_stay), (91.97, s_date), (96.98, s_steep),
          (101.21, s_walls), (104.07, s_dawn), (106.30, s_hold), (110.58, s_thermo), (113.92, s_guide), (117.34, s_above),
          (119.36, s_falling), (122.27, s_rally), (125.58, s_die), (128.92, s_strip), (133.06, s_burial), (136.49, s_sign),
          (140.40, s_time), (142.0, s_escape), (143.84, s_captured), (146.84, s_gave), (153.32, s_final)]

if __name__ == "__main__":
    from engine import run_video
    run_video(SCENES, DUR)
