"""'Start today' episode cast: modern protagonist + feeling-monsters + props. Feet at (x, y)."""
import math
from PIL import Image, ImageDraw, ImageFont

K = (26, 22, 30)
SKIN, SKIN_D = (232, 184, 140), (196, 146, 106)
HAIR = (70, 44, 32)
def R(d, x0, y0, x1, y1, c, o=True):
    if o: d.rectangle([x0 - 1, y0 - 1, x1 + 1, y1 + 1], fill=K)
    d.rectangle([x0, y0, x1, y1], fill=c)
def dk(c, k=.72): return tuple(int(v * k) for v in c)
def lt(c, k=40): return tuple(min(255, v + k) for v in c)

OUTFITS = {
    "hoodie":  dict(top=(230, 120, 60), top_d=(186, 90, 44), legs=(60, 80, 130), shoes=(240, 240, 240)),
    "pajamas": dict(top=(120, 150, 210), top_d=(90, 116, 170), legs=(120, 150, 210), shoes=(200, 160, 150)),
    "running": dict(top=(60, 190, 150), top_d=(40, 140, 110), legs=(40, 40, 52), shoes=(240, 80, 80)),
}

def you(d, x, y, pose="idle", frame=0, outfit="hoodie", mood="neutral"):
    o = OUTFITS[outfit]
    slump = 2 if pose == "tired" else 0
    # legs
    if pose in ("walk", "run"):
        a = (3 if pose == "run" else 1) * (1 if frame % 2 else -1)
        R(d, x - 3 + a, y - 7, x - 2 + a, y - 1, o["legs"]); R(d, x + 1 - a, y - 7, x + 2 - a, y - 1, o["legs"])
        d.rectangle([x - 4 + a, y - 1, x - 1 + a, y], fill=o["shoes"]); d.rectangle([x + 1 - a, y - 1, x + 4 - a, y], fill=o["shoes"])
    else:
        R(d, x - 3, y - 7, x - 2, y - 1, o["legs"]); R(d, x + 1, y - 7, x + 2, y - 1, o["legs"])
        d.rectangle([x - 4, y - 1, x - 1, y], fill=o["shoes"]); d.rectangle([x + 1, y - 1, x + 4, y], fill=o["shoes"])
    bob = -1 if pose == "run" and frame % 2 else (1 if pose == "walk" and frame % 2 else 0)
    by = y - 7 + bob + slump // 2
    R(d, x - 4, by - 10 + slump, x + 4, by, o["top"]); d.rectangle([x + 2, by - 10 + slump, x + 4, by], fill=o["top_d"])
    if outfit == "hoodie":
        d.rectangle([x - 2, by - 4, x + 2, by - 2], fill=o["top_d"]); d.point((x - 1, by - 9 + slump), fill=(250, 250, 250)); d.point((x + 1, by - 9 + slump), fill=(250, 250, 250))
    if outfit == "pajamas":
        for yy in range(by - 8 + slump, by, 3): d.point((x - 2, yy), fill=(240, 240, 255)); d.point((x + 1, yy + 1), fill=(240, 240, 255))
    if outfit == "running": d.line([x - 4, by - 6 + slump, x + 4, by - 6 + slump], fill=(250, 250, 250))
    # head
    hy = by - 10 + slump; hx = x + (1 if pose == "tired" else 0)
    R(d, hx - 4, hy - 8, hx + 4, hy - 1, SKIN); d.rectangle([hx - 4, hy - 2, hx + 4, hy - 1], fill=SKIN_D)
    R(d, hx - 4, hy - 10, hx + 4, hy - 7, HAIR); d.rectangle([hx - 5, hy - 8, hx - 3, hy - 4], fill=HAIR); d.point((hx + 3, hy - 10), fill=lt(HAIR))
    if mood == "tired" or pose == "tired":
        d.line([hx, hy - 5, hx + 1, hy - 5], fill=K); d.line([hx + 2, hy - 5, hx + 3, hy - 5], fill=K)
        d.point((hx + 1, hy - 4), fill=(150, 110, 150)); d.point((hx + 3, hy - 4), fill=(150, 110, 150))
    elif mood == "happy":
        d.point((hx + 1, hy - 5), fill=K); d.point((hx + 3, hy - 5), fill=K); d.line([hx + 1, hy - 3, hx + 3, hy - 3], fill=(170, 60, 60))
    elif mood == "worried":
        d.point((hx + 1, hy - 5), fill=K); d.point((hx + 3, hy - 5), fill=K); d.line([hx, hy - 7, hx + 1, hy - 6], fill=K); d.line([hx + 4, hy - 7, hx + 3, hy - 6], fill=K)
        d.point((hx - 2, hy - 6), fill=(140, 200, 250))
    else:
        d.point((hx + 1, hy - 5), fill=K); d.point((hx + 3, hy - 5), fill=K)
    # arms
    ac = o["top"]
    if pose == "action":     # holding phone, looking
        R(d, x + 3, by - 7, x + 6, by - 6, ac); R(d, x + 6, by - 10, x + 8, by - 6, (40, 40, 50)); d.point((x + 7, by - 9), fill=(140, 220, 255))
        R(d, x - 6, by - 8, x - 5, by - 2, ac)
    elif pose == "run":
        a = 1 if frame % 2 else -1
        R(d, x - 6, by - 8 + a, x - 5, by - 4 + a, ac); R(d, x + 5, by - 8 - a, x + 6, by - 4 - a, ac)
    elif pose == "cheer":
        R(d, x - 6, by - 14, x - 5, by - 8, ac); R(d, x + 5, by - 14, x + 6, by - 8, ac)
    else:
        R(d, x - 6, by - 8 + slump, x - 5, by - 1 + slump, ac); R(d, x + 5, by - 8 + slump, x + 6, by - 1 + slump, ac)

def you_pj(d, x, y, pose="idle", frame=0, mood="neutral"): you(d, x, y, pose, frame, "pajamas", mood)
def you_run(d, x, y, pose="idle", frame=0, mood="happy"): you(d, x, y, pose, frame, "running", mood)

# ---------------- feeling creatures ----------------
def task_note(d, x, y, frame=0, sad=False):
    """THE TASK: a little floating sticky-note creature. (x,y) = bottom centre."""
    b = int(math.sin(frame * .5) * 2)
    y += b
    R(d, x - 6, y - 14, x + 6, y, (255, 226, 90)); d.polygon([(x + 2, y), (x + 6, y), (x + 6, y - 4)], fill=(220, 180, 60))
    for k in range(3): d.line([x - 4, y - 11 + k * 3, x + 2 - k * 2, y - 11 + k * 3], fill=(200, 160, 60))
    d.point((x - 2, y - 7), fill=K); d.point((x + 2, y - 7), fill=K)
    if sad: d.line([x - 1, y - 3, x + 1, y - 3], fill=K); d.point((x - 2, y - 2), fill=K); d.point((x + 2, y - 2), fill=K)
    else: d.line([x - 1, y - 4, x + 1, y - 4], fill=K)

def guilt(d, x, y, frame=0):
    """GUILT: heavy grey blob dragging a ball and chain."""
    b = int(math.sin(frame * .4) * 1)
    d.ellipse([x - 12, y - 22 + b, x + 12, y], fill=K); d.ellipse([x - 11, y - 21 + b, x + 11, y - 1], fill=(110, 110, 128))
    d.ellipse([x - 8, y - 19 + b, x - 1, y - 13 + b], fill=(150, 150, 168))
    d.line([x - 6, y - 13 + b, x - 2, y - 11 + b], fill=K); d.line([x + 6, y - 13 + b, x + 2, y - 11 + b], fill=K)
    d.point((x - 4, y - 10 + b), fill=K); d.point((x + 4, y - 10 + b), fill=K); d.arc([x - 4, y - 7 + b, x + 4, y - 1 + b], 200, 340, fill=K)
    for k in range(4): d.ellipse([x + 10 + k * 4, y - 4, x + 13 + k * 4, y - 1], outline=(70, 70, 80))
    d.ellipse([x + 26, y - 9, x + 36, y + 1], fill=K); d.ellipse([x + 27, y - 8, x + 35, y], fill=(60, 60, 72)); d.point((x + 29, y - 6), fill=(140, 140, 160))

def embarrassment(d, x, y, frame=0):
    """EMBARRASSMENT: small pink blob hiding behind its hands, blushing."""
    b = int(math.sin(frame * .7) * 1)
    d.ellipse([x - 9, y - 18 + b, x + 9, y], fill=K); d.ellipse([x - 8, y - 17 + b, x + 8, y - 1], fill=(250, 140, 170))
    d.rectangle([x - 6, y - 10 + b, x - 4, y - 9 + b], fill=(240, 80, 110)); d.rectangle([x + 4, y - 10 + b, x + 6, y - 9 + b], fill=(240, 80, 110))
    R(d, x - 5, y - 14 + b, x - 1, y - 10 + b, (255, 180, 200)); R(d, x + 1, y - 14 + b, x + 5, y - 10 + b, (255, 180, 200))
    for k in range(3): d.line([x + 9 + k * 2, y - 18 - k, x + 10 + k * 2, y - 20 - k], fill=(240, 80, 110))

def argument(d, x, y, frame=0):
    """THE ARGUMENT: a grumpy storm cloud with two shouting mouths and a zigzag."""
    b = int(math.sin(frame * .6) * 2)
    for cx, cy, r in [(x - 8, y - 26, 8), (x + 6, y - 28, 10), (x - 1, y - 33, 8)]:
        d.ellipse([cx - r - 1, cy - r - 1 + b, cx + r + 1, cy + r + 1 + b], fill=K)
    for cx, cy, r in [(x - 8, y - 26, 8), (x + 6, y - 28, 10), (x - 1, y - 33, 8)]:
        d.ellipse([cx - r, cy - r + b, cx + r, cy + r + b], fill=(80, 76, 110))
    d.rectangle([x - 12, y - 29 + b, x - 9, y - 27 + b], fill=K); d.ellipse([x - 13, y - 25 + b, x - 7, y - 21 + b], fill=(180, 40, 40))
    d.rectangle([x + 5, y - 32 + b, x + 8, y - 30 + b], fill=K); d.ellipse([x + 4, y - 27 + b, x + 11, y - 22 + b], fill=(180, 40, 40))
    if frame % 2: d.line([x - 2, y - 18, x + 2, y - 12, x - 1, y - 10, x + 3, y - 3], fill=(255, 220, 70), width=2)

def excuse(d, x, y, frame=0):
    """EXCUSES: a little purple imp holding a 'TOMORROW' sign."""
    b = -1 if frame % 2 else 0
    R(d, x - 2, y - 4, x - 1, y - 1, (110, 60, 150)); R(d, x + 1, y - 4, x + 2, y - 1, (110, 60, 150))
    d.ellipse([x - 6, y - 16 + b, x + 6, y - 3 + b], fill=K); d.ellipse([x - 5, y - 15 + b, x + 5, y - 4 + b], fill=(150, 90, 200))
    d.polygon([(x - 5, y - 13 + b), (x - 7, y - 19 + b), (x - 2, y - 15 + b)], fill=(110, 60, 150)); d.polygon([(x + 5, y - 13 + b), (x + 7, y - 19 + b), (x + 2, y - 15 + b)], fill=(110, 60, 150))
    d.point((x - 2, y - 11 + b), fill=(255, 240, 120)); d.point((x + 2, y - 11 + b), fill=(255, 240, 120)); d.line([x - 2, y - 7 + b, x + 2, y - 8 + b], fill=K)
    d.line([x + 7, y - 4, x + 7, y - 20], fill=(120, 80, 50)); R(d, x + 3, y - 28, x + 36, y - 17, (250, 246, 230))
    d.text((x + 5, y - 28), "LATER", fill=(150, 40, 60))

# ---------------- props ----------------
def bed(d, x, y, night=True):
    R(d, x - 30, y - 12, x + 30, y - 4, (120, 80, 56)); R(d, x - 32, y - 24, x - 28, y, (100, 66, 46)); R(d, x + 28, y - 16, x + 32, y, (100, 66, 46))
    R(d, x - 27, y - 16, x + 27, y - 12, (240, 240, 250)); R(d, x - 26, y - 19, x - 16, y - 15, (250, 250, 255))
    R(d, x - 12, y - 17, x + 27, y - 11, (90, 110, 180)); d.line([x - 12, y - 14, x + 27, y - 14], fill=(110, 130, 200))
def alarm_clock(d, x, y, ring=False):
    d.ellipse([x - 7, y - 14, x + 7, y], fill=K); d.ellipse([x - 6, y - 13, x + 6, y - 1], fill=(240, 80, 80))
    d.ellipse([x - 4, y - 11, x + 4, y - 3], fill=(250, 250, 240)); d.line([x, y - 7, x, y - 10], fill=K); d.line([x, y - 7, x + 2, y - 7], fill=K)
    d.ellipse([x - 8, y - 17, x - 3, y - 12], fill=(250, 210, 70)); d.ellipse([x + 3, y - 17, x + 8, y - 12], fill=(250, 210, 70))
    if ring:
        for s in (-1, 1): d.line([x + s * 10, y - 14, x + s * 13, y - 17], fill=(255, 255, 255)); d.line([x + s * 10, y - 9, x + s * 14, y - 9], fill=(255, 255, 255))
def phone(d, x, y, notes=0):
    R(d, x - 6, y - 20, x + 6, y, (40, 40, 52)); d.rectangle([x - 5, y - 18, x + 5, y - 2], fill=(140, 200, 250))
    for k in range(min(notes, 4)): d.rectangle([x - 4, y - 17 + k * 4, x + 4, y - 15 + k * 4], fill=(255, 255, 255)); d.point((x - 3, y - 16 + k * 4), fill=(240, 80, 80))
    if notes:
        d.ellipse([x + 3, y - 24, x + 11, y - 16], fill=(230, 50, 60)); d.text((x + 5, y - 25), str(min(notes, 9)), fill=(255, 255, 255))
def laptop(d, x, y, blank=True):
    R(d, x - 20, y - 26, x + 20, y - 4, (60, 60, 72)); d.rectangle([x - 18, y - 24, x + 18, y - 6], fill=(250, 250, 252))
    if not blank:
        for k in range(4): d.line([x - 15, y - 21 + k * 4, x + 12 - (k * 5) % 15, y - 21 + k * 4], fill=(120, 120, 140))
    else:
        d.line([x - 15, y - 21, x - 15, y - 18], fill=K)
    R(d, x - 24, y - 4, x + 24, y, (150, 150, 164))
def car(d, x, y):
    R(d, x - 30, y - 16, x + 30, y - 5, (80, 140, 210)); d.polygon([(x - 18, y - 16), (x - 10, y - 27), (x + 14, y - 27), (x + 22, y - 16)], fill=K)
    d.polygon([(x - 16, y - 16), (x - 9, y - 25), (x + 13, y - 25), (x + 20, y - 16)], fill=(80, 140, 210))
    d.polygon([(x - 13, y - 17), (x - 8, y - 23), (x, y - 23), (x, y - 17)], fill=(180, 220, 250)); d.polygon([(x + 2, y - 17), (x + 2, y - 23), (x + 12, y - 23), (x + 17, y - 17)], fill=(180, 220, 250))
    for wx in (-18, 18): d.ellipse([x + wx - 6, y - 10, x + wx + 6, y + 2], fill=K); d.ellipse([x + wx - 3, y - 7, x + wx + 3, y - 1], fill=(170, 170, 180))
    d.rectangle([x + 27, y - 13, x + 30, y - 10], fill=(255, 240, 150))
def sink(d, x, y):
    R(d, x - 22, y - 30, x + 22, y, (220, 220, 210)); d.rectangle([x - 22, y - 30, x + 22, y - 26], fill=(150, 150, 160))
    R(d, x - 14, y - 26, x + 14, y - 18, (180, 210, 230)); d.line([x, y - 40, x, y - 30], fill=(170, 170, 180), width=2); d.line([x, y - 40, x + 5, y - 40], fill=(170, 170, 180), width=2)
    for k in range(4): d.ellipse([x - 12 + k * 6, y - 34 - k % 2 * 2, x - 4 + k * 6, y - 26], outline=K, fill=(250, 250, 250))
def shoes(d, x, y):
    for ox in (-8, 6):
        d.polygon([(x + ox - 6, y), (x + ox - 6, y - 5), (x + ox - 1, y - 7), (x + ox + 6, y - 3), (x + ox + 7, y)], fill=K)
        d.polygon([(x + ox - 5, y - 1), (x + ox - 5, y - 5), (x + ox - 1, y - 6), (x + ox + 5, y - 3), (x + ox + 6, y - 1)], fill=(240, 80, 80))
        d.line([x + ox - 5, y - 1, x + ox + 6, y - 1], fill=(250, 250, 250)); d.point((x + ox - 1, y - 5), fill=(250, 250, 250))
def envelope(d, x, y):
    R(d, x - 10, y - 14, x + 10, y, (250, 246, 230)); d.line([x - 10, y - 14, x, y - 6, x + 10, y - 14], fill=(180, 170, 150)); d.ellipse([x - 2, y - 9, x + 2, y - 5], fill=(200, 50, 50))

# ---------------- sheet ----------------
if __name__ == "__main__":
    FB = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"; FR = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
    W, H = 1760, 1040
    img = Image.new("RGB", (W, H)); d = ImageDraw.Draw(img)
    for yy in range(H): d.line([0, yy, W, yy], fill=(int(30 + yy * .02), int(26 + yy * .02), int(42 + yy * .03)))
    T, N, P = ImageFont.truetype(FB, 40), ImageFont.truetype(FB, 17), ImageFont.truetype(FR, 13)
    d.text((40, 22), "START TODAY — CAST SHEET", font=T, fill=(255, 214, 90))
    def cell(fn, s=3, w=40, h=50, **kw):
        c = Image.new("RGBA", (w, h), (0, 0, 0, 0)); fn(ImageDraw.Draw(c), w // 2, h - 3, **kw)
        return c.resize((w * s, h * s), Image.NEAREST)
    rows = [("YOU — everyday (hoodie)", "hoodie", [("idle", "neutral"), ("walk", "neutral"), ("action", "worried"), ("cheer", "happy")]),
            ("YOU — bedtime / tired morning", "pajamas", [("idle", "happy"), ("tired", "tired"), ("walk", "tired"), ("action", "worried")]),
            ("YOU — running", "running", [("idle", "happy"), ("run", "happy"), ("run", "happy"), ("cheer", "happy")])]
    for r, (name, outfit, poses) in enumerate(rows):
        x0, y0 = 40, 90 + r * 230
        d.text((x0, y0), name, font=N, fill=(240, 230, 210))
        for k, (p, m) in enumerate(poses):
            c = cell(you, pose=p, frame=k % 2, outfit=outfit, mood=m); img.paste(c, (x0 + k * 115, y0 + 20), c)
            d.text((x0 + k * 115 + 30, y0 + 172), f"{p} · {m}", font=P, fill=(150, 140, 170))
    creatures = [("THE TASK", task_note, {}), ("THE TASK (sad)", lambda dd, x, y, **k: task_note(dd, x, y - 10, sad=True), {}),
                 ("GUILT", guilt, {}), ("EMBARRASSMENT", embarrassment, {}), ("THE ARGUMENT", argument, {"frame": 1}), ("EXCUSES", excuse, {})]
    for i, (name, fn, kw) in enumerate(creatures):
        x0, y0 = 560 + (i % 3) * 300, 90 + (i // 3) * 230
        d.text((x0, y0), name, font=N, fill=(240, 230, 210))
        c = cell(lambda dd, x, y, **k: fn(dd, x - (8 if fn in (guilt, excuse) else 0), y, **kw), s=4, w=56, h=46); img.paste(c, (x0, y0 + 20), c)
    props = [("BED", lambda dd: bed(dd, 34, 30), 68, 32), ("ALARM", lambda dd: alarm_clock(dd, 15, 20, ring=True), 30, 22),
             ("PHONE", lambda dd: phone(dd, 14, 28, notes=5), 28, 30), ("LAPTOP (blank page)", lambda dd: laptop(dd, 26, 28), 52, 30),
             ("CAR", lambda dd: car(dd, 34, 30), 68, 32), ("SINK + DISHES", lambda dd: sink(dd, 24, 44), 48, 46),
             ("RUNNING SHOES", lambda dd: shoes(dd, 16, 12), 32, 14), ("APPLICATION", lambda dd: envelope(dd, 12, 16), 24, 18)]
    for i, (name, fn, w, h) in enumerate(props):
        x0, y0 = 560 + (i % 4) * 300, 560 + (i // 4) * 230
        c = Image.new("RGBA", (w, h), (0, 0, 0, 0)); fn(ImageDraw.Draw(c)); s = 4 if w < 40 else 3
        c = c.resize((w * s, h * s), Image.NEAREST); img.paste(c, (x0, y0 + 30), c); d.text((x0, y0), name, font=N, fill=(240, 230, 210))
    img.save("cast_sheet.png")
