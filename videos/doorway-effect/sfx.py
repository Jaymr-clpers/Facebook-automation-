"""Synthesized sound effects for the doorway-effect reel (no downloaded samples).
REUSE: the sound generators (pop, tick, clink, cash, whoosh, shimmer, rise, ding, thud, ticks) and the mixer.
REPLACE: the cue sheet (the add(...) lines) and DUR to match your new video's visual events.

Usage: python sfx.py VOICE.mp3 VIDEO_IN.mp4 VIDEO_OUT.mp4
Writes sfx_stem.wav (effects only) and mix_voice_sfx.wav next to this script, then muxes.
"""
import os, subprocess, sys, wave
import numpy as np

SR = 44100
DUR = 61.0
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


def step(vol=1.0):
    """soft footstep"""
    t = T(0.09)
    f = 110 * np.exp(-t * 20) + 70
    s = np.sin(2 * np.pi * np.cumsum(f) / SR) * env(t, 0.002, 0.03)
    s += 0.2 * bandnoise(0.09, 300, 1500) * env(t, 0.001, 0.01)
    return s * 0.6 * vol


def steps(a, b, every=0.36, vol=0.2):
    out, k, x = [], 0, a
    while x < b:
        out.append((x, step(vol * (0.85 + 0.15 * (k % 2)))))
        x += every
        k += 1
    return out


def clap(vol=1.0):
    """clapperboard snap"""
    t = T(0.07)
    s = bandnoise(0.07, 1200, 8000) * env(t, 0.0003, 0.01) + 0.5 * np.sin(2 * np.pi * 1900 * t) * env(t, 0.0005, 0.008)
    return s * 0.7 * vol


def buzz(vol=1.0):
    """soft 'wrong answer' buzz"""
    t = T(0.32)
    s = np.sign(np.sin(2 * np.pi * 120 * t)) * 0.5 + np.sin(2 * np.pi * 180 * t) * 0.5
    s *= np.minimum(1, t / 0.01) * np.clip((0.32 - t) / 0.06, 0, 1)
    return bandnoise(0.32, 80, 2500) * 0 + s * 0.35 * vol


def drawer(vol=1.0):
    """slide + shut"""
    out = np.zeros(int(0.6 * SR))
    w = whoosh(0.22, 0.8, 300, 2200)
    out[:len(w)] += w
    th = thud(1.0)
    i = int(0.2 * SR)
    out[i:i + len(th)] += th[:len(out) - i]
    return out * vol


# ------------------------------------------------------------------ cue sheet (seconds, sound) — doorway-effect
C = []
add = lambda t, s: C.append((t, s))

C.extend(steps(0.3, 1.7, 0.35, 0.22))             # walking into the kitchen
add(1.78, pop(1.2, 0.13))                         # "?" replaces the scissors
add(2.35, tick(0.22, 2200))                       # pause
add(2.76, pop(0.9, 0.1))                          # OLD AGE
add(3.42, whoosh(0.15, 0.25, 2000, 6000))         # struck out
add(3.95, tick(0.2, 2000))                        # pause
add(4.54, thud(0.28))                             # the door lights up
add(4.56, shimmer(0.22, 5, 0.5))
add(5.3, whoosh(0.45, 0.4))                       # cut (pause)
add(5.9, thud(0.3))                               # 2011
add(6.76, pop(0.9, 0.11))                         # psychologist
add(7.44, pop(1.1, 0.1))                          # name pill
add(8.15, whoosh(0.3, 0.3))                       # floor plan
for k, f in enumerate((0.0, 0.1748, 0.3497, 0.5245, 0.6993, 1.0)):
    add(8.6 + 4.9 * f, tick(0.16, 2200 + k * 180))    # object swap at each table
add(10.44, pop(1.0, 0.09))                        # 55 rooms
add(13.65, whoosh(0.35, 0.35))                    # pause: quiz card
add(14.13, pop(1.15, 0.14))                       # QUIZ
add(15.88, pop(1.0, 0.09))                        # CARRYING
add(16.16, pop(1.1, 0.09))                        # JUST SET DOWN
add(16.85, whoosh(0.4, 0.4))                      # cut (pause)
add(17.4, pop(1.0, 0.1))
add(17.7, pop(1.1, 0.1))
C.extend(steps(17.55, 19.0, 0.36, 0.14))          # both figures walk
add(19.08, rise(0.6, 0.1, 220, 520))              # TIME bars
add(19.86, rise(0.6, 0.1, 260, 620))              # ERROR bars
C.extend(ticks(21.68, 22.18, 6, 0.12, accel=False))   # same distance rulers
add(23.65, whoosh(0.4, 0.4))                      # cut (pause)
C.extend(steps(24.25, 26.6, 0.4, 0.2))            # real room, real box
add(24.62, pop(0.95, 0.09))                       # REAL ROOMS
add(26.77, ding(0.28, 2093))                      # SAME RESULT
add(26.79, shimmer(0.2, 5, 0.5))
add(27.65, whoosh(0.5, 0.4))                      # cut (pause)
add(28.4, pop(0.9, 0.11))                         # brain
C.extend((30.3 + k * 0.1, tick(0.07, 1500)) for k in range(26))   # projector rattle
for k in range(3):
    add(33.1 + k * 0.12, pop(1.0 + k * 0.1, 0.09))    # strip splits into scenes
add(34.5, tick(0.2, 2400))                        # pause
add(34.98, thud(0.22))                            # doorway appears
add(36.58, clap(0.35))                            # clapper: new scene
add(37.4, whoosh(0.3, 0.3))                       # pause
add(38.9, drawer(0.3))                            # filed away
add(39.07, pop(1.0, 0.08))                        # FILED
add(39.6, whoosh(0.45, 0.4))                      # cut (pause)
C.extend(steps(40.25, 41.8, 0.38, 0.2))           # walking back
add(42.31, buzz(0.2))                             # didn't help
add(42.6, pop(0.9, 0.1))
add(43.05, whoosh(0.4, 0.4))                      # cut (pause)
add(43.56, clink(0.8, 0.2))                       # to be fair (scale)
add(44.59, thud(0.25))                            # 2021 card
add(45.67, thud(0.3))                             # stamp
add(45.69, clap(0.18))
add(47.35, whoosh(0.4, 0.35))                     # pause
add(48.2, rise(2.0, 0.08, 200, 640))              # mental load fills
for k in range(4):
    add(48.4 + k * 0.45, tick(0.14, 2600 - k * 200))  # 100-6, 94-6 ...
add(50.2, buzz(0.16))                             # busy
add(50.7, whoosh(0.3, 0.3))                       # pause
add(52.3, thud(0.25))                             # calendar drops
add(53.25, tick(0.2, 2200))                       # pause
add(53.85, pop(0.9, 0.09))                        # door
add(55.73, pop(1.15, 0.13))                       # speech bubble
add(57.06, shimmer(0.14, 4, 0.4))                 # out loud
C.extend(steps(57.65, 58.6, 0.32, 0.18))          # walks through, goal kept
add(58.45, pop(1.2, 0.13))                        # GOAL
add(58.62, tick(0.2, 3000))                       # check
add(58.71, rise(0.6, 0.1, 330, 880))              # louder
add(59.92, ding(0.45, 1046))                      # after the last word
add(59.94, shimmer(0.4, 6, 0.6))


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
