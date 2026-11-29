"""EXAMPLE renderer from a finished reel ('The Hidden Shine', 9:16 monochrome motion graphics).

REUSE as-is (the engine): canvas Cv, easing helpers, asset functions (car, person, coins, pill,
counter, screen, sparkle, clock, ...), captions (SEGS/GROUPS markup: *italic*, ^BIG), camera(),
draw_highlights(), render(), and the video/stills entry point.
REPLACE per video: SEGS + GROUPS (your voiceover timings), the scene functions sc1..scN,
SCENES, CAM_KEYS, HIGHLIGHTS, DUR, and the footer time ranges in render().
Fonts: uses Windows fonts (segoeuib.ttf, georgiai.ttf) from C:/Windows/Fonts/; on macOS/Linux
change FONTS and the font names to any bold sans + italic serif you have.
Needs: Python 3, Pillow, numpy, ffmpeg on PATH.

Usage:
  python render.py stills OUTDIR t1 t2 ...   -> PNG frames at given seconds
  python render.py video AUDIO OUT.mp4       -> full render with voiceover
"""
import math, sys, subprocess, os
from multiprocessing import Pool
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageChops

W, H, FPS, SS = 1080, 1920, 30, 2
DUR = 54.9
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


# ---------------------------------------------------------------- captions
SEGS = [
    (0.05, 2.45, "Some car washes *barely* make money on the ^wash."),
    (2.98, 4.61, "The basic wash is ten dollars."),
    (5.05, 7.30, "Water, soap and staff eat *seven.*"),
    (7.86, 8.64, "Three dollars left."),
    (9.34, 11.12, "The six-dollar shine costs them one."),
    (11.69, 12.34, "^Five *kept.*"),
    (12.85, 14.46, "What you came for pays the bills."),
    (15.01, 16.26, "The ^extra pays the owner."),
    (16.93, 17.97, "Airlines sell the seat,"),
    (18.32, 19.11, "then the legroom."),
    (19.62, 20.71, "Hotels sell the room,"),
    (21.07, 22.09, "then the late checkout."),
    (22.67, 24.85, "Now picture two car washes on the same road,"),
    (25.28, 26.72, "two hundred cars a day each."),
    (27.27, 29.36, "The first sells the wash and *nothing* else."),
    (29.87, 30.86, "Three dollars a car."),
    (31.24, 32.20, "Six hundred a day."),
    (32.96, 35.00, "The second asks one question at the screen:"),
    (35.33, 37.57, "add the shine? Two in five say yes."),
    (37.93, 38.68, "Four hundred more."),
    (38.98, 39.94, "Then a tire shine."),
    (40.60, 42.47, "Forty more yeses, another hundred."),
    (42.78, 43.58, "Same cars."),
    (43.86, 44.82, "^Eleven ^hundred a day."),
    (45.18, 45.86, "Almost *double.*"),
    (46.33, 49.05, "This week, offer one small upgrade right when people pay."),
    (49.52, 50.74, "Count the yeses out of ten."),
    (51.07, 52.16, "The wash brings them in."),
    (52.51, 54.00, "The ^shine is the *business.*"),
]
GROUPS = [[0], [1], [2], [3], [4], [5], [6], [7], [8, 9], [10, 11], [12], [13], [14],
          [15, 16], [17], [18], [19], [20, 21], [22], [23], [24], [25], [26], [27], [28]]


def build_captions():
    caps = []
    for gi, grp in enumerate(GROUPS):
        words = []
        for si in grp:
            s, e, txt = SEGS[si]
            toks = txt.split()
            wts = [len(tk.strip("*^")) + 2 for tk in toks]
            tot = sum(wts)
            acc = 0
            for tk, wt in zip(toks, wts):
                st = s + (acc / tot) * (e - s) * 0.92
                acc += wt
                sty = "i" if tk.startswith("*") else ("b" if tk.startswith("^") else "n")
                wd = tk.strip("*^")
                words.append((wd.upper() if sty == "b" else wd, st, sty))
        caps.append(words)
    starts = [cw[0][1] for cw in caps]
    out = []
    for i, cw in enumerate(caps):
        end = starts[i + 1] - 0.02 if i + 1 < len(caps) else DUR
        out.append((cw[0][1] - 0.05, end, cw))
    return out


CAPS = build_captions()
CAP_SIZE, CAP_Y, CAP_LH, CAP_MAXW = 60, 300, 80, 900


CAP_STY = {"n": ("segoeuib.ttf", 60), "i": ("georgiai.ttf", 66), "b": ("segoeuib.ttf", 96)}


def put_word(c, x, base_y, wd, f, b, blur):
    """Draw a word (left/baseline anchored, 1x coords) with optional blur, additively."""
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
        q = prog(t, e - 0.16, 0.16) if e < DUR else 0.0   # blur-out before next caption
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
def sc1(c, t):  # 0 - 2.7  hook
    ground(c)
    ax = 540
    arch(c, ax, GROUND, 1.1, 1.0, phase=t * 4)
    cx = lerp(-200, ax, eo(prog(t, 0.0, 0.9)))
    car(c, cx, GROUND, 1.05, 1.0)
    # a single thin coin: "barely"
    p = prog(t, 0.55, 0.3)
    coins(c, 900, GROUND, [0.9 * p], w=90, h=22)
    if p > 0:
        c.text(900, GROUND - 60, "PROFIT", 20, 0.55 * p, track=6)


def sc2(c, t):  # 2.7 - 7.58
    ground(c)
    car(c, 300, GROUND, 1.05, 1.0)
    pill(c, 300, GROUND - 190, "$10", 40, 1.0, eob(prog(t, 3.75, 0.35)))
    # stack of 10 bars
    lv = []
    eat = prog(t, 6.7, 0.5)
    for i in range(10):
        a = prog(t, 3.85 + i * 0.05, 0.15)
        if i >= 3:
            a *= lerp(1.0, 0.12, eat)
        lv.append(a)
    coins(c, 760, GROUND, lv, w=150, h=28, gap=9)
    # cost icons
    icons = [(5.05, "drop", 640), (5.75, "soap", 760), (6.35, "staff", 880)]
    for (st, kind, x) in icons:
        p = eob(prog(t, st, 0.35))
        if p <= 0:
            continue
        b = prog(t, st, 0.15)
        y = 760
        if kind == "drop":
            drop_icon(c, x, y, 0.95 * p, b)
        elif kind == "soap":
            soap_icon(c, x, y, 1.0 * p, b)
        else:
            c.circle(x, y - 30 * p, 18 * p, fill=b)
            c.rrect(x - 28 * p, y - 8 * p, x + 28 * p, y + 44 * p, 26 * p, fill=b)
    pill(c, 760, 870, "−$7", 32, 1.0, eob(prog(t, 6.9, 0.35)), solid=False)
    footer(c, prog(t, 3.8, 0.4))


def sc3(c, t):  # 7.58 - 12.6
    ground(c)
    lx, rx = 320, 760
    dimL = lerp(1.0, 0.45, prog(t, 11.7, 0.4))
    # left: wash keeps $3
    coins(c, lx, GROUND, [dimL] * 3, w=170, h=34, gap=12)
    pill(c, lx, GROUND - 3 * 46 - 50, "$3", 40, dimL, eob(prog(t, 7.86, 0.35)))
    c.text(lx, GROUND + 50, "WASH", 22, 0.6 * dimL, track=7)
    # right: shine
    a = prog(t, 9.34, 0.2)
    if a > 0:
        lost = prog(t, 10.45, 0.45)
        kept = prog(t, 11.69, 0.3)
        lv = []
        for i in range(6):
            pi = prog(t, 9.5 + i * 0.07, 0.15)
            v = pi * lerp(0.75, 1.0, kept)
            if i == 5:
                v = pi * lerp(0.75, 0.1, lost)
            lv.append(v)
        coins(c, rx, GROUND, lv, w=170, h=34, gap=12)
        lab = "$6" if kept <= 0 else "$5 KEPT"
        top = GROUND - (5 if lost > 0.5 else 6) * 46 - 50
        pill(c, rx, top, lab, 40, 1.0, eob(prog(t, 9.6, 0.35)) if kept <= 0 else eob(kept))
        pill(c, rx + 175, GROUND - 5 * 46 - 17 + lost * 60, "−$1", 28, 0.9 * (1 - kept),
             eob(prog(t, 10.6, 0.3)), solid=False)
        c.text(rx, GROUND + 50, "SHINE", 22, 0.6, track=7)
        sp = eob(prog(t, 9.4, 0.4))
        sparkle(c, rx - 120, top - 70, 34 * sp, 1.0, rot=t * 0.8)
        sparkle(c, rx + 70, top - 95, 20 * sp, 0.8, rot=-t)
    footer(c, 1.0)


def sc4(c, t):  # 12.6 - 16.6
    ground(c)
    dim = lerp(1.0, 0.35, prog(t, 15.0, 0.4))
    arch(c, 300, GROUND, 0.85, dim, phase=t * 4)
    car(c, 300, GROUND, 0.8, dim)
    for i in range(3):
        st = 13.55 + i * 0.25
        p = prog(t, st, 1.0)
        if 0 < p < 1:
            x = 300 + (i - 1) * 90 + p * 40 * (i - 1)
            y = GROUND - 260 - eo(p) * 260
            receipt(c, x, y, 1.0, (1 - p) * 0.9 * dim + 0.05)
    c.text(300, GROUND + 50, "THE WASH", 22, 0.6 * dim, track=7)
    a = prog(t, 15.0, 0.3)
    if a > 0:
        s = eob(prog(t, 15.0, 0.4))
        person(c, 770, GROUND - 40, 1.0 * s, a)
        lv = [prog(t, 15.2 + i * 0.08, 0.15) for i in range(7)]
        coins(c, 920, GROUND, lv, w=80, h=22, gap=8)
        sparkle(c, 700, GROUND - 300, 30 * s, 1.0, rot=t)
        sparkle(c, 850, GROUND - 330, 18 * s, 0.8, rot=-t)
        c.text(800, GROUND + 50, "THE EXTRA", 22, 0.6 * a, track=7)


def sc5(c, t):  # 16.6 - 22.38
    ground(c)
    air_out = 1 - prog(t, 19.35, 0.3)
    if air_out > 0:
        a = prog(t, 16.8, 0.3) * air_out
        c.text(540, 640, "AIRLINE", 22, 0.6 * a, track=8)
        lr = eo(prog(t, 18.32, 0.5))
        d1 = lerp(1.0, 0.4, lr)
        seat(c, 390, GROUND, 1.1, a * d1)
        x2 = lerp(620, 740, lr)
        seat(c, x2, GROUND, 1.1, a)
        if lr > 0:
            yy = GROUND - 25
            xa, xb = 450, x2 - 70
            c.line([(xa, yy), (xb, yy)], a * lr, 4)
            c.poly([(xa - 2, yy), (xa + 16, yy - 10), (xa + 16, yy + 10)], fill=a * lr)
            c.poly([(xb + 2, yy), (xb - 16, yy - 10), (xb - 16, yy + 10)], fill=a * lr)
            pill(c, x2, GROUND - 330, "+ LEGROOM", 30, a, eob(prog(t, 18.4, 0.35)))
    a = prog(t, 19.55, 0.3)
    if a > 0:
        c.text(540, 640, "HOTEL", 22, 0.6 * a, track=8)
        lc = prog(t, 21.07, 0.4)
        bed(c, 420, GROUND, 1.0, a * lerp(1.0, 0.4, lc))
        if lc > 0:
            s = eob(prog(t, 21.07, 0.4))
            clock(c, 800, GROUND - 250, 90 * s, lc, t - 21)
            pill(c, 800, GROUND - 400, "LATE CHECKOUT", 28, 1.0, eob(prog(t, 21.2, 0.35)))


A_X, B_X = 280, 800


def two_washes(c, t, dimA=1.0, dimB=1.0, carsA=True, carsB=True):
    ground(c)
    arch(c, A_X, GROUND, 0.72, dimA, phase=t * 4, label="WASH A")
    arch(c, B_X, GROUND, 0.72, dimB, phase=t * 4 + 2, label="WASH B")
    if carsA:
        f = (t * 0.45) % 1.0
        car(c, lerp(A_X - 110, A_X + 110, eio(f)), GROUND, 0.62, dimA * (1 - abs(f - 0.5) * 1.2 + 0.1))
    if carsB:
        f = (t * 0.45 + 0.3) % 1.0
        car(c, lerp(B_X - 110, B_X + 110, eio(f)), GROUND, 0.62, dimB * (1 - abs(f - 0.5) * 1.2 + 0.1))


def sc6(c, t):  # 22.38 - 27.0
    aA = prog(t, 22.6, 0.4)
    aB = prog(t, 22.9, 0.4)
    two_washes(c, t, aA, aB)
    p = eo(prog(t, 25.3, 1.1))
    if t > 25.28:
        b = prog(t, 25.28, 0.2)
        counter(c, A_X, 610, "CARS / DAY", str(int(round(200 * p))), b, 96)
        counter(c, B_X, 610, "CARS / DAY", str(int(round(200 * p))), b, 96)
    footer(c, prog(t, 25.3, 0.4))


def sc7(c, t):  # 27.0 - 32.58
    dB = lerp(1.0, 0.28, prog(t, 27.0, 0.35))
    two_washes(c, t, 1.0, dB)
    # A counter: cars -> per day $
    v = eo(prog(t, 31.24, 0.8))
    if t < 31.2:
        counter(c, A_X, 610, "CARS / DAY", "200", 1.0, 96)
    else:
        counter(c, A_X, 610, "PER DAY", money(600 * v), 1.0, 96)
    counter(c, B_X, 610, "CARS / DAY", "200", dB, 96)
    # "nothing else": dashed empty slot next to A
    n = prog(t, 28.25, 0.3) * (1 - prog(t, 29.8, 0.4))
    if n > 0:
        x, y, s = 540, 1080, 46
        for i in range(4):
            for j in range(3):
                pass
        dash = 12
        for (x0, y0, x1, y1) in [(x - s, y - s, x + s, y - s), (x + s, y - s, x + s, y + s),
                                 (x + s, y + s, x - s, y + s), (x - s, y + s, x - s, y - s)]:
            L = math.hypot(x1 - x0, y1 - y0)
            k = 0
            while k < L:
                e = min(k + dash, L)
                c.line([(x0 + (x1 - x0) * k / L, y0 + (y1 - y0) * k / L),
                        (x0 + (x1 - x0) * e / L, y0 + (y1 - y0) * e / L)], 0.55 * n, 3)
                k += dash * 2
    pill(c, A_X, 800, "$3 / CAR", 32, 1.0, eob(prog(t, 29.87, 0.35)))
    footer(c, 1.0)


ROW_Y = 1400
ROW_X = [300, 420, 540, 660, 780]


def car_row(c, t, appear, yes_idx, yes_t, tire_idx=None, tire_t=99, fade=1.0):
    for i, x in enumerate(ROW_X):
        a = prog(t, appear + i * 0.12, 0.2) * fade
        if a <= 0:
            continue
        lit = i in yes_idx and t >= yes_t
        tire = tire_idx is not None and i == tire_idx and t >= tire_t
        decided = t >= yes_t
        b = a * (1.0 if (lit or tire or not decided) else 0.3)
        car(c, x, ROW_Y, 0.4, b)
        if lit:
            s = eob(prog(t, yes_t + 0.1 * yes_idx.index(i), 0.35))
            sparkle(c, x + 28, ROW_Y - 80, 20 * s, a, rot=t)
        if tire:
            s = eob(prog(t, tire_t, 0.35))
            for wx in (x - 31, x + 31):
                sparkle(c, wx, ROW_Y - 10, 16 * s, a, rot=-t * 1.3)


def sc8(c, t):  # 32.58 - 38.8
    dA = 0.28
    dB = lerp(0.28, 1.0, prog(t, 32.6, 0.35))
    two_washes(c, t, dA, dB)
    counter(c, A_X, 610, "PER DAY", "$600", dA, 96)
    up = eo(prog(t, 37.95, 0.7))
    counter(c, B_X, 610, "PER DAY", money(600 + 400 * up), dB, 96)
    pill(c, B_X, 700, "+$400", 30, 1.0, eob(prog(t, 37.95, 0.35)))
    sc = eob(prog(t, 33.6, 0.4))
    screen(c, B_X, 850, "ADD SHINE?", 1.0, yes_lit=prog(t, 36.3, 0.2), scale=sc)
    car_row(c, t, 35.35, [0, 1], 36.45)
    footer(c, 1.0)


def sc9(c, t):  # 38.8 - 46.1
    same = prog(t, 42.7, 0.35)
    bars = prog(t, 43.8, 0.3)
    dA = lerp(0.28, 1.0, same) * lerp(1.0, 0.0, bars)
    dB = lerp(1.0, 1.0, same) * lerp(1.0, 0.0, bars)
    if dB > 0.01:
        two_washes(c, t, dA, dB)
    else:
        ground(c)
    cfade = 1 - bars
    up = eo(prog(t, 40.75, 0.8))
    counter(c, A_X, 610, "PER DAY", "$600", lerp(0.28, 1.0, same) * cfade, 96)
    counter(c, B_X, 610, "PER DAY", money(1000 + 100 * up), cfade, 96)
    pill(c, B_X, 700, "+$100", 30, cfade, eob(prog(t, 40.65, 0.35)))
    sfade = 1 - same
    if sfade > 0:
        title = "ADD SHINE?" if t < 39.0 else "TIRE SHINE?"
        screen(c, B_X, 850, title, sfade, yes_lit=prog(t, 39.6, 0.2))
        car_row(c, t, 0, [0, 1], 0, tire_idx=2, tire_t=39.5, fade=sfade)
    if same > 0 and bars < 1:
        b = same * (1 - bars)
        c.text(A_X, GROUND + 50, "200 CARS", 22, 0.7 * b, track=6)
        c.text(B_X, GROUND + 50, "200 CARS", 22, 0.7 * b, track=6)
    if bars > 0:
        hA = 330 * eo(prog(t, 43.9, 0.6))
        hB = 605 * eo(prog(t, 44.05, 0.75))
        for (x, h, v, lab, b) in [(380, hA, 600, "WASH A", 0.55), (700, hB, 1100, "WASH B", 1.0)]:
            c.rrect(x - 90, GROUND - h, x + 90, GROUND, 18, fill=b * bars)
            c.text(x, GROUND - h - 50, money(v * (h / (330 if v == 600 else 605) if h > 0 else 0)),
                   54, bars * (0.7 if v == 600 else 1.0))
            c.text(x, GROUND + 50, lab, 22, 0.6 * bars, track=6)
        pill(c, 900, GROUND - 380, "1.8×", 40, 1.0, eob(prog(t, 45.2, 0.35)))
        c.text(900, GROUND - 320, "PER DAY", 20, 0.55 * prog(t, 45.3, 0.3), track=6)
    footer(c, 1.0)


def sc10(c, t):  # 46.1 - 54.9
    out1 = 1 - prog(t, 50.95, 0.3)
    ground(c)
    if out1 > 0 and t < 51.3:
        a = prog(t, 46.1, 0.2) * out1
        person(c, 330, GROUND - 40, 1.0, a)
        # kiosk
        kx = 640
        c.line([(kx, GROUND), (kx, GROUND - 230)], a, 8)
        c.rrect(kx - 110, GROUND - 400, kx + 110, GROUND - 230, 20, fill=0, out=a, w=5)
        pill(c, kx, GROUND - 315, "+ UPGRADE", 26, a, eob(prog(t, 47.0, 0.35)))
        # coin moving from person to kiosk on "pay"
        p = prog(t, 48.4, 0.5)
        if 0 < p < 1:
            x = lerp(380, kx - 20, eio(p))
            y = GROUND - 200 - math.sin(p * math.pi) * 90
            c.circle(x, y, 18, fill=a)
        # tally
        for i in range(10):
            x = 180 + i * 80
            ap = prog(t, 49.55 + i * 0.05, 0.15) * out1
            if ap <= 0:
                continue
            yes = i in (1, 4, 7) and t >= 50.05 + (1, 4, 7).index(i) * 0.25 if i in (1, 4, 7) else False
            if yes:
                c.circle(x, 1390, 26, fill=ap)
                c.line([(x - 11, 1390), (x - 3, 1399), (x + 12, 1380)], 0, 5)
            else:
                c.circle(x, 1390, 26, out=ap * 0.6, w=4)
        cnt = sum(1 for k, i in enumerate((1, 4, 7)) if t >= 50.05 + k * 0.25)
        if t > 49.6:
            c.text(540, 1470, f"{cnt} / 10 SAID YES", 22, 0.6 * out1, track=6)
    a2 = prog(t, 51.0, 0.3)
    if a2 > 0:
        end = 1 - prog(t, 54.35, 0.5)
        shine = prog(t, 52.55, 0.4)
        arch(c, 540, GROUND, 1.1, a2 * end, phase=t * 4 * (1 - shine), drops=shine < 1)
        cx = lerp(-200, 540, eo(prog(t, 51.05, 1.0)))
        car(c, cx, GROUND, 1.05, a2 * end)
        if shine > 0:
            for (dx, dy, r, ph) in [(-150, -200, 40, 0), (120, -170, 30, 0.15), (40, -260, 22, 0.3),
                                    (-60, -60, 18, 0.45), (170, -40, 24, 0.2)]:
                s = eob(prog(t, 52.55 + ph, 0.4))
                sparkle(c, 540 + dx, GROUND + dy, r * s, end, rot=t * (0.8 if r > 25 else -1.2))


SCENES = [(0.0, 2.7, sc1), (2.7, 7.58, sc2), (7.58, 12.6, sc3), (12.6, 16.6, sc4),
          (16.6, 22.38, sc5), (22.38, 27.0, sc6), (27.0, 32.58, sc7), (32.58, 38.8, sc8),
          (38.8, 46.1, sc9), (46.1, DUR + 1, sc10)]


# ---------------------------------------------------------------- camera + highlights
# (time, zoom, focus_x, focus_y, ease_seconds); ease 0 = hard cut
CAM_KEYS = [
    (0.0, 1.30, 540, 1100, 0), (0.9, 1.50, 820, 1150, 0.6), (1.9, 1.0, 540, 1000, 0.6),
    (2.7, 1.25, 330, 1110, 0), (4.6, 1.0, 560, 1000, 0.7), (6.7, 1.30, 760, 1060, 0.5),
    (7.58, 1.35, 320, 1110, 0), (9.2, 1.05, 540, 1050, 0.7), (11.6, 1.35, 760, 1060, 0.4),
    (12.6, 1.30, 300, 1080, 0), (14.8, 1.25, 790, 1080, 0.6),
    (16.6, 1.0, 540, 1050, 0), (18.2, 1.30, 660, 1100, 0.5), (19.4, 1.15, 450, 1100, 0),
    (20.9, 1.35, 760, 1050, 0.5),
    (22.38, 1.0, 540, 1000, 0),
    (27.0, 1.20, 320, 900, 0.6), (31.1, 1.25, 300, 880, 0.4),
    (32.58, 1.25, 780, 900, 0.7), (35.2, 1.0, 540, 1050, 0.5), (37.9, 1.40, 800, 700, 0.4),
    (38.8, 1.20, 640, 950, 0), (40.6, 1.40, 800, 700, 0.4), (42.7, 1.0, 540, 1000, 0.5),
    (45.15, 1.20, 780, 850, 0.4),
    (46.1, 1.25, 480, 1100, 0), (49.4, 1.0, 540, 1150, 0.5), (51.0, 1.0, 540, 1000, 0),
    (52.5, 1.35, 540, 1100, 1.4),
]
# (kind, start, end, x, y, r)  ring = focus circle drawn on, spot = soft spotlight glow
HIGHLIGHTS = [
    ("ring", 0.95, 2.7, 900, 1240, 75),
    ("spot", 3.75, 7.58, 300, 1070, 120), ("ring", 6.95, 7.58, 760, 1205, 115),
    ("spot", 7.86, 9.3, 320, 1180, 150), ("spot", 11.69, 12.6, 760, 1110, 230),
    ("ring", 11.75, 12.6, 760, 980, 95),
    ("spot", 12.6, 15.0, 300, 1120, 200), ("spot", 15.0, 16.6, 780, 1100, 240),
    ("ring", 15.6, 16.6, 920, 1180, 100),
    ("ring", 18.45, 19.35, 560, 1235, 120), ("spot", 21.07, 22.38, 800, 1010, 200),
    ("spot", 25.3, 27.0, 280, 610, 130), ("spot", 25.3, 27.0, 800, 610, 130),
    ("spot", 27.0, 32.58, 280, 1100, 260), ("ring", 28.35, 29.8, 540, 1080, 85),
    ("ring", 31.3, 32.58, 280, 600, 135),
    ("spot", 32.6, 38.8, 800, 1100, 260), ("ring", 33.7, 35.3, 800, 850, 200),
    ("ring", 36.3, 37.8, 738, 890, 58), ("ring", 37.95, 38.8, 800, 700, 80),
    ("ring", 39.5, 40.5, 540, 1380, 72), ("ring", 40.65, 42.6, 800, 700, 80),
    ("spot", 44.1, 46.1, 700, 950, 320), ("ring", 45.2, 46.1, 900, 880, 85),
    ("spot", 47.0, 49.4, 640, 945, 170), ("spot", 52.5, DUR, 540, 1130, 320),
]
EMPH_T = [st for (_, _, ws) in CAPS for (_, st, sty) in ws if sty in ("b", "i")]
SCENE_STARTS = [a for (a, _, _) in SCENES]


def camera(t):
    cur = [1.0, 540.0, 1000.0]
    for (kt, z, fx, fy, d) in CAM_KEYS:
        if t < kt:
            break
        p = eio(prog(t, kt, d)) if d > 0 else 1.0
        cur = [lerp(cur[0], z, p), lerp(cur[1], fx, p), lerp(cur[2], fy, p)]
    ss = max(a for a in SCENE_STARTS if a <= t)
    z = cur[0] * (1 + 0.012 * (t - ss))          # slow push-in within each scene
    for e in EMPH_T:                              # small punch-in on emphasised words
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
    draw_caption(cap, t, fade=1 - prog(t, 54.35, 0.5))
    fb = 0.0
    for (a, e) in [(3.8, 12.6), (25.3, 46.1)]:
        fb = max(fb, prog(t, a, 0.4) * (1 - prog(t, e - 0.2, 0.2)))
    footer_screen(cap, fb)
    im = ImageChops.lighter(world, cap.im).resize((W, H), Image.LANCZOS)
    small = im.resize((W // 4, H // 4), Image.BILINEAR).filter(ImageFilter.GaussianBlur(5))
    glow = small.resize((W, H), Image.BILINEAR)
    arr = np.asarray(im, dtype=np.float32) + 0.55 * np.asarray(glow, dtype=np.float32)
    return np.clip(arr, 0, 255).astype(np.uint8)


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
        with Pool(max(1, os.cpu_count() - 1)) as pool:
            for k, buf in enumerate(pool.imap(render_frame, range(n), chunksize=8)):
                p.stdin.write(buf)
                if k % 150 == 0:
                    print(f"frame {k}/{n}", flush=True)
        p.stdin.close()
        p.wait()
        print("done", p.returncode)
