"""EXAMPLE synthesized sound effects (no downloaded samples), from 'The Hidden Shine'.
REUSE: the sound generators (pop, tick, clink, cash, whoosh, shimmer, rise, ding, thud, ticks) and the mixer.
REPLACE: the cue sheet (the add(...) lines) and DUR to match your new video's visual events.

Usage: python sfx.py VOICE.mp3 VIDEO_IN.mp4 VIDEO_OUT.mp4
Writes sfx_stem.wav (effects only) and mix_voice_sfx.wav next to this script, then muxes.
"""
import os, subprocess, sys, wave
import numpy as np

SR = 44100
DUR = 57.2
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


# ------------------------------------------------------------------ cue sheet (seconds, sound) — mere-exposure
C = []
add = lambda t, s: C.append((t, s))

add(0.0, shimmer(0.25, 5, 0.6))                   # headphones / notes
add(1.0, tick(0.25, 2400))                        # pause
C.extend(ticks(1.62, 2.62, 18, 0.18))             # played x1..x30
add(3.3, ding(0.3, 2093))                         # pause: liked meter full
add(3.6, whoosh(0.25, 0.35))                      # cut (pause)
for st, p in ((4.62, 1.0), (5.36, 1.1), (6.9, 1.25)):
    add(st, pop(p, 0.15))                         # FAMILIAR -> SAFE -> GOOD
add(7.3, ding(0.25, 2349))                        # pause
for k in range(5):
    add(8.3 + k * 0.35, tick(0.18, 1800 + k * 150))   # the same ad again and again
add(11.0, whoosh(0.5, 0.4))                       # cut (pause)
add(12.12, thud(0.3))                             # 1968
add(13.46, pop(0.9, 0.12))                        # psychologist
for st in (15.64, 16.98, 18.3):
    add(st, pop(1.1, 0.12))                       # flash cards
C.extend((20.28 + k * 0.468, tick(0.25, 2600 + k * 150)) for k in range(6))  # seen x0..x25
add(23.3, ding(0.3, 2637))                        # pause
add(23.55, whoosh(0.25, 0.35))                    # cut (pause)
add(24.12, rise(2.4, 0.12, 220, 600))             # liking curve climbs
add(26.7, tick(0.25, 2200))                       # pause
add(28.2, whoosh(0.5, 0.4))                       # cut (pause)
for i in range(4):
    add(30.16 + i * 0.1, pop(0.9 + i * 0.05, 0.1))    # four women
add(32.2, tick(0.25, 2000))                       # pause
add(34.0, whoosh(0.3, 0.3))                       # pause
C.extend((35.34 + k * 0.25, tick(0.18, 2400 + k * 200)) for k in range(4))  # attendance dots
add(37.5, ding(0.2, 1568))                        # hearts
add(38.2, whoosh(0.4, 0.4))                       # cut (pause)
add(39.6, pop(1.2, 0.15))                         # heart between desks
add(40.2, shimmer(0.3, 4, 0.3))                   # pause
add(41.34, pop(1.0, 0.15))                        # PROXIMITY
add(42.1, whoosh(0.4, 0.4))                       # cut (pause)
add(45.54, rise(0.8, 0.1, 500, 220))              # impressive fades
add(47.1, whoosh(0.3, 0.3))                       # pause
for d in range(7):
    add(48.24 + d * 0.08, tick(0.15, 2800))       # every day
add(49.25, ding(0.3, 2093))                       # pause
for st in (49.86, 51.38, 53.06):
    add(st, pop(1.1, 0.12))                       # post / gym / hi
    add(st + 0.35, tick(0.25, 3000))              # checked
add(54.2, whoosh(0.3, 0.35))                      # pause
add(54.68, shimmer(0.15, 6, 0.8))                 # crowd of hearts
add(56.2, ding(0.45, 1046))                       # after the last word
add(56.22, shimmer(0.45, 6, 0.6))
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
