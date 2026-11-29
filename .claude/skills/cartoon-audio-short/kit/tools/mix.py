#!/usr/bin/env python3
# Level-lock mix: music at 50% (-6 dB) of the voice's gated RMS; SFX at <=50% with peaks <= 0.7x voice peak.
import sys, subprocess, numpy as np, wave
SR = 48000
def load(p):
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', p, '-ac', '1', '-ar', str(SR), '-f', 'f32le', '-'], capture_output=True).stdout
    return np.frombuffer(raw, np.float32).astype(np.float64)
def gated_rms(x, blk=0.4, gate_db=-50):
    n = int(blk * SR); m = len(x) // n
    b = x[:m * n].reshape(m, n); r = np.sqrt((b ** 2).mean(1) + 1e-12)
    keep = 20 * np.log10(r) > gate_db
    rel = r[keep]; thr = np.sqrt((rel ** 2).mean()) * 10 ** (-20 / 20)
    keep2 = r > thr
    return np.sqrt((r[keep2] ** 2).mean())
db = lambda v: 20 * np.log10(v)
voice, music, sfx = (load(p) for p in sys.argv[1:4])
L = len(voice); music = np.pad(music, (0, max(0, L - len(music))))[:L]; sfx = np.pad(sfx, (0, max(0, L - len(sfx))))[:L]
vr, vp = gated_rms(voice), np.abs(voice).max()
gm = 0.5 * vr / gated_rms(music)
gs = min(0.5 * vr / gated_rms(sfx), 0.7 * vp / np.abs(sfx).max())
m2, s2 = music * gm, sfx * gs
print(f'voice gated RMS {db(vr):.1f} dBFS, peak {db(vp):.1f}')
print(f'music vs voice: {db(gated_rms(m2) / vr):+.1f} dB')
print(f'sfx   vs voice: {db(gated_rms(s2) / vr):+.1f} dB, sfx peak / voice peak {np.abs(s2).max() / vp:.2f}')
mix = voice + m2 + s2
pk = np.abs(mix).max()
if pk > 0.98: mix *= 0.98 / pk  # one linear gain only (ratios preserved)
with wave.open('mix.wav', 'wb') as w:
    w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((np.clip(mix, -1, 1) * 32767).astype(np.int16).tobytes())
print('wrote mix.wav')
