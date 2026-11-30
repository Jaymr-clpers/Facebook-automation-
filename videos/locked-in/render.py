"""Locked-in psychology reel (9:16 monochrome motion graphics), built on the psychology-reel engine.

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
DUR = 72.8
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



# ---------------------------------------------------------------- captions
# One caption per line; tokens map 1:1 onto the voiceover's words (words.json, from speech-to-text).
CAPTIONS = [
    "You weren't fucking ^locked in.",
    "You checked your phone ^40 times",
    "and had the *audacity* to call that shit a ^grind.",
    "That's not *focus.*",
    "That's ^switching.",
    "Study, text, study, *scroll.*",
    "It feels like work because it's *exhausting.*",
    "But being tired as fuck",
    "doesn't mean you've accomplished a damn ^thing.",
    "Psychologists call it ^attention residue.",
    "In one study, people who switched away",
    "from an *unfinished* task",
    "did ^worse on the next one.",
    "Part of their mind was still *stuck* on the last thing.",
    "So every time you check your damn phone,",
    "you leave a little bit of your attention ^behind.",
    "It hits hardest when the work gets ^difficult.",
    "The moment a problem gets *confusing,*",
    "your hand reaches for the ^phone",
    "like it's some kind of fucking *escape* button.",
    "So you're not necessarily *lazy.*",
    "Your brain is just spread across ^ten goddamn tabs,",
    "trying to process everything",
    "while barely accomplishing *anything.*",
    "This week, pick one fucking ^task",
    "and one *timer.*",
    "^25 minutes.",
    "Put your damn phone in another *room.*",
    "If a random thought pops up,",
    "write that shit *down*",
    "and come back to it later.",
    "No *notifications,*",
    "no bullshit *excuses,*",
    "no ^switching.",
    "One task,",
    "^25 minutes of actual *focus.*",
    "That's what being fucking ^locked in looks like.",
]
CENSOR = False      # True -> f*cking / sh*t in the captions (the voice is unchanged)
_CENS = {"fucking": "f*cking", "fuck": "f*ck", "shit": "sh*t", "damn": "d*mn", "motherfuckers": "m*therf*ckers",
         "goddamn": "godd*mn", "bullshit": "bullsh*t", "hell": "h*ll", "tempting-ass": "tempting-*ss", "shitty": "sh*tty",
         "fucked": "f*cked", "deep-ass": "deep-*ss", "dumbass": "dumb*ss"}
HERE = os.path.dirname(os.path.abspath(__file__))
WT = __import__("json").load(open(os.path.join(HERE, "words.json")))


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
                        put_word(c, x + (wdt - ww) / 2, base + (sc - 1) * sz * 0.3, wd, f, b, blur)
                    else:
                        put_word(c, x, base + (1 - k) * 10, wd, font(fn, sz), b, blur)
                x += wdt + space
            top += lh
        return



# ---------------------------------------------------------------- scenes
def sc1(c, t):  # 0 - 6.6  you weren't locked in: 40 phone checks
    ground(c)
    person(c, 480, GROUND - 40, 1.0, 1.0)
    desk(c, 540, 1.0)
    open_book(c, 470, 1080, 130, 50, 1.0)
    k = prog(t, 2.6, 1.0)
    checks = int(round(40 * eo(k)))
    lit = 1.0 if (k > 0 and k < 1 and int(t * 14) % 2 == 0) or (2.02 < t < 2.6) else 0.0
    phone_flat(c, 640, 1088, 1.0, lit)
    counter(c, 790, 740, "PHONE CHECKS", str(checks), prog(t, 2.0, 0.3), 104)
    cr = eo(prog(t, 5.7, 0.35))
    s = lerp(0.85, 1.0, pop(t, 0.0, 0.35))
    lock(c, 300, 720, 0.9 * s, lerp(1.0, 0.5, cr), closed=1 - cr)
    c.text(300, 860, "LOCKED IN", 26, lerp(1.0, 0.5, cr), track=7)
    if cr > 0:
        c.line([(250, 680), (285, 730), (270, 760), (310, 805)], cr, 5)


def sc2(c, t):  # 6.6 - 12.28  not focus, switching: study, text, study, scroll
    open_book(c, 290, 1000, 300, 200, 1.0)
    for j in range(4):
        c.line([(165, 940 + j * 38), (275, 940 + j * 38)], 0.35, 4)
        c.line([(305, 940 + j * 38), (415, 940 + j * 38)], 0.35, 4)
    phone(c, 790, 990, 190, 330, 1.0)
    keys = [(9.15, 0), (9.92, 1), (10.61, 0), (11.28, 1)]
    if t < 7.9:
        pos = 0.0
    elif t < 9.15:
        pos = 0.5 - 0.5 * math.cos((t - 7.9) * 2 * math.pi * 1.6)
    else:
        pos = 0.0
        for (kt, side) in keys:
            if t >= kt:
                prev = pos
                pos = lerp(prev, side, eio(prog(t, kt, 0.18)))
    bx = lerp(290, 790, pos)
    by = 800 - math.sin(pos * math.pi) * 70
    c.circle(bx, by, 34, fill=1.0)
    c.text(bx, by - 62, "FOCUS", 18, 0.6, track=5)
    labels = [(9.15, "STUDY", 290), (9.92, "TEXT", 790), (10.61, "STUDY", 290), (11.28, "SCROLL", 790)]
    for i, (st, lab, x) in enumerate(labels):
        nxt = labels[i + 1][0] if i + 1 < len(labels) else 12.28
        if st <= t < nxt:
            pill(c, x, 1230, lab, 30, 1.0, pop(t, st, 0.25))
    ks = eo(prog(t, 6.96, 0.3))
    if t < 7.9:
        pill(c, 540, 610, "FOCUS", 32, lerp(1.0, 0.4, ks), pop(t, 6.6), solid=False)
        strike(c, 540, 610, 80, ks)
    else:
        pill(c, 540, 610, "SWITCHING", 34, 1.0, pop(t, 7.9))


def sc3(c, t):  # 12.28 - 18.7  exhausting, but nothing done
    e = 1 - 0.85 * eo(prog(t, 13.0, 2.6))
    hbar(c, 220, 860, 760, e, 1.0, label="ENERGY")
    wd = 0.06 * eo(prog(t, 16.72, 0.6))
    hbar(c, 220, 860, 920, wd, 1.0, label="WORK DONE")
    ground(c)
    tired = prog(t, 15.08, 0.5)
    person(c, 540, GROUND - 40 + 12 * tired, 1.0, lerp(1.0, 0.6, tired))
    for k in range(3):
        s = pop(t, 15.44 + k * 0.15, 0.3) * (1 - prog(t, 16.7, 0.3))
        if s > 0.02:
            x, y = 600 + k * 22, 1040 + k * 18
            c.circle(x, y, 7 * s, fill=0.8)


def sc4(c, t):  # 18.7 - 21.23  attention residue
    s = lerp(0.8, 1.0, pop(t, 18.7, 0.4))
    pie(c, 540, 980, 150 * s, 1.0, 1.0)
    c.text(540, 1180, "YOUR FOCUS", 24, 0.6, track=8)
    pill(c, 540, 720, "ATTENTION RESIDUE", 36, 1.0, pop(t, 19.74))


def task_card(c, cx, cy, title, prog_frac, b, extra=""):
    c.rrect(cx - 150, cy - 110, cx + 150, cy + 110, 22, fill=0, out=b, w=5)
    c.text(cx, cy - 60, title, 30, b, track=4)
    c.rrect(cx - 110, cy - 14, cx + 110, cy + 14, 14, fill=0, out=b * 0.6, w=3)
    if prog_frac > 0.02:
        c.rrect(cx - 104, cy - 8, cx - 104 + 208 * prog_frac, cy + 8, 8, fill=b)
    if extra:
        c.text(cx, cy + 60, extra, 20, b * 0.6, track=5)


def sc5(c, t):  # 21.23 - 29.14  the study: switched away from an unfinished task
    task_card(c, 290, 820, "TASK A", 0.5, 1.0, "UNFINISHED")
    task_card(c, 790, 820, "TASK B", 0.0, prog(t, 21.6, 0.3))
    m = eio(prog(t, 22.58, 0.7))
    fx, fy = lerp(290, 790, m), 1080
    left = 0.3 * prog(t, 22.7, 0.4)
    pie(c, fx, fy, 90, 1 - left, 1.0)
    if left > 0:
        wedge(c, 290, 1080, 90, -90 + 360 * (1 - left), 270, 0.75)
    if m > 0.95:
        c.text(fx, fy + 125, "FOCUS ON B", 20, 0.6, track=5)
        c.text(290, 1205, "STILL ON A", 20, 0.6 * prog(t, 27.28, 0.3), track=5)
    pill(c, 790, 660, "DID WORSE", 30, 1.0, pop(t, 24.8))


def sc6(c, t):  # 29.14 - 34.0  every phone check leaves a piece behind
    checks = [30.04, 30.72, 31.54]
    n = sum(1 for x in checks if t >= x + 0.3)
    frac = 1 - 0.15 * sum(eo(prog(t, x + 0.1, 0.4)) for x in checks)
    pie(c, 360, 980, 150, frac, 1.0)
    c.text(360, 1180, "YOUR FOCUS", 22, 0.6, track=7)
    lit = any(x <= t < x + 0.5 for x in checks)
    phone(c, 800, 980, 180, 320, 1.0)
    if lit:
        c.rrect(730, 840, 870, 1120, 18, fill=0.35)
    for k, x in enumerate(checks):
        p = prog(t, x + 0.1, 0.5)
        if 0 < p < 1:
            px = lerp(430, 800, eio(p))
            py = lerp(930, 1050 - k * 40, eio(p)) - math.sin(p * math.pi) * 120
            wedge(c, px, py, 46, -30, 30, 1.0)
        elif p >= 1:
            wedge(c, 800, 1060 - k * 40, 46, -30 + k * 40, 30 + k * 40, 0.85)


def sc7(c, t):  # 34.0 - 42.06  hard work, hand reaches for the phone
    c.rrect(140, 700, 640, 1040, 20, fill=0, out=0.8, w=4)
    c.text(390, 800, "x² + 7x = 18", 46, 1.0)
    c.text(390, 880, "x = ?", 46, 1.0 * prog(t, 35.0, 0.3))
    q = pop(t, 37.48, 0.4)
    if q > 0.02:
        c.text(560, 980, "?", 110 * q, 1.0)
    ground(c)
    phone(c, 820, 1100, 150, 260, 1.0)
    esc = pop(t, 40.9, 0.35)
    if esc > 0.02:
        pill(c, 820, 1100, "ESCAPE", 22, 1.0, esc)
    hm = eio(prog(t, 38.48, 1.1))
    hand(c, lerp(260, 690, hm), lerp(1210, 1130, hm), 1.0, prog(t, 38.34, 0.2))


def sc8(c, t):  # 42.06 - 44.21  not necessarily lazy
    ground(c)
    person(c, 540, GROUND - 40, 1.05, 1.0)
    k = eo(prog(t, 43.2, 0.35))
    pill(c, 540, 790, "LAZY", 40, lerp(1.0, 0.4, k), pop(t, 42.2), solid=False)
    strike(c, 540, 790, 90, k)


def sc9(c, t):  # 44.21 - 50.9  ten tabs
    c.rrect(140, 700, 940, 1200, 20, fill=0, out=0.9, w=5)
    for i in range(10):
        x = 160 + i * 78
        s = pop(t, 45.64 + i * 0.06, 0.25)
        if s <= 0.02:
            continue
        c.rrect(x, 670, x + 70, 712, 10, fill=0, out=0.9, w=3)
        wedge(c, x + 35, 691, 13 * s, -90, -54, 1.0)
    sp = prog(t, 47.06, 0.3) * (1 - prog(t, 48.6, 0.3))
    if sp > 0:
        a = t * 360 * 1.2
        c.d.arc(c.S(480, 860, 600, 980), a, a + 270, fill=g(sp), width=int(10 * SS))
        c.text(540, 1030, "PROCESSING EVERYTHING...", 22, 0.6 * sp, track=4)
    pb = prog(t, 48.7, 0.3)
    if pb > 0:
        c.text(540, 900, "ACTUALLY DONE", 22, 0.6 * pb, track=6)
        c.rrect(220, 950, 860, 990, 20, fill=0, out=pb, w=4)
        c.rrect(228, 958, 228 + 24 * eo(prog(t, 49.14, 0.6)) + 8, 982, 12, fill=pb)
        c.text(540, 1060, "3%", 54, pb)


def sc10(c, t):  # 50.9 - 55.66  one task, one timer, 25 minutes
    task_card(c, 300, 900, "ONE TASK", 0.0, lerp(0.4, 1.0, prog(t, 51.62, 0.3)))
    a = prog(t, 53.54, 0.3)
    if a > 0:
        timer_ring(c, 780, 900, 150, 1.0 * eo(prog(t, 54.4, 0.6)), "25:00" if t >= 54.4 else "00:00", a)
        c.text(780, 1100, "TIMER", 22, 0.6 * a, track=8)


def sc11(c, t):  # 55.66 - 57.8  phone into another room
    ground(c)
    c.rrect(740, 760, 950, GROUND, 10, fill=0, out=0.8, w=6)
    c.text(845, 720, "ANOTHER ROOM", 22, 0.7, track=5)
    desk(c, 360, 1.0)
    m = eio(prog(t, 56.24, 0.8))
    a = 1 - prog(t, 57.0, 0.3)
    if a > 0:
        phone_flat(c, lerp(420, 850, m), lerp(1088, 1000, m) - math.sin(m * math.pi) * 60, a, 0.0)


THOUGHTS = [("TEXT BACK", 58.26), ("SNACK?", 58.58), ("THAT VIDEO", 58.84)]


def sc12(c, t):  # 57.8 - 61.84  write the thought down, come back later
    ground(c)
    person(c, 300, GROUND - 40, 1.0, 1.0)
    c.rrect(600, 900, 900, 1230, 16, fill=0, out=1.0, w=5)
    c.text(750, 950, "LATER", 26, prog(t, 60.64, 0.3), track=8)
    for k, (lab, st) in enumerate(THOUGHTS):
        s = pop(t, st, 0.3)
        fly = eio(prog(t, 59.9 + k * 0.1, 0.5))
        if s <= 0.02:
            continue
        x0, y0 = 220 + k * 150, 700 + (k % 2) * 70
        x1, y1 = 750, 1020 + k * 60
        x, y = lerp(x0, x1, fly), lerp(y0, y1, fly)
        if fly < 1:
            pill(c, x, y, lab, 24, 1.0, s * lerp(1.0, 0.8, fly), solid=False)
        else:
            c.text(640, y1, "• " + lab, 22, 1.0, anchor="lm")


def sc13(c, t):  # 61.84 - 65.88  no notifications, no excuses, no switching
    items = [("NOTIFICATIONS", 61.84, 62.46), ("EXCUSES", 62.98, 64.0), ("SWITCHING", 64.74, 65.3)]
    for j, (lab, a, k_t) in enumerate(items):
        y = 780 + j * 170
        s = pop(t, a, 0.3)
        k = eo(prog(t, k_t, 0.3))
        pill(c, 540, y, lab, 40, lerp(1.0, 0.45, k), s, solid=False)
        strike(c, 540, y, 60 + len(lab) * 13, k)


def sc14(c, t):  # 65.88 - 69.26  one task, 25 minutes of actual focus
    timer_ring(c, 540, 930, 190, 1 - 0.03 * prog(t, 66.86, 2.4), "", 1.0)
    f = eo(prog(t, 67.96, 0.9))
    c.text(540, 1200, "ONE TASK", 26, 0.6 * prog(t, 65.88, 0.3), track=8)
    for k in range(6):
        p = prog(t, 67.96 + k * 0.08, 0.6)
        if 0 < p < 1:
            a = k * 60
            x = 540 + math.cos(math.radians(a)) * 380 * (1 - eio(p))
            y = 930 + math.sin(math.radians(a)) * 380 * (1 - eio(p))
            wedge(c, x, y, 40, a - 25, a + 25, 1.0)
    if f > 0:
        pie(c, 540, 930, 150 * f, 1.0, 0.9)
    c.d.text((540 * SS, 930 * SS), "25:00" if t < 67.5 else "24:59", font=font("segoeuib.ttf", 84),
             fill=0 if f > 0.75 else 255, anchor="mm")


def sc15(c, t):  # 69.26 - end  that's what locked in looks like
    end = 1 - prog(t, DUR - 0.5, 0.5)
    cl = eob(prog(t, 70.46, 0.35))
    s = lerp(0.85, 1.0, pop(t, 69.26, 0.4))
    lock(c, 540, 940, 1.6 * s, end, closed=cl)
    pill(c, 540, 1200, "LOCKED IN", 40, end, pop(t, 70.86))


SCENES = [(0.0, 6.6, sc1), (6.6, 12.28, sc2), (12.28, 18.7, sc3), (18.7, 21.23, sc4), (21.23, 29.14, sc5),
          (29.14, 34.0, sc6), (34.0, 42.06, sc7), (42.06, 44.21, sc8), (44.21, 50.9, sc9), (50.9, 55.66, sc10),
          (55.66, 57.8, sc11), (57.8, 61.84, sc12), (61.84, 65.88, sc13), (65.88, 69.26, sc14),
          (69.26, DUR + 1, sc15)]

CAM_KEYS = [
    (0.0, 1.2, 330, 860, 0), (2.0, 1.1, 650, 880, 0.5), (4.0, 1.0, 540, 960, 0.6), (5.6, 1.1, 430, 880, 0.4),
    (6.6, 1.15, 540, 760, 0), (8.0, 1.0, 540, 960, 0.5),
    (12.28, 1.0, 540, 960, 0), (16.6, 1.2, 540, 900, 0.5),
    (18.7, 1.2, 540, 930, 0),
    (21.23, 1.0, 540, 960, 0), (24.7, 1.2, 790, 820, 0.5), (27.2, 1.2, 290, 1000, 0.6),
    (29.14, 1.0, 560, 980, 0), (32.6, 1.2, 760, 1000, 0.5),
    (34.0, 1.2, 390, 850, 0), (37.3, 1.1, 460, 920, 0.4), (38.4, 1.0, 560, 1040, 0.6), (40.8, 1.3, 800, 1100, 0.4),
    (42.06, 1.2, 540, 960, 0),
    (44.21, 1.0, 540, 940, 0), (48.6, 1.15, 540, 980, 0.5),
    (50.9, 1.15, 300, 900, 0), (53.5, 1.1, 700, 900, 0.6),
    (55.66, 1.05, 620, 1020, 0),
    (57.8, 1.0, 540, 980, 0), (59.8, 1.15, 700, 1060, 0.6),
    (61.84, 1.0, 540, 950, 0),
    (65.88, 1.1, 540, 950, 0),
    (69.26, 1.15, 540, 980, 0), (70.4, 1.3, 540, 1000, 1.2),
]
HIGHLIGHTS = [
    ("spot", 0.0, 2.0, 300, 760, 170), ("ring", 2.72, 4.0, 790, 720, 130),
    ("ring", 5.75, 6.6, 300, 760, 140),
    ("ring", 9.15, 9.6, 290, 1000, 190), ("ring", 9.92, 10.4, 790, 990, 200),
    ("ring", 10.61, 11.1, 290, 1000, 190), ("ring", 11.28, 12.28, 790, 990, 200),
    ("ring", 17.62, 18.7, 540, 920, 340),
    ("spot", 18.8, 21.23, 540, 980, 260),
    ("ring", 24.8, 26.3, 790, 660, 130), ("ring", 27.54, 29.14, 290, 1080, 120),
    ("ring", 32.88, 34.0, 800, 1020, 110),
    ("ring", 37.5, 38.3, 560, 960, 90), ("spot", 40.9, 42.06, 820, 1100, 180),
    ("ring", 43.25, 44.21, 540, 790, 130),
    ("spot", 45.7, 47.0, 540, 760, 320), ("ring", 49.2, 50.9, 540, 1060, 90),
    ("ring", 54.4, 55.66, 780, 900, 185),
    ("spot", 56.6, 57.8, 845, 1000, 200),
    ("ring", 60.64, 61.84, 750, 950, 90),
    ("spot", 67.96, 69.26, 540, 930, 300),
    ("spot", 70.5, DUR, 540, 1000, 380),
]
EMPH_T = [st for (_, _, ws) in CAPS for (_, st, sty) in ws if sty in ("b", "i")]
SCENE_STARTS = [a for (a, _, _) in SCENES]
FOOTERS = [
    (2.0, 6.6, "ILLUSTRATIVE"),
    (21.23, 29.14, "LEROY, OBHDP 2009"),
    (29.14, 34.0, "ILLUSTRATIVE"),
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
                c.d.arc(c.S(x - rr, y - rr, x + rr, y + rr), -90, -90 + 360 * p, fill=g(b), width=3 * SS)


_MASK = None


def top_mask():
    global _MASK
    if _MASK is None:
        col = np.clip((np.arange(H * SS) / SS - 410) / 60, 0, 1) * 255
        _MASK = Image.fromarray(np.repeat(col[:, None], W * SS, 1).astype(np.uint8))
    return _MASK


def render(t):
    c = Cv()
    for (a, b, fn) in SCENES:
        if a <= t < b:
            fn(c, t)
            break
    draw_highlights(c, t)
    world = c.im
    if c.gl is not None:
        spot = c.gl.filter(ImageFilter.GaussianBlur(20)).resize((W * SS, H * SS), Image.BILINEAR)
        world = ImageChops.add(world, spot)
    z, fx, fy = camera(t)
    data = (1 / z, 0, fx * SS - 540 * SS / z, 0, 1 / z, fy * SS - 1000 * SS / z)
    world = world.transform((W * SS, H * SS), Image.AFFINE, data, resample=Image.BILINEAR)
    world = ImageChops.multiply(world, top_mask())
    cap = Cv()
    endf = 1 - prog(t, DUR - 0.5, 0.5)
    draw_caption(cap, t, fade=endf)
    for (a, e, txt) in FOOTERS:
        if a <= t < e:
            fb = prog(t, a, 0.4) * (1 - prog(t, e - 0.2, 0.2)) * endf
            if fb > 0.01:
                cap.text(540, 1490, txt, 20, 0.38 * fb, track=6)
    im = ImageChops.lighter(world, cap.im).resize((W, H), Image.LANCZOS)
    small = im.resize((W // 4, H // 4), Image.BILINEAR).filter(ImageFilter.GaussianBlur(5))
    glow = small.resize((W, H), Image.BILINEAR)
    arr = np.asarray(im, dtype=np.float32) + 0.55 * np.asarray(glow, dtype=np.float32)
    return np.clip(arr * endf, 0, 255).astype(np.uint8)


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
        cmd = ["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "gray", "-s", f"{W}x{H}",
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
