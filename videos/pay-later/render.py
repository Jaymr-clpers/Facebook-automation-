"""Pay-later psychology reel (9:16 monochrome motion graphics), built on the psychology-reel engine.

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
DUR = 78.6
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
        _fc[k] = ImageFont.truetype(font_path(name), int(size * SS))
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


# ---------------------------------------------------------------- captions
# One caption per line; tokens map 1:1 onto the voiceover's words (words.json, from speech-to-text).
CAPTIONS = [
    "Four *easy* payments of ^$24.99.",
    "Feels like ^nothing, right?",
    "Well, that's almost a ^hundred fucking dollars.",
    "The store just *chopped* that shit into pieces",
    "too ^small for your brain to bother adding up.",
    "And today, it feels like you're *barely* paying a damn thing.",
    "Every time you pay, your brain feels a ^sting.",
    "Researchers call it the *pain* *of* *paying.*",
    "Split the price, push that shit until *later,*",
    "and suddenly, spending doesn't ^hurt as much.",
    "One study tracked shoppers' bank data.",
    "After their *first* pay-later purchase,",
    "total spending went up about ^60 fucking dollars a week.",
    "And that shit *stayed* up.",
    "It hits hardest at the end of the ^month,",
    "when you're *broke* as fuck.",
    "Late at ^night,",
    "tired and scrolling through shit you don't even *need.*",
    "Or juggling payments across ^three different apps,",
    "wondering where the fuck your *money* went.",
    "That's not a personal *failure.*",
    "The whole damn checkout process is ^designed",
    "so the *full* *price* is the last fucking thing you notice.",
    "So this week, before you buy some random shit in installments,",
    "do the fucking ^math.",
    "^Multiply it back.",
    "Say the full damn price *out* *loud.*",
    "If you wouldn't pay it *today,*",
    "four payments won't *magically* make that shit cheaper.",
    "You're not ^saving money.",
    "You're just *spreading* out the financial pain.",
    "Because no matter how small you *slice* that shit,",
    "^debt is still fucking ^debt.",
]
CENSOR = False      # True -> f*cking / sh*t in the captions (the voice is unchanged)
_CENS = {"fucking": "f*cking", "fuck": "f*ck", "shit": "sh*t", "damn": "d*mn"}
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
def sc1(c, t):  # 0 - 4.52  hook: checkout screen
    s = lerp(0.85, 1.0, pop(t, 0.0, 0.4))
    phone(c, 540, 880, 380 * s, 640 * s, 1.0)
    c.text(540, 620, "CHECKOUT", 24, 0.6 * prog(t, 0.0, 0.3), track=7)
    bag(c, 540, 770, pop(t, 0.15, 0.4), 1.0)
    pill(c, 540, 895, "PAY IN 4", 26, 0.75, pop(t, 0.7), solid=False)
    sc = pop(t, 1.3, 0.4)
    if sc > 0.02:
        c.text(540, 990, "4 × $24.99", 64 * sc, prog(t, 1.3, 0.15))
    pill(c, 540, 1110, "CONTINUE", 28, 1.0, pop(t, 1.9))
    p = prog(t, 3.06, 0.3)
    if p > 0:
        c.text(540, 1040, "TODAY: JUST $24.99", 20, 0.55 * p, track=5)


def sc2(c, t):  # 4.52 - 7.66  "almost a hundred dollars"
    ground(c)
    for i, x0 in enumerate(PX):
        a = prog(t, 4.52 + i * 0.05, 0.15)
        m = eo(prog(t, 5.26 + i * 0.12, 0.45))
        x = lerp(x0, 540, m)
        base = lerp(GROUND, GROUND - i * PIECE, m)
        piece(c, x, base, a)
        c.text(x0, GROUND + 50, "$24.99", 22, 0.6 * a * (1 - m), track=3)
    v = eo(prog(t, 5.5, 1.1))
    counter(c, 540, 760, "TOTAL", "${:.2f}".format(99.96 * v), prog(t, 5.45, 0.2), 110)


def sc3(c, t):  # 7.66 - 12.3  chopped into pieces too small to add up
    ground(c)
    sp = eo(prog(t, 8.4, 0.55))
    for i in range(4):
        x = lerp(540, PX[i], sp)
        base = lerp(GROUND - i * PIECE, GROUND, sp)
        piece(c, x, base, 1.0)
    k = prog(t, 8.24, 0.22)                     # the chop
    if 0 < k and t < 8.75:
        b = 1 - prog(t, 8.5, 0.25)
        x0, x1 = 360, 720
        for j in range(1, 4):
            y = GROUND - j * PIECE + 4
            c.line([(x0, y + 30), (lerp(x0, x1, eo(k)), y + 30 - 60 * eo(k))], b, 4)
    for i in range(4):
        pill(c, PX[i], GROUND - PIECE - 55, "$24.99", 24, 1.0, pop(t, 9.2 + i * 0.08))
    plus = prog(t, 10.9, 0.25)
    dimp = lerp(1.0, 0.22, prog(t, 11.36, 0.4))
    for i in range(3):
        if plus > 0:
            c.text((PX[i] + PX[i + 1]) / 2, GROUND - 40, "+", 54, plus * dimp)
    pill(c, 540, 860, "TOTAL  ?", 36, 0.8, pop(t, 11.45), solid=False)


def sc4(c, t):  # 12.3 - 15.72  today it barely costs anything
    ground(c)
    later = prog(t, 12.42, 0.4)
    lit = [1.0] + [lerp(1.0, 0.3, later)] * 3
    slots(c, 1.0, lit=lit)
    for i in range(4):
        y = 1120 - (0 if i == 0 else 30 * eo(later))
        piece(c, PX[i], y, lit[i])
    pill(c, 270, 960, "$24.99 TODAY", 28, 1.0, pop(t, 13.2))
    pill(c, 630, 940, "LATER", 28, 0.5, pop(t, 12.6), solid=False)


def sc5(c, t):  # 15.72 - 18.86  every time you pay: a sting
    ground(c)
    person(c, 360, GROUND - 40, 1.0, prog(t, 15.72, 0.15) * 0.4 + 0.6)
    lit = prog(t, 16.6, 0.2)
    reader(c, 720, 1010, 1.0, lit)
    m = eio(prog(t, 15.9, 0.6))
    bob = math.sin(prog(t, 16.5, 0.3) * math.pi) * 12
    card(c, lerp(450, 720, m), lerp(1080, 905, m) + bob, 0.8, 1.0)
    s = pop(t, 17.94, 0.3)
    sting(c, 430, 950, 46 * s, 1.0, rot=t * 0.6)
    sting(c, 300, 930, 24 * s, 0.7, rot=-t)


def sc6(c, t):  # 18.86 - 21.46  pain of paying
    ground(c)
    person(c, 330, GROUND - 40, 1.0, 0.55)
    sting(c, 400, 950, 40, 0.8, rot=t * 0.6)
    f = eo(prog(t, 18.9, 0.8)) * 0.85
    meter(c, 740, 820, 1240, f, 1.0)
    pill(c, 540, 690, "PAIN OF PAYING", 32, 1.0, pop(t, 19.9))


def sc7(c, t):  # 21.46 - 26.6  split it, push it later, it hurts less
    ground(c)
    push = eo(prog(t, 22.56, 0.6))
    for i in range(4):
        if i == 0:
            x, base, b = 260, GROUND, 1.0
        else:
            x = lerp(260, 560, push)
            base = lerp(GROUND - i * PIECE, GROUND - (i - 1) * PIECE, push)
            b = lerp(1.0, 0.32, push)
        piece(c, x, base, b)
    if push > 0.3:
        c.text(560, GROUND + 50, "LATER", 22, 0.5 * prog(t, 22.8, 0.3), track=7)
        c.text(260, GROUND + 50, "TODAY", 22, 0.7 * prog(t, 22.8, 0.3), track=7)
    lab = "$99.96" if push < 0.5 else "$24.99"
    pill(c, 260, lerp(GROUND - 4 * PIECE - 50, GROUND - PIECE - 50, push), lab, 32, 1.0,
         lerp(lerp(0.85, 1.0, pop(t, 21.46, 0.3)), 1.0, push))
    f = lerp(0.85, 0.22, eo(prog(t, 24.22, 0.7)))
    meter(c, 840, 820, 1240, f, 1.0)


CH_X0, CH_X1, CH_Y = 150, 950, 1200
CH_LOW, CH_HIGH, CH_MARK = 1085, 935, 500


def chart_y(x):
    j = 10 * math.sin(x * 0.045) + 6 * math.sin(x * 0.11 + 1.3)
    if x < CH_MARK + 10:
        return CH_LOW + j
    k = clamp((x - CH_MARK - 10) / 40)
    return lerp(CH_LOW, CH_HIGH, eio(k)) + j


def sc8(c, t):  # 26.6 - 36.22  the study: spending steps up and stays up
    a = lerp(0.5, 1.0, prog(t, 26.6, 0.3))
    c.line([(CH_X0, 690), (CH_X0, CH_Y), (CH_X1, CH_Y)], 0.55 * a, 4)
    c.text(CH_X0, 650, "WEEKLY SPENDING", 22, 0.6 * a, anchor="lm", track=6)
    c.text(CH_X1, CH_Y + 40, "WEEKS", 20, 0.45 * a, anchor="rm", track=6)
    for k in range(9):
        x = CH_X0 + 90 * (k + 0.5)
        c.line([(x, CH_Y), (x, CH_Y + 12)], 0.4 * a, 3)
    xe = CH_X0
    xe = lerp(CH_X0, 480, eio(prog(t, 27.0, 1.4)))
    xe = max(xe, lerp(480, 740, eio(prog(t, 31.2, 2.0))) if t >= 31.2 else xe)
    xe = max(xe, lerp(740, CH_X1 - 10, eio(prog(t, 34.8, 1.0))) if t >= 34.8 else xe)
    if xe > CH_X0 + 4:
        pts = [(x, chart_y(x)) for x in np.arange(CH_X0, xe, 6)] + [(xe, chart_y(xe))]
        c.line(pts, 1.0, 6)
        c.circle(xe, chart_y(xe), 11, fill=1.0)
    m = prog(t, 28.54, 0.5)
    if m > 0:
        dashline(c, CH_MARK, CH_Y, CH_MARK, lerp(CH_Y, 780, eo(m)), 0.75, 4)
        pill(c, CH_MARK, 760, "FIRST PAY-LATER", 24, 1.0, pop(t, 29.7))
    u = prog(t, 32.38, 0.4)
    if u > 0:
        xb = 790
        c.line([(xb, CH_LOW), (xb, lerp(CH_LOW, CH_HIGH + 12, eo(u)))], 0.8, 4)
        c.line([(xb - 14, CH_LOW), (xb + 14, CH_LOW)], 0.8, 4)
        pill(c, 830, 860, "+$60 / WEEK", 34, 1.0, pop(t, 32.38))


def sc9(c, t):  # 36.22 - 39.64  end of the month, broke
    ground(c)
    day = int(round(lerp(24, 30, eo(prog(t, 36.4, 1.4)))))
    cal_page(c, 320, 1000, day, 1.0)
    v = lerp(340, 12, eo(prog(t, 36.5, 1.7)))
    counter(c, 770, 760, "BALANCE", "${:,.0f}".format(v), 1.0, 104)
    wallet(c, 770, 1120, 1.0, eo(prog(t, 38.58, 0.35)))


def sc10(c, t):  # 39.64 - 43.5  late at night, scrolling
    moon(c, 240, 720, 56 * lerp(0.6, 1.0, pop(t, 39.64, 0.4)), 1.0)
    for (x, y, r, ph) in [(340, 660, 14, 0.1), (160, 830, 10, 0.25), (380, 820, 9, 0.4)]:
        sparkle(c, x, y, r * pop(t, 39.8 + ph, 0.4), 0.7, rot=t * 0.5)
    pill(c, 250, 960, "1:12 AM", 30, 1.0, pop(t, 39.98))
    px, py, pw, ph_ = 680, 900, 340, 580
    phone(c, px, py, pw, ph_, 1.0)
    top, bot = py - ph_ / 2 + 60, py + ph_ / 2 - 30
    off = 70 * (t - 39.64) + 190 * max(0, t - 41.26)
    for k in range(-1, 40):
        y = top + 80 + k * 150 - (off % 150) + 0 * k
        idx = k + int(off // 150)
        if y < top + 55 or y > bot - 55:
            continue
        b = clamp(min(y - top - 55, bot - 55 - y) / 50)
        c.rrect(px - 135, y - 60, px + 135, y + 60, 16, fill=0, out=b * 0.85, w=4)
        c.rrect(px - 120, y - 45, px - 30, y + 45, 10, fill=b * 0.35)
        c.line([(px - 10, y - 20), (px + 110, y - 20)], b * 0.6, 6)
        c.line([(px - 10, y + 8), (px + 60, y + 8)], b * 0.4, 6)
        if idx % 2 == 0:
            c.rrect(px + 40, y + 24, px + 115, y + 46, 11, fill=b * 0.8)
    ground(c, x0=80, x1=440)
    items = [prog(t, 42.2 + k * 0.3, 0.3) for k in range(3)]
    if items[0] > 0 or t > 41.8:
        cart(c, 260, GROUND, 0.85, prog(t, 41.8, 0.25), 3, [eob(p) for p in items])


def app_tile(c, x, y, b, s, name):
    if s <= 0.02:
        return
    phone(c, x, y, 210 * s, 320 * s, b)
    c.text(x, y - 90 * s, name, 22 * s, 0.6 * b, track=5)
    pill(c, x, y - 20 * s, "1 OF 4", 26, b, s)
    for k in range(4):
        cx = x - 54 * s + k * 36 * s
        if k == 0:
            c.circle(cx, y + 60 * s, 11 * s, fill=b)
        else:
            c.circle(cx, y + 60 * s, 11 * s, out=b * 0.6, w=3)


def sc11(c, t):  # 43.5 - 48.26  juggling plans across three apps
    ground(c)
    names = ["SHOP", "TECH", "STYLE"]
    for k, (x, st) in enumerate(zip((230, 540, 850), (43.6, 44.7, 45.2))):
        app_tile(c, x, 820, 1.0, pop(t, st, 0.4), names[k])
    op = eo(prog(t, 46.2, 0.3))
    wallet(c, 540, 1150, 1.0, op)
    for k in range(9):
        st = 46.3 + k * 0.13
        p = prog(t, st, 0.55)
        if 0 < p < 1:
            tx = (230, 540, 850)[k % 3]
            x = lerp(540, tx, eio(p))
            y = lerp(1060, 960, eio(p)) - math.sin(p * math.pi) * 140
            c.circle(x, y, 16, fill=1.0 - 0.6 * p)
    q = pop(t, 47.4, 0.4)
    if q > 0.02:
        c.text(740, 1120 - 20 * q, "?", 110 * q, 1.0)


def sc12(c, t):  # 48.26 - 50.02  not a personal failure
    ground(c)
    person(c, 540, GROUND - 40, 1.05, 1.0)
    s = pop(t, 48.3, 0.35)
    strike = eo(prog(t, 49.2, 0.3))
    pill(c, 540, 790, "PERSONAL FAILURE", 34, lerp(1.0, 0.4, strike), s, solid=False)
    if strike > 0:
        c.line([(540 - 230, 790 + 30), (540 - 230 + 460 * strike, 790 - 30 * (2 * strike - 1))], 1.0, 6)


def sc13(c, t):  # 50.02 - 55.56  checkout designed so the total is last
    phone(c, 540, 930, 430, 720, 1.0)
    c.text(540, 640, "CHECKOUT", 24, 0.6, track=7)
    sc = lerp(0.85, 1.0, pop(t, 50.02, 0.35))
    c.text(540, 770, "4 × $24.99", 76 * sc, 1.0)
    c.text(540, 840, "PAY IN 4  ·  0% INTEREST", 22, 0.6, track=3)
    sparkle(c, 760, 720, 26 * pop(t, 51.96, 0.4), 1.0, rot=t)
    pill(c, 540, 1010, "CONTINUE", 32, 1.0, lerp(0.9, 1.0, pop(t, 50.2)))
    c.line([(380, 1120), (700, 1120)], 0.2, 3)
    c.text(540, 1200, "Order total: $99.96", 21, lerp(0.32, 0.6, prog(t, 54.0, 0.6)))


def sc14(c, t):  # 55.56 - 61.24  before you buy in installments, do the math
    ground(c)
    cart(c, 320, GROUND, 1.0, 1.0, 1, [pop(t, 57.6, 0.35)])
    pill(c, 320, 880, "4 × $24.99", 34, 1.0, pop(t, 58.62))
    a = prog(t, 59.4, 0.25)
    if a > 0:
        d1 = "24.99 × 4" if t >= 60.0 else ""
        d2 = "99.96" if t >= 60.32 else ("24.99" if t >= 59.7 else "0")
        calc(c, 770, 1000, a, d1, d2)


def sc15(c, t):  # 61.24 - 64.76  multiply it back, say it out loud
    ground(c)
    for i, x0 in enumerate(PX):
        m = eo(prog(t, 61.35 + i * 0.1, 0.45))
        piece(c, lerp(x0, 700, m), lerp(GROUND, GROUND - i * PIECE, m), 1.0)
    pill(c, 700, GROUND - 4 * PIECE - 55, "$99.96", 38, 1.0, pop(t, 61.95))
    a = prog(t, 62.4, 0.25)
    if a > 0:
        person(c, 280, GROUND - 40, 1.0, a)
        s = pop(t, 63.2, 0.35)
        if s > 0.02:
            bubble(c, 330, 800, 300 * s, 140 * s, 1.0, 300, 960)
            c.text(330, 800, "$99.96", 54 * s, 1.0)


def sc16(c, t):  # 64.76 - 69.2  four payments won't make it cheaper
    s = lerp(0.85, 1.0, pop(t, 64.76, 0.35))
    w, h = 400 * s, 220 * s
    cx, cy = 540, 760
    c.rrect(cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2, 24, fill=0, out=1.0, w=5)
    c.text(cx, cy - 45 * s, "PAY $99.96 TODAY?", 32 * s, 1.0)
    no = prog(t, 65.62, 0.25)
    pill(c, cx - 75 * s, cy + 45 * s, "YES", 28, 0.6, s, solid=False)
    pill(c, cx + 75 * s, cy + 45 * s, "NO", 28, lerp(0.6, 1.0, no), s, solid=no > 0.5)
    ground(c)
    xs = [180, 330, 480, 630]
    for i, x in enumerate(xs):
        a = prog(t, 66.38 + i * 0.07, 0.2)
        piece(c, x, GROUND, a, w=120)
        fz = prog(t, 67.9, 0.5)
        sp = pop(t, 67.34 + i * 0.06, 0.35) * (1 - fz)
        sparkle(c, x + 45, GROUND - PIECE - 30, 26 * sp, 1.0, rot=t)
    eq = pop(t, 68.46)
    if eq > 0.02:
        c.text(735, GROUND - 40, "=", 64 * eq, 1.0)
    pill(c, 865, GROUND - 40, "$99.96", 34, 1.0, eq)


def sc17(c, t):  # 69.2 - 72.92  not saving, just spreading the pain
    ground(c)
    counter(c, 540, 760, "SAVED", "$0.00", lerp(0.6, 1.0, pop(t, 69.2, 0.3)), 120)
    a = prog(t, 70.6, 0.3)
    slots(c, a)
    for i, x in enumerate(PX):
        s = pop(t, 71.0 + i * 0.22, 0.35)
        sting(c, x, 1060, 40 * s, 1.0, rot=t * 0.5 + i)


def sc18(c, t):  # 72.92 - end  debt is still debt
    ground(c)
    end = 1 - prog(t, DUR - 0.5, 0.5)
    sl = eo(prog(t, 74.42, 0.6))
    back = eob(prog(t, 75.7, 0.5))
    for k in range(8):
        y_whole = GROUND - k * (PHH + PGAP)
        x_sl = 190 + k * 100
        x = lerp(lerp(540, x_sl, sl), 540, back)
        base = lerp(lerp(y_whole, GROUND, sl), y_whole, back)
        w = lerp(lerp(PW, 70, sl), PW, back)
        coins(c, x, base, [end], w=w, h=PHH, gap=PGAP)
    if 73.85 < t < 74.65:
        k = prog(t, 73.88, 0.3)
        for j in range(1, 8):
            y = GROUND - j * (PHH + PGAP) + 4
            c.line([(420, y), (lerp(420, 660, eo(k)), y)], 1 - prog(t, 74.42, 0.2), 3)
    pill(c, 540, GROUND - 8 * (PHH + PGAP) - 60, "DEBT  $99.96", 40, end, pop(t, 76.16))


SCENES = [(0.0, 4.52, sc1), (4.52, 7.66, sc2), (7.66, 12.3, sc3), (12.3, 15.72, sc4),
          (15.72, 18.86, sc5), (18.86, 21.46, sc6), (21.46, 26.6, sc7), (26.6, 36.22, sc8),
          (36.22, 39.64, sc9), (39.64, 43.5, sc10), (43.5, 48.26, sc11), (48.26, 50.02, sc12),
          (50.02, 55.56, sc13), (55.56, 61.24, sc14), (61.24, 64.76, sc15), (64.76, 69.2, sc16),
          (69.2, 72.92, sc17), (72.92, DUR + 1, sc18)]

# (time, zoom, focus_x, focus_y, ease_seconds); ease 0 = hard cut
CAM_KEYS = [
    (0.0, 1.25, 540, 880, 0), (1.2, 1.0, 540, 1000, 0.7), (3.0, 1.3, 540, 1000, 0.5),
    (4.52, 1.0, 540, 1050, 0), (5.6, 1.25, 540, 900, 0.6),
    (7.66, 1.25, 540, 1100, 0), (8.4, 1.0, 540, 1050, 0.6), (11.3, 1.15, 540, 980, 0.5),
    (12.3, 1.0, 540, 1050, 0), (13.0, 1.3, 330, 1050, 0.6),
    (15.72, 1.2, 520, 1050, 0), (17.6, 1.35, 400, 1000, 0.4),
    (18.86, 1.1, 540, 1000, 0), (19.9, 1.2, 600, 900, 0.6),
    (21.46, 1.05, 540, 1060, 0), (22.5, 1.0, 540, 1030, 0.6), (24.1, 1.3, 800, 1040, 0.6),
    (26.6, 1.0, 540, 950, 0), (28.5, 1.2, 470, 960, 0.6), (31.1, 1.05, 560, 960, 0.6),
    (32.3, 1.35, 760, 960, 0.5), (34.7, 1.1, 720, 960, 0.6),
    (36.22, 1.05, 520, 960, 0), (36.9, 1.2, 340, 980, 0.5), (37.9, 1.25, 770, 900, 0.5),
    (39.64, 1.2, 300, 820, 0), (40.6, 1.1, 640, 900, 0.6), (42.0, 1.25, 320, 1080, 0.5),
    (43.5, 1.0, 540, 950, 0), (46.2, 1.2, 540, 1030, 0.5),
    (48.26, 1.2, 540, 960, 0),
    (50.02, 1.15, 540, 820, 0), (52.6, 1.6, 540, 1190, 1.0),
    (55.56, 1.15, 330, 1060, 0), (59.4, 1.25, 760, 990, 0.5),
    (61.24, 1.0, 540, 1050, 0), (62.3, 1.15, 460, 980, 0.5),
    (64.76, 1.25, 540, 800, 0), (66.3, 1.0, 540, 1000, 0.5), (68.3, 1.3, 760, 1150, 0.4),
    (69.2, 1.3, 540, 760, 0), (70.6, 1.0, 540, 1000, 0.6),
    (72.92, 1.15, 540, 1080, 0), (74.0, 1.0, 540, 1050, 0.5), (75.7, 1.3, 540, 1020, 1.4),
]
# (kind, start, end, x, y, r)
HIGHLIGHTS = [
    ("spot", 0.0, 4.52, 540, 880, 260), ("ring", 3.32, 4.52, 540, 995, 172),
    ("ring", 6.12, 7.66, 540, 760, 200),
    ("ring", 11.45, 12.3, 540, 860, 130),
    ("spot", 13.2, 15.72, 270, 1060, 160), ("ring", 13.88, 15.72, 270, 1090, 95),
    ("spot", 15.9, 18.86, 720, 1000, 170), ("ring", 17.94, 18.86, 430, 950, 75),
    ("spot", 19.9, 21.46, 740, 1030, 200),
    ("ring", 21.86, 22.5, 260, 1040, 120), ("spot", 24.2, 26.6, 840, 1030, 200),
    ("ring", 24.92, 26.6, 840, 1030, 120),
    ("ring", 29.7, 31.1, 500, 760, 140), ("spot", 32.38, 34.7, 790, 980, 200),
    ("ring", 32.45, 34.6, 830, 860, 150), ("ring", 35.2, 36.22, 940, CH_HIGH, 60),
    ("spot", 36.4, 37.9, 320, 1000, 200), ("ring", 38.92, 39.64, 770, 760, 160),
    ("spot", 40.6, 42.0, 680, 900, 240), ("ring", 42.84, 43.5, 260, 1080, 110),
    ("spot", 46.3, 48.26, 540, 1100, 220),
    ("spot", 48.26, 50.02, 540, 1080, 220), ("ring", 49.2, 50.02, 540, 790, 250),
    ("spot", 50.1, 52.6, 540, 770, 230), ("ring", 54.0, 55.56, 540, 1200, 150),
    ("ring", 58.7, 59.4, 320, 880, 140), ("spot", 59.6, 61.24, 770, 1000, 220),
    ("ring", 60.4, 61.24, 770, 916, 130),
    ("spot", 61.95, 64.76, 700, 1050, 220), ("ring", 63.4, 64.76, 330, 800, 175),
    ("ring", 65.62, 66.3, 615, 805, 70), ("ring", 68.5, 69.2, 865, 1220, 110),
    ("ring", 70.0, 70.6, 540, 760, 170), ("spot", 71.0, 72.92, 540, 1100, 380),
    ("spot", 75.7, DUR, 540, 1000, 300),
]
EMPH_T = [st for (_, _, ws) in CAPS for (_, st, sty) in ws if sty in ("b", "i")]
SCENE_STARTS = [a for (a, _, _) in SCENES]

# screen-space labels at the bottom: (start, end, text)
FOOTERS = [
    (0.2, 15.72, "ILLUSTRATIVE NUMBERS"),
    (19.9, 21.46, "PRELEC & LOEWENSTEIN, 1998"),
    (21.46, 26.6, "ILLUSTRATIVE NUMBERS"),
    (26.6, 36.22, "DI MAGGIO, KATZ & WILLIAMS · NBER 2022"),
    (50.02, 69.2, "ILLUSTRATIVE NUMBERS"),
    (72.92, DUR - 0.5, "ILLUSTRATIVE NUMBERS"),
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
