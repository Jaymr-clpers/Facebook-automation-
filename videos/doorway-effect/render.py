"""Doorway-effect reel (COLOUR, navy theme) (9:16 monochrome motion graphics), built on the psychology-reel engine.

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
DUR = 61.0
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




# ---------------------------------------------------------------- extra assets (ben-franklin)
def tricorn(c, cx, base, s, b):
    hy = base - 178 * s
    c.poly([(cx - 58 * s, hy - 18 * s), (cx + 58 * s, hy - 18 * s), (cx, hy - 62 * s)], fill=b)
    c.rrect(cx - 62 * s, hy - 26 * s, cx + 62 * s, hy - 14 * s, 6 * s, fill=b)


def book(c, cx, cy, s, b, col="gold"):
    with c.col(col):
        c.rrect(cx - 40 * s, cy - 52 * s, cx + 40 * s, cy + 52 * s, 6 * s, fill=b)
        c.rrect(cx - 30 * s, cy - 40 * s, cx + 30 * s, cy - 20 * s, 3 * s, fill=0)
        c.line([(cx - 32 * s, cy + 52 * s), (cx - 32 * s, cy - 52 * s)], 0, 4 * s)


def note(c, cx, cy, s, b):
    c.rrect(cx - 36 * s, cy - 24 * s, cx + 36 * s, cy + 24 * s, 4 * s, fill=b)
    for k in range(3):
        c.line([(cx - 24 * s, cy - 10 * s + k * 10 * s), (cx + 22 * s, cy - 10 * s + k * 10 * s)], 0, 2)


def shelf(c, cx, base, b):
    c.rrect(cx - 120, base - 380, cx + 120, base, 8, fill=0, out=b * 0.6, w=4)
    for r in range(3):
        y = base - 120 - r * 120
        c.line([(cx - 120, y), (cx + 120, y)], b * 0.6, 4)
        for k in range(6):
            x = cx - 100 + k * 34
            c.rrect(x, y - 90 + (k % 3) * 8, x + 22, y, 3, fill=b * 0.35)


def meter_h(c, x0, x1, y, frac, col, label, b=1.0):
    c.rrect(x0, y - 22, x1, y + 22, 22, fill=0, out=b * 0.7, w=4)
    fw = (x1 - x0 - 16) * clamp(frac)
    if fw > 10:
        with c.col(col):
            c.rrect(x0 + 8, y - 14, x0 + 8 + fw, y + 14, 14, fill=b)
    c.text((x0 + x1) / 2, y - 50, label, 22, 0.7 * b, track=6)


def coins_stack(c, cx, base, n, b):
    with c.col("gold"):
        for k in range(n):
            c.rrect(cx - 34, base - 14 - k * 16, cx + 34, base - 2 - k * 16, 7, fill=b)


def brain(c, cx, cy, s, b):
    c.circle(cx - 40 * s, cy, 70 * s, fill=0, out=b, w=5)
    c.circle(cx + 40 * s, cy, 70 * s, fill=0, out=b, w=5)
    c.rrect(cx - 50 * s, cy - 40 * s, cx + 50 * s, cy + 40 * s, 30 * s, fill=0)
    c.line([(cx, cy - 66 * s), (cx, cy + 66 * s)], b * 0.7, 4)
    for k in range(3):
        c.d.arc(c.S(cx - 90 * s, cy - 50 * s + k * 30 * s, cx - 20 * s, cy - 10 * s + k * 30 * s), 200, 340, fill=g(b * 0.6), width=int(3 * SS))
        c.d.arc(c.S(cx + 20 * s, cy - 50 * s + k * 30 * s, cx + 90 * s, cy - 10 * s + k * 30 * s), 200, 340, fill=g(b * 0.6), width=int(3 * SS))


def cold_person(c, cx, base, s, b, thaw=0.0):
    col = "blue" if thaw < 0.5 else "green"
    with c.col(col):
        person(c, cx, base, s, b)
    fr = 1 - thaw
    if fr > 0.02:
        with c.col("blue"):
            sparkle(c, cx + 60 * s, base - 230 * s, 18 * s * fr, b, rot=0.4)
            sparkle(c, cx - 64 * s, base - 160 * s, 12 * s * fr, b, rot=1.1)


def heart_col(c, cx, cy, s, b):
    with c.col("pink"):
        heart(c, cx, cy, s, b)


def jar(c, cx, base, fill_frac, b):
    c.rrect(cx - 110, base - 300, cx + 110, base, 30, fill=0, out=b, w=5)
    c.rrect(cx - 80, base - 330, cx + 80, base - 300, 8, fill=0, out=b, w=4)
    h = 260 * clamp(fill_frac)
    if h > 6:
        with c.col("green"):
            c.rrect(cx - 96, base - 14 - h, cx + 96, base - 14, 20, fill=0.85 * b)
    c.text(cx, base + 50, "LIKING", 22, 0.7 * b, track=8)




# ---------------------------------------------------------------- extra assets (mere-exposure)
def headphones(c, cx, cy, s, b):
    c.d.arc(c.S(cx - 110 * s, cy - 120 * s, cx + 110 * s, cy + 100 * s), 180, 360, fill=g(b), width=int(12 * s * SS))
    for sg in (-1, 1):
        c.rrect(cx + sg * 110 * s - 28 * s, cy - 20 * s, cx + sg * 110 * s + 28 * s, cy + 70 * s, 18 * s, fill=b)


def music_note(c, cx, cy, s, b):
    c.circle(cx - 20 * s, cy + 40 * s, 18 * s, fill=b)
    c.line([(cx - 4 * s, cy + 40 * s), (cx - 4 * s, cy - 50 * s), (cx + 30 * s, cy - 36 * s)], b, 7 * s)


def flashcard(c, cx, cy, kind, b, n=0):
    for k in range(3, 0, -1):
        c.rrect(cx - 110 + k * 6, cy - 80 - k * 6, cx + 110 + k * 6, cy + 80 - k * 6, 12, fill=0, out=b * 0.35, w=3)
    c.rrect(cx - 110, cy - 80, cx + 110, cy + 80, 12, fill=0, out=b, w=4)
    if kind == "word":
        c.text(cx, cy, "KADIRGA", 34, b, track=3)
    elif kind == "glyph":
        c.line([(cx - 40, cy - 40), (cx + 40, cy - 40)], b, 7)
        c.line([(cx, cy - 55), (cx, cy + 50)], b, 7)
        c.line([(cx - 45, cy + 5), (cx - 10, cy + 40)], b, 7)
        c.line([(cx + 45, cy + 5), (cx + 15, cy + 40)], b, 7)
    else:
        c.circle(cx, cy - 18, 32, fill=b)
        c.rrect(cx - 50, cy + 18, cx + 50, cy + 70, 24, fill=b)
    if n:
        with c.col("red"):
            pill(c, cx, cy + 115, f"SEEN ×{n}", 22, b, 1.0)


def desk2(c, cx, b):
    c.rrect(cx - 110, 1110, cx + 110, 1130, 8, fill=b)
    c.line([(cx - 90, 1130), (cx - 90, GROUND)], b, 5)
    c.line([(cx + 90, 1130), (cx + 90, GROUND)], b, 5)
    c.rrect(cx - 40, 1020, cx + 40, 1100, 8, fill=0, out=b, w=4)



# ---------------------------------------------------------------- extra assets (doorway-effect)
COLORS["white"] = (250, 246, 236)   # front layer: figures that must sit on top of coloured doors


def walk_x(t, a, d, x0, x1):
    """x position and head-bob of a figure walking from x0 to x1 between a and a + d."""
    p = prog(t, a, d)
    x = lerp(x0, x1, eio(p))
    bob = 7 * abs(math.sin((t - a) * 9)) if 0 < p < 1 else 0.0
    return x, bob


def doorway(c, cx, base, b, col="blue", glow=0.0, s=1.0):
    if b <= 0.01:
        return
    w, h = 180 * s, 340 * s
    with c.col(col):
        c.rrect(cx - w / 2 - 14 * s, base - h - 14 * s, cx + w / 2 + 14 * s, base, 10 * s, fill=0, out=b, w=8 * s)
        if glow > 0:
            c.rrect(cx - w / 2 + 6 * s, base - h + 6 * s, cx + w / 2 - 6 * s, base - 4, 6 * s, fill=0.22 * glow * b)
        c.poly([(cx - w / 2, base - h), (cx - w / 2 + 50 * s, base - h + 26 * s),
                (cx - w / 2 + 50 * s, base - 22 * s), (cx - w / 2, base)], fill=0, out=b * 0.8, w=4 * s)
        c.circle(cx - w / 2 + 38 * s, base - h / 2, 6 * s, fill=b * 0.8)


def fridge(c, cx, base, b, s=1.0):
    w, h = 170 * s, 380 * s
    c.rrect(cx - w / 2, base - h, cx + w / 2, base, 16 * s, fill=0, out=b, w=5)
    c.line([(cx - w / 2, base - h * 0.62), (cx + w / 2, base - h * 0.62)], b, 5 * max(s, 0.6))
    c.line([(cx - w / 2 + 26 * s, base - h + 40 * s), (cx - w / 2 + 26 * s, base - h * 0.62 - 30 * s)], b, 7 * max(s, 0.6))
    c.line([(cx - w / 2 + 26 * s, base - h * 0.62 + 30 * s), (cx - w / 2 + 26 * s, base - h * 0.62 + 110 * s)], b, 7 * max(s, 0.6))


def kcounter(c, x0, x1, base, b):
    c.rrect(x0, base - 160, x1, base - 140, 6, fill=b)
    c.rrect(x0 + 10, base - 140, x1 - 10, base, 8, fill=0, out=b, w=4)
    m = (x0 + x1) / 2
    c.line([(m, base - 130), (m, base - 10)], b * 0.7, 4)
    for x in (m - 24, m + 24):
        c.line([(x, base - 100), (x, base - 70)], b, 5)
    # kettle on the counter
    c.rrect(x0 + 40, base - 230, x0 + 110, base - 160, 18, fill=b)
    c.line([(x0 + 110, base - 215), (x0 + 135, base - 235)], b, 6)


def scissors(c, cx, cy, s, b):
    for sg in (-1, 1):
        c.circle(cx - 34 * s, cy + sg * 22 * s, 17 * s, fill=0, out=b, w=6 * s)
    c.line([(cx - 20 * s, cy - 12 * s), (cx + 50 * s, cy + 18 * s)], b, 7 * s)
    c.line([(cx - 20 * s, cy + 12 * s), (cx + 50 * s, cy - 18 * s)], b, 7 * s)


def thought(c, cx, cy, r, b, hx, hy):
    """Thought cloud at (cx, cy) with two trailing dots toward the head at (hx, hy)."""
    if r < 2 or b <= 0.01:
        return
    for k, (f, rr) in enumerate(((0.45, 0.17), (0.78, 0.1))):
        c.circle(lerp(cx, hx, f), lerp(cy + r, hy, f), r * rr, fill=0, out=b, w=4)
    c.circle(cx, cy, r, fill=0, out=b, w=5)


def shoebox(c, cx, cy, s, b):
    with c.col("gold"):
        c.rrect(cx - 70 * s, cy - 34 * s, cx + 70 * s, cy + 44 * s, 6 * s, fill=b)
        c.rrect(cx - 78 * s, cy - 50 * s, cx + 78 * s, cy - 28 * s, 6 * s, fill=b)
        c.line([(cx - 74 * s, cy - 27 * s), (cx + 74 * s, cy - 27 * s)], 0, 4 * s)


def film(c, x0, x1, cy, b, off=0.0, h=170, frames=True, clip_y=None):
    """Film strip from x0 to x1 (draw inside a colour layer). clip_y: hide everything below this y."""
    if x1 - x0 < 8 or b <= 0.01:
        return
    y0, y1 = cy - h / 2, cy + h / 2
    if clip_y is not None:
        if clip_y <= y0 + 4:
            return
        y1 = min(y1, clip_y)
    c.rrect(x0, y0, x1, y1, 10, fill=b)
    wy0, wy1 = cy - h / 2 + 30, min(cy + h / 2 - 30, y1 - 4)
    if wy1 > wy0:
        c.rrect(x0 + 10, wy0, x1 - 10, wy1, 6, fill=0)
    hs = 36
    k = math.floor((x0 - off) / hs)
    while True:
        x = off + k * hs
        k += 1
        if x > x1 - 18:
            break
        if x < x0 + 6:
            continue
        for yy in (cy - h / 2 + 15, cy + h / 2 - 15):
            if yy + 6 < y1:
                c.rrect(x, yy - 6, x + 14, yy + 6, 3, fill=0)
    if frames and wy1 > wy0:
        k = math.floor((x0 - off * 2) / 170)
        while True:
            x = off * 2 + k * 170
            k += 1
            if x > x1 - 10:
                break
            if x > x0 + 10:
                c.line([(x, wy0), (x, wy1)], b, 6)


def clapper(c, cx, cy, s, b, snap=1.0, label="SCENE 2"):
    c.rrect(cx - 80 * s, cy - 20 * s, cx + 80 * s, cy + 70 * s, 8 * s, fill=b)
    ang = lerp(-0.5, 0.0, snap)
    px, py = cx - 80 * s, cy - 26 * s
    L, th = 160 * s, 18 * s
    ca, sa = math.cos(ang), math.sin(ang)
    c.poly([(px, py), (px + L * ca, py + L * sa), (px + L * ca + th * sa, py + L * sa - th * ca), (px + th * sa, py - th * ca)], fill=b)
    c.d.text((cx * SS, (cy + 25 * s) * SS), label, font=font("segoeuib.ttf", 24 * s), fill=0, anchor="mm")


def cabinet(c, cx, base, b, w=220, h=260):
    c.rrect(cx - w / 2, base - h, cx + w / 2, base, 10, fill=0, out=b, w=5)
    dh = (h - 42) / 2
    for k in range(2):
        y0 = base - h + 14 + k * (dh + 14)
        c.rrect(cx - w / 2 + 14, y0, cx + w / 2 - 14, y0 + dh, 8, fill=0, out=b * 0.8, w=4)
        c.rrect(cx - 30, y0 + 24, cx + 30, y0 + 38, 7, fill=b)


def balance(c, cx, cy, s, b, tilt=0.0):
    c.line([(cx, cy - 110 * s), (cx, cy + 110 * s)], b, 7)
    c.rrect(cx - 70 * s, cy + 104 * s, cx + 70 * s, cy + 120 * s, 8, fill=b)
    dx, dy = 150 * s * math.cos(tilt), 150 * s * math.sin(tilt)
    c.line([(cx - dx, cy - 110 * s - dy), (cx + dx, cy - 110 * s + dy)], b, 7)
    for sg in (-1, 1):
        px, py = cx + sg * dx, cy - 110 * s + sg * dy
        c.line([(px, py), (px - 46 * s, py + 90 * s)], b * 0.7, 3)
        c.line([(px, py), (px + 46 * s, py + 90 * s)], b * 0.7, 3)
        c.d.chord(c.S(px - 60 * s, py + 60 * s, px + 60 * s, py + 120 * s), 0, 180, fill=g(b))
    c.circle(cx, cy - 110 * s, 12 * s, fill=b)


def cal_day(c, cx, cy, b, day="MONDAY", items=("EMAILS", "MEETING", "DEADLINE")):
    c.rrect(cx - 150, cy - 160, cx + 150, cy + 160, 22, fill=0, out=b, w=5)
    with c.col("red"):
        c.rrect(cx - 150, cy - 160, cx + 150, cy - 80, 22, fill=b)
        c.rrect(cx - 150, cy - 110, cx + 150, cy - 80, 0, fill=b)
        c.d.text((cx * SS, (cy - 118) * SS), day, font=font("segoeuib.ttf", 36), fill=0, anchor="mm")
    with c.col("white"):
        for x in (cx - 80, cx + 80):
            c.rrect(x - 9, cy - 185, x + 9, cy - 140, 9, fill=0, out=b, w=4)
    for k, it in enumerate(items):
        y = cy - 30 + k * 62
        c.rrect(cx - 120, y - 16, cx - 88, y + 16, 6, fill=0, out=b * 0.8, w=3)
        c.text(cx - 70, y, it, 26, b * 0.85, anchor="lm", track=3)


def waves(c, cx, cy, s, b, t):
    for k in range(3):
        r = (30 + k * 26) * s
        a = b * (0.55 + 0.45 * math.sin(t * 10 - k * 1.2))
        c.d.arc(c.S(cx - r, cy - r, cx + r, cy + r), -40, 40, fill=g(a), width=int(5 * SS))


def mini_door(c, cx, cy, b):
    c.rrect(cx - 22, cy - 46, cx + 22, cy + 46, 4, fill=0, out=b, w=5)
    c.poly([(cx - 18, cy - 42), (cx - 4, cy - 34), (cx - 4, cy + 36), (cx - 18, cy + 42)], fill=b * 0.8)


# top-down floor plan of the virtual building
FP_X = [150, 410, 670, 930]
FP_Y = [560, 760, 960, 1160]
GAPS_V = {(1, 0), (1, 2), (2, 0), (2, 1)}     # (wall index in FP_X, row) with a door
GAPS_H = {(1, 0), (1, 2), (2, 1)}             # (wall index in FP_Y, col) with a door
FP_PATH = [(280, 660), (410, 660), (540, 660), (670, 660), (800, 660), (800, 760), (800, 860),
           (670, 860), (540, 860), (540, 960), (540, 1060)]
FP_TABLE_WP = [0, 2, 4, 6, 8, 10]
FP_OBJ = ["gold", "blue", "green", "pink", "purple", "red"]


def _fp_cum():
    d = [0.0]
    for (a, b2) in zip(FP_PATH, FP_PATH[1:]):
        d.append(d[-1] + math.hypot(b2[0] - a[0], b2[1] - a[1]))
    return d


FP_CUM = _fp_cum()


def fp_point(f):
    L = FP_CUM[-1] * clamp(f)
    for i in range(len(FP_PATH) - 1):
        if L <= FP_CUM[i + 1] or i == len(FP_PATH) - 2:
            seg = FP_CUM[i + 1] - FP_CUM[i]
            u = (L - FP_CUM[i]) / seg if seg else 0
            (x0, y0), (x1, y1) = FP_PATH[i], FP_PATH[i + 1]
            return lerp(x0, x1, u), lerp(y0, y1, u), i
    return FP_PATH[-1][0], FP_PATH[-1][1], len(FP_PATH) - 2


def floorplan(c, b, gw=44, arc_b=None):
    ab = b if arc_b is None else arc_b
    c.rrect(FP_X[0], FP_Y[0], FP_X[-1], FP_Y[-1], 6, fill=0, out=b, w=6)
    for i in (1, 2):
        x = FP_X[i]
        for r in range(3):
            ya, yb = FP_Y[r], FP_Y[r + 1]
            if (i, r) in GAPS_V:
                m = (ya + yb) / 2
                c.line([(x, ya), (x, m - gw)], b, 6)
                c.line([(x, m + gw), (x, yb)], b, 6)
                with c.col("blue"):
                    c.d.arc(c.S(x - 2 * gw, m - 3 * gw, x + 2 * gw, m + gw), 0, 90, fill=g(ab * 0.7), width=int(3 * SS))
                    c.line([(x, m - gw), (x + 2 * gw, m - gw)], ab * 0.9, 4)
            else:
                c.line([(x, ya), (x, yb)], b, 6)
    for j in (1, 2):
        y = FP_Y[j]
        for col in range(3):
            xa, xb = FP_X[col], FP_X[col + 1]
            if (j, col) in GAPS_H:
                m = (xa + xb) / 2
                c.line([(xa, y), (m - gw, y)], b, 6)
                c.line([(m + gw, y), (xb, y)], b, 6)
                with c.col("blue"):
                    c.d.arc(c.S(m - 3 * gw, y - 2 * gw, m + gw, y + 2 * gw), 0, 90, fill=g(ab * 0.7), width=int(3 * SS))
                    c.line([(m - gw, y), (m - gw, y + 2 * gw)], ab * 0.9, 4)
            else:
                c.line([(xa, y), (xb, y)], b, 6)



# ---------------------------------------------------------------- captions
# One caption per line; tokens map 1:1 onto the voiceover's words (words.json, from speech-to-text).
CAPTIONS = [
    "You walked into the ^kitchen",
    "and forgot ^why.",
    "That's not old *age.*",
    "That's the ^door.",
    "In ^2011,",
    "psychologist Gabriel *Radvansky*",
    "had people carry *objects*",
    "through a *virtual* building.",
    "Room to room,",
    "table to *table.*",
    "Then he'd quiz them:",
    "what are you ^holding right now?",
    "Right after a ^doorway,",
    "people were ^slower",
    "and less *accurate*",
    "than people who walked the same ^distance",
    "inside *one* room.",
    "He tried it with *real* rooms",
    "and real ^boxes.",
    "Same ^result.",
    "Here's ^why.",
    "Your brain doesn't record your day",
    "as one long *video.*",
    "It saves it in ^scenes.",
    "A ^doorway tells your brain:",
    "^new ^scene.",
    "So the last one gets filed *away.*",
    "And walking ^back",
    "into the first *room?*",
    "Didn't ^help.",
    "To be *fair,*",
    "a ^2021 study",
    "mostly couldn't *repeat* it.",
    "It only showed up",
    "when people's minds were already ^busy.",
    "So, basically,",
    "every ^Monday.",
    "So before you walk through a *door,*",
    "say what you're ^going for.",
    "Out *loud.*",
    "Make the ^goal",
    "^louder than the door.",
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
def sc1(c, t):  # 0 - 5.8  walked into the kitchen and forgot why; not old age; it's the door
    ground(c)
    kcounter(c, 600, 800, GROUND, 1.0)
    fridge(c, 910, GROUND, 1.0)
    c.text(910, 850, "KITCHEN", 20, 0.45, track=8)
    dg = prog(t, 4.54, 0.4)
    doorway(c, 420, GROUND, 1.0 - dg, col="blue")
    doorway(c, 420, GROUND, dg, col="gold", glow=dg)
    x, bob = walk_x(t, 0.2, 1.5, 190, 640)
    base = GROUND - 40 - bob
    with c.col("white"):
        person(c, x, base, 1.0, 1.0)
    bx, by = x + 120, 800
    thought(c, bx, by, 78, 1.0, x + 20, base - 215)
    keep = 1 - prog(t, 1.44, 0.3)
    if keep > 0.01:
        with c.col("gold"):
            scissors(c, bx - 8, by, 1.15 * (0.6 + 0.4 * keep), keep)
    q = pop(t, 1.78, 0.35)
    if q > 0.02:
        with c.col("red"):
            c.text(bx, by + 4, "?", int(96 * q), 1.0)
    oa = pop(t, 2.76, 0.35) * (1 - prog(t, 4.15, 0.25))
    if oa > 0.02:
        pill(c, 540, 640, "OLD AGE", 40, oa, 1.0, solid=False)
        with c.col("red"):
            strike(c, 540, 640, 120, prog(t, 3.42, 0.25), oa)


def sc2(c, t):  # 5.8 - 17.34  Radvansky 2011: carry objects through a virtual building; quiz
    intro = 1 - prog(t, 8.2, 0.3)
    if intro > 0:
        ys = pop(t, 5.9, 0.4)
        yr = intro * (1 - prog(t, 6.7, 0.3))
        if ys > 0.02 and yr > 0.01:
            with c.col("gold"):
                c.text(540, 820, "2011", int(170 * ys), yr)
        pa = prog(t, 6.76, 0.3) * intro
        if pa > 0:
            ground(c, b=0.35 * pa)
            person(c, 540, GROUND - 40, 1.0, pa)
            with c.col("gold"):
                pill(c, 540, 820, "GABRIEL RADVANSKY", 34, pa, pop(t, 7.44))
            c.text(540, 890, "PSYCHOLOGIST", 20, 0.6 * pa, track=6)
    if t < 8.2:
        return
    fa = prog(t, 8.2, 0.4)
    qz = prog(t, 14.0, 0.4)
    fb = fa * lerp(1.0, 0.28, qz)
    cb = fa * (1 - qz)
    floorplan(c, fb, arc_b=cb)
    f = prog(t, 8.6, 4.9)
    px, py, seg = fp_point(f)
    # trail
    pts = [FP_PATH[i] for i in range(seg + 1)] + [(px, py)]
    for (a, b2) in zip(pts, pts[1:]):
        dashline(c, a[0], a[1], b2[0], b2[1], 0.35 * fb, w=3, d=10)
    for k, wp in enumerate(FP_TABLE_WP):
        tx, ty = FP_PATH[wp]
        tx, ty = tx + 66, ty - 52
        c.rrect(tx - 26, ty - 26, tx + 26, ty + 26, 6, fill=0, out=0.8 * fb, w=4)
        arrive = FP_CUM[wp] / FP_CUM[-1]
        swap = pop(t, 8.6 + 4.9 * arrive, 0.3) if t > 8.6 + 4.9 * arrive else 0.0
        col = FP_OBJ[(k + 1) % 6] if swap > 0 else FP_OBJ[k]
        with c.col(col):
            c.circle(tx, ty, 13 * (1 + 0.5 * (1 - swap) * (swap > 0)), fill=cb)
    with c.col("white"):
        c.circle(px, py, 24, fill=cb)
    with c.col("gold"):
        c.rrect(px - 14, py - 46, px + 14, py - 24, 5, fill=cb)
    lab = pop(t, 10.44, 0.35) * (1 - qz)
    if lab > 0.02:
        pill(c, 540, 1215, "VIRTUAL BUILDING · 55 ROOMS", 26, lab, 1.0, solid=False)
    if qz > 0:
        s = pop(t, 14.13, 0.4)
        if s > 0.02:
            c.rrect(540 - 350 * s, 960 - 250 * s, 540 + 350 * s, 960 + 250 * s, 30, fill=0, out=1.0, w=5)
            with c.col("gold"):
                pill(c, 540, 770, "QUIZ", 34, 1.0, s)
            c.text(540, 870, "WHAT ARE YOU", int(50 * s), 1.0)
            c.text(540, 940, "HOLDING RIGHT NOW?", int(50 * s), 1.0)
            for (x, txt, st) in ((390, "CARRYING", 15.88), (690, "JUST SET DOWN", 16.16)):
                pill(c, x, 1080, txt, 26, 0.9, pop(t, st), solid=False)


def sc3(c, t):  # 17.34 - 28.31  after a doorway: slower, less accurate; same distance; real rooms: same result
    pan = 1 - prog(t, 23.9, 0.3)
    if pan > 0.01:
        gy = 900
        c.line([(540, 600), (540, 1290)], 0.22 * pan, 3)
        with c.col("blue"):
            pill(c, 300, 545, "THROUGH A DOOR", 26, pan, pop(t, 17.4))
        pill(c, 780, 545, "SAME ROOM", 26, pan, pop(t, 17.7), solid=False)
        for (x0, x1) in ((90, 510), (570, 990)):
            c.line([(x0, gy), (x1, gy)], 0.35 * pan, 4)
        doorway(c, 300, gy, pan, col="blue", s=0.8)
        for (x0, x1) in ((130, 470), (610, 950)):
            x, bob = walk_x(t, 17.5, 1.5, x0, x1)
            with c.col("white"):
                person(c, x, gy - 30 - bob, 0.75, pan)
            dl = prog(t, 21.68, 0.5) * pan
            if dl > 0:
                dashline(c, x0, gy + 35, lerp(x0, x1, eo(dl)), gy + 35, 0.7 * pan, w=4, d=12)
                for xx in (x0, x1):
                    c.line([(xx, gy + 22), (xx, gy + 48)], 0.7 * dl, 4)
                c.text((x0 + x1) / 2, gy + 72, "SAME DISTANCE", 18, 0.65 * dl, track=5)
        bb = 1240
        for (x, hgt, st, col, lab) in ((230, 190, 19.08, "red", "TIME"), (370, 170, 19.86, "red", "ERRORS"),
                                       (710, 110, 19.08, "blue", "TIME"), (850, 80, 19.86, "blue", "ERRORS")):
            k = eo(prog(t, st, 0.6))
            if k > 0:
                with c.col(col):
                    c.rrect(x - 38, bb - hgt * k, x + 38, bb, 8, fill=pan)
                c.text(x, bb + 30, lab, 18, 0.6 * pan, track=4)
        if t > 19.08:
            c.line([(90, bb), (510, bb)], 0.35 * pan, 3)
            c.line([(570, bb), (990, bb)], 0.35 * pan, 3)
    rr = prog(t, 24.0, 0.3)
    if rr > 0:
        gy = 1180
        ground(c, b=0.35 * rr)
        doorway(c, 540, gy, rr, col="blue")
        x, bob = walk_x(t, 24.2, 2.4, 200, 860)
        base = gy - 40 - bob
        with c.col("white"):
            person(c, x, base, 1.0, rr)
        shoebox(c, x + 70, base - 80, 0.8, rr)
        pill(c, 540, 640, "REAL ROOMS · REAL BOXES", 30, rr, pop(t, 24.62), solid=False)
        sr = pop(t, 26.77, 0.4)
        if sr > 0.02:
            with c.col("gold"):
                pill(c, 540, 740, "SAME RESULT", 46, 1.0, sr)
                for (dx, dy, r) in ((-230, -40, 18), (235, -30, 14), (200, 50, 10)):
                    sparkle(c, 540 + dx, 740 + dy, r * sr, 1.0, rot=t)


CLIP_A = [(60, 380), (380, 700), (700, 1020)]
CLIP_B = [(70, 350), (400, 680), (730, 1010)]


def sc4(c, t):  # 28.31 - 40.13  brain saves scenes, not one long video; doorway = new scene; last one filed away
    cy = 900
    br = pop(t, 28.4, 0.4) * (1 - prog(t, 34.8, 0.3))
    if br > 0.02:
        with c.col("blue"):
            brain(c, 540, 650, 0.85 * br, 1.0)
    xe = lerp(60, 1020, eo(prog(t, 30.29, 0.9)))
    split = eio(prog(t, 33.07, 0.6))
    off = -t * 70
    cab = pop(t, 37.81, 0.35)
    drop = eio(prog(t, 38.3, 0.8))
    if split <= 0:
        with c.col("blue"):
            film(c, 60, xe, cy, 1.0, off=off)
        lv = prog(t, 31.23, 0.3) * (1 - prog(t, 32.9, 0.2))
        if lv > 0:
            c.text(540, 1035, "ONE LONG VIDEO", 22, 0.6 * lv, track=6)
    else:
        for k in range(3):
            (a0, a1), (b0, b1) = CLIP_A[k], CLIP_B[k]
            x0, x1 = lerp(a0, b0, split), lerp(a1, b1, split)
            yy = cy
            dim = 1.0
            if k == 0:
                dim = lerp(1.0, 0.55, prog(t, 36.56, 0.3))
                if drop > 0:
                    cxm = (x0 + x1) / 2
                    nx0 = lerp(x0, 210 - 110, drop)
                    nx1 = lerp(x1, 210 + 110, drop)
                    x0, x1 = nx0, nx1
                    yy = lerp(cy, 1040 + 100, drop)
            elif k == 1:
                dim = 1.0
            else:
                dim = 0.8
            clip = 1040 if (k == 0 and cab > 0) else None
            with c.col("blue"):
                film(c, x0, x1, yy, dim, off=off * (1 - split), frames=False, clip_y=clip)
            ic = prog(t, 33.75 + k * 0.12, 0.3)
            mx = (x0 + x1) / 2
            vis = ic * (1 - (drop if k == 0 else 0))
            if vis > 0.02 and (clip is None or yy < clip - 30):
                if k == 0:
                    with c.col("gold"):
                        scissors(c, mx - 6, yy, 0.8, vis * dim)
                elif k == 1:
                    fridge(c, mx, yy + 50, vis, s=0.26)
                else:
                    car(c, mx, yy + 30, 0.38, vis * dim)
            lab = prog(t, 33.75 + k * 0.12, 0.3) * (1 - (prog(t, 38.3, 0.3) if k == 0 else 0))
            if lab > 0:
                c.text((x0 + x1) / 2, cy + 115, f"SCENE {k + 1}", 20, 0.6 * lab * dim, track=5)
    md = pop(t, 34.98, 0.35) * (1 - prog(t, 38.2, 0.3))
    if md > 0.02:
        with c.col("gold"):
            mini_door(c, 375, cy, md)
    cl = pop(t, 36.4, 0.3) * (1 - prog(t, 38.4, 0.3))
    if cl > 0.02:
        clapper(c, 540, 715, 0.9 * cl, 1.0, snap=eob(prog(t, 36.56, 0.22)))
    if cab > 0.02:
        cabinet(c, 210, 1300, cab)
        with c.col("blue"):
            pill(c, 210, 1338, "FILED", 26, 1.0, pop(t, 39.07))


def sc5(c, t):  # 40.13 - 43.53  walking back into the first room didn't help
    gy = 1180
    ground(c, b=0.35)
    doorway(c, 540, gy, 1.0, col="blue")
    for (x, lab) in ((260, "ROOM 1"), (820, "ROOM 2")):
        c.text(x, gy + 45, lab, 22, 0.55, track=6)
    x, bob = walk_x(t, 40.2, 1.6, 840, 250)
    base = gy - 40 - bob
    with c.col("white"):
        person(c, x, base, 1.0, 1.0)
    sh = math.sin(t * 40) * 6 * prog(t, 42.31, 0.1) * (1 - prog(t, 42.7, 0.2))
    bx, by = x + 110 + sh, 820
    thought(c, bx, by, 72, 1.0, x + 20, base - 215)
    gh = prog(t, 41.7, 0.3) * (1 - prog(t, 42.31, 0.15))
    if gh > 0.01:
        scissors(c, bx - 6, by, 1.0, 0.3 * gh * (0.7 + 0.3 * math.sin(t * 18)))
    q = pop(t, 42.31, 0.3)
    if q > 0.02:
        with c.col("red"):
            c.text(bx, by + 4, "?", int(90 * q), 1.0)
    else:
        with c.col("red"):
            c.text(bx, by + 4, "?", 90, 1.0 - prog(t, 41.6, 0.3))
    dh = pop(t, 42.6, 0.35)
    if dh > 0.02:
        with c.col("red"):
            pill(c, 540, 640, "DIDN'T HELP", 40, 1.0, dh)


def sc6(c, t):  # 43.53 - 53.8  fair: 2021 study mostly couldn't repeat it; only when minds were busy; Monday
    bl = prog(t, 43.55, 0.3) * (1 - prog(t, 44.45, 0.2))
    if bl > 0.01:
        balance(c, 540, 930, 1.0, bl, tilt=0.18 * math.sin((t - 43.5) * 7) * math.exp(-(t - 43.5) * 1.5))
    cd = prog(t, 44.59, 0.3) * (1 - prog(t, 47.6, 0.3))
    if cd > 0.01:
        yo = 30 * (1 - eo(prog(t, 44.59, 0.4)))
        with c.col("blue"):
            c.rrect(240, 690 + yo, 840, 1000 + yo, 28, fill=0, out=cd, w=5)
        with c.col("gold"):
            c.text(540, 780 + yo, "2021", 96, cd)
        c.text(540, 875 + yo, "REPLICATION", 42, cd, track=6)
        c.text(540, 945 + yo, "McFADYEN ET AL.", 22, 0.65 * cd, track=5)
        st = pop(t, 45.67, 0.4)
        if st > 0.02:
            with c.col("red"):
                pill(c, 540, 1100, "MOSTLY NO EFFECT", 40, cd, st)
    pb = prog(t, 47.84, 0.35)
    if pb <= 0:
        return
    slide = eio(prog(t, 51.23, 0.5))
    px = lerp(540, 300, slide)
    jit = math.sin(t * 40) * 5 * prog(t, 50.17, 0.15) * (1 - prog(t, 51.1, 0.2))
    ground(c, b=0.35 * pb)
    person(c, px + jit, GROUND - 40, 1.0, pb)
    ml = pb * (1 - prog(t, 51.2, 0.3))
    if ml > 0.01:
        meter_h(c, 290, 790, 720, eio(prog(t, 48.2, 2.0)), "red", "MENTAL LOAD", ml)
        for k, (x, y, txt) in enumerate(((290, 920, "100 − 6"), (800, 880, "94 − 6"), (300, 1080, "88 − 6"), (790, 1050, "82 − 6"))):
            a = prog(t, 48.4 + k * 0.45, 0.25) * ml
            if a > 0:
                c.text(x, y - 12 * a, txt, 36, 0.75 * a)
    bq = pop(t, 50.17, 0.35) * (1 - prog(t, 51.1, 0.2))
    if bq > 0.02:
        with c.col("red"):
            c.text(px + 110, 880, "?", int(100 * bq), 1.0)
    cm = pop(t, 52.3, 0.4)
    if cm > 0.02:
        yo = 60 * (1 - cm)
        cal_day(c, 760, 920 - yo, min(1.0, cm))


def sc7(c, t):  # 53.8 - end  say what you're going for, out loud; make the goal louder than the door
    gy = 1200
    end = 1 - prog(t, DUR - 0.5, 0.5)
    ground(c, b=0.35 * end)
    dfade = lerp(1.0, 0.3, prog(t, 59.11, 0.7))
    dp = prog(t, 53.85, 0.3) * dfade * end
    doorway(c, 640, gy, dp, col="blue")
    x, bob = walk_x(t, 57.62, 1.0, 300, 820)
    base = gy - 40 - bob
    with c.col("white"):
        person(c, x, base, 1.0, end)
    sp = pop(t, 55.73, 0.35) * (1 - prog(t, 57.55, 0.2))
    if sp > 0.02:
        loud = 1 + 0.12 * math.sin(math.pi * prog(t, 57.06, 0.5))
        w, h = 380 * sp * loud, 130 * sp * loud
        bubble(c, 360, 780, w, h, 1.0, 318, 930)
        with c.col("gold"):
            scissors(c, 360 - w / 2 + 58 * sp, 780, 0.6 * sp * loud, 1.0)
            c.text(400, 782, "SCISSORS!", int(44 * sp * loud), 1.0)
        wv = prog(t, 57.06, 0.2)
        if wv > 0:
            with c.col("gold"):
                waves(c, 345, base - 175, 1.0, wv * sp, t)
    th = prog(t, 57.6, 0.3)
    if th > 0.01:
        bx, by = x + 90, 830
        thought(c, bx, by, 64, th * end, x + 20, base - 215)
        with c.col("gold"):
            scissors(c, bx - 6, by, 0.9, th * end)
        ck = pop(t, 58.6, 0.3)
        if ck > 0.02:
            with c.col("green"):
                c.circle(bx + 60, by - 55, 26 * ck, fill=end)
                c.line([(bx + 48, by - 55), (bx + 57, by - 45), (bx + 73, by - 66)], 0, 6)
    gs = pop(t, 58.45, 0.4)
    if gs > 0.02:
        big = 1 + 0.6 * eio(prog(t, 58.71, 0.6))
        with c.col("gold"):
            pill(c, 540, 630, "GOAL", 56, end, gs * big)


SCENES = [(0.0, 5.8, sc1), (5.8, 17.34, sc2), (17.34, 28.31, sc3), (28.31, 40.13, sc4), (40.13, 43.53, sc5),
          (43.53, 53.8, sc6), (53.8, DUR + 1, sc7)]

CAM_KEYS = [
    (0.0, 1.06, 420, 1000, 0), (1.44, 1.1, 560, 1020, 0.8), (4.21, 1.2, 430, 1080, 0.5),
    (5.8, 1.0, 540, 960, 0), (8.2, 1.0, 540, 1000, 0.5), (14.13, 1.04, 540, 980, 0.5),
    (17.34, 1.0, 540, 1000, 0), (19.08, 1.04, 540, 1000, 0.6), (21.68, 1.0, 540, 1000, 0.5),
    (24.0, 1.0, 540, 1000, 0), (26.77, 1.08, 540, 920, 0.5),
    (28.31, 1.0, 540, 980, 0), (33.07, 1.0, 540, 960, 0.6), (37.81, 1.0, 500, 1040, 0.6),
    (40.13, 1.0, 540, 1000, 0), (42.31, 1.1, 360, 960, 0.4),
    (43.53, 1.0, 540, 980, 0), (47.84, 1.04, 540, 1000, 0.5), (51.23, 1.0, 540, 1000, 0.5),
    (53.8, 1.0, 540, 1000, 0), (55.73, 1.06, 440, 960, 0.6), (58.45, 1.04, 600, 940, 0.6),
]
HIGHLIGHTS = [
    ("ring", 4.21, 5.8, 420, GROUND - 175, 230),
    ("spot", 5.9, 7.2, 540, 820, 260),
    ("spot", 15.5, 17.34, 540, 1000, 320),
    ("ring", 19.08, 21.6, 300, 1150, 150),
    ("spot", 26.77, 28.31, 540, 740, 300),
    ("ring", 34.98, 36.5, 375, 900, 80),
    ("spot", 39.07, 40.13, 210, 1160, 200),
    ("ring", 42.6, 43.53, 360, 820, 105),
    ("ring", 45.67, 47.6, 540, 1100, 230),
    ("spot", 50.17, 51.2, 540, 1000, 260),
    ("ring", 52.6, 53.8, 760, 920, 210),
    ("spot", 58.45, DUR, 540, 640, 380),
]
EMPH_T = [st for (_, _, ws) in CAPS for (_, st, sty) in ws if sty in ("b", "i")]
SCENE_STARTS = [a for (a, _, _) in SCENES]
FOOTERS = [
    (5.8, 17.34, "RADVANSKY, KRAWIETZ & TAMPLIN, QJEP 2011"),
    (17.34, 28.31, "RADVANSKY ET AL., QJEP 2011 · BARS ILLUSTRATIVE"),
    (43.53, 53.8, "McFADYEN ET AL., BMC PSYCHOLOGY 2021"),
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
    endf = 1 - prog(t, DUR - 0.5, 0.5)
    draw_caption(cap, t, fade=endf)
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
