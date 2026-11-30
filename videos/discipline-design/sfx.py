"""EXAMPLE synthesized sound effects (no downloaded samples), from 'The Hidden Shine'.
REUSE: the sound generators (pop, tick, clink, cash, whoosh, shimmer, rise, ding, thud, ticks) and the mixer.
REPLACE: the cue sheet (the add(...) lines) and DUR to match your new video's visual events.

Usage: python sfx.py VOICE.mp3 VIDEO_IN.mp4 VIDEO_OUT.mp4
Writes sfx_stem.wav (effects only) and mix_voice_sfx.wav next to this script, then muxes.
"""
import os, subprocess, sys, wave
import numpy as np

SR = 44100
DUR = 83.1
rng = np.random.default_rng(7)


def T(d):
    return np.arange(int(d * SR)) / SR


def env(t, a, d):
    return np.minimum(1, t / max(a, 1e-4)) * np.exp(-t / d)


def bandnoise(d, lo, hi):
    n = rng.standard_normal(int(d * SR))
    F = np.fft.rfft(n)
    f = np.fft.rfftfreq(len(n), 1 / SR)
    F *= ((f > lo) & (f < hi)).astype(float)
    out = np.fft.irfft(F, len(n))
    return out / (np.abs(out).max() + 1e-9)


def pop(pitch=1.0, vol=1.0):
    t = T(0.12)
    f = (950 * np.exp(-t * 45) + 320) * pitch
    ph = 2 * np.pi * np.cumsum(f) / SR
    s = np.sin(ph) * env(t, 0.002, 0.035)
    s += 0.25 * bandnoise(0.12, 2000, 6000) * env(t, 0.0005, 0.004)
    return s * 0.8 * vol


def tick(vol=1.0, f=2600):
    t = T(0.03)
    return np.sin(2 * np.pi * f * t) * env(t, 0.0005, 0.006) * 0.5 * vol


def clink(pitch=1.0, vol=1.0, d=0.35):
    t = T(d)
    parts = [(2100, 1.0), (3420, 0.7), (5230, 0.45), (6810, 0.3), (8350, 0.2)]
    s = sum(a * np.sin(2 * np.pi * fr * pitch * t + rng.random() * 6) * np.exp(-t * (6 + fr / 900))
            for fr, a in parts)
    s += 0.3 * bandnoise(d, 3000, 9000) * env(t, 0.0003, 0.003)
    return s / 2.2 * vol


def cash(vol=1.0):
    """'cha-ching': drawer rattle + two bright bell strikes."""
    out = np.zeros(int(1.0 * SR))
    t = T(0.09)
    cha = bandnoise(0.09, 1800, 7000) * env(t, 0.002, 0.03) * 0.55
    out[:len(cha)] += cha
    for (st, p, v) in [(0.07, 1.0, 1.0), (0.16, 1.26, 0.9)]:
        t = T(0.8)
        bell = sum(a * np.sin(2 * np.pi * fr * p * t) * np.exp(-t * k)
                   for fr, a, k in [(1760, 1.0, 4.0), (3520, 0.5, 6.0), (5280, 0.25, 9.0), (2637, 0.35, 5.0)])
        i = int(st * SR)
        out[i:i + len(bell)] += bell[:len(out) - i] * 0.45 * v
    return out * vol


def whoosh(d=0.4, vol=1.0, lo=500, hi=4000):
    t = T(d)
    n = bandnoise(d, lo, hi)
    shape = np.sin(np.pi * np.clip(t / d, 0, 1)) ** 2
    return n * shape * 0.35 * vol


def shimmer(vol=1.0, n=6, d=0.6):
    out = np.zeros(int((d + 0.4) * SR))
    for k in range(n):
        st = k * d / n + rng.random() * 0.03
        f = rng.uniform(3200, 7200)
        t = T(0.35)
        s = np.sin(2 * np.pi * f * t) * env(t, 0.002, 0.07)
        i = int(st * SR)
        out[i:i + len(s)] += s * 0.22
    return out * vol


def rise(d=0.6, vol=1.0, f0=220, f1=660):
    t = T(d)
    f = f0 * (f1 / f0) ** (t / d)
    s = np.sin(2 * np.pi * np.cumsum(f) / SR) + 0.3 * np.sin(4 * np.pi * np.cumsum(f) / SR)
    return s * np.sin(np.pi * t / d) ** 1.5 * 0.25 * vol


def ding(vol=1.0, f=1568):
    t = T(0.6)
    s = np.sin(2 * np.pi * f * t) * np.exp(-t * 6) + 0.4 * np.sin(2 * np.pi * 2 * f * t) * np.exp(-t * 9)
    return s * env(t, 0.002, 10) * 0.4 * vol


def thud(vol=1.0):
    t = T(0.25)
    f = 140 * np.exp(-t * 4) + 60
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * env(t, 0.003, 0.07) * 0.7 * vol


def ticks(a, b, n, vol=0.6, accel=True):
    """n ticks between a and b, easing out like the on-screen counters."""
    out = []
    for k in range(n):
        x = k / max(1, n - 1)
        x = 1 - (1 - x) ** 0.5 if accel else x  # dense early, sparse late
        out.append((a + (b - a) * x, tick(vol, 2400 + 400 * (k % 2))))
    return out


# ------------------------------------------------------------------ cue sheet (seconds, sound) — discipline-design
C = []
add = lambda t, s: C.append((t, s))

add(0.0, whoosh(0.6, 0.5, 300, 2500))            # open
for k in range(3):
    add(0.0 + k * 0.15, pop(1.0 + k * 0.1, 0.35))  # temptations around the left person
add(0.3, pop(0.85, 0.35))                         # right person
add(2.68, rise(0.4, 0.25, 300, 380))              # strain while resisting
add(3.75, whoosh(0.4, 0.45, 300, 2000))           # pause: wall slides up
add(4.35, thud(0.35))                             # wall lands
add(4.9, ding(0.25, 2093))                        # ring: doesn't see it
add(5.85, whoosh(0.35, 0.5))                      # cut (pause)
add(7.94, thud(0.4))                              # FIGHT swords
add(8.15, whoosh(0.3, 0.35, 200, 1200))           # tug (pause)
add(8.87, whoosh(0.3, 0.35, 200, 1200))           # tug (pause)
add(10.48, rise(0.5, 0.25, 260, 330))             # gritted teeth
add(11.2, whoosh(0.3, 0.45))                      # cut (pause)
for k in range(7):
    add(11.58 + k * 0.06, pop(1.2 + k * 0.03, 0.3))  # wins
for k in range(3):
    add(12.4 + k * 0.28, pop(0.6, 0.3))           # losses
add(13.72, whoosh(0.3, 0.45))                     # cut (pause)
add(14.9, tick(0.4, 3000))                        # pause before "beeped"
for k in range(3):
    add(15.54 + k * 0.18, tick(0.45, 3200))       # beep beep beep
C.extend(ticks(16.22, 17.0, 16, 0.18))            # 200 dots fill
add(16.4, pop(1.0, 0.4))                          # 200 ADULTS
add(17.46, pop(1.1, 0.35))                        # 7 DAYS
for k in range(3):
    add(18.5 + k * 0.4, pop(1.2 + k * 0.08, 0.3))   # cravings
add(19.66, whoosh(0.3, 0.45))                     # cut (pause)
add(20.5, rise(0.7, 0.35, 220, 520))              # LOW bar grows
add(21.1, rise(0.6, 0.3, 220, 360))               # HIGH bar (shorter)
add(23.26, pop(1.1, 0.45))                        # LESS OFTEN
add(24.62, pop(0.8, 0.3))                         # MORE
add(25.0, whoosh(0.25, 0.45))                     # cut (pause)
for k in range(6):
    add(25.26 + k * 0.05, clink(0.8 + k * 0.03, 0.15, 0.15))  # sword grids
add(27.05, whoosh(0.25, 0.35, 1500, 6000))        # pause before "fewer"
add(28.2, shimmer(0.4, 5, 0.4))                   # FEWER FIGHTS
add(29.4, whoosh(0.35, 0.4))                      # cut
add(29.7, shimmer(0.3, 4, 0.5))                   # stars
add(31.68, pop(0.9, 0.4))                         # 11:48 PM
for st in (32.62, 33.76, 34.82):
    add(st, pop(0.9, 0.35))                       # TIRED / STRESSED / BORED
add(33.4, rise(0.35, 0.3, 500, 260))              # willpower drains (pause)
add(36.38, whoosh(0.3, 0.45))                     # cut (pause)
add(37.26, ding(0.25, 2637))                      # phone lights up on pillow
for k, st in enumerate((38.8, 39.46, 39.76)):
    add(st, pop(1.0 + k * 0.1, 0.3))              # junk food
add(41.0, whoosh(0.3, 0.45))                      # cut (pause)
add(41.98, pop(0.8, 0.35))                        # MY FAULT
add(42.9, whoosh(0.2, 0.4, 2500, 8000))           # strike
add(44.08, ding(0.2, 1760))                       # pause
add(45.04, pop(0.8, 0.35))                        # CHARACTER FLAW
add(45.85, whoosh(0.25, 0.5, 2500, 8000))         # strike + cut (pause)
add(48.26, pop(1.0, 0.4))                         # DESIGNED FOR THE HABIT
add(48.74, pop(1.25, 0.3))                        # 0 SEC
add(49.0, pop(1.3, 0.3))
add(50.98, whoosh(0.35, 0.45))                    # cut (pause)
add(52.66, pop(1.0, 0.35))                        # cookie
C.extend(ticks(53.82, 54.8, 20, 0.3, accel=False))  # +20 SEC
add(54.85, ding(0.3, 2093))
for st, d in ((56.12, 0.8), (57.98, 0.9), (60.16, 0.9)):
    add(st, whoosh(d, 0.35, 600, 4000))           # items move
add(56.92, pop(1.1, 0.35))                        # +20 SEC
add(57.3, tick(0.4, 2600))                        # pause
add(59.24, pop(1.15, 0.35))                       # +20 SEC
add(59.66, tick(0.4, 2600))                       # pause
add(61.3, pop(1.2, 0.35))                         # 0 SEC
add(61.62, whoosh(0.3, 0.45))                     # cut (pause)
add(62.1, thud(0.35))                             # boulder
add(63.52, pop(0.9, 0.4))                         # HARDER
add(64.96, whoosh(0.3, 0.45))                     # cut (pause)
add(67.6, rise(1.6, 0.25, 480, 200))              # willpower drains all week
for k in range(7):
    add(67.64 + k * 0.2, pop(0.75 + k * 0.04, 0.25))  # a fight each day
add(69.46, whoosh(0.3, 0.45))                     # cut (pause)
add(70.35, whoosh(0.2, 0.4, 2500, 8000))          # strike STRONGER
add(70.64, whoosh(0.35, 0.45))                    # pause: cut to walking away
add(71.6, pop(1.0, 0.35))                         # DISTANCE
add(72.6, whoosh(0.4, 0.45))                      # cut (pause)
add(73.5, whoosh(0.5, 0.3, 200, 1500))            # cape
add(75.24, shimmer(0.3, 4, 0.3))                  # invincible
add(75.76, whoosh(0.2, 0.4, 2500, 8000))          # strike
add(76.4, whoosh(0.35, 0.45))                     # cut (pause)
add(79.06, rise(0.4, 0.3, 400, 700))              # path to the shoes
add(79.3, pop(1.2, 0.3))                          # 0 SEC
add(80.52, pop(1.0, 0.4))                         # EASIEST OPTION
add(81.95, shimmer(0.6, 6, 0.6))                  # after the last word
add(82.0, ding(0.45, 1568))
def build():
    n = int((DUR + 1.5) * SR)
    bus = np.zeros(n)
    for t0, s in C:
        i = int(t0 * SR)
        e = min(n, i + len(s))
        bus[i:e] += s[:e - i]
    return bus[:int(DUR * SR)]


def read_audio(path):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"],
                         capture_output=True, check=True).stdout
    return np.frombuffer(raw, dtype=np.float32).astype(np.float64)


def write_wav(path, x):
    x = np.clip(x, -1, 1)
    with wave.open(path, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes((x * 32767).astype(np.int16).tobytes())


if __name__ == "__main__":
    voice_p, vin, vout = sys.argv[1:4]
    here = os.path.dirname(os.path.abspath(__file__))
    sfx = build()
    voice = read_audio(voice_p)
    voice = np.pad(voice, (0, max(0, len(sfx) - len(voice))))[:len(sfx)]
    # SFX sit under the voice: peak about 9 dB below voice peak
    sfx *= (np.abs(voice).max() * 0.36) / (np.abs(sfx).max() + 1e-9)
    write_wav(os.path.join(here, "sfx_stem.wav"), sfx / (np.abs(sfx).max() + 1e-9) * 0.9)
    mix = voice + sfx
    mix *= 0.95 / np.abs(mix).max()
    mp = os.path.join(here, "mix_voice_sfx.wav")
    write_wav(mp, mix)
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", vin, "-i", mp, "-map", "0:v", "-map", "1:a",
                    "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-af", "loudnorm=I=-14:TP=-1.5:LRA=11",
                    "-shortest", "-movflags", "+faststart", vout], check=True)
    print("cues:", len(C), "->", vout)
