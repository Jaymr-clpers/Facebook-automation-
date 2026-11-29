import sys, re, os
sys.path.insert(0, os.path.expanduser("~/.claude/skills/pixel-story-video/scripts"))
from audio import Track
DUR = 158.27
tr = Track(DUR)
tr.loop(0, 17.48, 72, [294, 0, 349, 0, 330, 0, 262, 0], [73, 73, 65, 69], vm=.014, w="tri", drum=.02)          # cold open: grim
tr.loop(17.48, 41.57, 92, [392, 440, 523, 0, 440, 392, 330, 0], [98, 87, 110, 98], vm=.016, w="tri")          # origins
tr.loop(41.57, 62.25, 120, [523, 587, 659, 587, 523, 659, 784, 0], [131, 110, 98, 131], vm=.02, drum=.05)     # rise of the boy general
tr.loop(62.25, 72.44, 104, [659, 0, 784, 659, 587, 0, 523, 587], [131, 98, 110, 87], vm=.016, w="tri")        # charmer
tr.loop(72.44, 91.97, 96, [294, 311, 294, 0, 262, 247, 262, 0], [73, 69, 65, 62], vm=.017, drum=.05)          # americans / chase
tr.loop(91.97, 113.92, 132, [440, 0, 440, 523, 494, 0, 440, 392], [110, 110, 98, 87], vm=.018, drum=.07)      # battle at tirad
tr.loop(113.92, 125.58, 112, [294, 0, 311, 294, 0, 262, 0, 247], [73, 65, 62, 58], vm=.016, drum=.06)         # betrayal & fall
tr.loop(125.58, 140.4, 60, [294, 0, 262, 0, 247, 0, 220, 0], [73, 65, 62, 55], vm=.012, w="tri")              # death & burial
tr.loop(140.4, 153.32, 80, [392, 0, 440, 494, 523, 0, 494, 440], [98, 110, 87, 98], vm=.014, w="tri")         # legacy
tr.loop(153.32, DUR, 66, [523, 0, 494, 0, 440, 0, 392, 0], [131, 110, 98, 98], vm=.012, w="tri")              # question
src = open("video.py").read()
for t in sorted(set(float(x) for x in re.findall(r"after\(T, ([0-9.]+)", src))): tr.pop(t)
for t in (46.98, 105.54, 123.77, 145.48): tr.thud(t)
for t in [x / 10 for x in range(1063, 1100, 4)]: tr.noise(t, .05, .05, 50)     # rifle crackle at the pass
for t in (120.18, 120.43, 120.68, 121.5, 121.75, 122.0): tr.noise(t, .06, .06, 45)
tr.save("music.wav")
