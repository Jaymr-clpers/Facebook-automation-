"""EXAMPLE synthesized sound effects (no downloaded samples), from 'The Hidden Shine'.
REUSE: the sound generators (pop, tick, clink, cash, whoosh, shimmer, rise, ding, thud, ticks) and the mixer.
REPLACE: the cue sheet (the add(...) lines) and DUR to match your new video's visual events.

Usage: python sfx.py VOICE.mp3 VIDEO_IN.mp4 VIDEO_OUT.mp4
Writes sfx_stem.wav (effects only) and mix_voice_sfx.wav next to this script, then muxes.
"""
import os, subprocess, sys, wave
import numpy as np

SR = 44100
DUR = 78.6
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


# ------------------------------------------------------------------ cue sheet (seconds, sound) — pay-later
C = []
add = lambda t, s: C.append((t, s))

add(0.0, whoosh(0.6, 0.6, 300, 2500))            # phone in
add(0.15, pop(0.9, 0.5))                          # bag
add(0.7, pop(1.1, 0.45))                          # PAY IN 4
add(1.3, pop(1.0, 0.55))                          # 4 x $24.99
add(1.9, pop(1.2, 0.4))                           # CONTINUE
add(3.32, ding(0.25, 2093))                       # ring on "nothing"
add(4.2, whoosh(0.35, 0.5))                       # cut
for k in range(4):                                # four pieces
    add(4.52 + k * 0.05, clink(1.0 + k * 0.04, 0.25, 0.18))
add(5.26, whoosh(0.5, 0.45, 400, 3000))           # pieces fly together
for k in range(4):
    add(5.6 + k * 0.12, clink(1.05 + k * 0.03, 0.3, 0.2))
C.extend(ticks(5.5, 6.55, 14, 0.3))               # $0 -> $99.96
add(7.45, cash(0.5))                               # "dollars" (pause)
add(8.24, whoosh(0.22, 0.6, 2500, 8000))          # chop
add(8.4, whoosh(0.4, 0.4, 300, 2000))             # pieces slide apart
for k in range(4):
    add(9.2 + k * 0.08, pop(1.15 + k * 0.05, 0.4))  # $24.99 tags
for k in range(3):
    add(10.9 + k * 0.05, tick(0.35, 2200))        # plus signs
add(11.45, pop(0.8, 0.45))                        # TOTAL ?
add(12.1, whoosh(0.4, 0.5, 300, 2500))            # later pieces drift (pause)
add(12.6, pop(0.9, 0.35))                         # LATER
add(13.2, pop(1.1, 0.5))                          # $24.99 TODAY
add(13.88, ding(0.25, 2349))                      # ring on today
add(15.4, whoosh(0.35, 0.5))                      # cut (pause)
add(15.9, whoosh(0.5, 0.35, 1500, 6000))          # card slides
add(16.6, ding(0.3, 2637))                        # reader beep
add(17.94, thud(0.35))                            # sting
add(17.96, pop(0.6, 0.3))
add(18.9, rise(0.8, 0.45, 220, 520))              # pain meter fills
add(19.9, pop(1.0, 0.5))                          # PAIN OF PAYING
add(21.15, whoosh(0.3, 0.5))                      # cut (pause)
add(21.86, pop(1.0, 0.35))                        # $99.96
add(22.56, whoosh(0.55, 0.45, 300, 2500))         # pushed to later
for k in range(3):
    add(22.7 + k * 0.1, clink(0.95 - k * 0.04, 0.25, 0.2))
add(24.22, rise(0.7, 0.5, 620, 200))              # pain drops
add(24.92, ding(0.25, 1760))
add(26.32, whoosh(0.3, 0.5))                      # cut to chart (pause)
add(28.54, tick(0.5, 1800))                       # marker
add(29.7, pop(1.0, 0.45))                         # FIRST PAY-LATER
add(31.2, rise(0.9, 0.5, 300, 700))               # spending steps up
add(32.38, pop(1.2, 0.5))                         # +$60 / WEEK
add(34.47, ding(0.2, 2637))                            # pause before "stayed up"
add(35.2, shimmer(0.35, 4, 0.3))                  # stays up
add(35.97, whoosh(0.3, 0.5))                      # cut (pause)
C.extend(ticks(36.4, 37.8, 7, 0.3, accel=False))  # calendar days
C.extend(ticks(36.5, 38.2, 12, 0.2))              # balance drains
add(38.58, thud(0.9))                             # wallet opens: empty
add(39.42, whoosh(0.3, 0.5))                      # cut (pause)
add(39.7, shimmer(0.4, 5, 0.5))                   # stars
add(39.98, pop(0.9, 0.45))                        # 1:12 AM
add(41.26, whoosh(0.5, 0.3, 1500, 6000))          # scroll speeds up
for k in range(3):
    add(42.2 + k * 0.3, pop(1.2 + k * 0.08, 0.4))   # items into cart
add(43.3, whoosh(0.3, 0.5))                       # cut (pause)
for k, st in enumerate((43.6, 44.7, 45.2)):
    add(st, pop(1.0 + k * 0.1, 0.45))             # app tiles
for k in range(9):
    add(46.3 + k * 0.13 + 0.5, clink(1.0 + (k % 3) * 0.06, 0.2, 0.18))  # coins land
add(47.4, pop(0.7, 0.4))                          # ?
add(48.05, whoosh(0.3, 0.5))                      # cut (pause)
add(48.3, pop(0.9, 0.4))                          # PERSONAL FAILURE
add(49.2, whoosh(0.25, 0.5, 2000, 7000))          # strike-through
add(49.85, whoosh(0.3, 0.5))                      # cut (pause)
add(51.96, shimmer(0.35, 4, 0.3))                 # designed
add(52.6, whoosh(1.0, 0.3, 200, 1500))            # slow push down to the total
add(54.0, ding(0.3, 1568))                        # ring on total
add(55.3, whoosh(0.3, 0.45))                      # cut
add(57.6, pop(1.0, 0.4))                          # item in cart
add(58.62, pop(1.1, 0.45))                        # 4 x $24.99
add(59.4, pop(0.9, 0.25))                          # calculator
for st in (59.7, 60.0, 60.32):
    add(st, tick(0.5, 2800))                      # key presses
add(60.95, ding(0.25, 2093))                      # = 99.96 (pause)
add(61.2, whoosh(0.4, 0.35))
for k in range(4):
    add(61.5 + k * 0.1, clink(1.0 + k * 0.04, 0.3, 0.2))  # pieces snap back
add(61.95, pop(1.0, 0.45))                        # $99.96
add(62.45, pop(0.85, 0.18))                       # person
add(63.2, pop(1.15, 0.45))                        # speech bubble
add(64.55, whoosh(0.3, 0.5))                      # cut (pause)
add(65.62, tick(0.6, 3000))                       # NO
for k in range(4):
    add(66.38 + k * 0.07, pop(1.2 + k * 0.05, 0.3))
add(67.34, shimmer(0.35, 5, 0.4))                 # "magically"
add(67.9, rise(0.5, 0.35, 500, 200))              # sparkle fizzles
add(68.46, pop(0.9, 0.45))                        # = $99.96
add(68.98, whoosh(0.3, 0.5))                      # cut (pause)
add(69.98, thud(0.7))                             # SAVED $0.00
add(70.48, whoosh(0.3, 0.45))                     # pause
for k in range(4):
    add(71.0 + k * 0.22, pop(0.65, 0.2))         # stings spread out
add(72.67, whoosh(0.3, 0.5))                      # cut (pause)
add(73.88, whoosh(0.25, 0.5, 2500, 8000))         # slicing
add(74.42, whoosh(0.5, 0.4, 400, 3000))           # slices spread
add(75.3, whoosh(0.35, 0.55, 300, 2500))          # pause: slices rush back
for k in range(8):
    add(75.7 + k * 0.04, clink(0.9 + k * 0.02, 0.2, 0.15))
add(76.16, thud(0.35))                             # DEBT
add(77.75, ding(0.5, 1046))                       # final hit after the last word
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
