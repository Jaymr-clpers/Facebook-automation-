"""Measure: in 0.25 s windows, SFX must stay below the voice while someone is speaking."""
import numpy as np, sfx
s = sfx.build()
v = sfx.read_audio("voiceover.mp3")
v = np.pad(v, (0, max(0, len(s) - len(v))))[:len(s)]
s *= (np.abs(v).max() * 0.36) / (np.abs(s).max() + 1e-9)
n = int(0.25 * sfx.SR)
db = lambda x: 20 * np.log10(np.sqrt(np.mean(x ** 2)) + 1e-9)
vpk = db(v[np.argmax(np.abs(v)) - n // 2:][:n])
bad = []
for i in range(0, len(s) - n, n):
    vd, sd = db(v[i:i + n]), db(s[i:i + n])
    if vd > -40 and sd > vd - 3:            # speaking and SFX within 3 dB of the voice
        bad.append((round(i / sfx.SR, 2), round(vd, 1), round(sd, 1)))
print("peak ratio sfx/voice dB:", round(20 * np.log10(np.abs(s).max() / np.abs(v).max()), 1))
print("windows where SFX >= voice-3dB during speech:", bad if bad else "none")
