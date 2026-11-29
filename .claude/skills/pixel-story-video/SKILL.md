---
name: pixel-story-video
description: Turn a voiceover + script into a narrated retro pixel-art story video (side-scroller look, pop-in grassy label tags, big outlined captions, chiptune music), all drawn in code. Use when the user sends a script/voiceover for "this style", asks for a pixel-art explainer, history story or self-improvement video in this format, or asks to design characters for one.
---

# Pixel Story Video

Narrated 2D pixel-art videos drawn entirely in Python (PIL + numpy + ffmpeg). No AI image/video generators.
Look: 384×216 pixel canvas upscaled ×5 (nearest) to 1920×1080, 30 fps. Banded dithered skies, puffy clouds,
outlined chunky sprites, pop-in labels with a grass top (`tag`), big yellow outlined captions (`caption`),
speech bubbles, obstacles/feelings turned into little creatures, chiptune soundtrack under the voiceover.

## Workflow (always in this order)

### 1. Intake
- Copy the voiceover to a project folder (`vo.mp3`), get its length: `ffprobe -v error -show_entries format=duration -of csv=p=0 vo.mp3`.
- Save the script as `script.txt`, **one sentence per line**, exactly as spoken.

### 2. Character design FIRST — get approval before animating
- List every character, creature and prop the script needs.
- Write `cast.py` for the project. Start from the closest library in `casts/`:
  - `troy_greeks_trojans.py` – ancient soldiers, citizens, wooden horse, ship, city wall + gate
  - `mongols_khwarazm.py` – parametric `person()` (robe, hat: mongol/turban/crown/spike/boqta/braids, beard, child, gear: bow/sword/scimitar/scroll/basket/collar), horse, rider, camel, ger, walled city, throne
  - `modern_self_improvement.py` – modern `you()` in hoodie/pajamas/running outfits with moods, feeling-creatures (task note, guilt, embarrassment, argument, excuse imp), bed, alarm, phone, laptop, car, sink, shoes, envelope
- Every draw fn has the signature `fn(d, x, y, pose="idle", frame=0)` with **feet at (x, y)**, ~28 px tall, 1-px dark outline `K`.
  Give each character idle / walk (2 frames) / one action pose. Use distinct colour families per side/faction.
- Characters are always **original designs**. Real historical people are fine; copyrighted characters are not (make an original stand-in).
- Render a **cast sheet PNG** (each character in its poses at ×3, props, labels) — see `if __name__ == "__main__"` in the cast files and `examples/*_cast_sheet.png`. Check it visually for overlaps/clipping, send it, and **wait for approval**.

### 3. Timing
- `pip install --break-system-packages pocketsphinx` (bundles its English model; Whisper/HF downloads are often blocked).
- `python scripts/align.py vo.mp3 script.txt` → `timing.json` (sentence starts) and `wordtimes.json` (per-word starts).
  Spell digits out in `NUMBER_WORDS` the way the narrator says them. Rare names are skipped — that's fine.
- Fallback if alignment fails: `ffmpeg -i vo.mp3 -af silencedetect=noise=-35dB:d=0.3 -f null -` and snap sentences to pauses.

### 4. Shot list + scene code
- One scene per 1–3 sentences (≈ one every 4–8 s; a 90 s VO ≈ 14 scenes, 3 min ≈ 28).
- Write `video.py`:
  ```python
  import sys; sys.path.insert(0, "<skill>/scripts")
  from engine import *          # W,H,put,put_prop,tag,caption,bubble,backdrop,ground,SKIES,ease,lerp,run_video
  from cast import *
  def after(T, t0, k=3): return (T - t0) * k if T > t0 else 0     # pop-in progress
  def s_intro(img, t, T): ...   # t = time in scene, T = global time (use T for word cues)
  SCENES = [(0.0, s_intro), (10.62, s_next), ...]                 # starts from timing.json
  if __name__ == "__main__": run_video(SCENES, DUR)
  ```
- Scene recipe: background (sky/room/map/parchment) → props (`put_prop`) → characters (`put`, `s=2` for close-ups,
  `flip=True` to face left, `rot=90` for lying/fallen, `tint=(k,(r,g,b))` for night/silhouette) → overlays →
  **labels fire on the exact word time** from `wordtimes.json`: `tag(d, x, y, "SILVER", "done", after(T, 14.21))`.
  Tag kinds: `done` (green check), `lock` (padlock), `bad` (red warning), `plain`, `night`.
  Captions: 1–5 words, `caption(d, "GONE.", after(T, 15.24), y=12)`; red `(255,90,80)` for danger, green `(140,230,120)` for wins.
- Make motion constant: walking cycles `int(T*6)%2`, camera pans (`camx = t*speed`), bobbing creatures, counters that tick up, things that fill/fade.
- Keep violence non-graphic (red flash, figure falls/fades). Every frame must be a pure function of `n` (no state between frames) because rendering runs in parallel.
- See `examples/` for three complete videos (Troy 90 s, Genghis Khan 193 s, Start Today 110 s).

### 5. Stills QC
- `python video.py stills 4 12.5 20 ...` (one time per scene) → `stills.png` contact sheet. Look at it.
  Fix: text overlapping text/characters, things off-screen, clipped signs, characters floating or standing in water,
  unreadable dark scenes. Re-check until clean.

### 6. Render + sound + mux
- `python video.py` → `frames/` (fast: ~10–20 s per minute of video).
- Soundtrack: copy `examples/*_audio.py` or use `scripts/audio.py` `Track`: one `loop()` per mood section
  (calm / tense / festive / heavy / hopeful), `pop()` on every label time, `thud()` on impacts, alarm/ping/hoof SFX as needed.
- `python scripts/audio.py mux frames vo.mp3 music.wav final.mp4` (VO ×1.4, music ×0.5, loudnorm −14 LUFS).
- Spot-check 4–6 frames of the final MP4 and its duration, then send the file with a one-line summary of the scenes.

## Options
- 9:16 Shorts: set `W, H = 216, 384` in engine.py and re-lay out scenes (captions higher, characters centred).
- 4K: `SCALE = 10`.
- If the script ends mid-thought, fade out on the last beat and offer to continue with part 2 using the same cast.
