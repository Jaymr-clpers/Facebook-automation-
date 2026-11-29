import math, random, os, sys
import numpy as np
from PIL import Image, ImageDraw
import sys; sys.path.insert(0, "../scripts")
from engine import W, H, FPS, SCALE, ease, lerp, mixc, clampc, put, put_prop, tag, caption, bubble, backdrop, SKIES, STARS, F8, F16, F20, GRASS, GRASS_L
from cast import *

DUR = 110.03
def after(T, t0, k=3): return (T - t0) * k if T > t0 else 0
def P(img, fn, w, h, x, y, s=1, ax=None, ay=None): put_prop(img, fn, w, h, x, y, s=s, ax=ax if ax is not None else w / 2, ay=ay if ay is not None else h)
def Y(fn, pose="idle", outfit="hoodie", mood="neutral"):
    return lambda d, x, y, p, f: you(d, x, y, pose if pose else p, f, outfit, mood)
def creature(img, fn, x, y, fr, s=1, w=84, h=46):
    c = Image.new("RGBA", (w, h), (0, 0, 0, 0)); fn(ImageDraw.Draw(c), w // 2 - (8 if fn in (guilt, excuse) else 0), h - 2, frame=fr)
    if s != 1: c = c.resize((w * s, h * s), Image.NEAREST)
    img.alpha_composite(c, (int(x - w * s / 2), int(y - h * s)))
def note(img, x, y, fr, s=2, sad=False):
    c = Image.new("RGBA", (16, 22), (0, 0, 0, 0)); task_note(ImageDraw.Draw(c), 8, 19, fr, sad)
    c = c.resize((16 * s, 22 * s), Image.NEAREST); img.alpha_composite(c, (int(x - 8 * s), int(y - 22 * s)))

def room(img, T, mood="night"):
    d = ImageDraw.Draw(img)
    wall, floor = {"night": ((52, 50, 90), (70, 56, 60)), "morning": ((236, 214, 170), (170, 120, 80)), "day": ((210, 220, 230), (150, 110, 80))}[mood]
    d.rectangle([0, 0, W, 170], fill=wall)
    for x in range(0, W, 24): d.line([x, 0, x, 170], fill=mixc(wall, (0, 0, 0), .06))
    d.rectangle([0, 170, W, H], fill=floor)
    for x in range(-40, W, 30): d.line([x, 170, x - 30, H], fill=mixc(floor, (0, 0, 0), .15))
    d.rectangle([0, 168, W, 171], fill=mixc(wall, (0, 0, 0), .3))
    # window
    d.rectangle([250, 30, 330, 100], fill=(40, 30, 40))
    sky = {"night": (20, 24, 60), "morning": (255, 210, 150), "day": (150, 200, 240)}[mood]
    d.rectangle([253, 33, 327, 97], fill=sky)
    if mood == "night":
        d.ellipse([300, 40, 314, 54], fill=(250, 244, 210)); d.ellipse([304, 38, 318, 52], fill=sky)
        for k in range(6): d.point((260 + k * 11, 46 + (k * 7) % 30), fill=(255, 255, 220))
    if mood == "morning": d.ellipse([270, 60, 300, 90], fill=(255, 236, 170))
    d.line([290, 33, 290, 97], fill=(40, 30, 40), width=2); d.line([253, 65, 327, 65], fill=(40, 30, 40), width=2)
    if mood == "morning":
        rays = Image.new("RGBA", (W, H), (0, 0, 0, 0)); rd = ImageDraw.Draw(rays)
        rd.polygon([(253, 33), (327, 33), (200, 216), (60, 216)], fill=(255, 230, 160, 40)); img.alpha_composite(rays); d = ImageDraw.Draw(img)
    # picture frame + lamp
    d.rectangle([60, 40, 100, 70], fill=(40, 30, 30)); d.rectangle([63, 43, 97, 67], fill=(120, 170, 120)); d.polygon([(66, 64), (78, 50), (94, 64)], fill=(80, 130, 90))
    return d

def outside(img, T, camx=0, park=False):
    backdrop(img, "day", camx, T); d = ImageDraw.Draw(img)
    if not park:
        for k in range(8):
            bx = (k * 70 - camx * .5) % (W + 80) - 60; bh = 50 + (k * 23) % 40
            d.rectangle([bx, 160 - bh, bx + 56, 160], fill=(170, 180, 200));
            for wy in range(165 - bh, 155, 10):
                for wx in range(int(bx) + 6, int(bx) + 52, 12): d.rectangle([wx, wy, wx + 6, wy + 5], fill=(220, 236, 250))
        d.rectangle([0, 160, W, H], fill=(90, 90, 100)); d.rectangle([0, 160, W, 166], fill=(170, 170, 176))
        for x in range(0, W + 40, 40): xx = (x - camx) % (W + 40) - 20; d.rectangle([xx, 190, xx + 18, 192], fill=(250, 240, 180))
    else:
        d.rectangle([0, 176, W, H], fill=(80, 150, 60)); d.rectangle([0, 176, W, 179], fill=(110, 180, 70))
        d.rectangle([0, 192, W, 204], fill=(200, 180, 140))
        for k in range(5):
            tx = (k * 100 - camx * .6) % (W + 100) - 50
            d.rectangle([tx - 2, 150, tx + 2, 176], fill=(110, 72, 44)); d.ellipse([tx - 16, 120, tx + 16, 156], fill=(60, 140, 60)); d.ellipse([tx - 10, 124, tx + 4, 140], fill=(100, 180, 80))
    return d

def plan_card(d, x, y, items, ticks, grey=0):
    paper = mixc((250, 246, 230), (150, 150, 160), grey); ink = mixc((40, 40, 50), (100, 100, 110), grey)
    d.rectangle([x - 1, y - 1, x + 141, y + 107], fill=(26, 22, 30)); d.rectangle([x, y, x + 140, y + 106], fill=paper)
    d.rectangle([x, y, x + 140, y + 14], fill=mixc((240, 120, 60), (120, 120, 130), grey)); d.text((x + 6, y + 2), "THE NEW ME PLAN", font=F8, fill=(255, 255, 255))
    for i, (txt, t) in enumerate(zip(items, ticks)):
        if t <= 0: continue
        yy = y + 22 + i * 21
        d.rectangle([x + 8, yy, x + 18, yy + 10], outline=ink)
        if t > .3 and grey < .5: d.line([x + 9, yy + 5, x + 12, yy + 9, x + 18, yy + 1], fill=(60, 170, 60), width=2)
        d.text((x + 24, yy + 1), txt, font=F8, fill=ink)

# ---------- scenes ----------
def s_bed(img, t, T):
    d = room(img, T, "night")
    P(img, lambda dd: bed(dd, 34, 30), 68, 32, 150, 196, s=2, ay=30)
    up = T > 3.0
    if not up: put(img, Y(you, "idle", "pajamas", "tired"), "idle", 0, 104, 166, rot=90, s=2)
    else: put(img, Y(you, "idle", "pajamas", "happy"), "idle", 0, 120, 168, s=2)
    d = ImageDraw.Draw(img)
    if up:
        b = ease((T - 3.0) * 3); d.ellipse([112, 58 - 6 * b, 130, 76 - 6 * b], fill=(255, 230, 80)); d.rectangle([118, 76 - 6 * b, 124, 82 - 6 * b], fill=(170, 170, 180))
    caption(d, "ABOUT TO GO TO BED...", after(T, .3), y=12, col=(220, 220, 250)) if T < 3.0 else caption(d, "CHANGE YOUR WHOLE LIFE!", after(T, 3.0), y=12)

PLAN = ["GET UP EARLY", "PHONE AWAY", "FINISH THE THING", "START EXERCISING"]
PLAN_T = [5.47, 7.70, 9.28, 11.32]
def s_plan(img, t, T):
    d = room(img, T, "night")
    put(img, Y(you, "cheer" if T > 11.6 else "idle", "pajamas", "happy"), "idle", int(T * 4) % 2, 70, 200, s=2)
    d = ImageDraw.Draw(img)
    plan_card(d, 200, 40, PLAN, [after(T, x) for x in PLAN_T])
    caption(d, "TOMORROW...", after(T, 5.5), y=12)

def s_dream(img, t, T):
    d = room(img, T, "night")
    P(img, lambda dd: bed(dd, 34, 30), 68, 32, 100, 200, s=2, ay=30)
    put(img, Y(you, "idle", "pajamas", "happy"), "idle", 0, 54, 172, rot=90, s=2)
    d = ImageDraw.Draw(img)
    for r, (cx, cy) in zip((3, 5, 7), ((70, 130), (84, 116), (100, 100))): d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(250, 250, 255))
    op = ease((T - 14.0) * 2)
    if op > 0:
        cl = Image.new("RGBA", (W, H), (0, 0, 0, 0)); cd = ImageDraw.Draw(cl)
        for cx, cy, r in [(220, 70, 50), (170, 80, 36), (275, 80, 38), (220, 105, 40), (250, 45, 30), (190, 50, 30)]:
            cd.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(250, 250, 255, int(255 * op)))
        img.alpha_composite(cl); d = ImageDraw.Draw(img)
        d.rectangle([150, 60, 290, 120], fill=(170, 220, 250)); d.rectangle([150, 106, 290, 120], fill=(110, 180, 70))
        d.ellipse([256, 66, 272, 82], fill=(255, 230, 120))
        put(img, Y(you, "run", "running", "happy"), "run", int(T * 8) % 2, 150 + ((T * 30) % 140), 118)
        d = ImageDraw.Draw(img)
        tag(d, 220, 140, "A DIFFERENT ROUTINE", "done", after(T, 16.29))
        if T > 17.73: tag(d, 220, 160, "A DIFFERENT YOU", "done", after(T, 17.73))
    caption(d, "FOR A FEW MINUTES, YOU CAN SEE IT", after(T, 13.9), y=190, col=(220, 220, 250))

def s_alarm(img, t, T):
    d = room(img, T, "night")
    d.rectangle([140, 150, 244, 170], fill=(120, 80, 56))
    P(img, lambda dd: alarm_clock(dd, 15, 20), 30, 22, 192, 152, s=4, ay=20)
    d = ImageDraw.Draw(img)
    tag(d, 192, 40, "ALARM: 6:00 AM", "done", after(T, 20.3))

def s_morning(img, t, T):
    d = room(img, T, "morning")
    P(img, lambda dd: bed(dd, 34, 30), 68, 32, 110, 200, s=2, ay=30)
    P(img, lambda dd: alarm_clock(dd, 15, 20, ring=int(T * 8) % 2 == 0), 30, 22, 230, 186, s=2, ay=20)
    sx = random.Random(int(T * 20)).uniform(-1, 1) if T < 23.3 else 0
    put(img, Y(you, "tired", "pajamas", "tired"), "idle", 0, 170 + sx, 200, s=2)
    d = ImageDraw.Draw(img)
    caption(d, "THEN MORNING COMES.", after(T, 21.9), y=12)
    if T > 23.3: tag(d, 170, 100, "TIRED", "bad", after(T, 23.3))
    if T > 24.49:
        n = min(9, 1 + int((T - 24.49) * 4))
        P(img, lambda dd: phone(dd, 14, 28, notes=n), 28, 30, 300, 160, s=2, ay=28)
        d = ImageDraw.Draw(img); tag(d, 300, 86, f"{n} MESSAGES", "bad", after(T, 24.6))
    if T > 26.13: tag(d, 80, 100, "SOMETHING'S BROKEN", "bad", after(T, 26.13))

def s_fade(img, t, T):
    d = room(img, T, "day")
    g = ease((T - 30.0) / 3)
    put(img, Y(you, "tired", "hoodie", "tired"), "idle", 0, 70, 200, s=2)
    d = ImageDraw.Draw(img)
    plan_card(d, 190, 40 + g * 20, PLAN, [1, 1, 1, 1], grey=g)
    caption(d, "LAST NIGHT'S PLAN...", after(T, 27.1), y=12)
    if T > 31.5: tag(d, 260, 180, "NO ENERGY FOR THIS", "bad", after(T, 31.5))

def s_excuse(img, t, T):
    d = room(img, T, "day")
    put(img, Y(you, "idle", "hoodie", "neutral"), "idle", 0, 110, 200, s=2)
    creature(img, excuse, 240, 204, int(T * 4), s=2)
    d = ImageDraw.Draw(img)
    bubble(d, 110, 108, "I'LL START WHEN THINGS SETTLE DOWN", after(T, 34.8))
    if T > 37.0: tag(d, 250, 40, "EXCUSES", "bad", after(T, 37.0))

def s_mean(img, t, T):
    d = room(img, T, "day")
    put(img, Y(you, "idle", "hoodie", "worried" if T > 39.5 else "neutral"), "idle", 0, 192, 200, s=2)
    note(img, 230, 120, int(T * 4))
    d = ImageDraw.Draw(img)
    if T < 39.56:
        hb = 1 + .15 * math.sin(T * 8); cx, cy = 192, 70
        d.ellipse([cx - 10 * hb, cy - 8 * hb, cx, cy + 2 * hb], fill=(230, 60, 80)); d.ellipse([cx, cy - 8 * hb, cx + 10 * hb, cy + 2 * hb], fill=(230, 60, 80))
        d.polygon([(cx - 10 * hb, cy - 2), (cx + 10 * hb, cy - 2), (cx, cy + 12 * hb)], fill=(230, 60, 80))
        caption(d, "AND YOU MEAN IT.", after(T, 38.3), y=12)
    else:
        caption(d, "THAT'S WHAT'S FRUSTRATING", after(T, 39.6), y=12, col=(255, 140, 110))
        if T > 41.43: tag(d, 90, 70, "NOT PRETENDING", "done", after(T, 41.43))
        if T > 43.51: tag(d, 300, 70, "YOU WANT THIS", "done", after(T, 43.51))

def s_calendar(img, t, T):
    d = room(img, T, "day")
    d.rectangle([90, 30, 294, 186], fill=(26, 22, 30)); d.rectangle([92, 32, 292, 184], fill=(250, 248, 240))
    d.rectangle([92, 32, 292, 48], fill=(200, 60, 60)); d.text((168, 36), "THIS MONTH", font=F8, fill=(255, 255, 255))
    n = int((T - 46.0) * 6)
    for k in range(28):
        cx, cy = 98 + (k % 7) * 28, 54 + (k // 7) * 32
        d.rectangle([cx, cy, cx + 24, cy + 28], outline=(200, 200, 210)); d.text((cx + 2, cy + 1), str(k + 1), font=F8, fill=(120, 120, 130))
        if k < n:
            d.text((cx + 1, cy + 14), "LATER", font=F8, fill=(200, 40, 60)) if False else d.line([cx + 4, cy + 10, cx + 20, cy + 24], fill=(200, 40, 60), width=2)
            d.line([cx + 20, cy + 10, cx + 4, cy + 24], fill=(200, 40, 60), width=2)
    creature(img, excuse, 316, 214, int(T * 6), s=2)
    d = ImageDraw.Draw(img)
    caption(d, "ALWAYS A REASON. NOT TODAY.", after(T, 46.0), y=190, col=(255, 140, 110))

def s_carry(img, t, T):
    camx = t * 30; d = outside(img, T, camx)
    put(img, Y(you, "walk", "hoodie", "worried"), "walk", int(T * 5) % 2, 150, 190, s=2)
    note(img, 150, 96 + 3 * math.sin(T * 3), int(T * 4), s=2)
    d = ImageDraw.Draw(img)
    if T < 56.0:
        caption(d, "CARRIED AROUND FOR MONTHS", after(T, 52.7), y=12)
        tag(d, 300, 60, "MONTH " + str(min(6, 1 + int((T - 53) * 2))), "lock", after(T, 53.2))
    items = [(56.11, "APPLICATION", lambda dd: envelope(dd, 12, 16), 24, 18), (58.12, "PROJECT", lambda dd: laptop(dd, 26, 28, blank=False), 52, 30), (59.63, "CONVERSATION", None, 0, 0)]
    for k, (t0, lab, fn, w, h) in enumerate(items):
        if T < t0: continue
        x = 70 + k * 120; y = 70
        if fn: P(img, fn, w, h, x, y + 6, s=2 if w < 40 else 1, ay=h)
        else:
            d = ImageDraw.Draw(img); d.rectangle([x - 20, y - 22, x + 4, y - 8], fill=(255, 255, 255), outline=K); d.rectangle([x - 2, y - 14, x + 22, y], fill=(200, 230, 255), outline=K)
        d = ImageDraw.Draw(img); tag(d, x, y + 22, lab, "plain", after(T, t0))

def s_drive(img, t, T):
    if T < 65.04:
        camx = t * 80; d = outside(img, T, camx)
        P(img, lambda dd: car(dd, 34, 30), 68, 32, 180, 196, s=2, ay=30)
        note(img, 190, 110 + 3 * math.sin(T * 3), int(T * 4), s=2)
        d = ImageDraw.Draw(img); caption(d, "WHILE YOU'RE DRIVING", after(T, 63.2), y=12)
    else:
        d = room(img, T, "day")
        P(img, lambda dd: sink(dd, 24, 44), 48, 46, 200, 200, s=2, ay=44)
        put(img, Y(you, "idle", "hoodie", "neutral"), "idle", 0, 140, 204, s=2)
        note(img, 140, 90 + 3 * math.sin(T * 3), int(T * 4), s=2)
        d = ImageDraw.Draw(img); caption(d, "WASHING DISHES", after(T, 65.1), y=12)

def s_back(img, t, T):
    d = room(img, T, "day")
    d.rectangle([150, 150, 300, 160], fill=(150, 104, 70)); d.rectangle([160, 160, 166, 200], fill=(120, 80, 56)); d.rectangle([284, 160, 290, 200], fill=(120, 80, 56))
    P(img, lambda dd: laptop(dd, 26, 28, blank=False), 52, 30, 240, 152, s=2, ay=28)
    put(img, Y(you, "idle" if T < 69.5 else "idle", "hoodie", "neutral" if T < 69.5 else "worried"), "idle", 0, 130, 204, s=2)
    pop = ease((T - 69.3) * 3)
    if pop > 0: note(img, 130, 90 - pop * 6, int(T * 4), s=int(2 + pop))
    d = ImageDraw.Draw(img)
    caption(d, "IN THE MIDDLE OF SOMETHING ELSE...", after(T, 66.8), y=12) if T < 70.8 else bubble(d, 220, 60, "I STILL HAVEN'T DONE THAT.", after(T, 70.81))

def s_company(img, t, T):
    camx = t * 22; d = outside(img, T, camx, park=True)
    put(img, Y(you, "walk", "hoodie", "worried"), "walk", int(T * 5) % 2, 300, 196, s=2)
    note(img, 300, 100 + 3 * math.sin(T * 3), int(T * 4), s=2, sad=True)
    joins = [(76.48, guilt, "GUILT", 230), (78.45, embarrassment, "EMBARRASSMENT", 160), (79.92, argument, "THE ARGUMENT", 90)]
    for t0, fn, lab, x in joins:
        if T < t0: continue
        k = ease((T - t0) * 2); xx = lerp(-40, x, k)
        creature(img, fn, xx, 200 if fn is not argument else 150, int(T * 5), s=2)
        d = ImageDraw.Draw(img); tag(d, xx, 196 + 14 if fn is not argument else 50, lab, "bad", after(T, t0))
    d = ImageDraw.Draw(img)
    caption(d, "THE TASK GETS COMPANY", after(T, 73.2), y=12)

def s_page(img, t, T):
    d = room(img, T, "day")
    P(img, lambda dd: laptop(dd, 26, 28), 52, 30, 192, 200, s=4, ay=28)
    d = ImageDraw.Draw(img)
    # screen region at s=4: x 192-26*4+8*4..., compute: laptop screen spans (x-18..x+18, y-24..y-6) in 52x30 canvas centered 26
    sx0, sy0 = 192 - 26 * 4 + 8 * 4, 200 - 28 * 4 + 4 * 4
    if T > 85.5:
        n = int((T - 85.5) * 14)
        for k in range(min(n, 72)):
            x = sx0 + 6 + (k % 12) * 12; y = sy0 + 6 + (k // 12) * 11
            d.rectangle([x, y, x + 9, y + 8], fill=(240, 120, 120)); d.line([x + 2, y + 2, x + 7, y + 6], fill=(180, 30, 40)); d.line([x + 7, y + 2, x + 2, y + 6], fill=(180, 30, 40))
    if T < 85.5: caption(d, "A BLANK PAGE?", after(T, 83.7), y=12)
    elif T < 90.3: caption(d, "EVERY DAY YOU MEANT TO WRITE", after(T, 85.5), y=12, col=(255, 140, 110))
    else:
        caption(d, "THAT'S A LOT TO SIT DOWN WITH.", after(T, 90.3), y=12, col=(255, 140, 110))
        creature(img, guilt, 60, 214, int(T * 4), s=1); creature(img, embarrassment, 340, 214, int(T * 4), s=1); creature(img, argument, 340, 120, int(T * 4))

def s_release(img, t, T):
    mood = "day"
    d = room(img, T, mood)
    br = ease((T - 92.8) / 3)
    img.alpha_composite(Image.new("RGBA", (W, H), (255, 240, 200, int(50 * br)))); d = ImageDraw.Draw(img)
    put(img, Y(you, "idle", "hoodie", "neutral" if T < 96 else "happy"), "idle", 0, 192, 200, s=2)
    for k in range(18):  # missed-day tiles float away
        r = random.Random(k); x0, y0 = r.uniform(40, 340), r.uniform(40, 150)
        u = ease((T - 93.5 - k * .08) / 2.5); x = x0 + u * r.uniform(-60, 60); y = y0 - u * 160
        a = 1 - u
        if a > .05:
            c = mixc((240, 120, 120), (250, 240, 220), u); d.rectangle([x, y, x + 9, y + 8], fill=c)
    fade = ease((T - 94.0) / 2)
    for fn, x, y in [(guilt, 60, 214), (embarrassment, 340, 214), (argument, 330, 130)]:
        if fade < 1:
            c = Image.new("RGBA", (60, 46), (0, 0, 0, 0)); fn(ImageDraw.Draw(c), 30 - (8 if fn is guilt else 0), 44, frame=int(T * 4))
            a = np.asarray(c).copy(); a[..., 3] = (a[..., 3] * (1 - fade)).astype(np.uint8); img.alpha_composite(Image.fromarray(a), (x - 30, y - 46))
    note(img, 230, 120, int(T * 4), s=2)
    d = ImageDraw.Draw(img)
    caption(d, "LEAVE THE MISSED DAYS ALONE", after(T, 92.8), y=12)
    if T > 96.14: tag(d, 192, 190, "YOU'RE ALLOWED TO START TODAY", "done", after(T, 96.14))

def s_run(img, t, T):
    camx = t * 8; d = outside(img, T, camx, park=True)
    put(img, Y(you, "idle", "running", "happy"), "idle", 0, 110, 196, s=2)
    d = ImageDraw.Draw(img)
    caption(d, "IMAGINE: YOU START RUNNING", after(T, 100.4), y=12)
    if T > 102.76:
        P(img, lambda dd: shoes(dd, 16, 12), 32, 14, 230, 90, s=3, ay=12); d = ImageDraw.Draw(img); tag(d, 230, 106, "SHOES: RESEARCHED", "done", after(T, 102.76))
    if T > 104.97:
        P(img, lambda dd: laptop(dd, 26, 28, blank=False), 52, 30, 300, 160, s=1, ay=28); d = ImageDraw.Draw(img); tag(d, 300, 172, "TECHNIQUE: WATCHED", "done", after(T, 104.97))
    if T > 107.4:
        P(img, lambda dd: phone(dd, 14, 28, notes=0), 28, 30, 180, 160, s=2, ay=28); d = ImageDraw.Draw(img); tag(d, 180, 172, "PLAN: SAVED", "done", after(T, 107.4))

SCENES = [(0, s_bed), (5.47, s_plan), (13.84, s_dream), (20.21, s_alarm), (21.86, s_morning), (27.01, s_fade), (34.68, s_excuse),
          (38.28, s_mean), (45.83, s_calendar), (50.40, s_carry), (63.14, s_drive), (66.75, s_back), (73.07, s_company),
          (83.58, s_page), (92.65, s_release), (100.38, s_run)]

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

def work(rng):
    for n in rng: frame(n).save(f"frames/{n:05d}.png")

if __name__ == "__main__":
    os.makedirs("frames", exist_ok=True)
    if len(sys.argv) > 1 and sys.argv[1] == "stills":
        ts = [float(x) for x in sys.argv[2:]]
        ims = [frame(int(t * FPS)).resize((480, 270)) for t in ts]
        cols = 4; rows = (len(ims) + cols - 1) // cols
        sheet = Image.new("RGB", (480 * cols, 270 * rows))
        for i, im in enumerate(ims): sheet.paste(im, ((i % cols) * 480, (i // cols) * 270))
        sheet.save("stills.png"); raise SystemExit
    from multiprocessing import Pool
    N = int(DUR * FPS); P_ = os.cpu_count() or 4
    with Pool(P_) as p: p.map(work, [range(i, N, P_) for i in range(P_)])
