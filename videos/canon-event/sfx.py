"""EXAMPLE synthesized sound effects (no downloaded samples), from 'The Hidden Shine'.
REUSE: the sound generators (pop, tick, clink, cash, whoosh, shimmer, rise, ding, thud, ticks) and the mixer.
REPLACE: the cue sheet (the add(...) lines) and DUR to match your new video's visual events.

Usage: python sfx.py VOICE.mp3 VIDEO_IN.mp4 VIDEO_OUT.mp4
Writes sfx_stem.wav (effects only) and mix_voice_sfx.wav next to this script, then muxes.
"""
import os, subprocess, sys, wave
import numpy as np

SR = 44100
DUR = 72.5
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


# ------------------------------------------------------------------ cue sheet (seconds, sound) — canon-event
C = []
add = lambda t, s: C.append((t, s))

add(0.0, pop(0.9, 0.4))                           # test paper
add(1.75, thud(0.45))                             # F (pause)
add(2.42, pop(1.1, 0.35))                         # chat bubble
add(3.27, tick(0.15, 1800))                         # "read" (pause)
add(3.66, pop(1.0, 0.12))                         # calendar
add(4.3, whoosh(0.3, 0.35, 2500, 8000))           # crossed out
add(5.05, whoosh(0.4, 0.4))                       # pause: dim
add(7.68, pop(0.7, 0.25))                          # pot
add(8.62, whoosh(0.5, 0.35, 1500, 6000))          # steam hiss (pause)
add(9.14, whoosh(0.3, 0.4))                       # cut
add(10.14, whoosh(0.4, 0.35, 500, 3000))          # book opens
for st in (12.46, 13.42, 14.54):
    add(st, pop(0.85, 0.22))                      # PERMANENT / PERSONAL / EVERYWHERE
add(16.0, thud(0.5))                              # THE END (pause)
add(16.56, pop(1.0, 0.4))                         # SETBACK
add(19.0, whoosh(0.3, 0.35))                      # pause: branches
add(19.68, pop(0.9, 0.35))                        # bubble L
add(20.1, pop(1.15, 0.35))                        # bubble R
add(21.12, pop(0.7, 0.3))                         # GIVE UP
add(22.12, pop(1.2, 0.35))                        # KEEP GOING
add(22.66, whoosh(0.35, 0.45))                    # cut (pause)
for k in range(10):
    add(23.4 + k * 0.42 + 0.6, clink(0.8 + (k % 3) * 0.05, 0.12, 0.12))  # rejection letters land
add(24.9, tick(0.35, 2200))                       # pause
add(25.6, pop(0.8, 0.3))                          # I'M BAD AT THIS
add(26.78, pop(1.15, 0.35))                       # BAD DAY
add(27.36, whoosh(0.7, 0.3, 300, 2000))           # agent leaves
add(28.72, ding(0.3, 2093))                       # 2x
add(29.66, whoosh(0.35, 0.45))                    # cut (pause)
add(30.34, pop(1.0, 0.35))                        # SAME
add(31.36, whoosh(0.3, 0.35))                     # pause
add(31.72, pop(0.7, 0.35))                        # THE END book
add(32.0, pop(1.2, 0.2))                         # CHAPTER 2 book
add(32.98, whoosh(0.4, 0.45))                     # cut (pause)
add(33.7, shimmer(0.3, 4, 0.5))                   # stars
add(34.8, pop(0.9, 0.35))                         # 1:04 AM
add(36.34, whoosh(0.42, 0.45, 200, 1500))         # L falls
add(36.78, thud(0.3))                             # L lands (on "L", word end)
add(37.2, whoosh(0.3, 0.4))                       # cut (pause)
add(38.0, whoosh(1.0, 0.2, 1500, 6000))           # scroll
add(41.6, pop(0.8, 0.3))                          # WHY NOT ME?
add(42.7, whoosh(0.4, 0.45))                      # cut (pause)
add(43.3, rise(2.6, 0.2, 260, 520))               # story rises
add(43.76, pop(1.0, 0.3))                         # MAIN CHARACTER
add(46.5, rise(0.6, 0.35, 600, 180))              # everything goes to shit
add(47.5, thud(0.3))                            # bottom (pause)
add(48.4, pop(0.7, 0.3))                          # THE END?
add(49.0, rise(1.6, 0.25, 260, 700))              # story climbs again
add(50.22, ding(0.3, 2349))                       # CANON EVENT
add(51.0, shimmer(0.35, 5, 0.4))                  # pause
add(52.1, whoosh(0.35, 0.3, 1500, 6000))          # pencil in (pause)
C.extend((55.06 + k * 0.08, tick(0.2, 3400)) for k in range(12))     # writing
add(56.58, whoosh(0.3, 0.45, 2500, 8000))         # strike (pause)
C.extend((57.84 + k * 0.05, tick(0.18, 3400)) for k in range(12))
C.extend((59.02 + k * 0.05, tick(0.18, 3400)) for k in range(8))
C.extend((59.76 + k * 0.05, tick(0.18, 3400)) for k in range(12))
add(60.95, pop(1.0, 0.35))                        # TEMPORARY
add(61.85, pop(1.1, 0.2))                        # SPECIFIC
add(63.58, pop(1.2, 0.4))                         # FIXABLE
add(64.2, ding(0.2, 2093))                       # pause
for k in range(12):
    add(64.5 + k * 0.03, tick(0.2, 2000 + k * 60))  # chapters
add(65.46, thud(0.35))                            # bad chapter cracks
add(67.22, rise(0.5, 0.3, 300, 600))              # whole book lights up
add(68.14, whoosh(0.35, 0.45))                    # cut (pause)
add(68.62, pop(0.8, 0.35))                        # COOKED
add(69.3, whoosh(0.25, 0.4, 2500, 8000))          # strike
add(69.7, whoosh(0.3, 0.4))                       # pause: to the arc
add(70.04, pop(1.0, 0.35))                        # YOU ARE HERE
add(70.46, rise(1.2, 0.25, 300, 700))             # line climbs
add(71.5, shimmer(0.6, 6, 0.6))                  # after the last word
add(71.55, ding(0.45, 1568))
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
