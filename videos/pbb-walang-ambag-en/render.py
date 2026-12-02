"""PBB walang-ambag reel, ENGLISH voice (COLOUR; scenes reuse the Tagalog timeline through WARP) (9:16 monochrome motion graphics), built on the psychology-reel engine.

Usage:
  python render.py stills OUTDIR t1 t2 ...   -> PNG frames at given seconds
  python render.py video voiceover.mp3 OUT.mp4
Caption timings come from words.json (word-level speech-to-text of voiceover.mp3).
"""
import math, sys, subprocess, os
from multiprocessing import Pool
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageChops

W, H, FPS, SS = 1080, 1920, 30, 2
DUR = 59.7
TL_END = 66.8
GROUND = 1260
FONTS = "C:/Windows/Fonts/"
# Fallbacks when the Windows fonts are missing (Linux / macOS)
FONT_FALLBACK = {
    "segoeuib.ttf": ["/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
                     "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
                     "/System/Library/Fonts/Supplemental/Arial Bold.ttf"],
    "georgiai.ttf": ["/usr/share/fonts/truetype/liberation/LiberationSerif-Italic.ttf",
                     "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Italic.ttf",
                     "/System/Library/Fonts/Supplemental/Georgia Italic.ttf"],
}
_fc = {}


def font_path(name):
    for p in [FONTS + name] + FONT_FALLBACK.get(name, []):
        if os.path.exists(p):
            return p
    raise FileNotFoundError(f"no font found for {name}")


def font(name, size):
    k = (name, size)
    if k not in _fc:
        _fc[k] = ImageFont.truetype(font_path(name), max(1, int(size * SS)))
    return _fc[k]


def clamp(x, a=0.0, b=1.0):
    return max(a, min(b, x))


def prog(t, a, d=0.3):
    return clamp((t - a) / d) if d > 0 else float(t >= a)


def eo(x):
    return 1 - (1 - x) ** 3


def eio(x):
    return 3 * x * x - 2 * x * x * x


def eob(x):
    if x <= 0:
        return 0.0
    if x >= 1:
        return 1.0
    c1 = 1.70158
    c3 = c1 + 1
    return 1 + c3 * (x - 1) ** 3 + c1 * (x - 1) ** 2


def lerp(a, b, x):
    return a + (b - a) * x


def g(b):
    return int(clamp(b) * 255)


# ---------------------------------------------------------------- canvas
class Cv:
    def __init__(self):
        self.im = Image.new("L", (W * SS, H * SS), 0)
        self.d = ImageDraw.Draw(self.im)
        self.gl = None

    def S(self, *v):
        return [x * SS for x in v]

    def rrect(self, x0, y0, x1, y1, r, fill=None, out=None, w=5):
        r = max(0, min(r, (x1 - x0) / 2, (y1 - y0) / 2))
        self.d.rounded_rectangle(self.S(x0, y0, x1, y1), radius=r * SS,
                                 fill=None if fill is None else g(fill),
                                 outline=None if out is None else g(out),
                                 width=max(1, int(w * SS)) if out is not None else 0)

    def circle(self, cx, cy, r, fill=None, out=None, w=5):
        self.d.ellipse(self.S(cx - r, cy - r, cx + r, cy + r),
                       fill=None if fill is None else g(fill),
                       outline=None if out is None else g(out),
                       width=max(1, int(w * SS)) if out is not None else 0)

    def line(self, pts, b, w=5):
        p = [c * SS for xy in pts for c in xy]
        self.d.line(p, fill=g(b), width=max(1, int(w * SS)), joint="curve")
        for (x, y) in (pts[0], pts[-1]):
            rr = w / 2
            self.d.ellipse(self.S(x - rr, y - rr, x + rr, y + rr), fill=g(b))

    def poly(self, pts, fill=None, out=None, w=5):
        p = [(x * SS, y * SS) for x, y in pts]
        self.d.polygon(p, fill=None if fill is None else g(fill),
                       outline=None if out is None else g(out),
                       width=max(1, int(w * SS)) if out is not None else 1)

    def text(self, x, y, s, size, b, fname="segoeuib.ttf", anchor="mm", track=0):
        f = font(fname, size)
        if not track:
            self.d.text((x * SS, y * SS), s, font=f, fill=g(b), anchor=anchor)
            return
        widths = [f.getlength(c) / SS for c in s]
        total = sum(widths) + track * (len(s) - 1)
        cx = x - total / 2 if anchor[0] == "m" else x
        for c, wd in zip(s, widths):
            self.d.text((cx * SS, y * SS), c, font=f, fill=g(b), anchor="l" + anchor[1])
            cx += wd + track


# ---------------------------------------------------------------- assets
def car(c, cx, base, s=1.0, b=1.0, fill=0.0):
    w = 5 * max(s, 0.6)
    c.rrect(cx - 130 * s, base - 78 * s, cx + 130 * s, base - 22 * s, 22 * s, fill=fill, out=b, w=w)
    cab = [(cx - 72 * s, base - 78 * s), (cx - 42 * s, base - 124 * s),
           (cx + 48 * s, base - 124 * s), (cx + 86 * s, base - 78 * s)]
    c.poly(cab, fill=fill, out=b, w=w)
    c.line([(cx + 2 * s, base - 120 * s), (cx + 2 * s, base - 80 * s)], b, w)
    c.line([(cx + 110 * s, base - 60 * s), (cx + 124 * s, base - 60 * s)], b, w)
    for wx in (cx - 78 * s, cx + 78 * s):
        c.circle(wx, base - 24 * s, 24 * s, fill=0, out=b, w=w)
        c.circle(wx, base - 24 * s, 8 * s, fill=b)


def sparkle(c, cx, cy, r, b=1.0, rot=0.0):
    pts = []
    for i in range(8):
        a = rot + i * math.pi / 4
        rr = r if i % 2 == 0 else r * 0.26
        pts.append((cx + rr * math.cos(a), cy + rr * math.sin(a)))
    c.poly(pts, fill=b)


def arch(c, cx, base, s=1.0, b=1.0, phase=0.0, drops=True, label=None):
    w = 6 * max(s, 0.6)
    x0, x1, top = cx - 190 * s, cx + 190 * s, base - 340 * s
    r = 70 * s
    c.line([(x0, base), (x0, top + r)], b, w)
    c.line([(x1, base), (x1, top + r)], b, w)
    c.d.arc(c.S(x0, top, x0 + 2 * r, top + 2 * r), 180, 270, fill=g(b), width=int(w * SS))
    c.d.arc(c.S(x1 - 2 * r, top, x1, top + 2 * r), 270, 360, fill=g(b), width=int(w * SS))
    c.line([(x0 + r, top), (x1 - r, top)], b, w)
    # rollers
    for rx in (cx - 150 * s, cx + 150 * s):
        y0, y1 = base - 290 * s, base - 20 * s
        c.rrect(rx - 15 * s, y0, rx + 15 * s, y1, 15 * s, fill=0, out=b * 0.8, w=w * 0.7)
        n = 9
        for i in range(n):
            f = ((i + phase) % n) / n
            yy = y0 + 12 * s + f * (y1 - y0 - 24 * s)
            c.line([(rx - 9 * s, yy), (rx + 9 * s, yy)], b * 0.55, 3 * max(s, 0.6))
    # spray bar
    c.line([(cx - 110 * s, base - 300 * s), (cx + 110 * s, base - 300 * s)], b * 0.8, w * 0.8)
    if drops:
        for i in range(7):
            dx = cx - 96 * s + i * 32 * s
            f = (phase * 0.37 + i * 0.29) % 1.0
            dy = base - 285 * s + f * 140 * s
            c.circle(dx, dy, 4.5 * s, fill=b * 0.6 * (1 - f))
    if label:
        c.text(cx, top - 34 * s, label, 22, b * 0.75, track=6)


def coins(c, cx, base, levels, w=150, h=30, gap=10):
    """levels: list of brightness per bar, bottom first; None = not drawn."""
    for i, lv in enumerate(levels):
        if lv is None or lv <= 0.01:
            continue
        y1 = base - i * (h + gap)
        c.rrect(cx - w / 2, y1 - h, cx + w / 2, y1, h / 2, fill=lv)


def pill(c, cx, cy, s, size=34, b=1.0, scale=1.0, solid=True):
    if scale <= 0.02 or b <= 0.01:
        return
    f = font("segoeuib.ttf", size * scale)
    tw = f.getlength(s) / SS
    ph = size * scale * 1.5
    pw = tw + size * scale * 1.1
    if solid:
        c.rrect(cx - pw / 2, cy - ph / 2, cx + pw / 2, cy + ph / 2, ph / 2, fill=b)
        c.d.text((cx * SS, cy * SS), s, font=f, fill=0, anchor="mm")
    else:
        c.rrect(cx - pw / 2, cy - ph / 2, cx + pw / 2, cy + ph / 2, ph / 2, fill=0, out=b, w=3)
        c.d.text((cx * SS, cy * SS), s, font=f, fill=g(b), anchor="mm")


def person(c, cx, base, s=1.0, b=1.0):
    c.circle(cx, base - 178 * s, 34 * s, fill=b)
    c.rrect(cx - 52 * s, base - 128 * s, cx + 52 * s, base + 40 * s, 46 * s, fill=b)


def drop_icon(c, cx, cy, s, b):
    pts = []
    for i in range(41):
        a = math.pi * 2 * i / 40
        x = math.sin(a) * 26 * s
        y = -math.cos(a) * 26 * s
        if y < 0:
            x *= (1 + y / (26 * s)) * 0.9 + 0.1
        pts.append((cx + x, cy + y * (1.7 if y < 0 else 1)))
    c.poly(pts, fill=0, out=b, w=4)


def soap_icon(c, cx, cy, s, b):
    c.rrect(cx - 24 * s, cy - 22 * s, cx + 24 * s, cy + 36 * s, 10 * s, fill=0, out=b, w=4)
    c.rrect(cx - 9 * s, cy - 36 * s, cx + 9 * s, cy - 22 * s, 3 * s, fill=b)
    c.line([(cx, cy - 36 * s), (cx + 20 * s, cy - 40 * s)], b, 4)
    c.circle(cx - 6 * s, cy + 8 * s, 7 * s, out=b * 0.7, w=3)
    c.circle(cx + 8 * s, cy + 20 * s, 5 * s, out=b * 0.7, w=3)


def receipt(c, cx, cy, s, b):
    c.rrect(cx - 26 * s, cy - 34 * s, cx + 26 * s, cy + 34 * s, 5 * s, fill=0, out=b, w=4)
    for i in range(3):
        y = cy - 16 * s + i * 14 * s
        c.line([(cx - 14 * s, y), (cx + 14 * s, y)], b * 0.7, 3)
    c.text(cx, cy + 24 * s, "$", 18 * s, b)


def seat(c, cx, base, s, b):
    w = 5
    c.rrect(cx - 60 * s, base - 70 * s, cx + 40 * s, base - 40 * s, 12 * s, fill=0, out=b, w=w)
    c.rrect(cx + 18 * s, base - 200 * s, cx + 50 * s, base - 44 * s, 14 * s, fill=0, out=b, w=w)
    c.rrect(cx + 16 * s, base - 232 * s, cx + 52 * s, base - 196 * s, 10 * s, fill=b)
    c.line([(cx - 10 * s, base - 40 * s), (cx - 10 * s, base)], b, w)
    c.line([(cx - 40 * s, base), (cx + 20 * s, base)], b, w)


def bed(c, cx, base, s, b):
    w = 5
    c.rrect(cx - 170 * s, base - 210 * s, cx - 140 * s, base, 8 * s, fill=0, out=b, w=w)
    c.rrect(cx - 140 * s, base - 110 * s, cx + 170 * s, base - 50 * s, 14 * s, fill=0, out=b, w=w)
    c.rrect(cx - 128 * s, base - 150 * s, cx - 40 * s, base - 112 * s, 16 * s, fill=b)
    c.line([(cx + 160 * s, base - 50 * s), (cx + 160 * s, base)], b, w)


def clock(c, cx, cy, r, b, t):
    c.circle(cx, cy, r, fill=0, out=b, w=6)
    for i in range(12):
        a = i * math.pi / 6
        c.line([(cx + math.cos(a) * r * 0.78, cy + math.sin(a) * r * 0.78),
                (cx + math.cos(a) * r * 0.88, cy + math.sin(a) * r * 0.88)], b * 0.6, 3)
    a1 = -math.pi / 2 + t * 4.0
    a2 = -math.pi / 2 + t * 0.35 + 2.2
    c.line([(cx, cy), (cx + math.cos(a1) * r * 0.7, cy + math.sin(a1) * r * 0.7)], b, 5)
    c.line([(cx, cy), (cx + math.cos(a2) * r * 0.45, cy + math.sin(a2) * r * 0.45)], b, 7)
    c.circle(cx, cy, 8, fill=b)


def counter(c, cx, cy, label, value, b=1.0, size=104):
    if b <= 0.01:
        return
    c.text(cx, cy - size * 0.72, label, 20, b * 0.6, track=7)
    c.text(cx, cy, value, size, b)


def screen(c, cx, cy, title, b, yes_lit=0.0, scale=1.0):
    if scale <= 0.02 or b <= 0.01:
        return
    w, h = 320 * scale, 190 * scale
    c.rrect(cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2, 22 * scale, fill=0, out=b, w=5)
    c.text(cx, cy - 40 * scale, title, 30 * scale, b)
    pill(c, cx - 62 * scale, cy + 40 * scale, "YES", 26, b * lerp(0.75, 1.0, yes_lit), scale)
    pill(c, cx + 62 * scale, cy + 40 * scale, "NO", 26, b * 0.6, scale, solid=False)


def ground(c, b=0.35, x0=80, x1=1000):
    c.line([(x0, GROUND), (x1, GROUND)], b, 4)


def footer(c, b):
    return


def footer_screen(c, b):
    if b > 0.01:
        c.text(540, 1490, "ILLUSTRATIVE NUMBERS", 20, 0.38 * b, track=6)


def money(v):
    return "${:,.0f}".format(v)


# ---------------------------------------------------------------- extra assets (pay-later)
PW, PHH, PGAP = 140, 26, 8          # money bar size; 2 bars = one "piece", 8 bars = the whole price
PIECE = 2 * (PHH + PGAP)


def piece(c, cx, base, b=1.0, n=2, w=PW):
    coins(c, cx, base, [b] * n, w=w, h=PHH, gap=PGAP)


def whole(c, cx, base, b=1.0, n=8):
    coins(c, cx, base, [b] * n, w=PW, h=PHH, gap=PGAP)


def pop(t, a, d=0.35):
    return eob(prog(t, a, d))


def sting(c, cx, cy, r, b=1.0, rot=0.0):
    if r <= 1 or b <= 0.01:
        return
    pat = [1.0, 0.42, 0.78, 0.4, 0.95, 0.45, 0.7, 0.4, 1.0, 0.44, 0.82, 0.4]
    pts = []
    for i, k in enumerate(pat):
        a = rot + i * 2 * math.pi / len(pat)
        pts.append((cx + r * k * math.cos(a), cy + r * k * math.sin(a)))
    c.poly(pts, fill=b)


def meter(c, cx, top, bot, frac, b=1.0, w=90, label="PAIN"):
    if b <= 0.01:
        return
    c.rrect(cx - w / 2, top, cx + w / 2, bot, 24, fill=0, out=b, w=5)
    fh = (bot - top - 24) * clamp(frac)
    if fh > 6:
        c.rrect(cx - w / 2 + 12, bot - 12 - fh, cx + w / 2 - 12, bot - 12, 12, fill=b)
    if label:
        c.text(cx, top - 40, label, 22, 0.6 * b, track=7)


def phone(c, cx, cy, w, h, b=1.0):
    c.rrect(cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2, 44 * min(1, w / 300), fill=0, out=b, w=5)
    c.rrect(cx - w * 0.12, cy - h / 2 + 18, cx + w * 0.12, cy - h / 2 + 30, 6, fill=b * 0.6)


def bag(c, cx, cy, s, b):
    c.d.arc(c.S(cx - 32 * s, cy - 92 * s, cx + 32 * s, cy - 28 * s), 180, 360, fill=g(b), width=int(5 * SS))
    c.rrect(cx - 62 * s, cy - 60 * s, cx + 62 * s, cy + 60 * s, 14 * s, fill=0, out=b, w=5)


def card(c, cx, cy, s, b):
    c.rrect(cx - 75 * s, cy - 48 * s, cx + 75 * s, cy + 48 * s, 12 * s, fill=0, out=b, w=5)
    c.line([(cx - 75 * s, cy - 18 * s), (cx + 75 * s, cy - 18 * s)], b, 8 * s)
    c.rrect(cx - 55 * s, cy + 2 * s, cx - 25 * s, cy + 26 * s, 4 * s, fill=b * 0.8)


def reader(c, cx, cy, b, lit=0.0):
    c.rrect(cx - 72, cy - 112, cx + 72, cy + 112, 24, fill=0, out=b, w=5)
    c.rrect(cx - 50, cy - 90, cx + 50, cy - 22, 10, fill=b * 0.9 * lit, out=b * 0.7, w=4)
    if lit > 0.3:
        c.line([(cx - 16, cy - 56), (cx - 4, cy - 44), (cx + 18, cy - 68)], 0, 6)
    for i in range(3):
        for j in range(3):
            c.circle(cx - 30 + i * 30, cy + 8 + j * 30, 7, fill=b * 0.6)


def cal_page(c, cx, cy, day, b):
    c.rrect(cx - 130, cy - 140, cx + 130, cy + 140, 22, fill=0, out=b, w=5)
    c.rrect(cx - 130, cy - 140, cx + 130, cy - 70, 22, fill=b)
    c.rrect(cx - 130, cy - 100, cx + 130, cy - 70, 0, fill=b)
    for x in (cx - 70, cx + 70):
        c.rrect(x - 9, cy - 165, x + 9, cy - 120, 9, fill=0, out=b, w=4)
    c.d.text((cx * SS, (cy - 104) * SS), "MONTH END", font=font("segoeuib.ttf", 26), fill=0, anchor="mm")
    c.text(cx, cy + 35, str(day), 130, b)


def wallet(c, cx, cy, b, op=0.0):
    c.rrect(cx - 125, cy - 75, cx + 125, cy + 85, 20, fill=0, out=b, w=5)
    if op < 0.05:
        c.rrect(cx - 125, cy - 75, cx + 125, cy + 5, 20, fill=0, out=b, w=5)
        c.circle(cx + 92, cy - 32, 11, fill=b)
    else:
        h = 80 * op
        c.rrect(cx - 125, cy - 75 - h, cx + 125, cy - 75 + 4, 16, fill=0, out=b, w=5)
        for k in range(3):                       # empty pocket lines
            y = cy - 30 + k * 34
            c.line([(cx - 85, y), (cx + 85, y)], b * 0.3 * op, 3)


def moon(c, cx, cy, r, b):
    c.circle(cx, cy, r, fill=b)
    c.circle(cx + r * 0.45, cy - r * 0.28, r * 0.86, fill=0)


def cart(c, cx, base, s, b, items=0, ip=None):
    ip = ip or [1.0] * items
    for k in range(items):
        p = ip[k]
        if p <= 0:
            continue
        x = cx - 50 * s + k * 62 * s
        y = base - 175 * s - 30 * s * p
        c.rrect(x - 26 * s * p, y - 26 * s * p, x + 26 * s * p, y + 34 * s * p, 6 * s, fill=0, out=b, w=4)
    c.line([(cx - 150 * s, base - 215 * s), (cx - 112 * s, base - 215 * s), (cx - 82 * s, base - 80 * s)], b, 5)
    c.poly([(cx - 100 * s, base - 180 * s), (cx + 125 * s, base - 180 * s), (cx + 98 * s, base - 80 * s),
            (cx - 78 * s, base - 80 * s)], fill=0, out=b, w=5)
    c.line([(cx - 78 * s, base - 80 * s), (cx - 88 * s, base - 46 * s), (cx + 102 * s, base - 46 * s)], b, 5)
    for wx in (cx - 62 * s, cx + 82 * s):
        c.circle(wx, base - 22 * s, 17 * s, fill=0, out=b, w=5)


def calc(c, cx, cy, b, d1="", d2="0"):
    c.rrect(cx - 135, cy - 195, cx + 135, cy + 195, 28, fill=0, out=b, w=5)
    c.rrect(cx - 108, cy - 168, cx + 108, cy - 52, 14, fill=0, out=b * 0.7, w=4)
    if d1:
        c.text(cx + 92, cy - 132, d1, 30, b * 0.6, anchor="rm")
    c.text(cx + 92, cy - 84, d2, 44, b, anchor="rm")
    for i in range(4):
        for j in range(4):
            x, y = cx - 90 + i * 60, cy - 10 + j * 52
            c.rrect(x - 22, y - 18, x + 22, y + 18, 10, fill=b * (0.75 if i == 3 else 0.35))


def bubble(c, cx, cy, w, h, b, tx, ty):
    c.poly([(cx - w * 0.28, cy + h / 2 - 8), (cx - w * 0.08, cy + h / 2 - 8), (tx, ty)], fill=b)
    c.rrect(cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2, 30, fill=0, out=b, w=5)


def dashline(c, x0, y0, x1, y1, b, w=3, d=14):
    L = math.hypot(x1 - x0, y1 - y0)
    k = 0
    while k < L:
        e = min(k + d, L)
        c.line([(x0 + (x1 - x0) * k / L, y0 + (y1 - y0) * k / L),
                (x0 + (x1 - x0) * e / L, y0 + (y1 - y0) * e / L)], b, w)
        k += d * 2


def slots(c, b, xs=(270, 450, 630, 810), labels=("TODAY", "WEEK 2", "WEEK 4", "WEEK 6"), y=1185, lit=(1, 1, 1, 1)):
    for x, lab, l in zip(xs, labels, lit):
        bb = b * l
        c.rrect(x - 78, y - 36, x + 78, y + 36, 18, fill=0, out=bb, w=4)
        c.text(x, y, lab, 22, bb, track=3)


PX = [270, 450, 630, 810]       # four pieces in a row



# ---------------------------------------------------------------- extra assets (discipline-design)
def cookie(c, cx, cy, r, b):
    if r <= 1 or b <= 0.01:
        return
    c.circle(cx, cy, r, fill=0, out=b, w=5)
    for (dx, dy) in [(-0.35, -0.3), (0.3, -0.2), (-0.1, 0.25), (0.35, 0.35), (-0.45, 0.25), (0.05, -0.5)]:
        c.circle(cx + dx * r, cy + dy * r, r * 0.11, fill=b)


def phone_icon(c, cx, cy, s, b, lit=0.0):
    c.rrect(cx - 22 * s, cy - 38 * s, cx + 22 * s, cy + 38 * s, 8 * s, fill=b * lit, out=b, w=4)
    c.line([(cx - 6 * s, cy - 30 * s), (cx + 6 * s, cy - 30 * s)], b * (1 - lit) + 0.01, 3)


def remote(c, cx, cy, s, b):
    c.rrect(cx - 18 * s, cy - 50 * s, cx + 18 * s, cy + 50 * s, 10 * s, fill=0, out=b, w=4)
    c.circle(cx, cy - 28 * s, 7 * s, fill=b)
    for k in range(3):
        c.circle(cx, cy + k * 18 * s, 4 * s, fill=b * 0.6)


def chips(c, cx, cy, s, b):
    c.rrect(cx - 30 * s, cy - 36 * s, cx + 30 * s, cy + 46 * s, 8 * s, fill=0, out=b, w=4)
    c.line([(cx - 30 * s + 10 * s * k, cy - 36 * s - (8 * s if k % 2 else 0)) for k in range(7)], b, 4)
    c.circle(cx, cy + 6 * s, 13 * s, fill=b * 0.7)


def soda(c, cx, cy, s, b):
    c.rrect(cx - 20 * s, cy - 42 * s, cx + 20 * s, cy + 42 * s, 8 * s, fill=0, out=b, w=4)
    c.line([(cx - 20 * s, cy - 26 * s), (cx + 20 * s, cy - 26 * s)], b, 3)
    c.line([(cx - 20 * s, cy + 26 * s), (cx + 20 * s, cy + 26 * s)], b, 3)


def pager(c, cx, cy, b, lit=0.0):
    c.rrect(cx - 95, cy - 62, cx + 95, cy + 62, 24, fill=0, out=b, w=5)
    c.rrect(cx - 70, cy - 38, cx + 35, cy + 14, 8, fill=b * lit, out=b * 0.7, w=3)
    if lit > 0.5:
        c.d.text(((cx - 17) * SS, (cy - 12) * SS), "BEEP", font=font("segoeuib.ttf", 22), fill=0, anchor="mm")
    for k in range(2):
        c.circle(cx + 62, cy - 20 + k * 34, 9, fill=b * 0.6)


def swords(c, cx, cy, s, b):
    if s <= 0.02 or b <= 0.01:
        return
    w = 5
    c.line([(cx - 32 * s, cy - 32 * s), (cx + 26 * s, cy + 26 * s)], b, w)
    c.line([(cx + 32 * s, cy - 32 * s), (cx - 26 * s, cy + 26 * s)], b, w)
    c.line([(cx + 12 * s, cy + 30 * s), (cx + 30 * s, cy + 12 * s)], b, w)
    c.line([(cx - 12 * s, cy + 30 * s), (cx - 30 * s, cy + 12 * s)], b, w)


def dumbbell(c, cx, cy, s, b):
    c.line([(cx - 80 * s, cy), (cx + 80 * s, cy)], b, 10 * s)
    for sg in (-1, 1):
        c.rrect(cx + sg * 58 * s - 12 * s, cy - 48 * s, cx + sg * 58 * s + 12 * s, cy + 48 * s, 6 * s, fill=b)
        c.rrect(cx + sg * 86 * s - 10 * s, cy - 34 * s, cx + sg * 86 * s + 10 * s, cy + 34 * s, 6 * s, fill=b)


def shoes_icon(c, cx, cy, s, b):
    for dx in (-15, 15):
        c.rrect(cx + dx * s - 12 * s, cy - 24 * s, cx + dx * s + 12 * s, cy + 24 * s, 12 * s, fill=0, out=b, w=4)


def snack_icon(c, cx, cy, s, b):
    cookie(c, cx, cy, 20 * s, b)


def person_top(c, cx, cy, b):
    c.rrect(cx - 42, cy - 14, cx + 42, cy + 14, 14, fill=b * 0.55)
    c.circle(cx, cy, 24, fill=b)


def cape_person(c, cx, base, s, b, cape=1.0):
    if cape > 0:
        c.poly([(cx - 46 * s, base - 128 * s), (cx + 46 * s, base - 128 * s), (cx + 95 * s * cape, base + 40 * s),
                (cx - 95 * s * cape, base + 40 * s)], fill=b * 0.3)
    person(c, cx, base, s, b)


def hbar(c, x0, x1, y, frac, b, label="WILLPOWER"):
    c.rrect(x0, y - 22, x1, y + 22, 22, fill=0, out=b, w=4)
    fw = (x1 - x0 - 16) * clamp(frac)
    if fw > 10:
        c.rrect(x0 + 8, y - 14, x0 + 8 + fw, y + 14, 14, fill=b)
    if label:
        c.text((x0 + x1) / 2, y - 48, label, 22, 0.6 * b, track=7)


def strike(c, cx, cy, half, k, b=1.0):
    if k > 0:
        c.line([(cx - half, cy + 26), (cx - half + 2 * half * k, cy + 26 - 52 * k)], b, 6)


# floor plan (top-down) -------------------------------------------------
BED_C = (260, 790)
HABIT = {"phone": (260, 708), "snack": (410, 1015), "shoes": (898, 1180)}
DESIGN = {"phone": (895, 900), "snack": (720, 684), "shoes": (395, 860)}


def room(c, b):
    c.rrect(130, 640, 950, 1230, 18, fill=0, out=b * 0.75, w=5)
    c.line([(560, 640), (560, 880)], b * 0.6, 5)                                      # bedroom wall
    c.rrect(160, 670, 360, 905, 14, fill=0, out=b, w=4)                              # bed
    c.rrect(175, 684, 345, 732, 14, fill=b * 0.3)                                    # pillow
    c.text(260, 870, "BED", 18, 0.5 * b, track=5)
    c.rrect(860, 670, 930, 1060, 10, fill=0, out=b, w=4)                             # kitchen counter
    c.text(895, 1090, "KITCHEN", 16, 0.5 * b, track=3)
    c.rrect(600, 662, 840, 706, 8, fill=0, out=b * 0.7, w=3)                         # top shelf
    c.text(720, 726, "TOP SHELF", 15, 0.45 * b, track=3)
    c.rrect(340, 990, 480, 1040, 10, fill=0, out=b * 0.7, w=3)                       # coffee table
    c.rrect(300, 1080, 520, 1180, 22, fill=0, out=b * 0.8, w=4)                      # couch
    c.text(410, 1130, "COUCH", 16, 0.45 * b, track=3)
    c.rrect(860, 1140, 935, 1220, 8, fill=0, out=b * 0.5, w=3)                       # closet


def room_items(c, b, ph, sn, sh, lit=1.0):
    phone_icon(c, ph[0], ph[1], 0.55, b, lit)
    snack_icon(c, sn[0], sn[1], 1.0, b)
    shoes_icon(c, sh[0], sh[1], 0.9, b)


def mixp(a, bpos, m):
    return (lerp(a[0], bpos[0], m), lerp(a[1], bpos[1], m))


# ---------------------------------------------------------------- extra assets (canon-event)
def test_paper(c, cx, cy, s, b):
    c.rrect(cx - 75 * s, cy - 100 * s, cx + 75 * s, cy + 100 * s, 10 * s, fill=0, out=b, w=4)
    for k in range(4):
        y = cy - 40 * s + k * 34 * s
        c.line([(cx - 52 * s, y), (cx + (20 if k % 2 else 45) * s, y)], b * 0.45, 4)
    c.circle(cx + 38 * s, cy - 62 * s, 30 * s, fill=0, out=b, w=4)
    c.text(cx + 38 * s, cy - 62 * s, "F", 40 * s, b)


def chat(c, cx, cy, s, b):
    c.rrect(cx - 105 * s, cy - 50 * s, cx + 105 * s, cy + 30 * s, 26 * s, fill=b)
    c.poly([(cx + 70 * s, cy + 26 * s), (cx + 100 * s, cy + 26 * s), (cx + 104 * s, cy + 50 * s)], fill=b)
    c.d.text((cx * SS, (cy - 10) * SS), "you up?", font=font("segoeuib.ttf", 30 * s), fill=0, anchor="mm")
    c.text(cx + 100 * s, cy + 72 * s, "Read 11:02 PM", 18 * s, b * 0.6, anchor="rm")


def mini_cal(c, cx, cy, s, b, x=0.0):
    c.rrect(cx - 75 * s, cy - 80 * s, cx + 75 * s, cy + 80 * s, 14 * s, fill=0, out=b, w=4)
    c.rrect(cx - 75 * s, cy - 80 * s, cx + 75 * s, cy - 40 * s, 14 * s, fill=b)
    c.rrect(cx - 75 * s, cy - 56 * s, cx + 75 * s, cy - 40 * s, 0, fill=b)
    c.d.text((cx * SS, (cy - 60 * s) * SS), "DUE", font=font("segoeuib.ttf", 20 * s), fill=0, anchor="mm")
    c.text(cx, cy + 22 * s, "15", 64 * s, b)
    if x > 0:
        c.line([(cx - 50 * s, cy - 20 * s), (cx - 50 * s + 100 * s * x, cy - 20 * s + 90 * s * x)], b, 6)
        if x > 0.5:
            k = (x - 0.5) * 2
            c.line([(cx + 50 * s, cy - 20 * s), (cx + 50 * s - 100 * s * k, cy - 20 * s + 90 * s * k)], b, 6)


def pot(c, cx, cy, s, b, t=0.0, steam=1.0):
    for k in range(3):                                   # steam
        x0 = cx + (k - 1) * 36 * s
        pts = []
        for j in range(12):
            u = j / 11
            pts.append((x0 + math.sin(u * 6 + t * 5 + k) * 9 * s, cy - 70 * s - u * 80 * s))
        c.line(pts, b * 0.6 * steam, 4)
    c.rrect(cx - 85 * s, cy - 42 * s, cx + 85 * s, cy + 62 * s, 36 * s, fill=0, out=b, w=5)
    c.line([(cx - 108 * s, cy - 42 * s), (cx + 108 * s, cy - 42 * s)], b, 7)
    for sg in (-1, 1):
        c.line([(cx + sg * 85 * s, cy - 14 * s), (cx + sg * 112 * s, cy - 14 * s)], b, 6)


def book_cover(c, cx, cy, w, h, title, b, sub=""):
    c.rrect(cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2, 14, fill=0, out=b, w=5)
    c.line([(cx - w / 2 + 22, cy - h / 2 + 4), (cx - w / 2 + 22, cy + h / 2 - 4)], b * 0.6, 4)
    c.text(cx + 10, cy - 10, title, min(40, 0.85 * w / max(1, len(title)) * 1.6), b)
    if sub:
        c.text(cx + 10, cy + 40, sub, 16, b * 0.5, track=4)


def open_book(c, cx, cy, w, h, b):
    c.rrect(cx - w / 2, cy - h / 2, cx, cy + h / 2, 12, fill=0, out=b, w=5)
    c.rrect(cx, cy - h / 2, cx + w / 2, cy + h / 2, 12, fill=0, out=b, w=5)


def envelope(c, cx, cy, s, b):
    c.rrect(cx - 34 * s, cy - 22 * s, cx + 34 * s, cy + 22 * s, 5 * s, fill=0, out=b, w=4)
    c.line([(cx - 34 * s, cy - 20 * s), (cx, cy + 4 * s), (cx + 34 * s, cy - 20 * s)], b, 3)


def desk(c, cx, b):
    c.rrect(cx - 120, 1110, cx + 120, 1132, 8, fill=b)
    c.line([(cx - 100, 1132), (cx - 100, GROUND)], b, 5)
    c.line([(cx + 100, 1132), (cx + 100, GROUND)], b, 5)


def trophy(c, cx, cy, s, b):
    c.poly([(cx - 26 * s, cy - 28 * s), (cx + 26 * s, cy - 28 * s), (cx + 16 * s, cy + 6 * s), (cx - 16 * s, cy + 6 * s)], fill=b)
    c.line([(cx, cy + 6 * s), (cx, cy + 20 * s)], b, 5)
    c.rrect(cx - 18 * s, cy + 18 * s, cx + 18 * s, cy + 28 * s, 3, fill=b)


def plane(c, cx, cy, s, b):
    c.line([(cx - 34 * s, cy + 10 * s), (cx + 34 * s, cy - 10 * s)], b, 8)
    c.poly([(cx - 4 * s, cy), (cx + 10 * s, cy - 4 * s), (cx - 14 * s, cy - 30 * s)], fill=b)
    c.poly([(cx - 4 * s, cy), (cx + 10 * s, cy - 4 * s), (cx + 6 * s, cy + 26 * s)], fill=b)


def heart(c, cx, cy, s, b):
    c.circle(cx - 12 * s, cy - 8 * s, 14 * s, fill=b)
    c.circle(cx + 12 * s, cy - 8 * s, 14 * s, fill=b)
    c.poly([(cx - 25 * s, cy - 2 * s), (cx + 25 * s, cy - 2 * s), (cx, cy + 26 * s)], fill=b)


def arc_y(x):
    if x <= 520:
        return 1150 - (x - 140) / 380 * 250 + 8 * math.sin(x * 0.05)
    if x <= 600:
        return lerp(900, 1180, eio((x - 520) / 80))
    return lerp(1180, 760, eio(clamp((x - 600) / 340)))


def story_arc(c, xe, b=1.0, w=6):
    if xe <= 144:
        return
    pts = [(x, arc_y(x)) for x in np.arange(140, xe, 5)] + [(xe, arc_y(xe))]
    c.line(pts, b, w)
    c.circle(xe, arc_y(xe), 12, fill=b)


def typed(c, x, y, s, size, t, a, d, b=1.0):
    n = int(round(len(s) * clamp((t - a) / d)))
    if n > 0:
        c.text(x, y, s[:n], size, b, anchor="lm")




# ---------------------------------------------------------------- extra assets (aura-farming)
def cone(c, x, top, bottom, w, b):
    c.poly([(x - 26, top), (x + 26, top), (x + w, bottom), (x - w, bottom)], fill=0.11 * b)


def shades(c, cx, base, s=1.0):
    hy = base - 178 * s
    c.rrect(cx - 30 * s, hy - 9 * s, cx + 30 * s, hy + 7 * s, 6 * s, fill=0)


def cool_person(c, cx, base, s, b, glasses=True):
    person(c, cx, base, s, b)
    if glasses:
        shades(c, cx, base, s)


def seat(c, x, y, b):
    c.rrect(x - 32, y - 40, x + 32, y + 4, 10, fill=0, out=b, w=4)
    c.rrect(x - 36, y, x + 36, y + 22, 8, fill=0, out=b, w=4)


def eye(c, x, y, s, b, op=1.0):
    if s <= 0.02 or b <= 0.01:
        return
    if op > 0.15:
        h = 18 * s * op
        c.rrect(x - 32 * s, y - h, x + 32 * s, y + h, h, fill=0, out=b, w=4)
        c.circle(x, y, 9 * s * op, fill=b)
    else:
        c.line([(x - 30 * s, y), (x + 30 * s, y)], b, 4)


def frown(c, x, y, r, b):
    c.circle(x, y, r, fill=0, out=b, w=3)
    c.circle(x - r * 0.35, y - r * 0.2, r * 0.12, fill=b)
    c.circle(x + r * 0.35, y - r * 0.2, r * 0.12, fill=b)
    c.d.arc(c.S(x - r * 0.45, y + r * 0.15, x + r * 0.45, y + r * 0.75), 200, 340, fill=g(b), width=int(3 * SS))


def cam_icon(c, x, y, b, rec=0.0):
    c.rrect(x - 85, y - 55, x + 85, y + 55, 16, fill=0, out=b, w=5)
    c.circle(x, y, 34, fill=0, out=b, w=5)
    c.circle(x, y, 12, fill=b * 0.6)
    c.rrect(x + 40, y - 80, x + 75, y - 55, 6, fill=0, out=b, w=4)
    for dx in (-50, 0, 50):
        c.line([(x, y + 55), (x + dx, GROUND)], b * 0.8, 4)
    if rec > 0:
        c.circle(x - 55, y - 32, 9, fill=rec)
        c.text(x - 28, y - 32, "REC", 16, rec, anchor="lm")


def aura_meter(c, t, val, b=1.0, x=830, y=640):
    if b <= 0.01:
        return
    counter(c, x, y, "AURA", f"{int(val)}", b, 84)


def aura_at(t):
    v = 0
    for st in (7.96, 9.22, 10.92, 12.38):
        v += 10 * eo(prog(t, st, 0.4))
    return v


def checkbox(c, x, y, k, b):
    c.rrect(x - 22, y - 22, x + 22, y + 22, 8, fill=b * k, out=b, w=4)
    if k > 0.5:
        c.line([(x - 10, y), (x - 2, y + 9), (x + 12, y - 10)], 0, 5)




# ---------------------------------------------------------------- extra assets (locked-in)
def lock(c, cx, cy, s, b, closed=1.0):
    lift = 34 * s * (1 - closed)
    c.d.arc(c.S(cx - 42 * s, cy - 92 * s - lift, cx + 42 * s, cy - 8 * s - lift), 180, 360, fill=g(b), width=int(10 * s * SS))
    c.line([(cx - 42 * s, cy - 50 * s - lift), (cx - 42 * s, cy - 10 * s)], b, 10 * s)
    c.line([(cx + 42 * s, cy - 50 * s - lift), (cx + 42 * s, cy - 10 * s - lift)], b, 10 * s)
    c.rrect(cx - 62 * s, cy - 14 * s, cx + 62 * s, cy + 86 * s, 16 * s, fill=b)
    c.circle(cx, cy + 26 * s, 12 * s, fill=0)
    c.rrect(cx - 5 * s, cy + 30 * s, cx + 5 * s, cy + 56 * s, 3, fill=0)


def pie(c, cx, cy, r, frac, b):
    if frac <= 0.005 or b <= 0.01:
        return
    if frac >= 0.995:
        c.circle(cx, cy, r, fill=b)
        return
    c.d.pieslice(c.S(cx - r, cy - r, cx + r, cy + r), -90, -90 + 360 * frac, fill=g(b))


def wedge(c, cx, cy, r, a0, a1, b):
    c.d.pieslice(c.S(cx - r, cy - r, cx + r, cy + r), a0, a1, fill=g(b))


def phone_flat(c, cx, cy, b, lit=0.0):
    c.rrect(cx - 46, cy - 20, cx + 46, cy + 20, 8, fill=b * lit, out=b, w=4)


def hand(c, cx, cy, s, b):
    c.rrect(cx - 40 * s, cy - 30 * s, cx + 40 * s, cy + 40 * s, 18 * s, fill=b)
    for k in range(4):
        x = cx - 30 * s + k * 20 * s
        c.rrect(x - 8 * s, cy - 78 * s + abs(k - 1.5) * 8 * s, x + 8 * s, cy - 20 * s, 8 * s, fill=b)
    c.rrect(cx + 34 * s, cy - 18 * s, cx + 62 * s, cy + 10 * s, 12 * s, fill=b)


def timer_ring(c, cx, cy, r, frac, label, b=1.0):
    c.circle(cx, cy, r, fill=0, out=b * 0.35, w=10)
    if frac > 0.005:
        c.d.arc(c.S(cx - r, cy - r, cx + r, cy + r), -90, -90 + 360 * frac, fill=g(b), width=int(12 * SS))
    c.text(cx, cy, label, 84, b)




# ---------------------------------------------------------------- extra assets (mid)
def bell(c, x0, x1, base, h, b, upto=1.0):
    pts = []
    n = 60
    for i in range(int(n * upto) + 1):
        u = i / n
        x = lerp(x0, x1, u)
        y = base - h * math.exp(-((u - 0.5) ** 2) / (2 * 0.15 ** 2))
        pts.append((x, y))
    if len(pts) > 1:
        c.line(pts, b, 5)


def blindfold(c, cx, base, s=1.0, k=1.0):
    if k <= 0:
        return
    hy = base - 178 * s
    w = 40 * s * k
    c.rrect(cx - w, hy - 12 * s, cx + w, hy + 8 * s, 6 * s, fill=0)
    if k > 0.9:
        c.line([(cx + 36 * s, hy), (cx + 58 * s, hy + 22 * s)], 0.0, 6)


def stairs(c, x0, base, n, sw, sh, b, lit=None):
    for i in range(n):
        bb = b * (lit[i] if lit else 1.0)
        x = x0 + i * sw
        y = base - (i + 1) * sh
        c.line([(x, y + sh), (x, y), (x + sw, y)], bb, 5)


def gauge(c, cx, cy, r, ang, b, label=""):
    c.d.arc(c.S(cx - r, cy - r, cx + r, cy + r), 180, 360, fill=g(b * 0.6), width=int(6 * SS))
    for k in range(11):
        a = math.pi + k * math.pi / 10
        c.line([(cx + math.cos(a) * r * 0.85, cy + math.sin(a) * r * 0.85),
                (cx + math.cos(a) * r * 0.97, cy + math.sin(a) * r * 0.97)], b * 0.5, 3)
    a = math.pi + ang * math.pi
    c.line([(cx, cy), (cx + math.cos(a) * r * 0.8, cy + math.sin(a) * r * 0.8)], b, 6)
    c.circle(cx, cy, 12, fill=b)
    if label:
        c.text(cx, cy + 45, label, 20, b * 0.6, track=6)


CAR_X = [112 + i * 95 for i in range(10)]




# ---------------------------------------------------------------- extra assets (your-friend)
FRIENDS_X = [160, 350, 540, 730, 920]


def friends(c, t, b=1.0, s=0.75, start=0.0, xs=FRIENDS_X):
    for i, x in enumerate(xs):
        a = prog(t, start + i * 0.06, 0.25) * b
        person(c, x, GROUND - 40, s, a)


def typing_dots(c, cx, cy, t, b):
    c.rrect(cx - 80, cy - 40, cx + 80, cy + 40, 40, fill=0, out=b, w=4)
    for k in range(3):
        ph = (math.sin(t * 6 - k * 0.9) + 1) / 2
        c.circle(cx - 36 + k * 36, cy - 4 * ph, 10, fill=b * lerp(0.4, 1.0, ph))


def bracket(c, x0, x1, y, b):
    c.line([(x0, y + 24), (x0, y), (x1, y), (x1, y + 24)], b, 4)


def door(c, cx, base, b, op=0.0, glow=0.0):
    w, h = 170, 330
    c.rrect(cx - w / 2, base - h, cx + w / 2, base, 8, fill=0, out=b, w=5)
    if op > 0.02:
        if glow > 0:
            c.rrect(cx - w / 2 + 8, base - h + 8, cx + w / 2 - 8, base - 4, 4, fill=0.25 * glow)
        ow = (w - 10) * (1 - op * 0.85)
        c.poly([(cx - w / 2 + 4, base - h + 4), (cx - w / 2 + 4 + ow, base - h + 4 + 30 * op),
                (cx - w / 2 + 4 + ow, base - 4 - 30 * op), (cx - w / 2 + 4, base - 4)], fill=0, out=b, w=4)
    else:
        c.circle(cx + w / 2 - 28, base - h / 2, 8, fill=b)


def chat_line(c, x, y, wd, b, lab="", right=False, hi=0.0):
    x0 = x - wd if right else x
    fill = lerp(0.25, 1.0, hi) * b
    c.rrect(x0, y - 24, x0 + wd, y + 24, 24, fill=fill)
    if lab:
        c.d.text(((x0 + wd / 2) * SS, y * SS), lab, font=font("segoeuib.ttf", 24), fill=0, anchor="mm")




# ---------------------------------------------------------------- extra assets (doubters)
DOUBTERS = [(170, 1000), (330, 920), (750, 920), (910, 1000)]


def doubters_row(c, t, b=0.45, bubbles=1.0, start=-1.0, texts=("QUIT", "ALL TALK", "BROKE", "NO WAY")):
    for i, (x, base) in enumerate(DOUBTERS):
        a = prog(t, start + i * 0.05, 0.25) * b
        person(c, x, base, 0.62, a)
        if bubbles > 0.02 and a > 0:
            s = bubbles
            c.rrect(x - 70 * s, base - 260 - 30 * s, x + 70 * s, base - 260 + 30 * s, 26 * s, fill=0, out=a * 1.6, w=3)
            if s > 0.3:
                c.text(x, base - 260, texts[i], 20 * s, min(1, a * 1.6))


def check_badge(c, cx, cy, s, b=1.0, label="CORRECT"):
    if s <= 0.02:
        return
    w = 150 * s
    c.rrect(cx - w, cy - 32 * s, cx + w, cy + 32 * s, 32 * s, fill=b)
    c.circle(cx - w + 32 * s, cy, 20 * s, fill=0)
    c.line([(cx - w + 22 * s, cy), (cx - w + 30 * s, cy + 8 * s), (cx - w + 44 * s, cy - 10 * s)], b, 5 * s)
    c.d.text(((cx + 18 * s) * SS, cy * SS), label, font=font("segoeuib.ttf", 30 * s), fill=0, anchor="mm")


def flag(c, x, base, s, b):
    c.line([(x, base), (x, base - 260 * s)], b, 6)
    c.poly([(x, base - 255 * s), (x + 150 * s, base - 220 * s), (x, base - 170 * s)], fill=b)


def tomb(c, cx, base, s, b, label=""):
    c.rrect(cx - 60 * s, base - 150 * s, cx + 60 * s, base, 50 * s, fill=0, out=b, w=4)
    c.rrect(cx - 60 * s, base - 80 * s, cx + 60 * s, base, 0, fill=0, out=b, w=4)
    c.rrect(cx - 56 * s, base - 84 * s, cx + 56 * s, base - 76 * s, 0, fill=0)
    if label:
        c.text(cx, base - 85 * s, label, 15 * s, b, track=2)


def laptop(c, cx, cy, s, b):
    c.rrect(cx - 170 * s, cy - 120 * s, cx + 170 * s, cy + 90 * s, 14 * s, fill=0, out=b, w=5)
    c.poly([(cx - 200 * s, cy + 100 * s), (cx + 200 * s, cy + 100 * s), (cx + 230 * s, cy + 130 * s), (cx - 230 * s, cy + 130 * s)],
           fill=0, out=b, w=5)


def ball(c, cx, cy, r, b, kind):
    c.circle(cx, cy, r, fill=0, out=b, w=5)
    if kind == 0:      # basketball
        c.line([(cx - r, cy), (cx + r, cy)], b, 3)
        c.line([(cx, cy - r), (cx, cy + r)], b, 3)
    elif kind == 1:    # soccer
        c.poly([(cx, cy - r * 0.35), (cx + r * 0.33, cy - r * 0.1), (cx + r * 0.2, cy + r * 0.3),
                (cx - r * 0.2, cy + r * 0.3), (cx - r * 0.33, cy - r * 0.1)], fill=b)
    else:              # baseball
        c.d.arc(c.S(cx - r * 1.6, cy - r, cx - r * 0.4, cy + r), -40, 40, fill=g(b), width=int(3 * SS))
        c.d.arc(c.S(cx + r * 0.4, cy - r, cx + r * 1.6, cy + r), 140, 220, fill=g(b), width=int(3 * SS))


def cloud(c, cx, cy, s, b):
    for (dx, dy, r) in [(-50, 10, 40), (0, -15, 55), (55, 10, 42), (0, 25, 45)]:
        c.circle(cx + dx * s, cy + dy * s, r * s, fill=b)


def said_card(c, t, st, text, b=1.0):
    a = prog(t, st, 0.25) * b
    if a <= 0:
        return
    c.text(540, 640, "THEY SAID:", 22, 0.6 * a, track=8)
    pill(c, 540, 710, text, 40, a, pop(t, st, 0.35), solid=False)


def tally(c, t, n, b=1.0):
    c.text(540, 1290, f"PREDICTIONS CORRECT  {n}/6", 26, b, track=4)


CARDS = [(5.97, 7.36), (8.38, 10.72), (12.32, 17.36), (18.34, 22.9), (23.87, 27.14), (28.13, 32.82)]


def n_correct(t):
    return sum(1 for (_, k) in CARDS if t >= k)




# ---------------------------------------------------------------- extra assets (gonna-die)
def ecg(c, x0, x1, y, t, b, flat=0.0, speed=260):
    pts = []
    for x in np.arange(x0, x1, 4):
        u = ((x - x0) - t * speed) % 300
        if flat < 1 and 120 < u < 170:
            k = (u - 120) / 50
            if k < 0.2:
                dy = -k / 0.2 * 30
            elif k < 0.4:
                dy = -30 + (k - 0.2) / 0.2 * 130
            elif k < 0.6:
                dy = 100 - (k - 0.4) / 0.2 * 150
            else:
                dy = -50 + (k - 0.6) / 0.4 * 50
            dy *= (1 - flat)
        else:
            dy = 0
        pts.append((x, y - dy * 0.8))
    c.line(pts, b, 4)


def hourglass(c, cx, cy, s, b, t, sand=0.5):
    w, h = 90 * s, 150 * s
    c.line([(cx - w, cy - h), (cx + w, cy - h)], b, 8)
    c.line([(cx - w, cy + h), (cx + w, cy + h)], b, 8)
    c.poly([(cx - w * 0.85, cy - h + 10), (cx + w * 0.85, cy - h + 10), (cx + 8, cy), (cx + w * 0.85, cy + h - 10),
            (cx - w * 0.85, cy + h - 10), (cx - 8, cy)], fill=0, out=b, w=5)
    top = 1 - sand
    if top > 0.02:
        ty = cy - h * 0.8 * top
        c.poly([(cx - w * 0.75 * top, cy - 8 - (h - 20) * top + 0), (cx + w * 0.75 * top, cy - 8 - (h - 20) * top),
                (cx + 4, cy - 6), (cx - 4, cy - 6)], fill=b * 0.8)
    if sand > 0.02:
        c.poly([(cx - w * 0.8, cy + h - 12), (cx + w * 0.8, cy + h - 12), (cx, cy + h - 12 - (h - 30) * sand)], fill=b * 0.8)
    c.line([(cx, cy), (cx, cy + h - 14)], b * 0.6 * (0.5 + 0.5 * math.sin(t * 20)), 2)


GX0, GY0, CW, CH = 150, 560, 15.0, 8.75


def week_grid(c, t, used_rows, b=1.0, lit_after=None, max_rows=80):
    for r in range(max_rows):
        y = GY0 + r * CH
        for k in range(52):
            x = GX0 + k * CW
            if r < used_rows:
                c.d.rectangle(c.S(x, y, x + CW - 3, y + CH - 2), fill=g(b))
            elif lit_after is not None and r * 52 + k < lit_after:
                c.d.rectangle(c.S(x, y, x + CW - 3, y + CH - 2), fill=g(0.75 * b))
            else:
                c.d.rectangle(c.S(x, y, x + CW - 3, y + CH - 2), outline=g(0.38 * b), width=1)


def send_btn(c, cx, cy, s, b, pressed=0.0):
    c.rrect(cx - 90 * s, cy - 34 * s, cx + 90 * s, cy + 34 * s, 34 * s, fill=b * pressed, out=b, w=4)
    c.d.text((cx * SS, cy * SS), "SEND", font=font("segoeuib.ttf", 30 * s), fill=0 if pressed > 0.5 else g(b), anchor="mm")


def ticket(c, cx, cy, s, b):
    c.rrect(cx - 110 * s, cy - 55 * s, cx + 110 * s, cy + 55 * s, 12 * s, fill=0, out=b, w=4)
    dashline(c, cx + 50 * s, cy - 50 * s, cx + 50 * s, cy + 50 * s, b * 0.6, 3, 8)
    plane(c, cx - 30 * s, cy, 1.0 * s, b)


def paper(c, cx, cy, w, h, b, label=""):
    c.rrect(cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2, 6, fill=0, out=b, w=4)
    if label:
        c.text(cx, cy, label, max(8, min(44, w / max(1, len(label)) * 1.6)), b)




# ---------------------------------------------------------------- extra assets (carry-the-fire)
def flame(c, cx, base, s, b, t, seed=0.0):
    if s <= 0.02 or b <= 0.01:
        return
    fl = 1 + 0.08 * math.sin(t * 13 + seed) + 0.05 * math.sin(t * 7.3 + seed * 2)
    sway = 6 * s * math.sin(t * 5 + seed)
    pts = []
    for i in range(41):
        a = math.pi * 2 * i / 40
        x = math.sin(a) * 30 * s
        y = -math.cos(a) * 30 * s
        if y < 0:
            k = -y / (30 * s)
            x *= (1 - k) * 0.95 + 0.05
            y = y * 2.6 * fl
            x += sway * k
        pts.append((cx + x, base - 30 * s + y))
    c.poly(pts, fill=b)
    inner = []
    for (x, y) in pts:
        inner.append((cx + (x - cx) * 0.45, base - 30 * s + (y - (base - 30 * s)) * 0.5 + 8 * s))
    c.poly(inner, fill=0)


def candle(c, cx, base, h, b, lit, t, seed=0.0):
    c.rrect(cx - 34, base - h, cx + 34, base, 8, fill=0, out=b, w=5)
    c.line([(cx, base - h), (cx, base - h - 18)], b, 4)
    if lit > 0:
        flame(c, cx, base - h - 10, 1.0 * lit, lit, t, seed)


def ghost(c, cx, base, s, b):
    """A faint dashed-outline person: someone who's gone."""
    if b <= 0.01:
        return
    hy = base - 178 * s
    for k in range(0, 20, 2):
        a0, a1 = 2 * math.pi * k / 20, 2 * math.pi * (k + 1) / 20
        c.line([(cx + 34 * s * math.cos(a0), hy + 34 * s * math.sin(a0)),
                (cx + 34 * s * math.cos(a1), hy + 34 * s * math.sin(a1))], b, 4)
    x0, x1, y0, y1 = cx - 52 * s, cx + 52 * s, base - 128 * s, base + 40 * s
    dashline(c, x0, y0 + 40 * s, x0, y1, b, 4, 12)
    dashline(c, x1, y0 + 40 * s, x1, y1, b, 4, 12)
    c.d.arc(c.S(x0, y0, x1, y0 + 92 * s), 180, 360, fill=g(b), width=int(4 * SS))


def lying(c, cx, base, s, b):
    c.circle(cx - 150 * s, base - 34 * s, 34 * s, fill=b)
    c.rrect(cx - 110 * s, base - 80 * s, cx + 160 * s, base, 40 * s, fill=b)


def sunrise(c, cx, horizon, r, k, b):
    y = horizon + r - 2 * r * eo(k) * 0.55
    c.d.pieslice(c.S(cx - r, y - r, cx + r, y + r), 180, 360, fill=g(b))
    for j in range(9):
        a = math.pi + j * math.pi / 8
        if math.sin(a) > -0.05:
            continue
        c.line([(cx + math.cos(a) * (r + 20), y + math.sin(a) * (r + 20)),
                (cx + math.cos(a) * (r + 20 + 40 * k), y + math.sin(a) * (r + 20 + 40 * k))], b * 0.8, 4)
    c.rrect(60, horizon, 1020, horizon + 200, 0, fill=0)


def rain(c, t, b, x0=80, x1=1000, y0=480, y1=1250):
    for i in range(40):
        x = x0 + ((i * 97) % (x1 - x0))
        y = y0 + ((i * 53 + t * 900) % (y1 - y0))
        c.line([(x, y), (x - 14, y + 40)], b * 0.45, 3)


STARS = [(140, 560), (260, 700), (400, 540), (520, 640), (700, 560), (860, 680), (960, 540), (330, 860), (780, 820), (620, 900)]




# ---------------------------------------------------------------- COLOR add-on
# Drawings stay on the grayscale canvas (rendered as warm white on a navy gradient);
# anything drawn inside `with c.col("gold"):` goes to a colour layer instead.
COLORS = {
    "gold": (255, 196, 64), "red": (255, 82, 96), "blue": (92, 170, 255),
    "green": (84, 222, 140), "purple": (182, 128, 255), "pink": (255, 128, 190),
}
BG_TOP = np.array([18, 20, 46], dtype=np.float32)
BG_BOT = np.array([5, 6, 16], dtype=np.float32)
FG = np.array([250, 246, 236], dtype=np.float32)
SPOT_COL = np.array([255, 214, 160], dtype=np.float32)
CAP_BIG = "gold"           # colour of ^BIG caption words
RING_COL = "gold"          # colour of highlight rings


class _ColCtx:
    def __init__(self, c, name):
        self.c, self.name = c, name

    def __enter__(self):
        c = self.c
        if self.name not in c.layers:
            im = Image.new("L", (W * SS, H * SS), 0)
            c.layers[self.name] = (im, ImageDraw.Draw(im))
        self.prev = (c.im, c.d)
        c.im, c.d = c.layers[self.name]
        return c

    def __exit__(self, *a):
        self.c.im, self.c.d = self.prev


def _cv_init(self):
    self.im = Image.new("L", (W * SS, H * SS), 0)
    self.d = ImageDraw.Draw(self.im)
    self.gl = None
    self.layers = {}


Cv.__init__ = _cv_init
Cv.col = lambda self, name: _ColCtx(self, name)


# ---------------------------------------------------------------- extra assets (pbb-walang-ambag)
def medal(c, cx, cy, s, b=1.0, text=""):
    if s <= 0.02:
        return
    with c.col("red"):
        c.poly([(cx - 40 * s, cy - 150 * s), (cx - 8 * s, cy - 150 * s), (cx + 6 * s, cy - 40 * s), (cx - 22 * s, cy - 40 * s)], fill=b)
        c.poly([(cx + 40 * s, cy - 150 * s), (cx + 8 * s, cy - 150 * s), (cx - 6 * s, cy - 40 * s), (cx + 22 * s, cy - 40 * s)], fill=b * 0.8)
    with c.col("gold"):
        c.circle(cx, cy, 52 * s, fill=b)
        c.circle(cx, cy, 38 * s, fill=0, out=b, w=4 * s)
        sparkle(c, cx, cy, 22 * s, b)
    if text:
        with c.col("red"):
            pill(c, cx, cy + 90 * s, text, 22 * s, b, 1.0)


def eye_logo(c, cx, cy, s, b):
    with c.col("purple"):
        c.rrect(cx - 60 * s, cy - 30 * s, cx + 60 * s, cy + 30 * s, 30 * s, fill=0, out=b, w=5)
        c.circle(cx, cy, 18 * s, fill=b)


def bb_house(c, cx, base, s, b):
    c.poly([(cx - 220 * s, base - 260 * s), (cx, base - 420 * s), (cx + 220 * s, base - 260 * s)], fill=0, out=b, w=5)
    c.rrect(cx - 190 * s, base - 262 * s, cx + 190 * s, base, 6, fill=0, out=b, w=5)
    c.rrect(cx - 40 * s, base - 120 * s, cx + 40 * s, base, 6, fill=0, out=b * 0.7, w=4)
    eye_logo(c, cx, base - 190 * s, 1.0 * s, b)


def rack(c, cx, base, b, t):
    c.line([(cx - 200, base - 330), (cx + 200, base - 330)], b, 6)
    c.line([(cx - 190, base - 330), (cx - 190, base)], b, 5)
    c.line([(cx + 190, base - 330), (cx + 190, base)], b, 5)
    cols = ["blue", "pink", "green", "gold"]
    for k in range(4):
        x = cx - 140 + k * 95
        sw = math.sin(t * 2 + k) * 4
        c.line([(x, base - 330), (x + sw, base - 300)], b, 3)
        with c.col(cols[k]):
            c.poly([(x - 40 + sw, base - 295), (x + 40 + sw, base - 295), (x + 55 + sw, base - 265), (x + 38 + sw, base - 255),
                    (x + 36 + sw, base - 170), (x - 36 + sw, base - 170), (x - 38 + sw, base - 255), (x - 55 + sw, base - 265)], fill=b * 0.9)


def ballot_box(c, cx, base, b):
    c.rrect(cx - 110, base - 170, cx + 110, base, 12, fill=0, out=b, w=5)
    c.rrect(cx - 60, base - 176, cx + 60, base - 162, 6, fill=b)
    c.text(cx, base - 85, "VOTE", 30, b, track=8)


def tear(c, x, y, s, b):
    with c.col("blue"):
        c.poly([(x, y - 18 * s), (x + 9 * s, y), (x, y + 10 * s), (x - 9 * s, y)], fill=b)
        c.circle(x, y + 2 * s, 9 * s, fill=b)


def chair(c, cx, base, b):
    c.rrect(cx - 90, base - 120, cx + 90, base - 90, 10, fill=b * 0.6)
    c.rrect(cx + 60, base - 300, cx + 90, base - 100, 10, fill=b * 0.6)
    c.line([(cx - 80, base - 90), (cx - 80, base)], b * 0.6, 6)
    c.line([(cx + 75, base - 90), (cx + 75, base)], b * 0.6, 6)


def tv(c, cx, cy, b, inner=None):
    c.rrect(cx - 170, cy - 110, cx + 170, cy + 110, 16, fill=0, out=b, w=5)
    with c.col("blue"):
        c.rrect(cx - 150, cy - 92, cx + 150, cy + 92, 10, fill=0.25 * b)
    c.line([(cx - 60, cy + 150), (cx, cy + 112), (cx + 60, cy + 150)], b, 4)
    if inner:
        inner(c)


def weight(c, cx, cy, s, b, label=""):
    with c.col("gold"):
        c.poly([(cx - 90 * s, cy + 60 * s), (cx + 90 * s, cy + 60 * s), (cx + 60 * s, cy - 50 * s), (cx - 60 * s, cy - 50 * s)], fill=b)
        c.rrect(cx - 30 * s, cy - 80 * s, cx + 30 * s, cy - 50 * s, 10 * s, fill=0, out=b, w=6 * s)
        if label:
            c.d.text((cx * SS, (cy + 12 * s) * SS), label, font=font("segoeuib.ttf", 22 * s), fill=0, anchor="mm")


def quote_card(c, cx, cy, w, h, lines, who, b, col="purple", size=34):
    with c.col(col):
        c.rrect(cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2, 22, fill=0, out=b, w=5)
        c.text(cx - w / 2 + 40, cy - h / 2 + 46, "“", 90, b, anchor="lm")
    for j, ln in enumerate(lines):
        c.text(cx, cy - (len(lines) - 1) * size * 0.65 + j * size * 1.3, ln, size, b)
    if who:
        c.text(cx, cy + h / 2 - 34, who, 20, 0.7 * b, track=4)


EYES_PB = [(200, 620), (880, 640), (140, 820), (940, 840), (260, 1010), (820, 1020), (330, 470), (750, 480)]



# ---------------------------------------------------------------- captions
# One caption per line; tokens map 1:1 onto the voiceover's words (words.json, from speech-to-text).
CAPTIONS = [
    "Imagine wearing a medal that says",
    "\"Pinaka ^walang ^ambag.\"",
    "The one who contributed the *least.*",
    "In front of the whole *country.*",
    "That's what happened to ^Daniela ^Stranner",
    "on Pinoy Big Brother Collab Edition 3.0.",
    "After a *streetwear* selling task,",
    "her fellow housemates voted her and Eugene Reggio",
    "as the ones who contributed the ^least.",
    "And they had to wear the ^medal.",
    "In the confession room,",
    "Daniela *broke* down.",
    "\"I did all of that because I wanna help everybody,",
    "yet I'm the one who's ^carrying this.\"",
    "Her biggest *worry?*",
    "Her ^family.",
    "She said she came in to prove herself",
    "and make her parents ^proud.",
    "Big Brother said it was never meant to humiliate her.",
    "But even the very first Big Winner,",
    "^Nene ^Tamayo, spoke up.",
    "\"A ^task is different from public ^shaming.\"",
    "And she has a point.",
    "^Feedback tells you what was wrong with what you *did.*",
    "^Shaming makes you feel like something is wrong with *you.*",
    "So before you comment,",
    "before you *laugh,*",
    "ask yourself:",
    "am I ^helping,",
    "or just adding ^weight?",
    "Nobody contributes ^nothing.",
    "Sometimes,",
    "it's just not *seen.*",
]
CENSOR = False      # True -> f*cking / sh*t in the captions (the voice is unchanged)
_CENS = {"fucking": "f*cking", "fuck": "f*ck", "shit": "sh*t", "damn": "d*mn", "motherfuckers": "m*therf*ckers",
         "goddamn": "godd*mn", "bullshit": "bullsh*t", "hell": "h*ll", "tempting-ass": "tempting-*ss", "shitty": "sh*tty",
         "fucked": "f*cked", "deep-ass": "deep-*ss", "dumbass": "dumb*ss", "ass.": "*ss.", "bullshitting": "bullsh*tting"}
HERE = os.path.dirname(os.path.abspath(__file__))
WT = __import__("json").load(open(os.path.join(HERE, "words.json"), encoding="utf-8"))


def _norm(s):
    return "".join(ch for ch in s.lower() if ch.isalnum() or ch in "$'-")


def build_captions():
    caps, idx = [], 0
    for txt in CAPTIONS:
        words = []
        for tk in txt.split():
            raw = tk.strip("*^")
            if _norm(raw) != _norm(WT[idx][2]):
                raise ValueError(f"caption '{raw}' != voice '{WT[idx][2]}' at {WT[idx][0]}")
            st = WT[idx][0]
            idx += 1
            sty = "i" if tk.startswith("*") else ("b" if tk.startswith("^") else "n")
            if CENSOR:
                core = raw.rstrip(".,?!")
                if core.lower() in _CENS:
                    raw = _CENS[core.lower()] + raw[len(core):]
            words.append((raw.upper() if sty == "b" else raw, st, sty))
        caps.append(words)
    assert idx == len(WT), f"{len(WT) - idx} voice words not captioned"
    starts = [cw[0][1] for cw in caps]
    out = []
    for i, cw in enumerate(caps):
        end = starts[i + 1] - 0.07 if i + 1 < len(caps) else DUR
        out.append((cw[0][1] - 0.05, end, cw))
    return out


CAPS = build_captions()
CAP_SIZE, CAP_Y, CAP_LH, CAP_MAXW = 60, 300, 80, 900
CAP_STY = {"n": ("segoeuib.ttf", 60), "i": ("georgiai.ttf", 66), "b": ("segoeuib.ttf", 96)}


def put_word(c, x, base_y, wd, f, b, blur):
    if b <= 0.01:
        return
    if blur < 0.4:
        c.d.text((x * SS, base_y * SS), wd, font=f, fill=g(b), anchor="ls")
        return
    pad = int(blur * 3 + 6) * SS
    l, tp, r, bt = f.getbbox(wd, anchor="ls")
    w, h = int(r - l + 2 * pad), int(bt - tp + 2 * pad)
    tmp = Image.new("L", (w, h), 0)
    ImageDraw.Draw(tmp).text((pad - l, pad - tp), wd, font=f, fill=g(b), anchor="ls")
    tmp = tmp.filter(ImageFilter.GaussianBlur(blur * SS))
    ox, oy = int(x * SS + l - pad), int(base_y * SS + tp - pad)
    box = (ox, oy, ox + w, oy + h)
    reg = c.im.crop(box)
    c.im.paste(ImageChops.lighter(reg, tmp), box)


def draw_caption(c, t, fade=1.0):
    for (a, e, words) in CAPS:
        if not (a <= t < e):
            continue
        space = font("segoeuib.ttf", 60).getlength(" ") / SS
        items = []
        for (wd, st, sty) in words:
            fn, sz = CAP_STY[sty]
            items.append((wd, st, sty, sz, font(fn, sz).getlength(wd) / SS))
        lines, cur, cw = [], [], 0
        for itm in items:
            add = itm[4] + (space if cur else 0)
            if cur and cw + add > CAP_MAXW:
                lines.append((cur, cw))
                cur, cw = [], 0
                add = itm[4]
            cur.append(itm)
            cw += add
        if cur:
            lines.append((cur, cw))
        lhs = [max(it[3] for it in ln) * 1.22 for ln, _ in lines]
        top = CAP_Y - sum(lhs) / 2
        q = prog(t, e - 0.16, 0.16) if e < DUR else 0.0
        for (ln, lw), lh in zip(lines, lhs):
            x = 540 - lw / 2
            base = top + lh * 0.8
            for (wd, st, sty, sz, wdt) in ln:
                p = prog(t, st, 0.24)
                if p > 0:
                    k = eo(p)
                    b = lerp(0.3, 1.0, k) * min(p * 3, 1) * fade * (1 - q)
                    blur = (1 - k) * 9 + q * 9
                    fn, _ = CAP_STY[sty]
                    if sty == "b":
                        sc = 1 + 0.35 * (1 - eob(prog(t, st, 0.35)))
                        f = font(fn, int(sz * sc))
                        ww = f.getlength(wd) / SS
                        with c.col(CAP_BIG):
                            put_word(c, x + (wdt - ww) / 2, base + (sc - 1) * sz * 0.3, wd, f, b, blur)
                    else:
                        put_word(c, x, base + (1 - k) * 10, wd, font(fn, sz), b, blur)
                x += wdt + space
            top += lh
        return



# ---------------------------------------------------------------- scenes
def sc1(c, t):  # 0 - 6.79  imagine wearing a medal that says "pinaka walang ambag", in front of the nation
    ground(c)
    person(c, 540, GROUND - 40, 1.1, 1.0)
    s = eob(prog(t, 1.82, 0.5))
    drop = lerp(-300, 0, eo(prog(t, 1.82, 0.5)))
    medal(c, 540, GROUND - 120 + drop, 0.9 * s, 1.0)
    if t >= 3.36:
        with c.col("red"):
            pill(c, 540, 760, "PINAKA WALANG AMBAG", 34, 1.0, pop(t, 3.36))
    for i, (x, y) in enumerate(EYES_PB):
        eye(c, x, y + 200, 0.8 * pop(t, 4.92 + i * 0.09, 0.3), 1.0, 1.0)


def sc2(c, t):  # 6.79 - 11.63  that's what happened to Daniela Stranner on PBB Collab Edition 3.0
    ground(c)
    bb_house(c, 540, GROUND, 1.0, prog(t, 8.6, 0.4) * 0.8 + 0.2)
    with c.col("purple"):
        pill(c, 540, 1300, "PBB COLLAB EDITION 3.0", 30, 1.0, pop(t, 9.38))
    pill(c, 540, 700, "DANIELA STRANNER", 36, 1.0, pop(t, 7.58))
    c.text(540, 770, "EPISODE: DEC 1, 2026", 20, 0.6 * prog(t, 8.0, 0.3), track=5)


def sc3(c, t):  # 11.63 - 19.6  the streetwear task, the vote, "pinaka walang ambag"
    ground(c)
    if t < 14.02:
        rack(c, 540, GROUND, 1.0, t)
        for k in range(3):
            s = pop(t, 12.9 + k * 0.2, 0.3)
            if s > 0.02:
                with c.col("green"):
                    pill(c, 360 + k * 180, 760, "SOLD", 26, 1.0, s)
        return
    ballot_box(c, 300, GROUND, 1.0)
    for k in range(6):
        p = prog(t, 14.1 + k * 0.22, 0.45)
        if 0 < p < 1:
            c.rrect(260 + (k % 3) * 20, lerp(700, GROUND - 175, eio(p)) - 18, 300 + (k % 3) * 20, lerp(700, GROUND - 175, eio(p)) + 18, 3, fill=0, out=1.0, w=3)
    for (x, name, st) in ((640, "DANIELA", 15.98), (860, "EUGENE", 16.46)):
        a = prog(t, st, 0.3)
        if a > 0:
            person(c, x, GROUND - 40, 0.85, a)
            c.text(x, GROUND + 50, name, 20, 0.8 * a, track=5)
    if t >= 17.82:
        with c.col("red"):
            pill(c, 750, 860, "PINAKA WALANG AMBAG", 30, 1.0, pop(t, 17.82))


def sc4(c, t):  # 19.6 - 22.2  and they had to wear the medal
    ground(c)
    for (x, name) in ((400, "DANIELA"), (700, "EUGENE")):
        person(c, x, GROUND - 40, 1.0, 1.0)
        c.text(x, GROUND + 50, name, 20, 0.8, track=5)
        s = eob(prog(t, 20.4 + (0.15 if x > 500 else 0), 0.45))
        medal(c, x, GROUND - 110 + lerp(-200, 0, eo(prog(t, 20.4, 0.45))), 0.75 * s, 1.0)


def sc5(c, t):  # 22.2 - 30.21  the confession room: she cried; "yet I'm the one who's carrying this"
    ground(c)
    chair(c, 540, GROUND, 1.0)
    person(c, 520, GROUND - 90, 0.95, 1.0)
    if t > 23.32:
        for k in range(2):
            p = ((t - 23.32 - k * 0.6) % 1.4) / 1.4
            tear(c, 545, GROUND - 90 - 168 + p * 80, 1.0, 1.0 - p)
    c.text(540, 720, "CONFESSION ROOM", 22, 0.6 * prog(t, 22.3, 0.3), track=7)
    ws = pop(t, 28.7, 0.45)
    if ws > 0.02:
        weight(c, 520, GROUND - 400 + 30 * math.sin(prog(t, 28.7, 0.5) * math.pi), 1.1 * ws, 1.0, "MEDAL")


def sc6(c, t):  # 30.21 - 37.7  her biggest worry: her family; make her parents proud
    ground(c)

    def inner(c2):
        person(c2, 800, 1000, 0.5, 0.9)
        with c2.col("gold"):
            c2.circle(800, 975, 14, fill=0.9 * pop(t, 30.3, 0.3))
    tv(c, 800, 960, 1.0, inner)
    for x in (230, 380):
        person(c, x, GROUND - 40, 0.8, prog(t, 31.94, 0.3) * 0.85)
    c.rrect(170, GROUND - 110, 440, GROUND - 40, 20, fill=0, out=0.6 * prog(t, 31.94, 0.3), w=4)
    c.text(305, GROUND + 50, "FAMILY", 22, 0.7 * prog(t, 31.94, 0.3), track=7)
    s = pop(t, 35.88, 0.4)
    if s > 0.02:
        bubble(c, 305, 760, 240 * s, 100 * s, 1.0, 320, 860)
        with c.col("gold"):
            c.text(305, 760, "PROUD?", 36 * s, 1.0)


def sc7(c, t):  # 37.7 - 44.6  Kuya's side; Nene Tamayo speaks
    if t < 40.9:
        eye_logo(c, 540, 760, 1.6, 1.0)
        c.text(540, 860, "BIG BROTHER", 24, 0.7, track=8)
        s = pop(t, 39.08, 0.35)
        if s > 0.02:
            with c.col("purple"):
                c.rrect(540 - 330 * s, 960 - 70 * s, 540 + 330 * s, 960 + 70 * s, 30, fill=0, out=1.0, w=5)
            c.text(540, 960, "NOT MEANT TO HUMILIATE", 30 * s, 1.0)
        return
    ground(c)
    person(c, 540, GROUND - 40, 0.95, 1.0)
    with c.col("gold"):
        trophy(c, 540, 740, 2.2 * pop(t, 41.72, 0.4), 1.0)
    pill(c, 540, 880, "NENE TAMAYO", 34, 1.0, pop(t, 42.46))
    c.text(540, 945, "PBB SEASON 1 BIG WINNER", 20, 0.7 * prog(t, 41.9, 0.3), track=5)


def sc8(c, t):  # 44.6 - 46.85  "iba ang task sa public shaming"
    a = prog(t, 44.6, 0.25)
    with c.col("purple"):
        c.rrect(140, 740, 940, 1160, 26, fill=0, out=a, w=5)
    with c.col("green"):
        pill(c, 380, 880, "TASK", 46, a, pop(t, 44.92))
    c.text(540, 880, "≠", 70, prog(t, 45.24, 0.2))
    with c.col("red"):
        pill(c, 720, 880, "PUBLIC SHAMING", 34, a, pop(t, 45.44))
    c.text(540, 1060, "— NENE TAMAYO", 22, 0.7 * a, track=5)


def sc9(c, t):  # 46.85 - 54.7  feedback points at what you did; shaming at who you are
    ground(c)
    c.line([(540, 680), (540, GROUND)], 0.25, 3)
    fa = prog(t, 48.16, 0.3)
    if fa > 0:
        with c.col("green"):
            pill(c, 290, 700, "FEEDBACK", 34, fa, pop(t, 48.16))
        c.rrect(180, 960, 400, 1120, 14, fill=0, out=fa, w=5)
        c.text(290, 1040, "WHAT YOU DID", 22, fa, track=2)
        k = eo(prog(t, 48.98, 0.5))
        with c.col("green"):
            c.line([(290, 760), (290, lerp(760, 945, k))], fa, 6)
            if k > 0.9:
                c.poly([(290, 955), (276, 930), (304, 930)], fill=fa)
    sa = prog(t, 51.7, 0.3)
    if sa > 0:
        with c.col("red"):
            pill(c, 790, 700, "SHAMING", 34, sa, pop(t, 51.7))
        person(c, 790, GROUND - 40, 0.9, sa)
        c.text(790, GROUND + 50, "YOU", 22, sa, track=8)
        k = eo(prog(t, 52.46, 0.5))
        with c.col("red"):
            c.line([(790, 760), (790, lerp(760, 930, k))], sa, 6)
            if k > 0.9:
                c.poly([(790, 940), (776, 915), (804, 915)], fill=sa)


def sc10(c, t):  # 54.7 - 62.07  before you comment: help, or add weight?
    c.rrect(150, 700, 930, 900, 22, fill=0, out=1.0, w=4)
    c.text(190, 750, "Write a comment...", 26, 0.5, anchor="lm")
    if int(t * 2.5) % 2 == 0:
        c.line([(190, 790), (190, 850)], 1.0, 3)
    s1 = pop(t, 58.83, 0.35)
    if s1 > 0.02:
        with c.col("green"):
            pill(c, 330, 1010, "HELPING", 34, 1.0, s1)
    s2 = pop(t, 60.08, 0.35)
    if s2 > 0.02:
        with c.col("red"):
            pill(c, 750, 1010, "ADDING WEIGHT", 34, 1.0, s2, solid=False)
    ground(c)
    person(c, 750, GROUND - 40, 0.8, prog(t, 60.08, 0.3))
    ws = pop(t, 60.98, 0.4)
    if ws > 0.02:
        weight(c, 750, GROUND - 320, 0.8 * ws, 1.0)


def sc11(c, t):  # 62.07 - end  nobody contributes nothing; sometimes it just isn't seen
    end = 1 - prog(t, TL_END - 0.5, 0.5)
    ground(c, b=0.35 * end)
    person(c, 540, GROUND - 40, 1.1, end)
    flip = prog(t, 63.04, 0.6)
    sx = abs(math.cos(flip * math.pi))
    front = flip < 0.5
    cx, cy = 540, 820
    r = 120
    if sx > 0.03:
        if front:
            with c.col("red"):
                c.d.ellipse(c.S(cx - r * sx, cy - r, cx + r * sx, cy + r), fill=g(0.9 * end))
                if sx > 0.6:
                    c.d.text((cx * SS, cy * SS), "WALANG", font=font("segoeuib.ttf", 30 * sx), fill=0, anchor="mm")
        else:
            with c.col("gold"):
                c.d.ellipse(c.S(cx - r * sx, cy - r, cx + r * sx, cy + r), fill=g(end))
                if sx > 0.6:
                    c.d.text((cx * SS, (cy - 18) * SS), "MAY", font=font("segoeuib.ttf", 34 * sx), fill=0, anchor="mm")
                    c.d.text((cx * SS, (cy + 22) * SS), "AMBAG", font=font("segoeuib.ttf", 34 * sx), fill=0, anchor="mm")
    sp = pop(t, 64.58, 0.6)
    with c.col("gold"):
        for (dx, dy, rr) in [(-190, -60, 26), (180, -90, 20), (-150, 110, 16), (170, 120, 18)]:
            sparkle(c, cx + dx, cy + dy, rr * sp * end, end, rot=t * 0.6)


SCENES = [(0.0, 6.79, sc1), (6.79, 11.63, sc2), (11.63, 19.6, sc3), (19.6, 22.2, sc4), (22.2, 30.21, sc5),
          (30.21, 37.7, sc6), (37.7, 44.6, sc7), (44.6, 46.85, sc8), (46.85, 54.7, sc9), (54.7, 62.07, sc10),
          (62.07, TL_END + 1, sc11)]

CAM_KEYS = [
    (0.0, 1.2, 540, 1040, 0), (1.8, 1.25, 540, 1000, 0.6), (4.8, 1.0, 540, 980, 0.8),
    (6.79, 1.05, 540, 940, 0), (9.0, 1.0, 540, 1000, 0.6),
    (11.63, 1.1, 540, 1000, 0), (14.0, 1.0, 560, 1000, 0), (17.6, 1.15, 750, 960, 0.5),
    (19.6, 1.1, 550, 1050, 0),
    (22.2, 1.0, 540, 1000, 0), (24.8, 1.2, 530, 1050, 0.8), (28.6, 1.0, 530, 960, 0.5),
    (30.21, 1.05, 620, 1000, 0), (33.2, 1.15, 760, 980, 0.6), (35.7, 1.15, 330, 900, 0.5),
    (37.7, 1.1, 540, 880, 0), (40.9, 1.1, 540, 960, 0),
    (44.6, 1.1, 540, 920, 0),
    (46.85, 1.0, 540, 960, 0), (48.1, 1.15, 330, 900, 0.5), (51.6, 1.15, 760, 960, 0.5), (53.6, 1.0, 540, 960, 0.6),
    (54.7, 1.1, 540, 860, 0), (58.6, 1.0, 540, 1000, 0.6),
    (62.07, 1.05, 540, 960, 0), (63.0, 1.25, 540, 880, 1.0), (65.2, 1.05, 540, 960, 1.0),
]
HIGHLIGHTS = [
    ("spot", 0.0, 6.79, 540, 1060, 230), ("ring", 3.45, 4.9, 540, 760, 230),
    ("ring", 7.7, 8.6, 540, 700, 210),
    ("ring", 17.9, 19.6, 750, 860, 220),
    ("spot", 20.4, 22.2, 550, 1100, 300),
    ("spot", 22.2, 30.21, 530, 1060, 220),
    ("spot", 31.0, 33.2, 800, 960, 200), ("ring", 35.95, 37.7, 305, 760, 150),
    ("ring", 39.15, 40.9, 540, 960, 350), ("spot", 41.7, 44.6, 540, 900, 220),
    ("spot", 48.2, 51.6, 290, 960, 200), ("spot", 51.7, 54.7, 790, 1060, 200),
    ("ring", 58.9, 60.0, 330, 1010, 150), ("ring", 60.15, 62.07, 750, 1010, 190),
    ("spot", 63.0, TL_END, 540, 840, 300),
]

# English voice time -> Tagalog scene time. Anchors pair matching moments in the two narrations.
WARP_EN = [0.0, 0.15, 0.44, 1.52, 5.31, 7.29, 8.10, 9.04, 9.84, 11.87, 12.30, 12.58, 13.66, 14.70, 15.14, 16.60, 18.01, 18.56,
           19.81, 21.02, 22.51, 25.96, 27.37, 28.74, 29.82, 32.02, 33.26, 33.90, 35.61, 36.60, 37.58, 38.30, 39.36, 39.46,
           40.52, 41.90, 43.26, 43.40, 46.06, 46.22, 48.73, 52.60, 53.60, 53.92, 54.99, 55.74, 56.14, 58.06, 59.70]
WARP_TL = [0.0, 0.18, 1.35, 3.36, 4.79, 6.79, 7.58, 8.60, 9.38, 11.63, 12.44, 12.90, 14.02, 15.98, 16.46, 17.82, 19.60, 20.40,
           22.20, 23.32, 24.82, 28.70, 30.21, 31.94, 33.24, 35.88, 37.70, 39.08, 40.90, 41.72, 42.46, 43.16, 44.60, 44.92,
           45.44, 46.85, 48.16, 48.98, 51.70, 52.46, 54.70, 58.83, 60.08, 60.98, 62.08, 63.04, 63.86, 64.96, 66.80]
assert all(WARP_EN[i] < WARP_EN[i + 1] for i in range(len(WARP_EN) - 1))
assert all(WARP_TL[i] < WARP_TL[i + 1] for i in range(len(WARP_TL) - 1)) and len(WARP_EN) == len(WARP_TL)


def warp(t):
    return float(np.interp(t, WARP_EN, WARP_TL))

EMPH_T = [warp(st) for (_, _, ws) in CAPS for (_, st, sty) in ws if sty in ("b", "i")]
SCENE_STARTS = [a for (a, _, _) in SCENES]
FOOTERS = [
    (7.0, 46.85, "SOURCES: GMA NEWS · LIONHEARTV · DEC 2, 2026"),
]


def camera(t):
    cur = [1.0, 540.0, 1000.0]
    for (kt, z, fx, fy, d) in CAM_KEYS:
        if t < kt:
            break
        p = eio(prog(t, kt, d)) if d > 0 else 1.0
        cur = [lerp(cur[0], z, p), lerp(cur[1], fx, p), lerp(cur[2], fy, p)]
    ss = max(a for a in SCENE_STARTS if a <= t)
    z = cur[0] * (1 + 0.012 * (t - ss))
    for e in EMPH_T:
        x = t - e
        if 0 <= x < 0.5:
            z *= 1 + 0.04 * math.sin(math.pi * x / 0.5)
    return z, cur[1], cur[2]


def draw_highlights(c, t):
    for (kind, a, e, x, y, r) in HIGHLIGHTS:
        if not (a <= t < e):
            continue
        out = 1 - prog(t, e - 0.25, 0.25) if e < DUR else 1.0
        if kind == "spot":
            if c.gl is None:
                c.gl = Image.new("L", (W * SS // 4, H * SS // 4), 0)
                c.gd = ImageDraw.Draw(c.gl)
            k = eo(prog(t, a, 0.35)) * out
            rr = r * lerp(0.6, 1.0, k) * SS / 4
            cx, cy = x * SS / 4, y * SS / 4
            c.gd.ellipse((cx - rr, cy - rr, cx + rr, cy + rr), fill=g(0.13 * k))
        else:
            p = eo(prog(t, a, 0.45))
            rr = r * (1 + 0.18 * (1 - p))
            b = 0.85 * min(1, prog(t, a, 0.1)) * out
            if p > 0.01:
                with c.col(RING_COL):
                    c.d.arc(c.S(x - rr, y - rr, x + rr, y + rr), -90, -90 + 360 * p, fill=g(b), width=3 * SS)


_MASK = None


def top_mask():
    global _MASK
    if _MASK is None:
        col = np.clip((np.arange(H * SS) / SS - 410) / 60, 0, 1) * 255
        _MASK = Image.fromarray(np.repeat(col[:, None], W * SS, 1).astype(np.uint8))
    return _MASK


_BG = None


def bg_rgb():
    global _BG
    if _BG is None:
        y = np.linspace(0, 1, H, dtype=np.float32)[:, None, None]
        _BG = (BG_TOP * (1 - y) + BG_BOT * y) * np.ones((1, W, 1), dtype=np.float32)
    return _BG


def _small(im):
    return np.asarray(im.resize((W, H), Image.LANCZOS), dtype=np.float32) / 255.0


def render(t):
    te = t
    t = warp(te)
    c = Cv()
    for (a, b, fn) in SCENES:
        if a <= t < b:
            fn(c, t)
            break
    draw_highlights(c, t)
    z, fx, fy = camera(t)
    data = (1 / z, 0, fx * SS - 540 * SS / z, 0, 1 / z, fy * SS - 1000 * SS / z)
    mask = top_mask()
    xf = lambda im: ImageChops.multiply(im.transform((W * SS, H * SS), Image.AFFINE, data, resample=Image.BILINEAR), mask)
    base = _small(xf(c.im))
    rgb = bg_rgb() * (1 - base[..., None]) + FG * base[..., None]
    if c.gl is not None:
        spot = c.gl.filter(ImageFilter.GaussianBlur(20)).resize((W * SS, H * SS), Image.BILINEAR)
        rgb += _small(xf(spot))[..., None] * SPOT_COL
    for name, (im, _) in c.layers.items():
        a = _small(xf(im))[..., None]
        rgb = rgb * (1 - a) + a * np.array(COLORS[name], dtype=np.float32)
    cap = Cv()
    endf = 1 - prog(te, DUR - 0.5, 0.5)
    draw_caption(cap, te, fade=endf)
    for (a, e, txt) in FOOTERS:
        if a <= t < e:
            fb = prog(t, a, 0.4) * (1 - prog(t, e - 0.2, 0.2)) * endf
            if fb > 0.01:
                cap.text(540, 1490, txt, 20, 0.38 * fb, track=6)
    rgb = np.maximum(rgb, _small(cap.im)[..., None] * FG)
    for name, (im, _) in cap.layers.items():
        rgb = np.maximum(rgb, _small(im)[..., None] * np.array(COLORS[name], dtype=np.float32))
    im8 = Image.fromarray(np.clip(rgb, 0, 255).astype(np.uint8), "RGB")
    glow = im8.resize((W // 4, H // 4), Image.BILINEAR).filter(ImageFilter.GaussianBlur(5)).resize((W, H), Image.BILINEAR)
    out = rgb + 0.55 * np.asarray(glow, dtype=np.float32)
    return np.clip(out * endf + bg_rgb() * (1 - endf) * 0, 0, 255).astype(np.uint8)


def render_frame(i):
    return render(i / FPS).tobytes()


if __name__ == "__main__":
    mode = sys.argv[1]
    if mode == "stills":
        od = sys.argv[2]
        os.makedirs(od, exist_ok=True)
        for ts in sys.argv[3:]:
            Image.fromarray(render(float(ts))).save(os.path.join(od, f"t{float(ts):05.2f}.png"))
    else:
        audio, out = sys.argv[2], sys.argv[3]
        n = int(DUR * FPS)
        cmd = ["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
               "-r", str(FPS), "-i", "-", "-i", audio, "-map", "0:v", "-map", "1:a",
               "-c:v", "libx264", "-preset", "medium", "-crf", "16", "-pix_fmt", "yuv420p",
               "-c:a", "aac", "-b:a", "192k", "-af", "apad", "-t", f"{DUR}", "-movflags", "+faststart", out]
        p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
        with Pool(max(1, os.cpu_count())) as pool:
            for k, buf in enumerate(pool.imap(render_frame, range(n), chunksize=8)):
                p.stdin.write(buf)
                if k % 150 == 0:
                    print(f"frame {k}/{n}", flush=True)
        p.stdin.close()
        p.wait()
        print("done", p.returncode)
