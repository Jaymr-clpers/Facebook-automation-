"""Measure: in 0.25 s windows that overlap a spoken word (words.json) and where the voice is audible (> -38 dB),
SFX must be quieter than the voice."""
import json, numpy as np, sfx
s = sfx.build()
v = sfx.read_audio("voiceover.mp3")
v = np.pad(v, (0, max(0, len(s) - len(v))))[:len(s)]
s *= (np.abs(v).max() * 0.36) / (np.abs(s).max() + 1e-9)
W = json.load(open("words.json"))
n = int(0.25 * sfx.SR)
db = lambda x: 20 * np.log10(np.sqrt(np.mean(x ** 2)) + 1e-9)
bad = []
for i in range(0, len(s) - n, n):
    a, b = i / sfx.SR, (i + n) / sfx.SR
    if not any(min(b, e) - max(a, st) > 0.08 for st, e, _ in W):
        continue
    vd, sd = db(v[i:i + n]), db(s[i:i + n])
    if vd > -38 and sd > vd:
        bad.append((round(a, 2), round(vd, 1), round(sd, 1)))
print("peak ratio sfx/voice dB:", round(20 * np.log10(np.abs(s).max() / np.abs(v).max()), 1))
print("speech windows where SFX is louder than the voice:", bad if bad else "none")
