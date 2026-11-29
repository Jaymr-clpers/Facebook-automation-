#!/usr/bin/env python3
# Synth music + SFX stems for the Bonifacio short. Writes music.wav and sfx.wav (48k mono).
import numpy as np, wave, sys
SR = 48000
DUR = float(sys.argv[1]) if len(sys.argv) > 1 else 65.686
N = int(DUR * SR) + SR
rng = np.random.default_rng(3)
F = lambda fr: fr / 30.0

def wr(name, x):
    x = np.clip(x, -1, 1)
    with wave.open(name, 'wb') as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes((x * 32767).astype(np.int16).tobytes())

def env(n, a=0.005, d=0.2):
    t = np.arange(n) / SR
    e = np.minimum(1, t / max(a, 1e-4)) * np.exp(-t / d)
    return e
def lp(x, fc):
    a = np.exp(-2 * np.pi * fc / SR); y = np.zeros_like(x); s = 0.0
    # vectorised one-pole via lfilter-like loop in chunks
    from scipy.signal import lfilter
    return lfilter([1 - a], [1, -a], x)
def hp(x, fc): return x - lp(x, fc)
def bp(x, lo, hi): return hp(lp(x, hi), lo)
def add(buf, t, sig, g=1.0):
    i = int(t * SR)
    if i < 0: sig = sig[-i:]; i = 0
    n = min(len(sig), len(buf) - i)
    if n > 0: buf[i:i + n] += sig[:n] * g
def noise(n): return rng.standard_normal(n)
def midi(m): return 440 * 2 ** ((m - 69) / 12)

# ---------- instruments ----------
def kick():
    n = int(0.45 * SR); t = np.arange(n) / SR
    f = 45 + 80 * np.exp(-t * 28); ph = 2 * np.pi * np.cumsum(f) / SR
    return np.sin(ph) * np.exp(-t * 7) + 0.2 * noise(n) * np.exp(-t * 80)
def snare():
    n = int(0.3 * SR); t = np.arange(n) / SR
    return 0.55 * bp(noise(n), 900, 6000) * np.exp(-t * 16) + 0.5 * np.sin(2 * np.pi * 190 * t) * np.exp(-t * 22)
def rimroll(dur):
    n = int(dur * SR); x = np.zeros(n)
    for k in range(int(dur * 16)):
        s = snare()[:int(0.08 * SR)] * (0.25 + 0.5 * k / (dur * 16)); i = int(k / 16 * SR); m = min(len(s), n - i)
        if m > 0: x[i:i + m] += s[:m]
    return x
def hat():
    n = int(0.06 * SR); t = np.arange(n) / SR
    return hp(noise(n), 7000) * np.exp(-t * 70) * 0.35
def pluck(m, dur=0.5):
    n = int(dur * SR); t = np.arange(n) / SR; f = midi(m)
    saw = 2 * ((t * f) % 1) - 1
    return lp(saw, 900) * np.exp(-t * 5) + 0.6 * np.sin(2 * np.pi * f * t) * np.exp(-t * 4)
def brass(ms, dur, att=0.06, bright=1800):
    n = int(dur * SR); t = np.arange(n) / SR; x = np.zeros(n)
    for m in ms:
        f = midi(m)
        for det in (-0.12, 0.0, 0.11):
            ff = f * 2 ** (det / 12) * (1 + 0.003 * np.sin(2 * np.pi * 5 * t))
            x += 2 * ((np.cumsum(ff) / SR) % 1) - 1
    e = np.minimum(1, t / att) * np.minimum(1, (dur - t) / 0.08).clip(0, 1)
    return lp(lp(x, bright), bright * 1.3) * e / (3 * len(ms))
def bugle(m, dur):
    n = int(dur * SR); t = np.arange(n) / SR; f = midi(m)
    tri = 2 * np.abs(2 * ((t * f) % 1) - 1) - 1
    e = np.minimum(1, t / 0.03) * np.minimum(1, (dur - t) / 0.05).clip(0, 1)
    return lp(tri + 0.3 * np.sign(np.sin(2 * np.pi * f * t)), 2500) * e * 0.6
def drone(m, dur):
    n = int(dur * SR); t = np.arange(n) / SR
    x = sum(np.sin(2 * np.pi * midi(m) * k * t + k) / k for k in (1, 2, 3)) + 0.4 * np.sin(2 * np.pi * midi(m) * 1.005 * t)
    e = np.minimum(1, t / 1.0) * np.minimum(1, (dur - t) / 1.0).clip(0, 1)
    return lp(x, 600) * e * 0.5

# ---------- music ----------
music = np.zeros(N)
BPM = 104; beat = 60 / BPM; bar = beat * 4
minor = [(50, [62, 65, 69]), (46, [62, 65, 70]), (41, [60, 65, 69]), (45, [61, 64, 69])]   # Dm Bb F A
major = [(41, [60, 65, 69]), (48, [60, 64, 67]), (50, [62, 65, 69]), (46, [62, 65, 70])]   # F C Dm Bb
mel_minor = [[69, 69, 72, 69], [70, 69, 67, 65], [65, 67, 69, 72], [73, 72, 69, 67]]
mel_major = [[72, 72, 74, 76], [76, 74, 72, 79], [77, 76, 74, 72], [74, 76, 77, 74]]

def section(t0, t1, prog, drums=True, mel=None, hats=True, pad_bright=1500, intensity=1.0, snare_on=True):
    nb = int((t1 - t0) / bar) + 1
    for b in range(nb):
        bt = t0 + b * bar
        if bt >= t1: break
        root, ch = prog[b % len(prog)]
        add(music, bt, brass(ch, min(bar, t1 - bt) + 0.02, att=0.15, bright=pad_bright), 0.55 * intensity)
        for k in range(4):
            tt = bt + k * beat
            if tt >= t1: break
            add(music, tt, pluck(root - 12 + (7 if k == 2 else 0), beat * 0.9), 0.5 * intensity)
            if drums:
                if k in (0, 2): add(music, tt, kick(), 0.9 * intensity)
                if k in (1, 3) and snare_on: add(music, tt, snare(), 0.45 * intensity)
                if k == 3 and snare_on: add(music, tt + beat / 2, snare()[:int(0.1 * SR)], 0.2 * intensity)
            if hats:
                add(music, tt + beat / 2, hat(), 0.6 * intensity); add(music, tt, hat(), 0.35 * intensity)
            if mel and b % 2 == 1:
                add(music, tt, bugle(mel[b % 4][k], beat * 0.85), 0.32 * intensity)

# hook: snare roll build, then hit
add(music, 0.0, rimroll(F(17)), 0.5)
section(F(17), F(46), minor, drums=True, hats=False, intensity=0.9)
add(music, F(46), drone(38, F(104 - 46) + 0.3), 0.9)          # cold turn
add(music, F(68), kick(), 1.2)
# Tondo childhood: lighter, no snare
section(F(105), F(451), minor, drums=True, hats=True, snare_on=False, intensity=0.7, pad_bright=1300)
# reading/clerk night: soft pad + pluck only
section(F(451), F(786), minor, drums=False, hats=False, intensity=0.6, pad_bright=1000)
# Rizal exile: drone + slow pad
section(F(786), F(946), minor, drums=False, hats=False, intensity=0.75, pad_bright=900)
add(music, F(786), drone(38, F(946 - 786)), 0.6)
# oath -> lanterns -> cry: full march with bugle
section(F(946), F(1306), minor, drums=True, hats=True, mel=mel_minor, intensity=0.9)
# vote: thinner, uneasy
section(F(1306), F(1500), minor, drums=True, hats=True, snare_on=False, intensity=0.7, pad_bright=1100)
add(music, F(1500), drone(37, F(1708 - 1500) + 0.5), 0.8)
section(F(1576), F(1708), minor, drums=True, hats=False, snare_on=False, intensity=0.55, pad_bright=800)
# twist: music stops at 1708; low drone continues until today
add(music, F(1708), drone(26, F(1817 - 1708) + 0.6), 1.2)
# today: major, triumphant
add(music, F(1817) - 0.6, rimroll(0.6), 0.5)
section(F(1817), DUR + 0.5, major, drums=True, hats=True, mel=mel_major, intensity=1.0, pad_bright=2200)
# fade tail
fade = np.ones(N); i0 = int((DUR - 1.2) * SR); fade[i0:] = np.linspace(1, 0, N - i0).clip(0, 1); music *= fade

# ---------- SFX ----------
sfx = np.zeros(N)
def whoosh(d=0.5, lo=300, hi=3000):
    n = int(d * SR); t = np.arange(n) / SR; e = np.sin(np.pi * t / d) ** 2
    return bp(noise(n), lo, hi) * e * 0.6
def thunk(f0=90, d=0.25):
    n = int(d * SR); t = np.arange(n) / SR
    return np.sin(2 * np.pi * f0 * t * (1 - 0.3 * t / d)) * np.exp(-t * 18) + 0.4 * lp(noise(n), 1500) * np.exp(-t * 40)
def ting(f=1800, d=0.8):
    n = int(d * SR); t = np.arange(n) / SR
    return (np.sin(2 * np.pi * f * t) + 0.5 * np.sin(2 * np.pi * f * 2.76 * t)) * np.exp(-t * 6) * 0.5
def pop(f=600):
    n = int(0.12 * SR); t = np.arange(n) / SR
    return np.sin(2 * np.pi * (f + 900 * t) * t) * np.exp(-t * 35)
def rip(d=0.35):
    n = int(d * SR); t = np.arange(n) / SR
    g = (rng.random(n) < 0.15).astype(float)
    return bp(noise(n) * (0.4 + g), 1500, 8000) * np.minimum(1, t / 0.02) * np.exp(-t * 5)
def step(): return thunk(120, 0.1) * 0.5
def rumble(d=1.5):
    n = int(d * SR); t = np.arange(n) / SR
    return lp(noise(n), 120) * np.exp(-t * 2.5) * 3
def creak(d=0.6):
    n = int(d * SR); t = np.arange(n) / SR
    f = 300 + 120 * np.sin(t * 9); ph = np.cumsum(f) / SR
    return lp(np.sign(np.sin(2 * np.pi * ph)) * (rng.random(n) < 0.6), 2000) * np.sin(np.pi * t / d) * 0.3
def boom(d=1.6):
    n = int(d * SR); t = np.arange(n) / SR
    return (lp(noise(n), 300) * 2 + np.sin(2 * np.pi * 50 * t)) * np.exp(-t * 3.5)
def crackle(d=1.0):
    n = int(d * SR); t = np.arange(n) / SR
    return hp(noise(n) * (rng.random(n) < 0.02), 2000) * np.exp(-t * 2.5) * 2
def whistle(d=0.5):
    n = int(d * SR); t = np.arange(n) / SR; f = 1200 + 1500 * t / d
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * 0.25 * np.sin(np.pi * t / d)
def sting():
    return thunk(45, 2.0) * 1.6 + rumble(2.0) * 0.6
def ambience(t0, t1, kind):
    n = int((t1 - t0) * SR); t = np.arange(n) / SR; e = np.minimum(1, np.minimum(t, (t1 - t0) - t) / 0.4).clip(0, 1)
    if kind == 'water': x = lp(noise(n), 500) * (0.6 + 0.4 * np.sin(2 * np.pi * 0.25 * t)) * 0.5
    elif kind == 'wind': x = bp(noise(n), 200, 900) * (0.5 + 0.5 * np.sin(2 * np.pi * 0.15 * t)) * 0.6
    else: x = lp(noise(n), 2500) * 0.08
    add(sfx, t0, x * e)

for fr in [105, 451, 666, 786, 946, 1111, 1177, 1306, 1576, 1817]: add(sfx, F(fr) - 0.25, whoosh(0.5), 0.8)
add(sfx, F(12), whoosh(0.35, 500, 4000), 0.6)
add(sfx, F(44), whoosh(1.2, 200, 1500), 0.7)
for k in range(6): add(sfx, F(50 + k * 4), step(), 0.6)
add(sfx, F(66), thunk(70, 0.5), 1.0); add(sfx, F(66), rumble(1.2), 0.5)
# Tondo
ambience(F(105), F(451), 'day')
for k in range(5): add(sfx, F(199 + k * 4) - 0.02, pop(500 + k * 80), 0.5)
add(sfx, F(219) - 0.02, pop(900), 0.6); add(sfx, F(258) - 0.02, pop(400), 0.6)
for k in range(5): add(sfx, F(250 + k * 9), bp(noise(int(0.3 * SR)), 2000, 6000) * env(int(0.3 * SR), 0.05, 0.1), 0.15)
add(sfx, F(343) - 0.03, whoosh(0.3, 1500, 6000), 0.5)
add(sfx, F(384) - 0.03, ting(2400, 0.7), 0.6)
for k in range(3): add(sfx, F(402 + k * 4), ting(1400 + k * 200, 0.3), 0.35)
# reading
add(sfx, F(482), thunk(140, 0.15), 0.5)
for k in range(8): add(sfx, F(506 + k * 5), thunk(200 + k * 10, 0.08), 0.3)
add(sfx, F(556), whoosh(0.3, 2000, 7000), 0.4); add(sfx, F(612), whoosh(0.3, 2000, 7000), 0.4)
for fr in (679, 689, 699, 709): add(sfx, F(fr), thunk(110, 0.25), 0.9)
add(sfx, F(744), ting(1600, 1.2), 0.5); add(sfx, F(748), ting(2100, 1.0), 0.35)
# pier
ambience(F(786), F(946), 'water')
for k in range(14): add(sfx, F(792 + k * 6), step(), 0.45)
add(sfx, F(898), creak(1.0), 0.6); add(sfx, F(921), thunk(60, 0.4), 0.6)
# oath
add(sfx, F(996), whoosh(0.35, 400, 3000), 0.6)
add(sfx, F(1004), thunk(80, 0.4), 0.7)
for fr in [1054, 1063, 1073, 1082, 1089, 1096]: add(sfx, F(fr) - 0.02, thunk(160, 0.12), 0.55)
# lanterns
for k in range(12): add(sfx, F(1118 + k * 4), ting(1500 + (k * 137) % 900, 0.6), 0.18)
# cry
add(sfx, F(1221) - 0.03, rip(0.4), 1.0)
for k in range(8): add(sfx, F(1230 + k * 3), rip(0.3), 0.5)
add(sfx, F(1264), thunk(55, 0.8), 1.0); add(sfx, F(1264), whoosh(1.0, 200, 2000), 0.8); add(sfx, F(1264), rumble(1.5), 0.4)
# vote
for k in range(27): add(sfx, F(1324 + k * 2), bp(noise(int(0.04 * SR)), 2500, 7000) * env(int(0.04 * SR), 0.002, 0.02), 0.35)
add(sfx, F(1356) - 0.2, whoosh(0.4), 0.5); add(sfx, F(1402) - 0.2, whoosh(0.5), 0.5)
add(sfx, F(1497), thunk(65, 0.6), 0.8)
# storm out
for k in range(7): add(sfx, F(1540 + k * 4.3), thunk(95, 0.14), 0.7)
add(sfx, F(1553), creak(0.5), 0.7); add(sfx, F(1570), thunk(70, 0.5), 1.1); add(sfx, F(1570), rumble(0.6), 0.6)
# arrest
for k in range(8): add(sfx, F(1598 + k * 3.2), step(), 0.55)
add(sfx, F(1620), thunk(85, 0.3), 0.9); add(sfx, F(1620), whoosh(0.25, 600, 3000), 0.5)
add(sfx, F(1663), thunk(120, 0.2), 0.5)
# sentence
add(sfx, F(1707), sting(), 1.0)
add(sfx, F(1757), thunk(75, 0.6), 1.2)
# empty hill
ambience(F(1779), F(1817), 'wind')
# today: fireworks
bursts = [1892, 1904, 1919, 1928, 1937, 1946, 1949, 1952, 1958]
for b in bursts:
    add(sfx, F(b) - 0.5, whistle(0.5), 0.6)
    add(sfx, F(b), boom(1.4), 0.7 if b != 1949 else 1.0); add(sfx, F(b) + 0.05, crackle(1.2), 0.6)
ambience(F(1817), DUR, 'day')

music = music[:int(DUR * SR)]; sfx = sfx[:int(DUR * SR)]
music /= np.abs(music).max() + 1e-9; sfx /= np.abs(sfx).max() + 1e-9
wr('music.wav', music * 0.9); wr('sfx.wav', sfx * 0.9)
print('wrote music.wav sfx.wav', len(music) / SR)
