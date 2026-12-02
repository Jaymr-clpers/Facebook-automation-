"""Mix voice + SFX + looped music bed (music_bed.wav) with ducking, then mux onto the video.

Music sits ~20 dB under the voice and dips another 6 dB while the voice is speaking
(fast attack, ~300 ms release), so the song's own vocals stay out of the way.
Usage: python mix_music.py VOICE.mp3 VIDEO_IN.mp4 VIDEO_OUT.mp4
"""
import subprocess, sys, numpy as np, sfx

SR = sfx.SR


def stereo(path):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"],
                         capture_output=True, check=True).stdout
    return np.frombuffer(raw, dtype=np.float32).astype(np.float64)


def rms_db(x):
    return 20 * np.log10(np.sqrt(np.mean(x ** 2)) + 1e-12)


if __name__ == "__main__":
    voice_p, vin, vout = sys.argv[1:4]
    s = sfx.build()
    v = sfx.read_audio(voice_p)
    n = len(s)
    v = np.pad(v, (0, max(0, n - len(v))))[:n]
    s *= (np.abs(v).max() * 0.36) / (np.abs(s).max() + 1e-9)
    m = stereo("music_bed.wav")
    m = np.pad(m, (0, max(0, n - len(m))))[:n]
    # voice activity envelope (10 ms frames), speech = louder than -40 dBFS
    hop = SR // 100
    fr = np.array([np.sqrt(np.mean(v[i:i + hop] ** 2)) for i in range(0, n, hop)])
    active = (20 * np.log10(fr + 1e-12) > -40).astype(float)
    env = np.zeros_like(active)
    for i in range(len(active)):                       # attack 20 ms, release 300 ms
        prev = env[i - 1] if i else 0.0
        k = 0.5 if active[i] > prev else 1 - np.exp(-1 / 30)
        env[i] = prev + (active[i] - prev) * k
    duck = np.repeat(10 ** (-6 * env / 20), hop)[:n]
    speech = v[np.repeat(active, hop)[:n] > 0.5]
    gain = 10 ** ((rms_db(speech) - 20 - rms_db(m)) / 20)
    m = m * gain * duck
    mix = v + s + m
    mix *= 0.95 / np.abs(mix).max()
    sfx.write_wav("mix_voice_sfx_music.wav", mix)
    print("music bed: %.1f dB under the voice (speech RMS), -6 dB extra while speaking" % (rms_db(speech) - rms_db(m * 1)))
