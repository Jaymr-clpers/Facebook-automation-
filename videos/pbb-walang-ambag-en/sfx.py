"""EXAMPLE synthesized sound effects (no downloaded samples), from 'The Hidden Shine'.
REUSE: the sound generators (pop, tick, clink, cash, whoosh, shimmer, rise, ding, thud, ticks) and the mixer.
REPLACE: the cue sheet (the add(...) lines) and DUR to match your new video's visual events.

Usage: python sfx.py VOICE.mp3 VIDEO_IN.mp4 VIDEO_OUT.mp4
Writes sfx_stem.wav (effects only) and mix_voice_sfx.wav next to this script, then muxes.
"""
import os, subprocess, sys, wave
import numpy as np

SR = 44100
DUR = 59.7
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


# ------------------------------------------------------------------ cue sheet (seconds, sound) — pbb-walang-ambag
C = []
add = lambda t, s: C.append((t, s))

add(0.75, whoosh(0.5, 0.3))                       # pause after "Isipin mo"
add(1.82, whoosh(0.45, 0.15, 200, 1200))          # medal drops
add(2.3, clink(0.6, 0.25, 0.5))                   # medal lands
add(3.02, thud(0.3))                              # pause
add(3.36, pop(0.7, 0.15))                         # PINAKA WALANG AMBAG
for i in range(8):
    add(4.92 + i * 0.09, pop(1.2 + (i % 3) * 0.08, 0.1))   # eyes: the whole country
add(6.05, whoosh(0.5, 0.4))                       # cut (pause)
add(7.58, pop(1.0, 0.15))                         # DANIELA STRANNER
add(8.6, whoosh(0.5, 0.12, 300, 1500))            # the house
add(9.38, pop(1.1, 0.15))                         # PBB COLLAB 3.0
add(11.15, whoosh(0.4, 0.4))                      # cut (pause)
for k in range(3):
    add(12.9 + k * 0.2, pop(1.2 + k * 0.06, 0.12))  # SOLD tags
add(13.66, whoosh(0.3, 0.35))                     # pause: to the vote
for k in range(6):
    add(14.1 + k * 0.22 + 0.4, tick(0.15, 2200))  # ballots drop
add(15.62, tick(0.2, 2600))                       # pause
add(17.38, thud(0.35))                            # pause: the verdict
add(17.82, pop(0.6, 0.15))                        # PINAKA WALANG AMBAG
add(19.15, whoosh(0.4, 0.35))                     # cut (pause)
add(20.4, clink(0.6, 0.2, 0.5))                   # medals put on
add(20.55, clink(0.65, 0.18, 0.5))
add(21.45, whoosh(0.6, 0.35, 200, 1200))          # cut (pause): confession room
add(23.32, ding(0.12, 1318))                      # tear
add(24.34, ding(0.2, 1174))                       # pause
add(28.7, thud(0.3))                              # the weight
add(29.5, whoosh(0.6, 0.35, 200, 1200))           # pause: to family
add(31.35, tick(0.2, 1800))                       # pause
add(31.94, pop(0.8, 0.12))                        # family
add(32.6, whoosh(0.4, 0.25))                      # pause
add(35.88, pop(1.0, 0.15))                        # PROUD?
add(36.96, whoosh(0.5, 0.35))                     # cut (pause): Kuya
add(39.08, ding(0.15, 1568))                      # Kuya's statement
add(40.45, whoosh(0.4, 0.35))                     # cut (pause): Nene
add(41.72, shimmer(0.15, 4, 0.4))                 # trophy
add(42.46, pop(1.0, 0.12))                        # NENE TAMAYO
add(44.06, whoosh(0.35, 0.35))                    # cut (pause)
add(44.92, pop(1.2, 0.15))                        # TASK
add(45.44, pop(0.6, 0.15))                        # PUBLIC SHAMING
add(46.2, thud(0.3))                              # pause
add(47.65, whoosh(0.3, 0.3))                      # pause
add(48.16, pop(1.2, 0.12))                        # FEEDBACK
add(48.98, rise(0.5, 0.1, 400, 700))              # arrow to the task
add(51.02, whoosh(0.4, 0.3))                      # pause
add(51.7, pop(0.6, 0.12))                         # SHAMING
add(52.46, rise(0.5, 0.1, 500, 250))              # arrow to the person
add(54.08, whoosh(0.4, 0.4))                      # cut (pause)
add(56.95, tick(0.2, 3000))                       # pause: cursor
add(58.83, pop(1.2, 0.15))                        # TUMULONG
add(59.78, tick(0.2, 2600))                       # pause
add(60.08, pop(0.6, 0.15))                        # DAGDAG BIGAT
add(60.98, thud(0.3))                             # the weight lands
add(61.4, whoosh(0.5, 0.35))                      # cut (pause)
add(63.04, whoosh(0.6, 0.15, 1500, 6000))         # medal flips
add(63.48, shimmer(0.35, 6, 0.4))                 # pause: MAY AMBAG
add(65.58, ding(0.45, 1568))                      # after the last word

# --- English version: the Tagalog cue sheet above is in Tagalog-scene time; map it onto the English voice
import render as _r
C = [(float(np.interp(t, _r.WARP_TL, _r.WARP_EN)), snd) for (t, snd) in C]
# two cues that land on English words: halve them
C = [(t, snd * 0.5 if (abs(t - 1.40) < 0.2 or abs(t - 55.95) < 0.15) else snd) for (t, snd) in C]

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
