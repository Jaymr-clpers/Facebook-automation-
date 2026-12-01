"""EXAMPLE synthesized sound effects (no downloaded samples), from 'The Hidden Shine'.
REUSE: the sound generators (pop, tick, clink, cash, whoosh, shimmer, rise, ding, thud, ticks) and the mixer.
REPLACE: the cue sheet (the add(...) lines) and DUR to match your new video's visual events.

Usage: python sfx.py VOICE.mp3 VIDEO_IN.mp4 VIDEO_OUT.mp4
Writes sfx_stem.wav (effects only) and mix_voice_sfx.wav next to this script, then muxes.
"""
import os, subprocess, sys, wave
import numpy as np

SR = 44100
DUR = 79.8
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


# ------------------------------------------------------------------ cue sheet (seconds, sound) — doubters
C = []
add = lambda t, s: C.append((t, s))

add(0.0, whoosh(0.6, 0.4, 200, 1500))             # open
for i in range(4):
    add(0.36 + i * 0.06, pop(0.8 + i * 0.05, 0.12))   # doubter bubbles
add(1.76, thud(0.3))                              # RIGHT stamp lands (with the visual)
add(1.78, pop(1.0, 0.15))
add(3.88, whoosh(0.2, 0.3))                       # pause
C.extend((4.3 + k * 0.06, tick(0.15, 3400)) for k in range(20))   # receipt prints
add(5.5, whoosh(0.3, 0.45))                       # cut (pause)
# --- contrast cards: each CORRECT stamp lands in the pause after the punchline
for (said, stamp) in [(5.97, 7.36), (8.38, 10.72), (12.32, 17.36), (18.34, 22.9), (23.87, 27.14), (28.13, 32.82)]:
    add(said, pop(0.85, 0.15))                    # THEY SAID pill
    add(stamp, thud(0.28))                        # CORRECT stamp (with the visual)
    add(stamp + 0.02, ding(0.13, 2093))           # tally +1
add(6.62, whoosh(0.4, 0.15, 200, 1200))           # flag
for k in range(7):
    add(9.3 + k * 0.35, pop(1.2 + (k % 3) * 0.1, 0.1))   # blah bubbles
for j in range(4):
    add(15.18 + j * 0.12, tick(0.18, 2600))       # half-finished files
add(16.02, whoosh(0.4, 0.15, 200, 1200))          # graveyard
add(19.62, whoosh(0.2, 0.15, 1500, 5000))         # wallet opens
add(21.9, whoosh(0.8, 0.12, 1500, 5000))          # gas money passes to mom
C.extend(ticks(25.96, 26.96, 18, 0.18))           # Monday counter
for j in range(3):
    add(32.5 + j * 0.12, whoosh(0.18, 0.2, 2500, 8000))  # three sports crossed out
add(34.0, whoosh(0.3, 0.4))                       # cut (pause)
for j in range(6):
    add(37.26 + j * 0.35 + 0.3, thud(0.18))       # blocks stack
add(40.2, whoosh(0.4, 0.4, 200, 1200))            # pause: everything goes quiet
add(42.0, tick(0.25, 1800))                       # pause
add(44.3, whoosh(0.35, 0.35))                     # pause: forecast card
add(47.65, whoosh(0.25, 0.25, 2500, 8000))        # forecast busted
add(48.8, shimmer(0.4, 5, 0.5))                   # sun comes out (on "day")
add(49.3, whoosh(0.35, 0.4))                      # cut (pause)
add(51.68, whoosh(0.8, 0.12, 300, 1500))          # ghost walks
add(52.66, thud(0.25))                            # quits at week two
add(55.3, rise(0.4, 0.15, 400, 180))              # folds
add(55.75, whoosh(0.3, 0.45))                     # cut (pause)
add(56.2, pop(0.8, 0.2))                          # scoreboard
for st in (58.75, 61.0, 63.54):
    add(st, tick(0.3, 3000))                      # checkbox
    add(st + 0.02, ding(0.13, 2349))              # YOU score +1
add(64.05, whoosh(0.3, 0.3, 300, 2000))           # pause: empty bleachers
add(66.8, whoosh(0.4, 0.4))                       # cut (pause)
add(67.98, whoosh(0.5, 0.15, 600, 3000))          # bubbles go empty
add(69.6, whoosh(0.5, 0.3, 200, 1200))            # pause: doubters fade into silence
add(71.4, shimmer(0.3, 6, 0.6))                   # trophy
add(72.0, ding(0.45, 1568))                       # pause: trophy rings out
add(73.15, whoosh(0.3, 0.4))                      # pause: callback
add(75.12, thud(0.28))                            # RIGHT stamp (with the visual)
add(76.56, whoosh(0.25, 0.3, 2500, 8000))         # flips to LIARS
add(77.3, cash(0.5))                              # pause: LIARS lands
add(78.6, thud(0.6))                              # after "wrong": PROVE ME WRONG
add(78.62, ding(0.4, 1046))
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
