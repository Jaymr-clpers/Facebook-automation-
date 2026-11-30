"""EXAMPLE synthesized sound effects (no downloaded samples), from 'The Hidden Shine'.
REUSE: the sound generators (pop, tick, clink, cash, whoosh, shimmer, rise, ding, thud, ticks) and the mixer.
REPLACE: the cue sheet (the add(...) lines) and DUR to match your new video's visual events.

Usage: python sfx.py VOICE.mp3 VIDEO_IN.mp4 VIDEO_OUT.mp4
Writes sfx_stem.wav (effects only) and mix_voice_sfx.wav next to this script, then muxes.
"""
import os, subprocess, sys, wave
import numpy as np

SR = 44100
DUR = 75.7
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


# ------------------------------------------------------------------ cue sheet (seconds, sound) — aura-farming
C = []
add = lambda t, s: C.append((t, s))

add(0.0, shimmer(0.3, 4, 0.5))                    # spotlight pose
add(0.98, whoosh(0.8, 0.35, 300, 2000))           # pull back: empty seats
add(1.76, pop(0.8, 0.25))                         # WATCHING: 0
add(2.65, thud(0.35))                             # pause: nobody
add(5.1, whoosh(0.35, 0.45))                      # cut (pause)
add(7.96, shimmer(0.18, 5, 0.4))                   # cool sparkles
add(7.96, pop(1.2, 0.18))                         # AURA +10 (on the word)
add(9.3, pop(1.0, 0.15))                          # GYM FIT
add(9.22, pop(1.25, 0.18))                        # AURA +10 (on the word)
add(10.6, whoosh(0.5, 0.2, 2000, 7000))           # typing caption
add(10.92, pop(1.3, 0.18))                        # AURA +10 (on the word)
add(12.38, whoosh(1.2, 0.2, 300, 1500))           # wind
add(12.38, pop(1.35, 0.18))                       # AURA +10 (on the word)
for i in range(10):
    add(14.8 + i * 0.08, pop(1.3 + (i % 3) * 0.08, 0.15))  # eyes pop
add(16.48, whoosh(0.6, 0.25, 600, 3000))          # eyes close
add(17.65, thud(0.35))                            # pause
add(18.05, pop(1.0, 0.3))                         # THE SPOTLIGHT EFFECT
add(20.28, whoosh(0.3, 0.45))                     # cut to the room (pause)
add(21.66, whoosh(0.8, 0.2, 300, 2000))           # walks in
add(23.16, pop(0.7, 0.25))                        # embarrassing shirt
add(24.34, whoosh(0.25, 0.45))                    # cut to bars (pause)
add(24.68, rise(0.7, 0.3, 220, 520))              # guessed bar
add(26.55, tick(0.4, 2600))                       # pause
add(26.82, rise(0.7, 0.3, 220, 330))              # actually-noticed bar (short)
add(27.38, pop(1.1, 0.3))                         # UNDER 1/4
add(28.88, whoosh(0.3, 0.45))                     # cut (pause)
add(29.2, pop(0.8, 0.35))                         # ?
add(29.6, whoosh(0.25, 0.4))                      # pause
for i in range(5):
    add(32.04 + i * 0.12, tick(0.25, 2400 + i * 150))  # everyone's own spotlight
for i in range(5):
    add(32.68 + i * 0.06, pop(1.2 + i * 0.05, 0.2))    # ME
add(33.52, whoosh(0.35, 0.45))                    # cut (pause)
add(35.6, pop(1.0, 0.3))                          # DAY 1
add(36.0, whoosh(0.35, 0.3))                      # pause: walk into the gym
add(36.96, clink(0.7, 0.25, 0.3))                 # dumbbell
add(37.32, whoosh(0.25, 0.4))                     # cut (pause)
add(38.4, ding(0.25, 2637))                       # REC
add(39.0, whoosh(0.3, 0.45))                      # cut (pause)
for i in range(12):
    add(39.78 + i * 0.09, pop(1.2 + (i % 4) * 0.06, 0.13))  # every eye
add(41.97, whoosh(0.3, 0.4, 600, 3000))           # pause
add(42.36, whoosh(0.6, 0.25, 600, 3000))          # eyes close
add(43.0, shimmer(0.4, 6, 0.5))                   # pause: light opens up
add(44.4, ding(0.3, 2093))                        # FREEDOM
add(45.04, whoosh(0.35, 0.45))                    # cut (pause)
add(45.54, pop(0.9, 0.25))                        # LOOK COOL
add(47.34, whoosh(0.2, 0.35, 2500, 8000))         # strike
add(48.2, whoosh(0.25, 0.4))                      # cut (pause)
add(48.45, whoosh(0.6, 0.2, 200, 1500))           # cape
add(50.2, whoosh(0.2, 0.35, 2500, 8000))          # strike
add(51.1, whoosh(0.2, 0.35))                      # cut (pause)
add(51.92, rise(1.0, 0.18, 300, 650))             # progress bar fills
add(53.05, ding(0.3, 2093))                       # pause: done
for st in (55.04, 57.36, 59.22):
    add(st, tick(0.45, 3000))                     # checkbox ticks
add(54.0, pop(1.0, 0.3))                          # pause
add(56.24, pop(1.05, 0.3))                        # pause
add(57.98, pop(1.1, 0.3))                         # pause
add(59.81, whoosh(0.25, 0.45))                    # cut (pause)
for i in range(18):
    add(60.78 + i * 0.04, tick(0.12, 1800 + (i % 5) * 200))   # ? ? ?
add(62.32, whoosh(0.5, 0.25, 300, 2000))          # crowd fades
add(62.94, whoosh(0.25, 0.45))                    # cut (pause)
add(64.26, rise(1.8, 0.25, 500, 180))             # potential drains
add(66.56, thud(0.3))                             # barely noticing
add(67.76, whoosh(0.3, 0.45))                     # cut (pause)
add(69.48, clink(0.6, 0.35, 0.5))                 # aura counter shatters
add(69.5, whoosh(0.4, 0.3, 2000, 7000))
add(70.17, shimmer(0.4, 5, 0.4))                  # pause
add(72.8, shimmer(0.3, 5, 0.5))                   # sparkles
add(74.8, ding(0.45, 1568))                       # after the last word
add(74.85, shimmer(0.5, 6, 0.6))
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
