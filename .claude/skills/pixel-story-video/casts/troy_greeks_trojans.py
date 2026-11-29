"""Troy cast: pixel-art characters drawn in code. Each draw fn(d, x, y, pose, frame) draws feet at (x, y)."""
import math
from PIL import Image, ImageDraw, ImageFont

K = (26, 22, 30)                      # outline
SKIN, SKIN_D = (236, 190, 150), (196, 146, 110)
SKIN2, SKIN2_D = (196, 140, 96), (156, 104, 70)
BRONZE, BRONZE_D, BRONZE_L = (206, 150, 60), (150, 100, 40), (250, 210, 120)
RED, RED_D = (200, 40, 40), (140, 24, 30)

def R(d, x0, y0, x1, y1, c, o=True):
    if o: d.rectangle([x0 - 1, y0 - 1, x1 + 1, y1 + 1], fill=K)
    d.rectangle([x0, y0, x1, y1], fill=c)

def legs(d, x, y, frame, pose, col, sandal=(120, 80, 50)):
    if pose == "walk":
        a = [(-3, -1), (1, 3)] if frame % 2 == 0 else [(-1, -1), (-1, 1)]
        R(d, x - 3 + a[0][0] // 2, y - 7, x - 2 + a[0][0] // 2, y - 1, col); R(d, x + 1 + a[1][1] // 2, y - 7, x + 2 + a[1][1] // 2, y - 1, col)
        d.rectangle([x - 4 + a[0][0] // 2, y - 1, x - 1 + a[0][0] // 2, y], fill=sandal); d.rectangle([x + a[1][1] // 2, y - 1, x + 3 + a[1][1] // 2, y], fill=sandal)
    elif pose == "crouch":
        R(d, x - 4, y - 3, x - 1, y - 1, col); R(d, x + 1, y - 3, x + 4, y - 1, col)
    else:
        R(d, x - 3, y - 7, x - 2, y - 1, col); R(d, x + 1, y - 7, x + 2, y - 1, col)
        d.rectangle([x - 4, y - 1, x - 1, y], fill=sandal); d.rectangle([x + 1, y - 1, x + 4, y], fill=sandal)

def head(d, x, y, skin, skin_d, eye=(20, 20, 28), beard=None, hair=None, face=1):
    R(d, x - 3, y - 6, x + 3, y, skin)
    d.rectangle([x - 3, y - 1, x + 3, y], fill=skin_d)
    d.point((x + face, y - 4), fill=eye); d.point((x + face + 2 if face > 0 else x - 3, y - 4), fill=eye)
    if beard: d.rectangle([x - 2, y - 2, x + 3, y], fill=beard)
    if hair: d.rectangle([x - 3, y - 7, x + 3, y - 5], fill=hair); d.rectangle([x - 4, y - 6, x - 2, y - 2], fill=hair)

# ---------------- GREEK SOLDIER (hoplite) ----------------
def greek_soldier(d, x, y, pose="idle", frame=0, captain=False):
    tunic, tunic_d = ((40, 70, 150), (28, 48, 110)) if not captain else ((240, 240, 230), (190, 190, 186))
    cape = RED if captain else None
    if pose == "crouch": y += 4
    legs(d, x, y, frame, pose, SKIN_D)
    by = y - 8 + (1 if pose == "walk" and frame % 2 else 0)
    if cape: R(d, x - 6, by - 10, x - 3, by + 3, cape)
    R(d, x - 4, by - 10, x + 4, by, BRONZE)                      # cuirass
    d.rectangle([x - 4, by - 3, x + 4, by], fill=tunic)           # skirt
    d.line([x - 4, by - 1, x + 4, by - 1], fill=tunic_d)
    d.point((x - 1, by - 8), fill=BRONZE_L); d.point((x + 1, by - 6), fill=BRONZE_D)
    hy = by - 10
    head(d, x, hy, SKIN, SKIN_D, beard=(90, 56, 34) if captain else None)
    R(d, x - 4, hy - 9, x + 4, hy - 4, BRONZE)                     # corinthian helmet
    d.rectangle([x - 4, hy - 4, x - 2, hy], fill=BRONZE); d.rectangle([x + 3, hy - 4, x + 4, hy - 1], fill=BRONZE_D)
    d.point((x - 2, hy - 7), fill=BRONZE_L)
    crest = RED if not captain else (240, 200, 60)
    R(d, x - 5, hy - 13, x + 3, hy - 10, crest); d.line([x - 5, hy - 13, x + 3, hy - 13], fill=(255, 120, 110) if not captain else (255, 240, 150))
    # spear + shield
    if pose != "crouch":
        sx = x + 6
        d.line([sx, hy - 16, sx, y], fill=(120, 80, 46), width=1); d.polygon([(sx - 1, hy - 16), (sx + 1, hy - 16), (sx, hy - 20)], fill=(210, 210, 220))
        R(d, x + 4, by - 9, x + 6, by - 6, SKIN)
    sh_x = x - 4 if pose != "crouch" else x + 2
    d.ellipse([sh_x - 7, by - 12, sh_x + 5, by + 0], fill=K)
    d.ellipse([sh_x - 6, by - 11, sh_x + 4, by - 1], fill=BRONZE)
    d.ellipse([sh_x - 4, by - 9, sh_x + 2, by - 3], fill=RED if not captain else (30, 30, 40))
    d.point((sh_x - 1, by - 6), fill=BRONZE_L)

def greek_captain(d, x, y, pose="idle", frame=0): greek_soldier(d, x, y, pose, frame, captain=True)

# ---------------- TROJAN GUARD ----------------
PURP, PURP_D = (110, 50, 130), (74, 32, 92)
TEAL = (40, 140, 140)
def trojan_guard(d, x, y, pose="idle", frame=0):
    legs(d, x, y, frame, pose, (70, 50, 80))
    by = y - 8 + (1 if pose == "walk" and frame % 2 else 0)
    R(d, x - 5, by - 10, x - 2, by + 2, PURP_D)                     # cloak
    R(d, x - 4, by - 10, x + 4, by, PURP)
    d.rectangle([x - 4, by - 7, x + 4, by - 6], fill=BRONZE)          # belt
    for i in range(-3, 5, 2): d.point((x + i, by - 3), fill=PURP_D)
    hy = by - 10
    head(d, x, hy, SKIN2, SKIN2_D, beard=(40, 30, 30))
    # phrygian-style helmet with forward crest
    R(d, x - 4, hy - 9, x + 4, hy - 5, (190, 190, 200)); d.rectangle([x - 4, hy - 5, x - 3, hy - 1], fill=(160, 160, 172))
    R(d, x - 1, hy - 13, x + 5, hy - 10, TEAL); d.point((x + 5, hy - 9), fill=TEAL)
    if pose == "celebrate":
        R(d, x - 6, hy - 6, x - 5, hy - 2, SKIN2); R(d, x + 5, hy - 6, x + 6, hy - 2, SKIN2)
        d.rectangle([x + 5, hy - 9, x + 7, hy - 7], fill=(200, 160, 60)); d.point((x + 6, hy - 9), fill=(150, 30, 60))
        return
    # tall rectangular shield + spear
    R(d, x + 3, by - 13, x + 8, by + 1, (150, 40, 40)); d.rectangle([x + 4, by - 12, x + 7, by - 11], fill=BRONZE)
    d.rectangle([x + 4, by - 1, x + 7, by], fill=BRONZE); d.line([x + 5, by - 9, x + 6, by - 4], fill=BRONZE_L)
    d.line([x - 7, hy - 16, x - 7, y], fill=(120, 80, 46)); d.polygon([(x - 8, hy - 16), (x - 6, hy - 16), (x - 7, hy - 20)], fill=(210, 210, 220))

# ---------------- TROJAN CITIZENS ----------------
def citizen(d, x, y, pose="idle", frame=0, woman=False):
    robe, robe_d = ((230, 200, 120), (190, 156, 80)) if woman else ((90, 140, 90), (60, 104, 64))
    skin, skin_d = (SKIN, SKIN_D) if woman else (SKIN2, SKIN2_D)
    hop = -2 if pose == "celebrate" and frame % 2 else 0
    y += hop
    if woman:
        R(d, x - 4, y - 16, x + 4, y - 1, robe); d.line([x - 1, y - 12, x - 1, y - 1], fill=robe_d)
        d.rectangle([x - 4, y - 11, x + 4, y - 10], fill=(200, 60, 80))
    else:
        legs(d, x, y, frame, "walk" if pose == "walk" else "idle", skin_d)
        R(d, x - 4, y - 16, x + 4, y - 6, robe); d.line([x - 4, y - 14, x + 4, y - 8], fill=robe_d)
    hy = y - 16
    if woman:
        head(d, x, hy, skin, skin_d)
        R(d, x - 4, hy - 8, x + 3, hy - 5, (60, 34, 24)); d.rectangle([x - 5, hy - 6, x - 3, hy + 3], fill=(60, 34, 24))
        d.rectangle([x - 4, hy - 8, x + 3, hy - 8], fill=(240, 200, 80))  # headband
    else:
        head(d, x, hy, skin, skin_d, beard=(50, 36, 30), hair=(50, 36, 30))
        d.rectangle([x - 3, hy - 8, x + 3, hy - 7], fill=(60, 140, 60)); d.point((x + 4, hy - 8), fill=(60, 140, 60))  # laurel
    if pose == "celebrate":
        up = frame % 2
        R(d, x - 6, hy - 5 - up, x - 5, hy, skin); R(d, x + 5, hy - 5 - (1 - up), x + 6, hy, skin)
        d.rectangle([x + 5, hy - 9 - (1 - up), x + 7, hy - 6 - (1 - up)], fill=(200, 160, 60)); d.point((x + 6, hy - 9 - (1 - up)), fill=(150, 30, 60))
    elif pose == "sleep":
        pass
    else:
        R(d, x - 5, hy + 2, x - 4, hy + 8, skin); R(d, x + 4, hy + 2, x + 5, hy + 8, skin)

def citizen_woman(d, x, y, pose="idle", frame=0): citizen(d, x, y, pose, frame, woman=True)

# ---------------- PROPS ----------------
WOOD, WOOD_D, WOOD_L, WOOD_DD = (176, 120, 66), (130, 84, 46), (214, 164, 100), (92, 58, 34)
def horse(d, x, y, open_=0.0):
    """Giant wooden horse, ~70px tall, on a wheeled platform. open_ 0..1 opens the belly hatch."""
    # platform + wheels
    R(d, x - 34, y - 10, x + 30, y - 6, WOOD_D)
    for wx in (-26, -8, 10, 24):
        d.ellipse([x + wx - 5, y - 10, x + wx + 5, y], fill=K); d.ellipse([x + wx - 4, y - 9, x + wx + 4, y - 1], fill=WOOD_DD)
        d.point((x + wx, y - 5), fill=WOOD_L)
    # legs
    for lx in (-24, -14, 10, 20):
        R(d, x + lx - 2, y - 32, x + lx + 2, y - 11, WOOD)
        d.line([x + lx + 2, y - 32, x + lx + 2, y - 11], fill=WOOD_D)
    # body (planked)
    R(d, x - 30, y - 50, x + 26, y - 30, WOOD)
    for py in range(y - 48, y - 30, 4): d.line([x - 30, py, x + 26, py], fill=WOOD_D)
    for px_ in range(x - 26, x + 26, 9): d.point((px_, y - 46), fill=WOOD_L); d.point((px_ + 4, y - 38), fill=WOOD_DD)
    d.line([x - 30, y - 50, x + 26, y - 50], fill=WOOD_L)
    # neck + head
    d.polygon([(x + 14, y - 50), (x + 26, y - 50), (x + 36, y - 74), (x + 26, y - 78)], fill=K)
    d.polygon([(x + 16, y - 50), (x + 25, y - 50), (x + 34, y - 73), (x + 27, y - 76)], fill=WOOD)
    R(d, x + 26, y - 84, x + 46, y - 72, WOOD); d.rectangle([x + 40, y - 76, x + 46, y - 72], fill=WOOD_D)
    d.rectangle([x + 33, y - 81, x + 35, y - 79], fill=K)            # eye
    d.polygon([(x + 27, y - 84), (x + 30, y - 91), (x + 32, y - 84)], fill=WOOD_D)   # ear
    for i in range(6): d.rectangle([x + 20 - i * 1, y - 78 + i * 5, x + 24 - i, y - 75 + i * 5], fill=(110, 60, 40))  # mane
    # tail
    d.line([x - 30, y - 46, x - 38, y - 34], fill=(110, 60, 40), width=3)
    # belly hatch
    hx0, hx1 = x - 10, x + 6
    if open_ <= 0: d.rectangle([hx0, y - 33, hx1, y - 31], outline=WOOD_DD)
    else:
        d.rectangle([hx0, y - 32, hx1, y - 30], fill=(10, 8, 12))
        drop = int(14 * open_)
        d.line([hx0, y - 31, hx0 + 2, y - 31 + drop], fill=WOOD_D, width=3)
        for k in range(drop // 3): d.line([hx1 - 2, y - 30 + k * 3, hx1 + 2, y - 30 + k * 3], fill=(200, 180, 140))  # rope ladder

def ship(d, x, y, frame=0):
    """Greek trireme ~ 90px long, waterline at y."""
    bob = int(math.sin(frame * .3) * 1)
    y += bob
    d.polygon([(x - 46, y - 10), (x + 40, y - 10), (x + 48, y - 18), (x + 44, y - 2), (x - 40, y), (x - 52, y - 16)], fill=K)
    d.polygon([(x - 44, y - 9), (x + 40, y - 9), (x + 46, y - 16), (x + 42, y - 3), (x - 39, y - 1), (x - 49, y - 15)], fill=(70, 46, 34))
    d.line([x - 44, y - 7, x + 42, y - 7], fill=(200, 160, 60))
    d.rectangle([x - 40, y - 5, x + 38, y - 4], fill=(30, 50, 80))
    d.ellipse([x + 34, y - 9, x + 38, y - 5], fill=(240, 240, 240)); d.point((x + 36, y - 7), fill=(20, 40, 120))  # painted eye
    for ox in range(-36, 36, 6): d.line([x + ox, y - 3, x + ox - 4, y + 5], fill=(150, 110, 70))  # oars
    d.line([x - 2, y - 10, x - 2, y - 52], fill=(100, 70, 44), width=2)
    d.line([x - 22, y - 48, x + 18, y - 48], fill=(100, 70, 44), width=1)
    R(d, x - 20, y - 47, x + 16, y - 20, (236, 228, 206))
    for sx in range(-20, 16, 6): d.rectangle([x + sx, y - 47, x + sx + 2, y - 20], fill=(180, 50, 46))

def wall_gate(d, x, y, w=160, open_=0.0):
    """Troy city wall section with a gate, ground at y."""
    stone, stone_d, stone_l = (212, 190, 150), (168, 146, 110), (236, 220, 186)
    R(d, x - w // 2, y - 70, x + w // 2, y, stone)
    for row, yy in enumerate(range(y - 68, y, 6)):
        off = 0 if row % 2 else 8
        d.line([x - w // 2, yy, x + w // 2, yy], fill=stone_d)
        for xx in range(x - w // 2 + off, x + w // 2, 16): d.line([xx, yy, xx, yy + 5], fill=stone_d); d.point((xx + 2, yy + 1), fill=stone_l)
    for bx in range(x - w // 2, x + w // 2, 12): R(d, bx, y - 78, bx + 6, y - 71, stone)   # crenellations
    for tx in (x - 34, x + 34):  # towers
        R(d, tx - 14, y - 96, tx + 14, y, stone); d.line([tx + 14, y - 96, tx + 14, y], fill=stone_d)
        for bx in range(tx - 14, tx + 14, 8): R(d, bx, y - 102, bx + 4, y - 97, stone)
        R(d, tx - 2, y - 80, tx + 2, y - 72, (40, 30, 40))
        d.line([tx, y - 102, tx, y - 116], fill=(100, 70, 44)); d.polygon([(tx, y - 116), (tx + 10, y - 113), (tx, y - 110)], fill=PURP)
    # gate arch
    gw = 18; d.rectangle([x - gw - 1, y - 44, x + gw + 1, y], fill=K); d.ellipse([x - gw - 1, y - 56, x + gw + 1, y - 32], fill=K)
    d.ellipse([x - gw, y - 55, x + gw, y - 33], fill=(40, 26, 20)); d.rectangle([x - gw, y - 44, x + gw, y], fill=(40, 26, 20))
    door = int(gw * (1 - open_))
    for side in (-1, 1):
        x0 = x if side > 0 else x - door; x1 = x + door if side > 0 else x
        if door > 0:
            d.rectangle([min(x0, x1), y - 44, max(x0, x1), y], fill=WOOD_D)
            for px_ in range(min(x0, x1), max(x0, x1), 4): d.line([px_, y - 44, px_, y], fill=WOOD_DD)
            d.line([min(x0, x1), y - 30, max(x0, x1), y - 30], fill=(80, 80, 90), width=2)

# ---------------- character sheet ----------------
if __name__ == "__main__":
    S = 6; W, H = 360, 250
    img = Image.new("RGB", (W, H), (34, 30, 44)); d = ImageDraw.Draw(img)
    for yy in range(H): d.line([0, yy, W, yy], fill=(int(34 + yy * .08), int(30 + yy * .06), int(46 + yy * .1)))
    f = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 7)
    ft = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 11)
    d.text((8, 5), "THE TROJAN HORSE — CAST", font=ft, fill=(255, 214, 90))
    rows = [("GREEK SOLDIER", greek_soldier, ["idle", "walk", "walk", "crouch"]),
            ("GREEK CAPTAIN", greek_captain, ["idle", "walk", "walk", "crouch"]),
            ("TROJAN GUARD", trojan_guard, ["idle", "walk", "walk", "celebrate"]),
            ("TROJAN MAN", citizen, ["idle", "walk", "celebrate", "celebrate"]),
            ("TROJAN WOMAN", citizen_woman, ["idle", "idle", "celebrate", "celebrate"])]
    for r, (name, fn, poses) in enumerate(rows):
        y0 = 52 + r * 42
        d.text((8, y0 - 16), name, font=f, fill=(230, 220, 200))
        for i, p in enumerate(poses):
            x = 20 + i * 24
            d.ellipse([x - 7, y0 - 1, x + 7, y0 + 2], fill=(20, 18, 26))
            fn(d, x, y0, p, i % 2)
        d.text((8, y0 + 4), "idle · walk · walk · " + poses[3], font=ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 6), fill=(150, 140, 160))
    d.text((130, 22), "THE WOODEN HORSE", font=f, fill=(230, 220, 200))
    horse(d, 165, 120); horse(d, 270, 120, open_=1.0)
    d.text((232, 124), "hatch open", font=ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 6), fill=(150, 140, 160))
    d.text((130, 134), "GREEK SHIP", font=f, fill=(230, 220, 200))
    d.rectangle([118, 186, 230, 196], fill=(50, 90, 150)); ship(d, 175, 190)
    d.text((240, 134), "WALLS OF TROY", font=f, fill=(230, 220, 200))
    d.rectangle([236, 232, 356, 236], fill=(120, 150, 70)); wall_gate(d, 296, 232, w=116)
    img.resize((W * S // 2 * 2 // 2 * 2 // 2, H * S // 2 * 2 // 2 * 2 // 2), Image.NEAREST)
    img.resize((W * 5, H * 5), Image.NEAREST).save("cast_sheet.png")
