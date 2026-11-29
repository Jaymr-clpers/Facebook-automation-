"""Gregorio del Pilar episode cast. Pixel-art people + props drawn in code. Feet at (x, y)."""
import math
from PIL import Image, ImageDraw, ImageFont

K = (26, 22, 30)
SKIN_F, SKIN_FD = (200, 146, 100), (160, 108, 70)     # Filipino
SKIN_S, SKIN_SD = (232, 186, 146), (192, 142, 104)    # Spanish / American
HAIR = (28, 22, 22)
def R(d, x0, y0, x1, y1, c, o=True):
    if o: d.rectangle([x0 - 1, y0 - 1, x1 + 1, y1 + 1], fill=K)
    d.rectangle([x0, y0, x1, y1], fill=c)
def dk(c, k=.72): return tuple(int(v * k) for v in c)
def lt(c, k=40): return tuple(min(255, v + k) for v in c)

RAYA, RAYA_S = (226, 230, 238), (120, 146, 196)        # rayadillo stripes

def fig(d, x, y, pose="idle", frame=0, shirt=(220, 220, 220), stripe=None, pants=(60, 60, 70), hat=None, hatc=(200, 180, 120),
        skin=(SKIN_F, SKIN_FD), hair=HAIR, mustache=False, beard=None, gear=None, sash=None, boots=(50, 36, 30),
        skirt=None, glasses=False, coat=False, belt=None, child=False):
    sk, skd = skin
    # ---- legs ----
    if skirt:
        R(d, x - 5, y - 9, x + 5, y - 1, skirt); d.rectangle([x + 3, y - 9, x + 5, y - 1], fill=dk(skirt))
        d.line([x - 5, y - 3, x + 5, y - 3], fill=lt(skirt, 30)); d.rectangle([x - 3, y, x + 3, y], fill=boots)
        by = y - 9
    else:
        if pose == "walk":
            o = 1 if frame % 2 else -1
            R(d, x - 3 + o, y - 7, x - 2 + o, y - 1, pants); R(d, x + 1 - o, y - 7, x + 2 - o, y - 1, pants)
            d.rectangle([x - 4 + o, y - 1, x - 1 + o, y], fill=boots); d.rectangle([x + 1 - o, y - 1, x + 4 - o, y], fill=boots)
        elif pose == "kneel":
            R(d, x - 4, y - 3, x + 1, y - 1, pants); R(d, x + 2, y - 6, x + 3, y - 1, pants); d.rectangle([x - 5, y - 1, x - 3, y], fill=boots)
            y += 3
        else:
            R(d, x - 3, y - 7, x - 2, y - 1, pants); R(d, x + 1, y - 7, x + 2, y - 1, pants)
            d.rectangle([x - 4, y - 1, x - 1, y], fill=boots); d.rectangle([x + 1, y - 1, x + 4, y], fill=boots)
        by = y - 7 + (1 if pose == "walk" and frame % 2 else 0) - (3 if pose == "kneel" else 0)
    top = by - 11
    # ---- torso ----
    R(d, x - 4, top, x + 4, by, shirt)
    if stripe:
        for sx in range(x - 3, x + 5, 2): d.line([sx, top, sx, by], fill=stripe)
    d.rectangle([x + 3, top, x + 4, by], fill=dk(shirt, .8))
    if coat:  # open lapels
        d.line([x - 1, top, x, top + 5], fill=(240, 240, 240)); d.line([x + 1, top, x, top + 5], fill=(240, 240, 240))
        d.point((x, top + 1), fill=(150, 30, 40))
    if belt: d.rectangle([x - 4, by - 3, x + 4, by - 3], fill=belt)
    if sash: d.line([x - 4, top + 1, x + 4, by - 2], fill=sash, width=2)
    # ---- head ----
    hy = top
    R(d, x - 3, hy - 7, x + 3, hy - 1, sk); d.rectangle([x - 3, hy - 2, x + 3, hy - 1], fill=skd)
    d.point((x + 1, hy - 5), fill=K); d.point((x + 3, hy - 5), fill=K)
    if glasses: d.line([x, hy - 5, x + 3, hy - 5], fill=(60, 60, 70)); d.point((x + 2, hy - 6), fill=(200, 220, 240))
    if mustache: d.line([x + 1, hy - 3, x + 3, hy - 3], fill=hair)
    if beard: d.rectangle([x - 1, hy - 3, x + 3, hy - 1], fill=beard)
    d.rectangle([x - 3, hy - 8, x + 3, hy - 7], fill=hair); d.rectangle([x - 4, hy - 7, x - 2, hy - 4], fill=hair)
    # ---- hats ----
    if hat == "kepi":     # officer cap with visor
        R(d, x - 3, hy - 11, x + 3, hy - 7, hatc); d.line([x + 3, hy - 7, x + 6, hy - 7], fill=K)
        d.line([x - 3, hy - 8, x + 3, hy - 8], fill=(230, 190, 70)); d.point((x + 1, hy - 10), fill=(250, 220, 90))
    elif hat == "salakot":  # wide woven conical hat
        d.polygon([(x - 9, hy - 6), (x, hy - 13), (x + 9, hy - 6)], fill=K)
        d.polygon([(x - 8, hy - 7), (x, hy - 12), (x + 8, hy - 7)], fill=hatc)
        d.line([x - 6, hy - 8, x + 6, hy - 8], fill=dk(hatc)); d.point((x, hy - 13), fill=dk(hatc, .5))
    elif hat == "campaign":  # US campaign hat, pinched crown, wide brim
        R(d, x - 7, hy - 8, x + 7, hy - 7, hatc); R(d, x - 3, hy - 12, x + 3, hy - 8, hatc)
        d.line([x, hy - 12, x, hy - 10], fill=dk(hatc)); d.line([x - 3, hy - 9, x + 3, hy - 9], fill=dk(hatc, .55))
    elif hat == "bandana":
        R(d, x - 4, hy - 9, x + 3, hy - 7, hatc); d.line([x - 4, hy - 7, x - 7, hy - 4 - frame % 2], fill=hatc, width=2)
    elif hat == "straw":
        R(d, x - 6, hy - 8, x + 6, hy - 7, hatc); R(d, x - 3, hy - 11, x + 3, hy - 8, hatc); d.line([x - 3, hy - 9, x + 3, hy - 9], fill=(130, 60, 40))
    elif hat == "spanish":  # white-covered kepi with neck cloth
        R(d, x - 3, hy - 11, x + 3, hy - 7, (236, 236, 230)); d.rectangle([x - 4, hy - 7, x - 3, hy - 2], fill=(236, 236, 230))
        d.line([x + 3, hy - 7, x + 6, hy - 7], fill=K); d.line([x - 3, hy - 8, x + 3, hy - 8], fill=(200, 40, 40))
    elif hat == "bun":
        R(d, x - 5, hy - 9, x - 3, hy - 6, hair, o=False); d.point((x - 2, hy - 9), fill=(240, 90, 120))
    # ---- arms / gear ----
    arm = shirt
    if pose == "action":
        if gear == "rifle":   # aiming forward
            R(d, x + 3, hy + 2, x + 7, hy + 3, arm); d.line([x + 2, hy + 1, x + 15, hy + 1], fill=(110, 70, 40), width=2)
            d.line([x + 9, hy, x + 16, hy], fill=(90, 90, 100))
        elif gear in ("sword", "bolo"):
            R(d, x + 4, hy - 5, x + 5, hy + 2, arm); d.point((x + 5, hy - 6), fill=sk)
            if gear == "sword": d.line([x + 5, hy - 7, x + 9, hy - 18], fill=(225, 225, 240), width=1); d.line([x + 3, hy - 7, x + 7, hy - 7], fill=(230, 190, 70))
            else: d.line([x + 5, hy - 7, x + 8, hy - 14], fill=(210, 210, 220), width=2)
            R(d, x - 6, hy + 2, x - 5, hy + 8, arm)
        elif gear in ("pamphlet", "newspaper", "quill", "rose"):
            R(d, x + 4, hy + 2, x + 8, hy + 3, arm); d.point((x + 9, hy + 2), fill=sk)
            if gear == "pamphlet": R(d, x + 9, hy - 1, x + 13, hy + 4, (240, 232, 200)); d.line([x + 10, hy + 1, x + 12, hy + 1], fill=(160, 40, 40))
            elif gear == "newspaper": R(d, x + 8, hy - 3, x + 14, hy + 5, (236, 232, 220)); [d.line([x + 9, hy - 1 + k * 2, x + 13, hy - 1 + k * 2], fill=(120, 120, 120)) for k in range(3)]
            elif gear == "quill": d.line([x + 9, hy + 2, x + 13, hy - 5], fill=(250, 250, 250), width=2); d.point((x + 9, hy + 3), fill=K)
            else: d.line([x + 9, hy + 3, x + 9, hy - 2], fill=(60, 140, 60)); R(d, x + 8, hy - 5, x + 10, hy - 3, (220, 40, 60))
            R(d, x - 6, hy + 2, x - 5, hy + 8, arm)
        elif gear == "flag":
            R(d, x + 4, hy - 5, x + 5, hy + 2, arm); d.line([x + 6, hy - 20, x + 6, y], fill=(120, 90, 60))
            ph_flag(d, x + 7, hy - 20, frame)
        else:  # wave / point
            R(d, x + 4, hy - 6, x + 5, hy + 2, arm); d.point((x + 5, hy - 7), fill=sk); R(d, x - 6, hy + 2, x - 5, hy + 8, arm)
    else:
        R(d, x - 6, hy + 2, x - 5, hy + 8, arm); R(d, x + 5, hy + 2, x + 6, hy + 8, arm)
        d.point((x - 5, hy + 9), fill=sk); d.point((x + 5, hy + 9), fill=sk)
        if gear == "rifle":
            d.line([x + 7, hy - 6, x + 7, y - 2], fill=(110, 70, 40), width=2); d.line([x + 7, hy - 9, x + 7, hy - 6], fill=(90, 90, 100))
        elif gear == "sword": d.line([x - 6, hy + 9, x - 9, y], fill=(200, 200, 214)); d.point((x - 6, hy + 8), fill=(230, 190, 70))
        elif gear == "bolo": d.line([x - 6, hy + 9, x - 8, y - 1], fill=(200, 200, 210), width=2)
        elif gear == "pamphlet": R(d, x + 6, hy + 4, x + 10, hy + 9, (240, 232, 200))
        elif gear == "newspaper": R(d, x + 6, hy + 3, x + 11, hy + 9, (236, 232, 220))
        elif gear == "books": R(d, x + 6, hy + 5, x + 11, hy + 7, (160, 50, 50)); R(d, x + 6, hy + 8, x + 11, hy + 9, (50, 90, 150))
        elif gear == "fan": d.pieslice([x + 3, hy + 1, x + 13, hy + 11], 270, 360, fill=(240, 200, 220)); d.point((x + 5, hy + 6), fill=K)
        elif gear == "rose": d.line([x + 6, hy + 9, x + 6, hy + 4], fill=(60, 140, 60)); R(d, x + 5, hy + 2, x + 7, hy + 4, (220, 40, 60))
        elif gear == "quill": R(d, x + 6, hy + 5, x + 11, hy + 9, (240, 232, 200)); d.line([x + 8, hy + 6, x + 11, hy + 1], fill=(250, 250, 250))
        elif gear == "flag": d.line([x + 7, hy - 20, x + 7, y], fill=(120, 90, 60)); ph_flag(d, x + 8, hy - 20, frame)

def ph_flag(d, x, y, frame=0):
    """Revolutionary flag: white triangle with sun, blue/red bands (simplified)."""
    w = 1 if frame % 2 else 0
    R(d, x, y, x + 13, y + 8, (40, 60, 160)); d.rectangle([x, y + 4, x + 13, y + 8], fill=(200, 30, 40))
    d.polygon([(x, y), (x + 6, y + 4), (x, y + 8)], fill=(250, 250, 250)); d.point((x + 2, y + 4), fill=(250, 200, 40))
    d.point((x + 13, y + 4 + w), fill=K)

# ---------------- cast ----------------
def goyo(d, x, y, pose="idle", frame=0):                     # General Gregorio del Pilar
    fig(d, x, y, pose, frame, shirt=RAYA, stripe=RAYA_S, pants=(70, 90, 140), hat="kepi", hatc=(40, 50, 90),
        sash=(200, 30, 40), gear="sword", boots=(40, 28, 24), belt=(110, 70, 40))
def goyo_student(d, x, y, pose="idle", frame=0):             # Ateneo student, banned pamphlets
    fig(d, x, y, pose, frame, shirt=(240, 236, 220), pants=(40, 40, 50), gear="pamphlet")
def goyo_katipunero(d, x, y, pose="idle", frame=0):          # 1896 rebel
    fig(d, x, y, pose, frame, shirt=(236, 232, 220), pants=(170, 40, 40), hat="bandana", hatc=(200, 30, 40), gear="bolo", boots=(200, 146, 100))
def goyo_poet(d, x, y, pose="idle", frame=0):                # charming poet
    fig(d, x, y, pose, frame, shirt=RAYA, stripe=RAYA_S, pants=(70, 90, 140), hat="kepi", hatc=(40, 50, 90), sash=(200, 30, 40), gear="rose", belt=(110, 70, 40))
def goyo_flag(d, x, y, pose="idle", frame=0):
    fig(d, x, y, pose, frame, shirt=RAYA, stripe=RAYA_S, pants=(70, 90, 140), hat="kepi", hatc=(40, 50, 90), sash=(200, 30, 40), gear="flag", belt=(110, 70, 40))
def marcelo(d, x, y, pose="idle", frame=0):                  # Marcelo H. del Pilar, reformist writer
    fig(d, x, y, pose, frame, shirt=(50, 44, 50), pants=(40, 36, 40), coat=True, glasses=True, mustache=True, gear="newspaper")
def aguinaldo(d, x, y, pose="idle", frame=0):                # President Emilio Aguinaldo
    fig(d, x, y, pose, frame, shirt=(60, 56, 70), pants=(50, 46, 56), coat=True, sash=(230, 190, 60), boots=(30, 24, 24))
def filipino_soldier(d, x, y, pose="idle", frame=0):         # revolutionary soldier
    fig(d, x, y, pose, frame, shirt=RAYA, stripe=RAYA_S, pants=(70, 90, 140), hat="salakot", hatc=(210, 180, 110), gear="rifle", boots=(120, 84, 54))
def katipunero(d, x, y, pose="idle", frame=0):
    fig(d, x, y, pose, frame, shirt=(236, 232, 220), pants=(170, 40, 40), hat="bandana", hatc=(200, 30, 40), gear="bolo", boots=(200, 146, 100))
def spanish_soldier(d, x, y, pose="idle", frame=0):
    fig(d, x, y, pose, frame, shirt=(40, 50, 110), pants=(190, 40, 40), hat="spanish", skin=(SKIN_S, SKIN_SD), mustache=True, gear="rifle", belt=(240, 240, 240))
def us_soldier(d, x, y, pose="idle", frame=0):
    fig(d, x, y, pose, frame, shirt=(52, 70, 120), pants=(170, 150, 100), hat="campaign", hatc=(150, 110, 60), skin=(SKIN_S, SKIN_SD), gear="rifle", belt=(150, 120, 60))
def us_officer(d, x, y, pose="idle", frame=0):
    fig(d, x, y, pose, frame, shirt=(44, 56, 100), pants=(170, 150, 100), hat="campaign", hatc=(120, 84, 44), skin=(SKIN_S, SKIN_SD), mustache=True, hair=(120, 80, 40), gear="sword", belt=(230, 190, 70))
def guide(d, x, y, pose="idle", frame=0):                    # local Ilocano guide
    fig(d, x, y, pose, frame, shirt=(190, 170, 130), pants=(110, 90, 70), hat="straw", hatc=(220, 196, 130), boots=(200, 146, 100))
def dalaga(d, x, y, pose="idle", frame=0):                   # young woman (hearts across Luzon)
    fig(d, x, y, pose, frame, shirt=(250, 236, 236), skirt=(220, 80, 120), hat="bun", gear="fan")

# ---------------- props ----------------
def stone_wall(d, w=40, h=14):
    for row in range(0, h, 5):
        off = 4 if (row // 5) % 2 else 0
        for bx in range(-off, w, 8):
            x0, x1 = max(0, bx), min(w - 1, bx + 7)
            c = (150, 146, 136) if (bx // 8 + row) % 3 else (128, 124, 116)
            d.rectangle([x0, row, x1, row + 4], fill=K); d.rectangle([x0 + 1, row + 1, x1 - 1, row + 3], fill=c)
            d.point((x0 + 2, row + 1), fill=(186, 182, 170))

def grave(d, x, y, sign=True):
    d.ellipse([x - 16, y - 8, x + 16, y + 4], fill=K); d.ellipse([x - 15, y - 7, x + 15, y + 3], fill=(120, 90, 60))
    R(d, x - 1, y - 30, x + 1, y - 4, (150, 110, 70)); R(d, x - 7, y - 25, x + 7, y - 23, (150, 110, 70))
    if sign:
        R(d, x - 12, y - 20, x + 12, y - 12, (236, 222, 180)); d.line([x - 9, y - 17, x + 9, y - 17], fill=(90, 70, 50)); d.line([x - 7, y - 15, x + 7, y - 15], fill=(90, 70, 50))

def diary(d, x, y):
    R(d, x - 5, y - 7, x + 5, y, (110, 60, 40)); d.line([x - 4, y - 6, x - 4, y - 1], fill=(200, 170, 90)); d.rectangle([x - 1, y - 5, x + 3, y - 4], fill=(220, 200, 150))

def boots_prop(d, x, y):
    for bx in (x - 5, x + 2):
        R(d, bx, y - 8, bx + 3, y, (50, 34, 28)); R(d, bx, y - 2, bx + 5, y, (50, 34, 28)); d.point((bx + 1, y - 7), fill=(100, 70, 56))

def nipa_hut(d, x, y, burning=0):
    for px in (x - 14, x - 4, x + 6, x + 14): d.line([px, y, px, y - 8], fill=(100, 70, 40), width=2)
    R(d, x - 16, y - 20, x + 16, y - 8, (190, 150, 90))
    for k in range(x - 15, x + 16, 3): d.line([k, y - 20, k, y - 9], fill=(170, 130, 74))
    R(d, x - 4, y - 17, x + 2, y - 9, (70, 46, 30))
    d.polygon([(x - 21, y - 19), (x, y - 36), (x + 21, y - 19)], fill=K); d.polygon([(x - 19, y - 20), (x, y - 34), (x + 19, y - 20)], fill=(200, 170, 90))
    for k in range(3): d.line([x - 15 + k * 4, y - 22 - k * 3, x + 15 - k * 4, y - 22 - k * 3], fill=(170, 140, 70))
    d.line([x - 6, y - 8, x - 10, y], fill=(120, 84, 50))

def ateneo(d, x, y):
    R(d, x - 50, y - 40, x + 50, y, (236, 228, 206)); d.rectangle([x + 40, y - 40, x + 50, y], fill=(210, 200, 176))
    d.polygon([(x - 54, y - 40), (x, y - 56), (x + 54, y - 40)], fill=K); d.polygon([(x - 51, y - 41), (x, y - 54), (x + 51, y - 41)], fill=(170, 70, 50))
    for wx in range(x - 42, x + 44, 14):
        R(d, wx, y - 34, wx + 6, y - 24, (60, 80, 110)); R(d, wx, y - 18, wx + 6, y - 8, (60, 80, 110))
    R(d, x - 7, y - 20, x + 7, y, (110, 70, 40)); d.ellipse([x - 7, y - 26, x + 7, y - 14], fill=(110, 70, 40))
    R(d, x - 3, y - 66, x + 3, y - 54, (236, 228, 206)); d.line([x, y - 66, x, y - 72], fill=(200, 170, 60)); d.line([x - 2, y - 70, x + 2, y - 70], fill=(200, 170, 60))

def fort(d, x, y, w=120, flag="spain"):
    st, st_d = (196, 182, 150), (160, 146, 116)
    R(d, x - w // 2, y - 36, x + w // 2, y, st)
    for yy in range(y - 32, y, 6): d.line([x - w // 2, yy, x + w // 2, yy], fill=st_d)
    for bx in range(x - w // 2, x + w // 2, 9): R(d, bx, y - 41, bx + 4, y - 37, st)
    R(d, x - 9, y - 22, x + 9, y, (70, 46, 30)); d.line([x, y - 22, x, y], fill=K)
    d.line([x + w // 2 - 10, y - 41, x + w // 2 - 10, y - 66], fill=(110, 80, 50))
    fx, fy = x + w // 2 - 9, y - 66
    if flag == "spain":
        R(d, fx, fy, fx + 16, fy + 9, (200, 30, 40)); d.rectangle([fx, fy + 3, fx + 16, fy + 6], fill=(250, 200, 40))
    elif flag == "ph": ph_flag(d, fx, fy)
    elif flag == "us":
        R(d, fx, fy, fx + 16, fy + 9, (250, 250, 250))
        for k in range(0, 10, 2): d.line([fx, fy + k, fx + 16, fy + k], fill=(200, 30, 40))
        d.rectangle([fx, fy, fx + 6, fy + 4], fill=(40, 50, 130))

def steamship(d, x, y):
    d.polygon([(x - 40, y - 12), (x + 44, y - 12), (x + 36, y), (x - 34, y)], fill=K)
    d.polygon([(x - 38, y - 11), (x + 42, y - 11), (x + 35, y - 1), (x - 33, y - 1)], fill=(40, 40, 50))
    d.line([x - 36, y - 9, x + 40, y - 9], fill=(200, 40, 40))
    R(d, x - 24, y - 20, x + 20, y - 12, (236, 232, 220)); [d.point((wx, y - 16), fill=(60, 80, 110)) for wx in range(x - 20, x + 18, 4)]
    R(d, x - 4, y - 32, x + 2, y - 20, (200, 60, 40)); d.rectangle([x - 4, y - 32, x + 2, y - 29], fill=K)

def pamphlet(d, x, y):
    R(d, x - 6, y - 16, x + 6, y, (240, 232, 200)); d.text  # banned writing
    for k in range(4): d.line([x - 4, y - 13 + k * 3, x + 4, y - 13 + k * 3], fill=(120, 110, 100))
    d.line([x - 7, y - 17, x + 7, y + 1], fill=(200, 30, 40), width=2)

def diploma(d, x, y):
    R(d, x - 12, y - 4, x + 12, y, (240, 232, 200)); d.ellipse([x - 14, y - 5, x - 9, y + 1], fill=(220, 210, 180)); d.ellipse([x + 9, y - 5, x + 14, y + 1], fill=(220, 210, 180))
    d.line([x - 2, y - 4, x - 4, y + 4], fill=(200, 30, 40), width=2); d.line([x + 2, y - 4, x + 4, y + 4], fill=(200, 30, 40), width=2)

def heart(d, x, y, c=(230, 50, 80)):
    d.ellipse([x - 4, y - 3, x, y + 1], fill=c); d.ellipse([x, y - 3, x + 4, y + 1], fill=c); d.polygon([(x - 4, y - 1), (x + 4, y - 1), (x, y + 4)], fill=c)
    d.point((x - 2, y - 2), fill=(255, 170, 190))

def broken_heart(d, x, y): heart(d, x, y); d.line([x, y - 2, x - 1, y, x + 1, y + 1, x, y + 3], fill=K)

def supply_crate(d, x, y):
    R(d, x - 7, y - 10, x + 7, y, (170, 130, 70)); d.line([x - 7, y - 10, x + 7, y], fill=(120, 90, 50)); d.line([x + 7, y - 10, x - 7, y], fill=(120, 90, 50))
    d.rectangle([x - 3, y - 6, x + 3, y - 4], fill=(60, 50, 40))

# ---------------- sheet ----------------
if __name__ == "__main__":
    FB = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"; FR = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
    W, H = 1760, 1180
    img = Image.new("RGB", (W, H)); d = ImageDraw.Draw(img)
    for yy in range(H): d.line([0, yy, W, yy], fill=(int(30 + yy * .02), int(26 + yy * .02), int(42 + yy * .03)))
    T, N, P = ImageFont.truetype(FB, 40), ImageFont.truetype(FB, 17), ImageFont.truetype(FR, 13)
    d.text((40, 22), "GREGORIO DEL PILAR — CAST SHEET", font=T, fill=(255, 214, 90))
    def cell(fn, pose, fr, s=3, w=34, h=50):
        c = Image.new("RGBA", (w, h), (0, 0, 0, 0)); fn(ImageDraw.Draw(c), w // 2 - 3, h - 3, pose, fr)
        return c.resize((w * s, h * s), Image.NEAREST)
    people = [("GOYO — the Boy General", goyo, "action"), ("GOYO — Ateneo student", goyo_student, "action"),
              ("GOYO — 1896 rebel", goyo_katipunero, "action"), ("GOYO — poet & charmer", goyo_poet, "action"),
              ("MARCELO H. DEL PILAR", marcelo, "action"), ("PRES. AGUINALDO", aguinaldo, "action"),
              ("FILIPINO SOLDIER", filipino_soldier, "action"), ("KATIPUNERO", katipunero, "action"),
              ("SPANISH SOLDIER", spanish_soldier, "action"), ("AMERICAN SOLDIER", us_soldier, "action"),
              ("AMERICAN OFFICER", us_officer, "idle"), ("LOCAL GUIDE", guide, "action"),
              ("DALAGA (admirer)", dalaga, "idle"), ("GOYO — with flag", goyo_flag, "idle")]
    for i, (name, fn, act) in enumerate(people):
        col, row = i % 4, i // 4
        x0, y0 = 40 + col * 300, 90 + row * 255
        d.text((x0, y0), name, font=N, fill=(240, 230, 210))
        poses = ["idle", "walk", act] if act != "idle" else ["idle", "walk", "kneel"]
        for k, p in enumerate(poses):
            c = cell(fn, p, k % 2); img.paste(c, (x0 + k * 90 - 10, y0 + 28), c)
        d.text((x0, y0 + 186), " · ".join(poses), font=P, fill=(150, 140, 170))
    def prop(fn, w, h, x, y, s, title):
        c = Image.new("RGBA", (w, h), (0, 0, 0, 0)); fn(ImageDraw.Draw(c))
        c = c.resize((w * s, h * s), Image.NEAREST); img.paste(c, (x, y + 26), c); d.text((x, y), title, font=N, fill=(240, 230, 210))
    prop(lambda dd: stone_wall(dd, 40, 14), 40, 15, 1240, 90, 3, "STONE WALL")
    prop(lambda dd: grave(dd, 20, 36), 40, 42, 1420, 90, 3, "GRAVE + SIGN")
    prop(lambda dd: (diary(dd, 8, 12), boots_prop(dd, 24, 12)), 34, 14, 1580, 90, 3, "DIARY · BOOTS")
    prop(lambda dd: nipa_hut(dd, 24, 38), 48, 40, 1240, 270, 3, "NIPA HUT")
    prop(lambda dd: (pamphlet(dd, 9, 20), diploma(dd, 34, 14)), 50, 22, 1420, 300, 3, "BANNED TEXT · DIPLOMA")
    prop(lambda dd: (heart(dd, 6, 6), broken_heart(dd, 18, 6), ph_flag(dd, 26, 2), supply_crate(dd, 52, 12)), 62, 14, 1240, 430, 3, "HEARTS · FLAG · CRATE")
    prop(lambda dd: steamship(dd, 46, 34), 92, 36, 1240, 520, 2, "SHIP (EXILE)")
    prop(lambda dd: ateneo(dd, 56, 74), 112, 76, 1480, 520, 2, "ATENEO")
    prop(lambda dd: fort(dd, 64, 70, flag="spain"), 128, 72, 1240, 720, 2, "SPANISH GARRISON")
    img.save("cast_sheet.png")
