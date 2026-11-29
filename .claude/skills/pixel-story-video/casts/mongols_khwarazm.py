"""Genghis Khan episode cast. Parametric pixel-art people + props. Feet at (x, y)."""
import math
from PIL import Image, ImageDraw, ImageFont

K = (26, 22, 30)
SKIN, SKIN_D = (226, 176, 128), (186, 136, 96)
SKIN_K, SKIN_KD = (206, 150, 104), (166, 112, 76)
def R(d, x0, y0, x1, y1, c, o=True):
    if o: d.rectangle([x0 - 1, y0 - 1, x1 + 1, y1 + 1], fill=K)
    d.rectangle([x0, y0, x1, y1], fill=c)
def dk(c, k=.72): return tuple(int(v * k) for v in c)
def lt(c, k=40): return tuple(min(255, v + k) for v in c)

def person(d, x, y, pose="idle", frame=0, robe=(60, 90, 150), trim=(200, 160, 60), sash=(190, 40, 40),
           hat="mongol", hatc=(180, 40, 40), fur=(120, 84, 50), beard=None, hair=(30, 24, 22), skin=None,
           child=False, gear=None, long_robe=False, boots=(60, 40, 30), shaved=False):
    sk, skd = skin or (SKIN, SKIN_D)
    s = .7 if child else 1.0
    lh = int(7 * s); bh = int(11 * s)
    # legs/boots
    if long_robe:
        pass
    elif pose == "walk":
        o = 1 if frame % 2 else -1
        R(d, x - 3 + o, y - lh, x - 2 + o, y - 1, boots); R(d, x + 1 - o, y - lh, x + 2 - o, y - 1, boots)
        d.rectangle([x - 4 + o, y - 1, x - 1 + o, y], fill=boots); d.rectangle([x + 1 - o, y - 1, x + 4 - o, y], fill=boots)
    else:
        R(d, x - 3, y - lh, x - 2, y - 1, boots); R(d, x + 1, y - lh, x + 2, y - 1, boots)
        d.rectangle([x - 4, y - 1, x - 1, y], fill=boots); d.rectangle([x + 1, y - 1, x + 4, y], fill=boots)
    bob = 1 if pose == "walk" and frame % 2 else 0
    by = y - lh + 1 + bob                       # bottom of robe
    top = by - bh - (lh if long_robe else 0)
    if long_robe: by = y
    # robe (deel / kaftan): wrap with diagonal trim
    R(d, x - 4, top, x + 4, by, robe)
    d.rectangle([x + 2, top, x + 4, by], fill=dk(robe))
    d.line([x - 3, top, x + 2, top + 5], fill=trim); d.line([x - 4, by, x + 4, by], fill=trim)
    d.rectangle([x - 4, top + int(6 * s), x + 4, top + int(7 * s)], fill=sash)
    # head
    hy = top
    R(d, x - 3, hy - 7, x + 3, hy - 1, sk); d.rectangle([x - 3, hy - 2, x + 3, hy - 1], fill=skd)
    d.point((x + 1, hy - 5), fill=K); d.point((x + 3, hy - 5), fill=K)
    if beard and not shaved:
        if beard == "mustache": d.line([x, hy - 3, x + 3, hy - 3], fill=hair); d.point((x, hy - 2), fill=hair)
        else: d.rectangle([x - 1, hy - 3, x + 3, hy], fill=beard if isinstance(beard, tuple) else hair)
    if shaved: d.rectangle([x - 1, hy - 3, x + 3, hy - 1], fill=(240, 196, 160))
    # hats
    if hat == "mongol":
        R(d, x - 4, hy - 9, x + 4, hy - 7, fur); d.polygon([(x - 3, hy - 9), (x + 3, hy - 9), (x, hy - 14)], fill=hatc)
        d.point((x, hy - 15), fill=(240, 200, 60)); d.rectangle([x - 4, hy - 7, x - 3, hy - 2], fill=hair)
    elif hat == "boqta":
        R(d, x - 4, hy - 9, x + 3, hy - 7, fur); R(d, x - 1, hy - 18, x + 1, hy - 10, hatc); R(d, x - 3, hy - 20, x + 3, hy - 18, hatc)
        d.point((x, hy - 21), fill=(240, 220, 120)); d.rectangle([x - 5, hy - 7, x - 3, hy + 2], fill=hair)
    elif hat == "turban":
        R(d, x - 4, hy - 11, x + 4, hy - 7, hatc); d.line([x - 4, hy - 9, x + 4, hy - 10], fill=dk(hatc))
        d.point((x, hy - 9), fill=(60, 200, 160)); d.point((x, hy - 12), fill=lt(hatc))
    elif hat == "crown":
        R(d, x - 5, hy - 12, x + 5, hy - 7, hatc); d.line([x - 5, hy - 10, x + 5, hy - 11], fill=dk(hatc))
        d.rectangle([x - 1, hy - 11, x + 1, hy - 9], fill=(200, 40, 60)); d.line([x, hy - 12, x + 2, hy - 16], fill=(255, 255, 255))
    elif hat == "spike":
        R(d, x - 4, hy - 10, x + 4, hy - 7, (170, 170, 184)); d.polygon([(x - 2, hy - 10), (x + 2, hy - 10), (x, hy - 15)], fill=(170, 170, 184))
        d.rectangle([x - 4, hy - 7, x - 3, hy - 1], fill=(130, 130, 144)); d.point((x - 1, hy - 9), fill=(230, 230, 240))
        R(d, x - 5, hy - 8, x + 5, hy - 7, hatc, o=False)
    elif hat == "braids":
        d.rectangle([x - 3, hy - 8, x + 3, hy - 6], fill=hair); d.rectangle([x - 5, hy - 6, x - 3, hy + 1], fill=hair)
        d.point((x - 4, hy + 2), fill=(190, 40, 40))
    # arms / gear
    if gear == "collar":  # wooden cangue
        R(d, x - 9, hy - 2, x + 9, hy + 1, (150, 104, 60)); d.line([x - 9, hy - 1, x + 9, hy - 1], fill=(110, 74, 40))
        R(d, x - 9, hy + 2, x - 8, hy + 5, sk); R(d, x + 8, hy + 2, x + 9, hy + 5, sk)
        return
    if pose == "action":
        if gear == "bow":
            R(d, x + 4, hy + 2, x + 9, hy + 3, sk); d.arc([x + 6, hy - 8, x + 14, hy + 12], 270, 90, fill=(120, 70, 30), width=2)
            d.line([x + 10, hy - 8, x + 3, hy + 2, x + 10, hy + 12], fill=(230, 230, 230)); d.line([x + 3, hy + 2, x + 15, hy + 2], fill=(80, 60, 40))
        elif gear == "sword":
            R(d, x + 4, hy - 4, x + 5, hy + 2, sk); d.line([x + 5, hy - 5, x + 10, hy - 15], fill=(220, 220, 236), width=2)
        else:
            R(d, x + 4, hy - 5, x + 5, hy + 2, sk); R(d, x - 6, hy + 2, x - 5, hy + 7, sk)
    else:
        R(d, x - 6, hy + 2, x - 5, hy + 8, robe); R(d, x + 5, hy + 2, x + 6, hy + 8, robe)
        d.point((x - 5, hy + 9), fill=sk); d.point((x + 5, hy + 9), fill=sk)
        if gear == "bow":
            d.arc([x - 10, hy - 4, x - 4, hy + 14], 90, 270, fill=(120, 70, 30), width=2); d.line([x - 7, hy - 4, x - 7, hy + 14], fill=(220, 220, 220))
            R(d, x + 4, hy + 1, x + 6, hy + 8, (110, 70, 40))  # quiver
            for k in range(3): d.point((x + 4 + k, hy), fill=(230, 230, 230))
        elif gear == "scimitar":
            d.arc([x + 4, hy - 4, x + 14, hy + 12], 200, 290, fill=(220, 220, 236), width=1)
            d.ellipse([x - 10, hy + 1, x - 3, hy + 8], fill=K); d.ellipse([x - 9, hy + 2, x - 4, hy + 7], fill=(200, 150, 60)); d.point((x - 7, hy + 4), fill=(240, 220, 150))
        elif gear == "scroll":
            R(d, x + 5, hy + 5, x + 9, hy + 7, (240, 230, 200))
        elif gear == "basket":
            R(d, x + 5, hy + 6, x + 10, hy + 10, (180, 140, 70))

# ---------------- cast ----------------
MONGOL_BLUE = (52, 82, 150)
def genghis(d, x, y, pose="idle", frame=0):
    person(d, x, y, pose, frame, robe=(40, 60, 120), trim=(230, 190, 70), sash=(200, 40, 40), hat="mongol", hatc=(200, 40, 40),
           fur=(170, 130, 80), beard=(70, 60, 56), hair=(50, 40, 36), gear="sword")
def temujin_young(d, x, y, pose="idle", frame=0, collar=False):
    person(d, x, y, pose, frame, robe=(120, 90, 60), trim=(80, 60, 40), sash=(60, 110, 160), hat="braids", beard="mustache",
           gear="collar" if collar else "bow")
def temujin_collar(d, x, y, pose="idle", frame=0): temujin_young(d, x, y, pose, frame, collar=True)
def temujin_child(d, x, y, pose="idle", frame=0):
    person(d, x, y, pose, frame, robe=(150, 110, 70), trim=(100, 76, 50), sash=(60, 110, 160), hat="braids", child=True, gear="basket")
def yesugei(d, x, y, pose="idle", frame=0):
    person(d, x, y, pose, frame, robe=(70, 110, 90), trim=(200, 170, 80), sash=(150, 40, 40), hat="mongol", hatc=(60, 60, 70), beard=(40, 30, 28), gear="bow")
def hoelun(d, x, y, pose="idle", frame=0):
    person(d, x, y, pose, frame, robe=(130, 50, 60), trim=(220, 180, 90), sash=(60, 40, 40), hat="boqta", hatc=(180, 40, 50), long_robe=True)
def borte(d, x, y, pose="idle", frame=0):
    person(d, x, y, pose, frame, robe=(50, 130, 110), trim=(240, 210, 120), sash=(200, 60, 80), hat="boqta", hatc=(60, 120, 200), skin=(SKIN, SKIN_D), long_robe=True)
def jebe(d, x, y, pose="idle", frame=0):
    person(d, x, y, pose, frame, robe=(130, 100, 70), trim=(70, 50, 40), sash=(40, 40, 40), hat="spike", hatc=(130, 100, 70), beard="mustache", gear="bow")
def mongol_archer(d, x, y, pose="idle", frame=0):
    person(d, x, y, pose, frame, robe=MONGOL_BLUE, trim=(200, 160, 60), sash=(190, 40, 40), hat="mongol", gear="bow")
def merchant(d, x, y, pose="idle", frame=0):
    person(d, x, y, pose, frame, robe=(150, 120, 90), trim=(90, 140, 160), sash=(200, 160, 60), hat="mongol", hatc=(90, 140, 160), beard=(60, 50, 44), gear="scroll")
def envoy(d, x, y, pose="idle", frame=0, shaved=False):
    person(d, x, y, pose, frame, robe=(90, 60, 130), trim=(230, 200, 100), sash=(230, 200, 100), hat="mongol", hatc=(90, 60, 130), beard=(50, 40, 36), gear="scroll", shaved=shaved)
def envoy_shaved(d, x, y, pose="idle", frame=0): envoy(d, x, y, pose, frame, shaved=True)
def shah(d, x, y, pose="idle", frame=0):
    person(d, x, y, pose, frame, robe=(40, 120, 80), trim=(240, 200, 80), sash=(240, 200, 80), hat="crown", hatc=(250, 250, 240), beard=(24, 20, 20), skin=(SKIN_K, SKIN_KD), long_robe=True, boots=(120, 90, 40))
def inalchuq(d, x, y, pose="idle", frame=0):
    person(d, x, y, pose, frame, robe=(170, 50, 40), trim=(240, 190, 80), sash=(40, 40, 50), hat="turban", hatc=(240, 150, 50), beard="mustache", hair=(30, 24, 22), skin=(SKIN_K, SKIN_KD))
def kh_soldier(d, x, y, pose="idle", frame=0):
    person(d, x, y, pose, frame, robe=(150, 140, 120), trim=(90, 90, 100), sash=(40, 110, 90), hat="spike", hatc=(40, 110, 90), beard=(30, 24, 22), skin=(SKIN_K, SKIN_KD), gear="scimitar")

# ---------------- animals & props ----------------
def steppe_horse(d, x, y, frame=0, col=(150, 100, 60), mane=(50, 34, 26), gallop=False):
    lg = [(-8, -6), (-5, -3), (5, 3), (8, 6)] if not gallop else ([(-10, -6), (-4, -2), (3, 8), (6, 10)] if frame % 2 else [(-7, -9), (-6, -4), (6, 2), (8, 5)])
    for a, b in lg: d.line([x + a, y - 9, x + b, y], fill=K, width=2); d.point((x + b, y), fill=(30, 26, 26))
    R(d, x - 10, y - 16, x + 8, y - 8, col); d.rectangle([x - 10, y - 9, x + 8, y - 8], fill=dk(col))
    d.polygon([(x + 6, y - 16), (x + 10, y - 22), (x + 14, y - 20), (x + 9, y - 13)], fill=col)
    R(d, x + 10, y - 23, x + 16, y - 19, col); d.point((x + 12, y - 22), fill=K); d.point((x + 15, y - 21), fill=dk(col, .5))
    d.line([x + 6, y - 17, x + 10, y - 23], fill=mane, width=2); d.line([x - 10, y - 15, x - 14, y - 8 - (frame % 2)], fill=mane, width=2)

def horse_archer(d, x, y, frame=0, gallop=True):
    steppe_horse(d, x, y, frame, gallop=gallop)
    c = Image.new("RGBA", (30, 40), (0, 0, 0, 0)); cd = ImageDraw.Draw(c)
    person(cd, 15, 38, "action" if frame % 2 else "idle", 0, robe=MONGOL_BLUE, hat="mongol", gear="bow")
    return c  # caller composites the rider (see put_rider)

def camel(d, x, y, frame=0, load=True):
    col = (200, 160, 100)
    st = frame % 2
    for a, b in [(-8, -8 - st), (-5, -5 + st), (6, 6 + st), (9, 9 - st)]: d.line([x + a, y - 12, x + b, y], fill=K, width=2)
    R(d, x - 11, y - 20, x + 10, y - 12, col)
    d.ellipse([x - 8, y - 28, x + 2, y - 16], fill=K); d.ellipse([x - 7, y - 27, x + 1, y - 17], fill=col)
    d.polygon([(x + 8, y - 18), (x + 12, y - 28), (x + 15, y - 28), (x + 12, y - 16)], fill=col)
    R(d, x + 12, y - 31, x + 19, y - 27, col); d.point((x + 14, y - 30), fill=K)
    d.line([x - 11, y - 18, x - 14, y - 12], fill=dk(col), width=1)
    if load:
        R(d, x - 12, y - 26, x - 7, y - 18, (200, 60, 70)); R(d, x + 1, y - 26, x + 6, y - 18, (220, 220, 230))
        R(d, x - 5, y - 32, x + 0, y - 28, (120, 84, 50))  # furs on top

def ger(d, x, y, w=36, col=(236, 228, 210)):
    R(d, x - w // 2, y - 16, x + w // 2, y, col)
    for k in range(-w // 2 + 3, w // 2, 6): d.line([x + k, y - 16, x + k, y], fill=dk(col, .88))
    d.polygon([(x - w // 2 - 2, y - 16), (x, y - 30), (x + w // 2 + 2, y - 16)], fill=K)
    d.polygon([(x - w // 2, y - 17), (x, y - 29), (x + w // 2, y - 17)], fill=lt(col, 10))
    d.line([x - w // 2, y - 10, x + w // 2, y - 10], fill=(190, 50, 50)); d.line([x - w // 2, y - 21, x, y - 28], fill=(190, 50, 50))
    R(d, x - 4, y - 10, x + 4, y, (200, 80, 50)); d.point((x, y - 5), fill=(240, 200, 80))
    d.line([x, y - 30, x - 1, y - 34], fill=(120, 120, 120))

def otrar(d, x, y, w=200, night=False):
    mud, mud_d, mud_l = (206, 170, 120), (166, 132, 90), (232, 204, 156)
    if night: mud, mud_d, mud_l = dk(mud, .5), dk(mud_d, .5), dk(mud_l, .5)
    # dome + minaret behind walls
    d.ellipse([x - 20, y - 92, x + 20, y - 56], fill=K); d.ellipse([x - 19, y - 91, x + 19, y - 57], fill=(60, 150, 170) if not night else (30, 70, 90))
    d.ellipse([x - 12, y - 88, x - 2, y - 80], fill=(120, 200, 210) if not night else (50, 90, 110))
    R(d, x + 40, y - 110, x + 48, y - 50, mud_l); d.rectangle([x + 39, y - 92, x + 49, y - 89], fill=(60, 150, 170))
    R(d, x - w // 2, y - 50, x + w // 2, y, mud)
    for yy in range(y - 46, y, 7): d.line([x - w // 2, yy, x + w // 2, yy], fill=mud_d)
    for bx in range(x - w // 2, x + w // 2, 10): R(d, bx, y - 56, bx + 5, y - 51, mud)
    for tx in (x - w // 2 + 8, x - 30, x + 30, x + w // 2 - 8):   # round towers
        R(d, tx - 9, y - 64, tx + 9, y, mud_l); d.line([tx + 9, y - 64, tx + 9, y], fill=mud_d)
        for bx in range(tx - 9, tx + 9, 6): R(d, bx, y - 69, bx + 3, y - 65, mud_l)
        d.rectangle([tx - 1, y - 54, tx + 1, y - 48], fill=K)
    d.ellipse([x - 13, y - 40, x + 13, y - 14], fill=K); d.rectangle([x - 13, y - 27, x + 13, y], fill=K)
    d.ellipse([x - 12, y - 39, x + 12, y - 15], fill=(70, 44, 30)); d.rectangle([x - 12, y - 27, x + 12, y], fill=(70, 44, 30))
    d.arc([x - 14, y - 41, x + 14, y - 13], 180, 360, fill=(60, 150, 170), width=2)

def throne(d, x, y):
    R(d, x - 14, y - 34, x + 14, y, (170, 120, 40)); R(d, x - 11, y - 30, x + 11, y - 12, (150, 30, 50))
    d.ellipse([x - 4, y - 42, x + 4, y - 34], fill=(240, 200, 80)); R(d, x - 18, y - 4, x + 18, y, (120, 80, 30))

# ---------------- sheet ----------------
if __name__ == "__main__":
    FB = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"; FR = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
    W, H = 1760, 1180
    img = Image.new("RGB", (W, H)); d = ImageDraw.Draw(img)
    for yy in range(H): d.line([0, yy, W, yy], fill=(int(30 + yy * .02), int(26 + yy * .02), int(42 + yy * .03)))
    T, N, P = ImageFont.truetype(FB, 40), ImageFont.truetype(FB, 17), ImageFont.truetype(FR, 13)
    d.text((40, 22), "GENGHIS KHAN — CAST SHEET", font=T, fill=(255, 214, 90))
    def cell(fn, pose, fr, s=3, w=34, h=50):
        c = Image.new("RGBA", (w, h), (0, 0, 0, 0)); fn(ImageDraw.Draw(c), w // 2, h - 3, pose, fr)
        return c.resize((w * s, h * s), Image.NEAREST)
    people = [("GENGHIS KHAN (adult)", genghis, "action"), ("TEMÜJIN (young man)", temujin_young, "action"),
              ("TEMÜJIN — wooden collar", temujin_collar, "walk"), ("TEMÜJIN (age 9)", temujin_child, "walk"),
              ("HÖELÜN (mother)", hoelun, "idle"), ("BÖRTE (wife)", borte, "idle"),
              ("YESÜGEI (father)", yesugei, "action"), ("JEBE (general)", jebe, "action"),
              ("MONGOL HORSE ARCHER", mongol_archer, "action"), ("MONGOL MERCHANT", merchant, "walk"),
              ("MONGOL ENVOY", envoy, "walk"), ("ENVOY — beard shaved", envoy_shaved, "idle"),
              ("SHAH MUHAMMAD", shah, "action"), ("GOV. INALCHUQ", inalchuq, "action"), ("KHWARAZM SOLDIER", kh_soldier, "walk")]
    for i, (name, fn, act) in enumerate(people):
        col, row = i % 4, i // 4
        x0, y0 = 40 + col * 300, 90 + row * 255
        d.text((x0, y0), name, font=N, fill=(240, 230, 210))
        poses = ["idle", "walk", act] if act != "idle" else ["idle", "walk", "idle"]
        for k, p in enumerate(poses):
            c = cell(fn, p, k % 2); img.paste(c, (x0 + k * 90 - 10, y0 + 28), c)
        d.text((x0, y0 + 186), " · ".join(poses), font=P, fill=(150, 140, 170))
    def prop(fn, w, h, x, y, s, title):
        c = Image.new("RGBA", (w, h), (0, 0, 0, 0)); fn(ImageDraw.Draw(c))
        c = c.resize((w * s, h * s), Image.NEAREST); img.paste(c, (x, y + 26), c); d.text((x, y), title, font=N, fill=(240, 230, 210))
    def archer_on_horse(dd):
        rider = horse_archer(dd, 24, 44, 1)
        cc = Image.new("RGBA", (50, 48), (0, 0, 0, 0)); return rider
    # horse archer composite
    c = Image.new("RGBA", (50, 62), (0, 0, 0, 0)); cd = ImageDraw.Draw(c); rider = horse_archer(cd, 24, 60, 1)
    c.alpha_composite(rider, (24 - 15 - 3, 60 - 13 - 38)); c = c.resize((150, 186), Image.NEAREST)
    img.paste(c, (1270, 100), c); d.text((1270, 90), "HORSE ARCHER", font=N, fill=(240, 230, 210))
    prop(lambda dd: camel(dd, 24, 36, 0), 48, 40, 1540, 90, 3, "CARAVAN CAMEL")
    prop(lambda dd: steppe_horse(dd, 20, 30, 0), 42, 32, 1270, 345, 3, "STEPPE HORSE")
    prop(lambda dd: ger(dd, 24, 36), 48, 40, 1520, 345, 3, "GER (yurt)")
    prop(lambda dd: throne(dd, 20, 46), 40, 48, 1270, 600, 3, "SHAH'S THRONE")
    prop(lambda dd: otrar(dd, 110, 116, w=200), 220, 120, 1240, 830, 2, "OTRAR — walled city")
    img.save("cast_sheet.png")
