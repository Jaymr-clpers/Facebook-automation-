"""Word-level alignment of a voiceover to its script (no model download needed).

Usage:  python align.py vo.mp3 script.txt
  script.txt: one sentence per line (the exact voiceover text).
Writes: timing.json    [[start_seconds, sentence], ...]
        wordtimes.json {word: [start_seconds, ...]}  (lower-case words)
Needs:  pip install pocketsphinx  (bundles its English model) + ffmpeg.
Numbers: spell them out the way they are spoken (see NUMBER_WORDS) or they are skipped.
"""
import sys, re, json, subprocess
from pocketsphinx import Decoder

NUMBER_WORDS = {  # extend per script: digits -> spoken words
    "1218": "twelve eighteen", "1162": "eleven sixty two", "1206": "twelve oh six", "450": "four hundred fifty",
}

def main(vo, script):
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", vo, "-ac", "1", "-ar", "16000", "-f", "s16le", "vo.raw"], check=True)
    d = Decoder(samprate=16000, bestpath=False)
    S = [l.strip() for l in open(script, encoding="utf-8") if l.strip()]
    def norm(s):
        s = s.lower().replace("’", "'").replace("ü", "u").replace("ö", "o")
        for k, v in NUMBER_WORDS.items(): s = s.replace(k, v)
        return [w for w in re.findall(r"[a-z']+", s) if d.lookup_word(w)]   # drop out-of-vocabulary words
    words = [w for s in S for w in norm(s)]
    d.set_align_text(" ".join(words)); raw = open("vo.raw", "rb").read()
    d.start_utt(); d.process_raw(raw, full_utt=True); d.end_utt()
    d.set_alignment(); d.start_utt(); d.process_raw(raw, full_utt=True); d.end_utt()
    al = [(re.sub(r"\(\d+\)", "", w.name), w.start / 100) for w in d.get_alignment() if w.name not in ("<sil>", "<s>", "</s>")]
    i = 0; out = []; W = {}
    for s in S:
        out.append((al[min(i, len(al) - 1)][1], s))
        for w in norm(s):
            for j in range(i, min(i + 5, len(al))):
                if al[j][0] == w: i = j + 1; W.setdefault(w, []).append(al[j][1]); break
    json.dump(out, open("timing.json", "w"), indent=0); json.dump(W, open("wordtimes.json", "w"))
    for t, s in out: print(f"{t:7.2f}  {s[:70]}")

if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
