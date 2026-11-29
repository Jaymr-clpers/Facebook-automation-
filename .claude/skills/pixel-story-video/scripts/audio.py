"""Chiptune soundtrack + SFX helpers, and the final mux.

Build music per video (see examples/*_audio.py):
    from audio import Track
    tr = Track(DUR)
    tr.loop(0, 23.7, bpm=92, mel=[440,0,523,440,392,0,349,392], bass=[73,73,65,58], drum=.04)   # one loop per mood section
    for t in label_times: tr.pop(t)            # tiny blip on every tag / caption
    tr.thud(32.1)                              # impacts
    tr.save("music.wav")
Then:  python audio.py mux frames vo.mp3 music.wav final.mp4
"""
import sys, wave, subprocess
import numpy as np

SR = 44100
class Track:
    def __init__(self, dur):
        self.dur = dur; self.A = np.zeros(int(SR * dur)); self.rng = np.random.default_rng(1)
    def tone(self, t0, f0, f1, dur, vol=.1, w="sq", dec=6):
        n = int(SR * dur); tt = np.arange(n) / SR; f = np.linspace(f0, f1, n); ph = 2 * np.pi * np.cumsum(f) / SR
        x = {"sq": np.sign(np.sin(ph)) * .6, "sin": np.sin(ph), "tri": 2 * np.abs(2 * (ph / (2 * np.pi) % 1) - 1) - 1}[w]
        s = int(t0 * SR); e = min(len(self.A), s + n)
        if e > s: self.A[s:e] += (x * vol * np.exp(-tt * dec))[:e - s]
    def noise(self, t0, dur, vol, dec=8):
        n = int(SR * dur); s = int(t0 * SR); e = min(len(self.A), s + n)
        if e > s: self.A[s:e] += (self.rng.standard_normal(n) * vol * np.exp(-np.arange(n) / SR * dec))[:e - s]
    def loop(self, a, b, bpm, mel, bass, vm=.02, vb=.04, w="sq", drum=0):
        st = 60 / bpm / 2; t = a; k = 0
        while t < b - .1:
            m = mel[k % len(mel)]
            if m: self.tone(t, m, m, st * .9, vm, w, 8)
            if k % 2 == 0: bb = bass[(k // 8) % len(bass)]; self.tone(t, bb, bb, st * 1.8, vb, "tri", 3)
            if drum and k % 4 == 0: self.noise(t, .07, drum, 40)
            t += st; k += 1
    def pop(self, t): self.tone(t, 880, 1320, .1, .04)
    def thud(self, t): self.tone(t, 80, 40, 1.0, .12, "sin", 3)
    def save(self, path="music.wav"):
        A = self.A.copy(); f = np.ones_like(A); f[-SR * 2:] = np.linspace(1, 0, SR * 2); A = np.clip(A * f, -1, 1)
        with wave.open(path, "wb") as w:
            w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((A * 30000).astype(np.int16).tobytes())

def mux(frames_dir, vo, music, out, music_vol=.5, vo_vol=1.4):
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-framerate", "30", "-i", f"{frames_dir}/%05d.png", "-i", vo, "-i", music,
                    "-filter_complex", f"[2:a]volume={music_vol}[m];[1:a]volume={vo_vol}[v];[v][m]amix=inputs=2:duration=longest:normalize=0,loudnorm=I=-14:TP=-1.5[a]",
                    "-map", "0:v", "-map", "[a]", "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-pix_fmt", "yuv420p",
                    "-c:a", "aac", "-b:a", "192k", "-shortest", out], check=True)
    print("wrote", out)

if __name__ == "__main__" and len(sys.argv) > 1 and sys.argv[1] == "mux":
    mux(*sys.argv[2:6])
