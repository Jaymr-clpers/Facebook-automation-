import math, random, os, sys
import numpy as np
from PIL import Image, ImageDraw
import sys; sys.path.insert(0, "../scripts")
from engine import W, H, FPS, SCALE, ease, lerp, mixc, clampc, put, put_prop, tag, caption, bubble, backdrop, SKIES, STARS, F8, F16, F20, GRASS, GRASS_L
from cast import *

DUR = 193.3
def after(T, t0, k=3): return (T - t0) * k if T > t0 else 0

# ---------- helpers ----------
def rider(img, x, y, fr, fn=mongol_archer, col=(150, 100, 60), flip=False, gallop=True, tint=None, fallen=0):
    c = Image.new("RGBA", (50, 62), (0, 0, 0, 0)); cd = ImageDraw.Draw(c)
    steppe_horse(cd, 24, 60, fr, col=col, gallop=gallop)
    p = Image.new("RGBA", (30, 40), (0, 0, 0, 0)); fn(ImageDraw.Draw(p), 15, 38, "action" if (fr % 2 and fn in (mongol_archer, jebe)) else "idle", 0)
    if not fallen: c.alpha_composite(p, (6, 60 - 13 - 38))
    if fallen: c = c.rotate(-90 * fallen, center=(24, 58))
    if flip: c = c.transpose(Image.FLIP_LEFT_RIGHT)
    if tint is not None:
        a = np.asarray(c).astype(float); a[..., :3] = a[..., :3] * tint[0] + np.array(tint[1]) * (1 - tint[0]); c = Image.fromarray(a.astype(np.uint8))
    img.alpha_composite(c, (int(x - 25), int(y - 60)))
    if fallen:
        img.alpha_composite(p if not flip else p.transpose(Image.FLIP_LEFT_RIGHT), (int(x - 25 + (30 if not flip else -10) * fallen), int(y - 40 + 2)))

def steppe(img, T, camx=0, mood="day", gers=True):
    backdrop(img, mood, camx, T); d = ImageDraw.Draw(img)
    g1, g2 = {"day": ((110, 180, 70), (80, 150, 60)), "dawn": ((150, 160, 80), (110, 120, 60)), "night": ((30, 56, 44), (22, 40, 34))}[mood]
    d.rectangle([0, 176, W, H], fill=g2); d.rectangle([0, 176, W, 179], fill=g1)
    for i in range(60):
        x = (i * 53 - camx) % (W + 20) - 10; y = 182 + (i * 37) % 34
        d.line([x, y, x + 1, y - 3], fill=g1)
    if gers:
        for gx in (60, 300):
            put_prop(img, lambda dd: ger(dd, 24, 36), 48, 40, gx - camx * .6, 178, ax=24, ay=36, tint=None if mood == "day" else (.55, (30, 30, 70)))
    return ImageDraw.Draw(img)

def desert(img, T, camx=0, river=True):
    backdrop(img, "day", camx, T); d = ImageDraw.Draw(img)
    d.rectangle([0, 176, W, H], fill=(214, 186, 130)); d.rectangle([0, 176, W, 178], fill=(232, 206, 150))
    for i in range(40):
        x = (i * 61 - camx) % (W + 20) - 10; y = 182 + (i * 29) % 30; d.line([x, y, x + 4, y], fill=(196, 166, 112))
    if river:
        d.rectangle([0, 204, W, H], fill=(60, 130, 190))
        for xx in range(0, W, 14): d.line([(xx + int(T * 10)) % W, 208, (xx + int(T * 10)) % W + 5, 208], fill=(130, 190, 230))
        d.line([0, 204, W, 204], fill=(80, 150, 70))
    return d

def palace(img, T, red=0):
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, W, H], fill=(60, 44, 54))
    for xx in range(0, W, 8):
        for yy in range(0, 150, 8):
            d.rectangle([xx, yy, xx + 7, yy + 7], fill=(40, 110, 130) if (xx // 8 + yy // 8) % 2 else (30, 80, 104))
            d.point((xx + 3, yy + 3), fill=(220, 200, 120))
    for ax in (40, 130, 254, 344):
        d.rectangle([ax - 22, 20, ax + 22, 150], fill=(30, 20, 30)); d.ellipse([ax - 22, 0, ax + 22, 44], fill=(30, 20, 30))
        d.rectangle([ax - 20, 22, ax + 20, 150], fill=(250, 200, 120)); d.ellipse([ax - 20, 2, ax + 20, 42], fill=(250, 200, 120))
        d.rectangle([ax - 26, 20, ax - 22, 150], fill=(200, 160, 90)); d.rectangle([ax + 22, 20, ax + 26, 150], fill=(200, 160, 90))
    d.rectangle([0, 150, W, H], fill=(120, 40, 50))
    for xx in range(0, W, 16): d.line([xx, 150, xx - 20, H], fill=(140, 56, 60))
    d.rectangle([150, 150, 234, H], fill=(170, 40, 50)); d.line([150, 150, 150, H], fill=(230, 190, 80)); d.line([234, 150, 234, H], fill=(230, 190, 80))
    if red: img.alpha_composite(Image.new("RGBA", (W, H), (180, 0, 0, int(70 * red)))); d = ImageDraw.Draw(img)
    return d

def parchment(img):
    d = ImageDraw.Draw(img); d.rectangle([0, 0, W, H], fill=(60, 40, 30))
    d.rectangle([20, 12, W - 20, H - 12], fill=(30, 20, 16)); d.rectangle([22, 14, W - 22, H - 14], fill=(228, 206, 160))
    for i in range(300):
        r = random.Random(i); d.point((r.uniform(22, W - 22), r.uniform(14, H - 14)), fill=(206, 182, 136))
    return d

def world_map(img, T, highlight=0):
    d = parchment(img)
    land = (214, 192, 140)
    d.polygon([(40, 60), (180, 40), (250, 70), (250, 160), (170, 190), (60, 180)], fill=(186, 164, 112))           # khwarazm region base
    d.polygon([(250, 40), (360, 30), (362, 140), (250, 150)], fill=(150, 176, 100))                                 # mongolia steppe
    d.ellipse([60, 70, 96, 140], fill=(80, 130, 180)); d.ellipse([100, 100, 120, 116], fill=(80, 130, 180))         # caspian + aral
    if highlight:
        ov = Image.new("RGBA", (W, H), (0, 0, 0, 0)); od = ImageDraw.Draw(ov)
        od.polygon([(40, 60), (180, 40), (250, 70), (250, 160), (170, 190), (60, 180)], fill=(40, 140, 90, int(120 * ease(highlight))))
        img.alpha_composite(ov); d = ImageDraw.Draw(img)
    d.line([(150, 120), (160, 98), (175, 90)], fill=(60, 130, 190), width=2)  # syr darya
    return d

def city_icon(d, x, y, col=(206, 170, 120)):
    d.rectangle([x - 7, y - 6, x + 7, y], fill=(30, 20, 20)); d.rectangle([x - 6, y - 5, x + 6, y], fill=col)
    for bx in (x - 6, x - 2, x + 2, x + 5): d.rectangle([bx, y - 7, bx + 1, y - 6], fill=col)

def falling(img, fn, x, y, k, flip=False):
    if k <= 0: put(img, fn, "idle", 0, x, y, flip=flip)
    else: put(img, fn, "idle", 0, x, y + 3, rot=int(90 * min(1, k)) * (-1 if flip else 1), flip=flip, tint=(.6, (60, 20, 20)))

def book(d, title, sub=None):
    d.rectangle([92, 40, 292, 180], fill=(30, 20, 16)); d.rectangle([94, 42, 290, 178], fill=(120, 40, 40))
    d.rectangle([98, 46, 286, 174], fill=(150, 56, 50)); d.rectangle([104, 52, 280, 168], outline=(230, 190, 90))
    for y_, line in enumerate(title.split("\n")):
        tw = d.textlength(line, font=F16); d.text((192 - tw / 2, 70 + y_ * 22), line, font=F16, fill=(250, 220, 130))
    d.ellipse([180, 132, 204, 156], outline=(230, 190, 90)); d.point((192, 144), fill=(230, 190, 90))

# ---------- scenes ----------
def s_arrive(img, t, T):
    camx = t * 4; d = desert(img, T, camx)
    put_prop(img, lambda dd: otrar(dd, 110, 116, w=200), 220, 120, 90 - camx * .3, 178, ax=110, ay=116)
    for k in range(5):
        x = 360 - t * 9 + k * 34 - camx * 0
        put_prop(img, lambda dd, kk=k: camel(dd, 24, 36, int(T * 4 + kk)), 48, 40, x, 192, ax=24, ay=36)
        put(img, merchant, "walk", int(T * 5 + k) % 2, x - 22, 196, flip=True)
    d = ImageDraw.Draw(img)
    tag(d, 330, 30, "1218", "lock", after(T, .3)); caption(d, "~450 MERCHANTS", after(T, 2.5), y=12)
    tag(d, 90 - camx * .3, 52, "OTRAR", "done", after(T, 4.7)); tag(d, 200, 60, "SYR DARYA RIVER", "plain", after(T, 6.6)) if T < 8.5 else None
    if T > 8.5: tag(d, 200, 60, "TODAY: KAZAKHSTAN", "plain", after(T, 8.5))

def s_goods(img, t, T):
    camx = t * 6; d = steppe(img, T, camx, gers=False)
    for k in range(3):
        x = 120 + k * 80 - t * 3
        put_prop(img, lambda dd, kk=k: camel(dd, 24, 36, int(T * 4 + kk)), 48, 40, x, 196, s=2, ax=24, ay=36)
    d = ImageDraw.Draw(img)
    caption(d, "ALL THE WAY FROM MONGOLIA", after(T, 10.7), y=12)
    tag(d, 90, 60, "SILVER", "done", after(T, 14.21)); tag(d, 190, 60, "SILK", "done", after(T, 14.86)); tag(d, 290, 60, "FURS", "done", after(T, 15.71))

def s_shah_intro(img, t, T):
    d = palace(img, T)
    put_prop(img, lambda dd: throne(dd, 20, 46), 40, 48, 192, 160, s=2, ax=20, ay=46)
    put(img, shah, "idle", 0, 192, 156, s=2)
    for x in (110, 274): put(img, kh_soldier, "idle", 0, x, 186, flip=x > 192)
    d = ImageDraw.Draw(img)
    caption(d, "TO OPEN TRADE WITH...", after(T, 16.8), y=10)
    if T > 20.5: tag(d, 192, 190, "SHAH MUHAMMAD OF KHWARAZM", "done", after(T, 20.6))

def s_spies(img, t, T):
    d = desert(img, T, 0)
    put_prop(img, lambda dd: otrar(dd, 110, 116, w=200), 220, 120, 80, 178, ax=110, ay=116)
    put(img, inalchuq, "action" if T > 27.4 else "idle", 0, 170, 194, s=2)
    for x in (140, 200): put(img, kh_soldier, "idle", 0, x, 190)
    for k in range(4): put(img, merchant, "idle", 0, 270 + k * 24, 194, flip=True)
    d = ImageDraw.Draw(img)
    tag(d, 170, 40, "GOVERNOR INALCHUQ", "done", after(T, 23.9))
    if T > 25.7:
        tag(d, 306, 140, "TRADERS?", "plain", after(T, 25.7))
        if T > 27.97:
            d.line([280, 134, 332, 146], fill=(200, 30, 30), width=2)
            tag(d, 306, 112, "SPIES!", "bad", after(T, 27.97))
            bubble(d, 180, 108, "SPIES!", after(T, 27.6))

def s_seize(img, t, T):
    red = ease((T - 32.1) / .6) if T > 32.1 else 0
    d = desert(img, T, 0)
    put_prop(img, lambda dd: otrar(dd, 110, 116, w=200), 220, 120, 80, 178, ax=110, ay=116)
    close = ease((T - 29.3) / 1.5)
    for k in range(4):
        x = 270 + k * 24; falling(img, merchant, x, 194, (T - 32.2 - k * .1) * 2, flip=True)
    for k in range(5):
        x = lerp(150 + k * 10, 236 + k * 34 - (k % 2) * 70, close)
        put(img, kh_soldier, "walk" if close < 1 else "idle", int(T * 6 + k) % 2, x, 198 + (k % 2) * 4)
    if red: img.alpha_composite(Image.new("RGBA", (W, H), (140, 0, 0, int(80 * red))))
    d = ImageDraw.Draw(img)
    caption(d, "CARAVAN SEIZED", after(T, 29.9), y=12)
    if T > 32.1: tag(d, 300, 60, "NEARLY ALL KILLED", "bad", after(T, 32.1))

def s_escape(img, t, T):
    mood = "dawn" if t < 2.2 else ("night" if t < 4.4 else "day")
    camx = t * 40; d = steppe(img, T, camx, mood=mood, gers=False)
    put(img, merchant, "walk", int(T * 10) % 2, 150 + t * 6, 198, flip=False)
    d = ImageDraw.Draw(img)
    caption(d, "ONE MAN GETS AWAY", after(T, 33.4), y=12, col=(255, 230, 150))
    tag(d, 300, 70, "THE LONG JOURNEY HOME", "plain", after(T, 35.5))
    if T > 38: tag(d, 300, 92, "TO TELL HIS RULER", "done", after(T, 38))

def s_envoys(img, t, T):
    d = steppe(img, T, t * 10)
    for k in range(3):
        rider(img, 120 + k * 40 + t * 22, 196 + (k % 2) * 3, int(T * 8 + k), fn=envoy)
    d = ImageDraw.Draw(img)
    caption(d, "AMBASSADORS SENT TO THE SHAH", after(T, 40.0), y=12)
    if T > 42.8: tag(d, 192, 60, "DEMAND JUSTICE", "bad", after(T, 42.87))

def s_insult(img, t, T):
    red = .7 if 45.1 < T < 45.7 else 0
    d = palace(img, T, red)
    put_prop(img, lambda dd: throne(dd, 20, 46), 40, 48, 300, 160, s=2, ax=20, ay=46)
    put(img, shah, "action" if T > 45 else "idle", 0, 300, 156, s=2, flip=True)
    if T < 49.6:
        for k in range(3):
            x = 80 + k * 40
            if k == 1 and T > 45.19:
                a = ease((T - 45.19) / .8)
                if a < 1: put(img, envoy, "idle", 0, x, 196, s=2, tint=(1 - a, (20, 10, 16)))
                continue
            put(img, envoy, "idle", 0, x, 196, s=2)
        for x in (210, 240): put(img, kh_soldier, "idle", 0, x, 196, flip=True)
    else:  # close-up shaved beards
        put(img, envoy_shaved, "idle", 0, 120, 236, s=4)
        put(img, envoy_shaved, "idle", 0, 220, 236, s=4)
        d = ImageDraw.Draw(img)
        for k in range(6):
            r = random.Random(k); hx = 120 + r.uniform(-20, 20); hy = 120 + ((T - 49.6) * 40 + r.uniform(0, 30)) % 60
            d.line([hx, hy, hx + 2, hy + 2], fill=(50, 40, 36))
    d = ImageDraw.Draw(img)
    if T < 49.6:
        if T > 45.19: tag(d, 120, 40, "ONE EXECUTED", "bad", after(T, 45.19))
        if T > 47.69: tag(d, 120, 62, "OTHERS HUMILIATED", "bad", after(T, 47.69))
    else:
        caption(d, "BEARDS SHAVED", after(T, 49.7), y=12, col=(255, 120, 100))
        if T > 50.9: tag(d, 300, 60, "SENT BACK", "bad", after(T, 50.9))

def s_empire(img, t, T):
    d = world_map(img, T, highlight=(T - 52.6) / 1.5)
    for (x, y) in [(70, 160), (110, 70), (150, 140), (175, 95), (200, 160), (220, 120), (130, 175), (90, 110)]:
        if T > 53 + (x % 7) * .3: city_icon(d, x, y)
    d.text((262, 80), "MONGOL", font=F8, fill=(60, 80, 40)); d.text((266, 90), "STEPPE", font=F8, fill=(60, 80, 40))
    caption(d, "THE KHWARAZMIAN EMPIRE", after(T, 52.6), y=18, col=(255, 230, 150))
    tag(d, 205, 182, "CENTRAL ASIA", "plain", after(T, 54.5)); tag(d, 80, 182, "IRAN", "plain", after(T, 56.38))
    if T > 58.2:
        tag(d, 150, 60, "WALLED CITIES", "done", after(T, 58.2)); tag(d, 150, 82, "MANY SOLDIERS", "done", after(T, 58.92))

def s_smug(img, t, T):
    red = ease((T - 65.6) / .5) * .6 if T > 65.6 else 0
    d = palace(img, T, red)
    d.rectangle([30, 40, 100, 110], fill=(30, 20, 30)); d.rectangle([32, 42, 98, 108], fill=(150, 200, 240))
    d.rectangle([32, 96, 98, 108], fill=(120, 170, 80)); ger(d, 66, 100, w=10)
    put_prop(img, lambda dd: throne(dd, 20, 46), 40, 48, 240, 160, s=2, ax=20, ay=46)
    put(img, shah, "idle", 0, 240, 156, s=2)
    d = ImageDraw.Draw(img)
    if T < 64.2: tag(d, 66, 124, "A DISTANT STEPPE PEOPLE", "plain", after(T, 61.5)); bubble(d, 240, 50, "MONGOLS? HA!", after(T, 60.4))
    else: caption(d, "HOW WRONG HE IS.", after(T, 65.4), y=12, col=(255, 90, 80))

def s_who(img, t, T):
    img.alpha_composite(SKIES["dawn"]); d = ImageDraw.Draw(img)
    d.polygon([(0, 216), (0, 170), (150, 130), (230, 128), (384, 170), (384, 216)], fill=(40, 30, 40))
    put(img, genghis, "idle", 0, 192, 132, s=2, tint=(0, (20, 14, 24)))
    d = ImageDraw.Draw(img)
    caption(d, "WHO IS THIS MAN?", after(T, 67.6), y=170, col=(255, 214, 70))

def s_birth(img, t, T):
    d = steppe(img, T, t * 3)
    put(img, hoelun, "idle", 0, 170, 192, s=2); put(img, yesugei, "idle", 0, 214, 192, s=2, flip=True)
    d = ImageDraw.Draw(img)
    d.ellipse([181, 130, 191, 138], fill=(236, 220, 190)); d.point((188, 133), fill=K)  # bundled baby
    tag(d, 80, 40, "c. 1162", "lock", after(T, 71.0)); tag(d, 300, 40, "MONGOLIAN GRASSLANDS", "plain", after(T, 72.0))
    if T > 73.6: caption(d, "NAMED TEMÜJIN", after(T, 73.6), y=12)

def s_book(img, t, T):
    d = parchment(img); book(d, "THE SECRET\nHISTORY OF\nTHE MONGOLS")
    tag(d, 192, 26, "OUR MAIN SOURCE", "done", after(T, 75.5))
    if T > 81.5: tag(d, 192, 196, "WRITTEN DECADES AFTER HIS DEATH", "plain", after(T, 81.5))

def s_caution(img, t, T):
    d = parchment(img)
    d.line([192, 60, 192, 170], fill=(80, 60, 40), width=3); d.line([120, 80, 264, 80], fill=(80, 60, 40), width=3)
    for x, lab, col in [(120, "HISTORY", (60, 120, 170)), (264, "LEGEND", (170, 90, 160))]:
        d.line([x, 80, x - 20, 120], fill=(80, 60, 40)); d.line([x, 80, x + 20, 120], fill=(80, 60, 40))
        d.rectangle([x - 26, 120, x + 26, 126], fill=col)
        tag(d, x, 140, lab, "plain", after(T, 85.5 if x < 200 else 86.8))
    d.rectangle([180, 170, 204, 176], fill=(80, 60, 40))
    caption(d, "OUR BEST SOURCE", after(T, 84.7), y=24, col=(255, 230, 150))
    if T > 89.9: tag(d, 192, 196, "TREAT THE DETAILS WITH CAUTION", "bad", after(T, 89.9))
    if T > 91.25:
        img.alpha_composite(Image.new("RGBA", (W, H), (0, 0, 0, 150))); d = ImageDraw.Draw(img)
        caption(d, "HERE'S THE STORY IT TELLS", after(T, 91.3), y=95)

def s_poison(img, t, T):
    d = steppe(img, T, 0, mood="dawn")
    falling(img, yesugei, 160, 196, (T - 95.8) * 2)
    for k, x in enumerate((230, 256)): put(img, kh_soldier if False else mongol_archer, "idle", 0, x, 196, flip=True, tint=(.5, (60, 20, 30)))
    put(img, temujin_child, "idle", 0, 120, 196)
    d = ImageDraw.Draw(img)
    tag(d, 120, 160, "TEMÜJIN, AGE 9", "done", after(T, 93.5))
    tag(d, 243, 150, "RIVALS", "bad", after(T, 94.5))
    if T > 95.78: caption(d, "HIS FATHER IS POISONED", after(T, 95.78), y=12, col=(255, 110, 100))

def s_abandoned(img, t, T):
    d = steppe(img, T, 0, gers=False); d.rectangle([0, 200, W, H], fill=(60, 130, 190))
    for xx in range(0, W, 14): d.line([(xx + int(T * 10)) % W, 206, (xx + int(T * 10)) % W + 5, 206], fill=(130, 190, 230))
    for k in range(3):
        rider(img, 250 + k * 30 + t * 30, 180 + k * 2, int(T * 8 + k), fn=mongol_archer, gallop=True)
    put(img, hoelun, "idle", 0, 110, 196)
    put(img, temujin_child, "action" if T > 101.6 else "walk", int(T * 3) % 2, 140, 196)
    put(img, temujin_child, "idle", 0, 80, 196, flip=True)
    d = ImageDraw.Draw(img)
    caption(d, "THE CLAN ABANDONS THEM", after(T, 97.7), y=12, col=(255, 230, 150))
    tag(d, 330, 120, "CLAN LEAVES", "bad", after(T, 98.5))
    if T > 101.6: tag(d, 120, 120, "ROOTS", "done", after(T, 101.69))
    if T > 102.3: tag(d, 120, 142, "FISHING", "done", after(T, 102.3))

def s_collar(img, t, T):
    d = steppe(img, T, t * (0 if T < 107.4 else 30), gers=True)
    esc = T > 107.4
    if not esc:
        put(img, temujin_collar, "idle", 0, 170, 196, s=2)
        for x in (240, 270): put(img, mongol_archer, "idle", 0, x, 196, flip=True, tint=(.5, (60, 20, 30)))
    else:
        u = T - 107.4
        put(img, temujin_young, "walk", int(T * 10) % 2, 170 + u * 30, 196, s=2)
        d = ImageDraw.Draw(img)
        for k in range(3): d.rectangle([150 - k * 12 - u * 20, 186 + k * 4, 158 - k * 12 - u * 20, 189 + k * 4], fill=(150, 104, 60))
    d = ImageDraw.Draw(img)
    caption(d, "CAPTURED", after(T, 104.4), y=12, col=(255, 110, 100)) if not esc else caption(d, "HE ESCAPES!", after(T, 107.42), y=12, col=(140, 230, 120))
    if not esc: tag(d, 170, 60, "WOODEN COLLAR", "bad", after(T, 106.5))

def s_borte(img, t, T):
    d = steppe(img, T, 0)
    if T < 113.9:
        put(img, borte, "idle", 0, 280, 196, flip=True)
        for x in (310, 334): put(img, mongol_archer, "idle", 0, x, 196, flip=True, tint=(.5, (70, 20, 30)))
        put(img, temujin_young, "idle", 0, 120, 196)
        d = ImageDraw.Draw(img)
        tag(d, 280, 150, "BÖRTE", "done", after(T, 109.0))
        if T > 110.57: caption(d, "KIDNAPPED BY A RIVAL TRIBE", after(T, 110.57), y=12, col=(255, 110, 100))
    else:
        u = T - 113.9
        for k in range(6): put(img, [mongol_archer, jebe, yesugei][k % 3] if k else temujin_young, "walk", int(T * 8 + k) % 2, 80 + k * 22 + u * 25, 196 + (k % 2) * 4)
        put(img, borte, "idle", 0, 320, 196, flip=True)
        d = ImageDraw.Draw(img)
        caption(d, "ALLIANCES BRING HER BACK", after(T, 113.95), y=12, col=(140, 230, 120))

def s_pattern(img, t, T):
    d = steppe(img, T, t * 2)
    put(img, temujin_young, "idle", 0, 192, 196, s=2)
    d = ImageDraw.Draw(img)
    caption(d, "THE PATTERN OF HIS RISE", after(T, 115.4), y=12)
    if T > 117.4:
        d.polygon([(176, 60), (180, 46), (186, 56), (192, 42), (198, 56), (204, 46), (208, 60)], fill=(240, 200, 60))
        if T > 118.0: d.line([170, 40, 214, 66], fill=(220, 30, 30), width=3); d.line([214, 40, 170, 66], fill=(220, 30, 30), width=3)
        tag(d, 192, 84, "NO INHERITED POWER", "bad", after(T, 117.6))

def s_collect(img, t, T):
    d = steppe(img, T, 0)
    put(img, temujin_young, "idle", 0, 192, 196, s=2)
    n = min(8, int((T - 119.3) / .6) + 1)
    slots = [(120, 194), (264, 194), (100, 200), (284, 200), (140, 204), (244, 204), (80, 206), (304, 206)]
    for k in range(n):
        x, y = slots[k]; enemy = k == 3 and T > 123.0
        if enemy:
            falling(img, mongol_archer, x, y, (T - 124.44) * 2, flip=True) if T > 124.44 else put(img, mongol_archer, "idle", 0, x, y, flip=True, tint=(.5, (160, 20, 20)))
        else: put(img, [mongol_archer, jebe, merchant][k % 3], "idle", 0, x, y, flip=x > 192)
    d = ImageDraw.Draw(img)
    tag(d, 192, 40, f"ALLIES: {n}", "done", after(T, 119.4))
    if T > 123.0: tag(d, 284, 140, "ALLY → RIVAL", "bad", after(T, 123.0))
    if T > 124.44: caption(d, "DEFEATED.", after(T, 124.44), y=12, col=(255, 110, 100))

def s_unite(img, t, T):
    d = steppe(img, T, 0, gers=False)
    m = ease((T - 128.0) / 2.0)
    tribes = [((200, 40, 40), -1), ((60, 130, 200), 1), ((230, 190, 60), -1), ((90, 170, 90), 1)]
    for i, (hc, side) in enumerate(tribes):
        cx0 = 60 + i * 90; cx = lerp(cx0, 192 + (i - 1.5) * 28, m)
        for k in range(3):
            fn = lambda dd, x, y, p, f, hc=hc: person(dd, x, y, p, f, robe=(80 + i * 20, 80, 120 - i * 10), hat="mongol", hatc=hc, gear="bow")
            put(img, fn, "walk" if 0 < m < 1 else "idle", int(T * 8 + k) % 2, cx + (k - 1) * 9, 194 + k * 3)
    d = ImageDraw.Draw(img)
    if T < 128.6:
        for k in range(8):
            u = (T * 1.2 + k * .13) % 1; sx = 60 + (k % 4) * 90; dirn = 1 if k % 2 else -1
            ax = sx + dirn * u * 80; ay = 150 - 30 * math.sin(u * math.pi)
            d.line([ax, ay, ax - dirn * 6, ay + 1], fill=(60, 40, 30)); d.point((ax, ay), fill=(220, 220, 230))
        caption(d, "YEARS OF WAR", after(T, 125.7), y=12, col=(255, 110, 100))
    tag(d, 60, 40, "1206", "lock", after(T, 125.7))
    if T > 128.61: caption(d, "THE STEPPE TRIBES UNITED", after(T, 128.61), y=12, col=(140, 230, 120))

def s_kurultai(img, t, T):
    d = steppe(img, T, 0, gers=True)
    d.rectangle([150, 156, 234, 176], fill=(30, 20, 20)); d.rectangle([152, 158, 232, 176], fill=(200, 60, 50))
    for x in (140, 244):
        d.line([x, 176, x, 100], fill=(90, 60, 40), width=2)
        for k in range(6): d.line([x, 100 + k * 2, x + 3 - k, 112 + k * 3], fill=(245, 245, 240))
    put(img, genghis, "action" if T > 135 else "idle", 0, 192, 158, s=2)
    for k in range(12):
        x = 30 + k * 30 if k < 6 else 30 + (k - 6) * 30 + 220
        if 140 < x < 250: continue
        put(img, [mongol_archer, jebe, merchant, hoelun][k % 4], "celebrate" if False else "idle", 0, x, 200 + (k % 2) * 4, flip=x > 192)
    d = ImageDraw.Draw(img)
    caption(d, "A GREAT ASSEMBLY: THE KURULTAI", after(T, 131.4), y=12)
    if T > 135.0: tag(d, 192, 56, "CHINGGIS KHAN", "done", after(T, 135.0), font=F16)
    if T > 138.0: tag(d, 192, 84, "= GENGHIS KHAN", "plain", after(T, 138.0))

def s_tribal(img, t, T):
    d = steppe(img, T, 0, gers=False)
    split = ease((T - 144.0) / 1.5)
    cols = [(200, 40, 40), (60, 130, 200), (230, 190, 60), (90, 170, 90)]
    for i, hc in enumerate(cols):
        cx = 192 + (i - 1.5) * lerp(44, 100, split)
        for k in range(4):
            fn = lambda dd, x, y, p, f, hc=hc: person(dd, x, y, p, f, robe=(90, 80, 110), hat="mongol", hatc=hc, gear="bow")
            put(img, fn, "idle", 0, cx + (k % 2) * 10 - 5, 192 + (k // 2) * 8, flip=i < 2 and split > 0)
        tag(d, cx, 140, f"TRIBE {'ABCD'[i]}", "plain", after(T, 142.3 + i * .3))
    d = ImageDraw.Draw(img)
    caption(d, "WHAT MAKES HIS ARMY DIFFERENT?", after(T, 139.3), y=12)
    if T > 144.5: tag(d, 192, 60, "TRIBES SPLIT APART", "bad", after(T, 144.5))

def s_units(img, t, T):
    d = parchment(img) if False else None
    img.alpha_composite(SKIES["day"]); d = ImageDraw.Draw(img); d.rectangle([0, 0, W, H], fill=(40, 52, 70))
    cols = [(200, 40, 40), (60, 130, 200), (230, 190, 60), (90, 170, 90)]
    if T < 148.5: caption(d, "GENGHIS BREAKS THAT UP", after(T, 146.8), y=90); return
    stage = 0 + (T > 151.6) + (T > 152.4) + (T > 153.7)
    n, sz = [(10, 5), (100, 3), (1000, 1), (10000, 1)][stage]
    shown = min(n, 1600)
    cols_n = {10: 5, 100: 20, 1000: 50, 10000: 80}[n]
    gap = {10: 12, 100: 8, 1000: 5, 10000: 4}[n]
    ox = W / 2 - cols_n * gap / 2; oy = 60
    for k in range(min(shown, cols_n * 26)):
        x = ox + (k % cols_n) * gap; y = oy + (k // cols_n) * gap
        c = cols[(k * 7 + k // 3) % 4]
        if n == 10:
            put(img, lambda dd, xx, yy, p, f, c=c: person(dd, xx, yy, p, f, robe=MONGOL_BLUE, hat="mongol", hatc=c, gear="bow"), "idle", 0, 132 + (k % 5) * 30, 120 + (k // 5) * 40)
        else: d.rectangle([x, y, x + sz, y + sz], fill=c)
    d = ImageDraw.Draw(img)
    label = {10: "10", 100: "100", 1000: "1,000", 10000: "10,000"}[n]
    caption(d, f"UNITS OF {label}", 1, y=14, col=(255, 214, 70))
    if T > 155.0: tag(d, 192, 190, "TRIBES MIXED TOGETHER", "done", after(T, 155.0))
    if T > 157.3:
        img.alpha_composite(Image.new("RGBA", (W, H), (0, 0, 0, 120))); d = ImageDraw.Draw(img)
        caption(d, "LOYAL TO COMMANDER + KHAN", after(T, 157.36), y=80, col=(140, 230, 120))
        if T > 159.5: caption(d, "NOT TO THEIR OLD CLAN", after(T, 159.5), y=108, col=(255, 120, 100))

def s_promote(img, t, T):
    d = steppe(img, T, 0, gers=False)
    put(img, genghis, "idle", 0, 70, 196, s=2)
    for k in range(5):
        up = k in (1, 3) and T > 162.8 + k * .4
        y = 196 - (ease((T - 162.8 - k * .4) / .5) * 14 if up else 0)
        fn = kh_soldier if k == 3 else mongol_archer
        put(img, fn, "idle", 0, 160 + k * 40, y, flip=True)
        if up:
            d = ImageDraw.Draw(img); x = 160 + k * 40
            d.polygon([(x - 3, y - 40), (x, y - 46), (x + 3, y - 40)], fill=(240, 200, 60)); d.rectangle([x - 1, y - 40, x + 1, y - 34], fill=(240, 200, 60))
    d = ImageDraw.Draw(img)
    caption(d, "PROMOTED FOR ABILITY + LOYALTY", after(T, 162.0), y=12)
    if T > 165.4: tag(d, 280, 120, "EVEN FORMER ENEMIES", "done", after(T, 165.4))

def s_jebe(img, t, T):
    d = steppe(img, T, 0, gers=False)
    fell = (T - 171.2) * 1.5 if T > 171.2 else 0
    if T < 173.8:
        rider(img, 260, 196, int(T * 8), fn=genghis, col=(230, 230, 220), flip=True, gallop=fell <= 0, fallen=min(1, fell))
        put(img, jebe, "action", 0, 90, 196, s=2)
        d = ImageDraw.Draw(img)
        if T > 170.4:
            u = min(1, (T - 170.4) / .8); ax = lerp(110, 250, u); d.line([ax, 160, ax + 8, 160], fill=(60, 40, 30), width=1); d.point((ax + 8, 160), fill=(220, 220, 230))
        tag(d, 90, 60, "JEBE", "done", after(T, 166.6))
        caption(d, "SHOT GENGHIS'S HORSE", after(T, 170.2), y=12, col=(255, 214, 70))
        if T > 171.3: tag(d, 260, 60, "LATER: A TOP GENERAL", "done", after(T, 172.0))
    else:
        d = parchment(img); book(d, "THE SECRET\nHISTORY")
        tag(d, 192, 196, "TAKE IT AS TRADITION", "bad", after(T, 176.6))

def s_horses(img, t, T):
    camx = t * 80; d = steppe(img, T, camx, gers=False)
    for k in range(3):
        y = 168 + k * 16
        x = 90 + k * 30
        rider(img, x, y, int(T * 10 + k), fn=mongol_archer)
        for j in range(2): rider_less = steppe_horse
        c = Image.new("RGBA", (50, 62), (0, 0, 0, 0)); steppe_horse(ImageDraw.Draw(c), 24, 60, int(T * 10 + k + 1), col=[(120, 80, 50), (190, 150, 100), (80, 70, 60)][k], gallop=True)
        img.alpha_composite(c, (int(x - 25 - 34), int(y - 60))); img.alpha_composite(c, (int(x - 25 - 66), int(y - 60)))
    d = ImageDraw.Draw(img)
    caption(d, "EVERY WARRIOR: A MOUNTED ARCHER", after(T, 178.1), y=12)
    if T > 180.5: tag(d, 300, 50, "SEVERAL HORSES EACH", "done", after(T, 180.55))
    if T > 182.0:
        tag(d, 300, 72, "FRESH MOUNTS", "done", after(T, 183.5))
        d.rectangle([220, 92, 380, 118], fill=(24, 20, 28)); d.rectangle([222, 94, 378, 116], fill=(240, 236, 214))
        d.text((226, 96), "MONGOLS", font=F8, fill=(40, 40, 40)); d.text((226, 106), "SETTLED", font=F8, fill=(40, 40, 40))
        a = ease((T - 184.0) / 2.5)
        d.rectangle([272, 97, 272 + 100 * a, 102], fill=(60, 170, 60)); d.rectangle([272, 107, 272 + 40 * a, 112], fill=(200, 60, 60))

def s_relay(img, t, T):
    camx = t * 40; d = steppe(img, T, camx, gers=False)
    for k, sx in enumerate((60, 200, 340)):
        x = sx - (camx % 140)
        put_prop(img, lambda dd: ger(dd, 24, 36), 48, 40, x, 180, ax=24, ay=36)
    u = (t * .6) % 1
    rider(img, 40 + u * 260, 200, int(T * 10), fn=mongol_archer)
    d = ImageDraw.Draw(img)
    d.rectangle([60 + u * 260, 158, 66 + u * 260, 161], fill=(240, 230, 200))
    caption(d, "A RELAY OF RIDERS", after(T, 188.0), y=12)
    if T > 190.5: tag(d, 192, 60, "MESSAGES FLY ACROSS THE STEPPE", "done", after(T, 190.59))

SCENES = [(0, s_arrive), (10.62, s_goods), (16.79, s_shah_intro), (23.77, s_spies), (29.25, s_seize), (33.28, s_escape),
          (39.90, s_envoys), (44.05, s_insult), (52.51, s_empire), (60.14, s_smug), (67.49, s_who), (70.45, s_birth),
          (75.19, s_book), (84.60, s_caution), (93.28, s_poison), (97.58, s_abandoned), (103.38, s_collar), (108.61, s_borte),
          (115.30, s_pattern), (119.24, s_collect), (125.58, s_unite), (131.30, s_kurultai), (139.21, s_tribal),
          (146.76, s_units), (161.90, s_promote), (166.15, s_jebe), (178.04, s_horses), (187.78, s_relay)]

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
        sheet.save(sys.argv[1] + ".png" if False else "stills.png"); raise SystemExit
    from multiprocessing import Pool
    N = int(DUR * FPS); P = os.cpu_count() or 4
    with Pool(P) as p: p.map(work, [range(i, N, P) for i in range(P)])
