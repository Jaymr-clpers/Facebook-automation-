"""EXAMPLE synthesized sound effects (no downloaded samples), from 'The Hidden Shine'.
REUSE: the sound generators (pop, tick, clink, cash, whoosh, shimmer, rise, ding, thud, ticks) and the mixer.
REPLACE: the cue sheet (the add(...) lines) and DUR to match your new video's visual events.

Usage: python sfx.py VOICE.mp3 VIDEO_IN.mp4 VIDEO_OUT.mp4
Writes sfx_stem.wav (effects only) and mix_voice_sfx.wav next to this script, then muxes.
"""
import os, subprocess, sys, wave
import numpy as np

SR = 44100
DUR = 54.9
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


# ------------------------------------------------------------------ cue sheet (seconds, sound)
C = []
add = lambda t, s: C.append((t, s))

add(0.0, whoosh(0.7, 0.8, 300, 2500))            # car rolls into the wash
add(0.55, pop(0.8, 0.6))                         # tiny profit bar
add(0.95, ding(0.35, 2093))                      # focus ring on profit
add(3.75, pop(1.0))                              # $10 tag
for k in range(5):                               # stack of bars builds
    add(3.85 + k * 0.1, clink(1 + k * 0.03, 0.35, 0.2))
for t0 in (5.05, 5.75, 6.35):                    # water / soap / staff icons
    add(t0, pop(1.15, 0.7))
add(6.7, whoosh(0.5, 0.7, 200, 1500))            # costs eat the money
add(6.72, rise(0.5, 0.6, 500, 180))              # downward drain
add(6.9, pop(0.75, 0.7))                         # -$7
add(7.86, pop(1.0, 0.9))                         # $3
add(9.34, shimmer(0.8))                          # shine appears
for k in range(6):
    add(9.5 + k * 0.07, clink(1.1 + k * 0.03, 0.3, 0.2))
add(9.6, pop(1.1))                               # $6 tag
add(10.55, pop(0.7, 0.55))                       # -$1
add(11.69, cash(0.7))                            # FIVE kept
for k in range(3):                               # bills fly away
    add(13.55 + k * 0.25, whoosh(0.3, 0.45, 1500, 6000))
add(15.0, shimmer(0.8))                          # the extra / owner
add(15.0, pop(1.0, 0.8))
for k in range(7):
    add(15.2 + k * 0.08, clink(1.05 + k * 0.02, 0.28, 0.18))
add(16.93, pop(0.9, 0.7))                        # seats
add(18.32, whoosh(0.45, 0.6))                    # seat slides back
add(18.4, pop(1.2, 0.8))                         # + LEGROOM
add(19.6, whoosh(0.35, 0.5))                     # switch to hotel
add(19.65, pop(0.9, 0.7))                        # bed
add(21.07, pop(1.0, 0.7))                        # clock
C.extend((21.25 + k * 0.25, tick(0.45, 1800)) for k in range(4))
add(21.2, pop(1.2, 0.8))                         # LATE CHECKOUT
add(22.6, pop(0.85, 0.7))                        # wash A
add(22.9, pop(0.95, 0.7))                        # wash B
C.extend(ticks(25.3, 26.4, 14, 0.45))            # cars/day counters
add(26.45, ding(0.4, 1760))
add(27.0, whoosh(0.5, 0.45))                     # camera to wash A
add(28.25, thud(0.8))                            # "nothing" else (empty box)
add(29.87, pop(1.0, 0.9))                        # $3 / car
C.extend(ticks(31.24, 32.0, 12, 0.45))           # $0 -> $600
add(32.05, cash(0.8))
add(32.6, whoosh(0.6, 0.55))                     # pan to wash B
add(33.6, pop(1.1, 0.9))                         # screen pops
for k in range(5):                               # row of 5 cars
    add(35.35 + k * 0.12, pop(1.3 + k * 0.05, 0.45))
add(36.3, tick(0.9, 3200))                       # YES pressed
add(36.45, shimmer(0.6, 4, 0.3))                 # two cars sparkle
add(37.95, cash(1.0))                            # +$400
C.extend(ticks(38.0, 38.6, 9, 0.35))
add(38.98, tick(0.8, 1500))                      # screen switches to tire shine
add(39.5, shimmer(0.6, 4, 0.3))                  # tires sparkle
add(39.6, tick(0.9, 3200))                       # YES
add(40.65, pop(1.15, 0.9))                       # +$100
C.extend(ticks(40.75, 41.5, 8, 0.25))
add(41.6, clink(1.0, 0.7, 0.4))
add(42.7, whoosh(0.5, 0.6))                      # zoom out: same cars
add(43.9, rise(0.6, 0.7, 200, 420))              # bar A rises
add(44.05, rise(0.75, 0.9, 260, 780))            # bar B rises higher
add(44.85, cash(0.9))                             # $1,100
add(45.2, pop(1.2, 1.0))                         # 1.8x
add(45.25, ding(0.5, 2349))
add(46.1, whoosh(0.5, 0.55))                     # new scene
add(47.0, pop(1.1, 0.9))                         # + UPGRADE
add(48.4, whoosh(0.4, 0.35, 2000, 7000))         # coin toss
add(48.85, clink(1.0, 0.8, 0.4))                 # coin lands
C.extend((49.55 + k * 0.05, tick(0.3, 2000)) for k in range(10))  # tally dots
for k in range(3):                               # 3 yeses checked
    add(50.05 + k * 0.25, pop(1.2 + k * 0.1, 0.8))
add(51.0, whoosh(0.9, 0.7, 300, 2500))           # car drives in
add(52.55, shimmer(1.0, 8, 0.8))                 # final shine
add(52.6, ding(0.6, 1568))
add(52.9, ding(0.45, 2349))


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
