#!/usr/bin/env python3
# timing.py voice.wav script.txt --out work  -> work/words.json, work/phrases.json (frames at 30 fps)
# Uses faster-whisper word timestamps (pip install faster-whisper scipy). Audio is decoded with ffmpeg to numpy.
import sys, json, re, os, subprocess, numpy as np
voice = sys.argv[1]; out = sys.argv[sys.argv.index('--out') + 1] if '--out' in sys.argv else 'work'
os.makedirs(out, exist_ok=True)
from faster_whisper import WhisperModel
a = np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-i', voice, '-ac', '1', '-ar', '16000', '-f', 'f32le', '-'], capture_output=True).stdout, np.float32)
segs, _ = WhisperModel('small.en', device='cpu', compute_type='int8').transcribe(a, word_timestamps=True, language='en')
words = [[w.word.strip(), round(w.start, 3), round(w.end, 3)] for s in segs for w in s.words]
json.dump(words, open(f'{out}/words.json', 'w'))
ph, cur = [], []
for w in words:
    cur.append(w)
    if re.search(r'[.?!]$', w[0]):
        ph.append({'text': ' '.join(x[0] for x in cur), 'f0': round(cur[0][1] * 30), 'f1': round(cur[-1][2] * 30)}); cur = []
if cur: ph.append({'text': ' '.join(x[0] for x in cur), 'f0': round(cur[0][1] * 30), 'f1': round(cur[-1][2] * 30)})
json.dump(ph, open(f'{out}/phrases.json', 'w'), indent=0)
dur = float(subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', voice], capture_output=True, text=True).stdout)
for i, p in enumerate(ph): print(i, p['f0'], p['f1'], p['text'])
print('word frames:', ' '.join(f"{w[0]}@{round(w[1]*30)}" for w in words))
print('total frames', round(dur * 30))
