"""EXAMPLE synthesized sound effects (no downloaded samples), from 'The Hidden Shine'.
REUSE: the sound generators (pop, tick, clink, cash, whoosh, shimmer, rise, ding, thud, ticks) and the mixer.
REPLACE: the cue sheet (the add(...) lines) and DUR to match your new video's visual events.

Usage: python sfx.py VOICE.mp3 VIDEO_IN.mp4 VIDEO_OUT.mp4
Writes sfx_stem.wav (effects only) and mix_voice_sfx.wav next to this script, then muxes.
"""
import os, subprocess, sys, wave
import numpy as np

SR = 44100
DUR = 73.0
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


def beep(vol=1.0, f=1000, d=0.12):
    t = T(d + 0.05)
    s = np.sin(2 * np.pi * f * t) * np.minimum(1, t / 0.004) * np.clip((d - t) / 0.02 + 1, 0, 1)
    return s * 0.35 * vol


def flatline(vol=1.0, f=1000, d=1.1):
    t = T(d)
    s = np.sin(2 * np.pi * f * t) * np.minimum(1, t / 0.01) * np.minimum(1, (d - t) / 0.35)
    return s * 0.3 * vol


# ------------------------------------------------------------------ cue sheet (seconds, sound) — gonna-die
C = []
add = lambda t, s: C.append((t, s))

for st in (0.14, 1.3):
    add(st, beep(0.35))                           # heart monitor
add(2.1, whoosh(0.3, 0.4))                        # cut (pause)
add(3.0, tick(0.3, 1500))                         # pause: sand
add(5.3, pop(0.8, 0.15))                          # PLANS card
add(5.96, whoosh(0.2, 0.2, 2500, 8000))           # plans struck
add(6.3, whoosh(0.4, 0.45))                       # cut (pause)
add(8.0, tick(0.3, 2200))                         # pause
add(8.88, pop(1.0, 0.15))                         # ~4,000 WEEKS
add(11.71, rise(1.3, 0.15, 300, 200))             # 20 years fill in
add(13.52, thud(0.45))                            # pause: GONE
add(14.3, whoosh(1.2, 0.2, 200, 1200))            # zoom into the empty weeks
add(15.5, whoosh(0.3, 0.4))                       # cut (pause)
add(17.46, pop(0.9, 0.15))                        # SOMEDAY
add(19.57, whoosh(0.2, 0.2, 2500, 8000))          # struck
add(19.86, whoosh(0.3, 0.4))                      # cut (pause)
add(22.4, tick(0.3, 3000))                        # pause: cursor blinks
add(24.36, tick(0.3, 3000))                       # pause
add(25.76, flatline(0.45, d=0.9))                 # flatline right after "die", into the pause
add(26.26, whoosh(0.3, 0.4))                      # cut (pause)
for j in range(4):
    add(28.08 + j * 0.1, pop(1.2, 0.1))           # HA HA bubbles
add(28.55, whoosh(0.4, 0.2, 2000, 6000))          # pause
add(30.4, whoosh(0.6, 0.15, 300, 1500))           # laughter fades like ghosts
add(30.76, whoosh(0.3, 0.4))                      # cut (pause)
add(32.72, tick(0.3, 1800))                       # pause: still loading
add(33.6, whoosh(0.3, 0.3))                       # to the deathbed
add(35.56, pop(0.8, 0.15))                        # I'M GLAD I WAITED
add(36.5, whoosh(0.3, 0.4, 2500, 8000))           # pause: struck
add(37.0, whoosh(0.3, 0.35))                      # cut (pause)
add(38.52, pop(1.0, 0.15))                        # REGRET
add(40.7, rise(1.0, 0.12, 400, 300))              # short-run line
add(44.56, rise(1.6, 0.15, 220, 520))             # lifetime: never-did line climbs
add(46.86, ding(0.3, 1760))                       # pause
add(47.7, whoosh(0.3, 0.15, 1500, 5000))          # crowd
add(49.7, whoosh(0.4, 0.3, 300, 1500))            # pause: crowd fades
add(51.06, pop(0.7, 0.15))                        # NEVER TRIED
add(51.56, thud(0.4))                             # pause
add(53.2, whoosh(0.3, 0.35))                      # pause
add(53.76, pop(0.8, 0.15))                        # DYING
add(55.1, whoosh(0.3, 0.3))                       # pause
add(56.98, whoosh(0.5, 0.15, 1500, 6000))         # paper falls
add(57.88, whoosh(0.5, 0.15, 600, 3000))          # unfolds
add(58.14, shimmer(0.3, 5, 0.4))                  # pause: THE DREAM
add(59.5, whoosh(0.3, 0.4))                       # cut (pause)
for st in (60.48, 61.65, 62.74, 64.0):
    add(st, pop(1.0, 0.15))                       # command icons
    add(st + 0.4, tick(0.3, 3000))                # checked
add(61.2, ding(0.2, 2093))
add(62.3, ding(0.2, 2349))
add(63.42, ding(0.2, 2637))
add(65.36, ding(0.3, 3136))                       # pause
C.extend((65.93 + k * 0.5, tick(0.3, 1500)) for k in range(6))   # stopwatch ticks
add(66.98, pop(0.7, 0.15))                        # pause button
add(67.3, thud(0.25))                             # doesn't work
add(68.1, whoosh(0.3, 0.35))                      # pause
for st, v in ((69.37, 0.25), (70.53, 0.2), (71.68, 0.15), (72.84, 0.35)):
    add(st, beep(v))                              # heart monitor: still alive (quieter under words)
add(70.44, rise(2.0, 0.12, 300, 600))             # weeks light up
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
