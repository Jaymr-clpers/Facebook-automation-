---
name: psychology-reel
description: Make faceless 9:16 business-psychology reels (sales tricks, why people buy, money behaviour) in a monochrome motion-graphics style. Writes the script, waits for the user's voiceover, then renders the MP4 with word-by-word captions, camera zooms, highlight rings, spotlights, synthesized sound effects, and a Suno background-music prompt.
---

# Psychology Reel — script to finished video

Use this skill when someone wants a short vertical explainer about **business or consumer psychology**: why sales tricks work, why people buy, why people spend even with little money, pricing tricks, and similar topics. The video style is a black screen, white line drawings, captions that appear word by word at the top, and smooth camera moves.

Files in this folder:
- `templates/render_example.py`: a complete working renderer from a finished reel. Reuse its engine (canvas, assets, captions, camera, highlights) and write new scene functions for each new topic.
- `templates/sfx_example.py`: synthesized sound effects (pop, coin, cash register, whoosh, tick, sparkle, rise, ding, thud) with a cue sheet and a voice mixer. No downloaded samples are needed.
- `templates/bgm-prompt.md`: the Suno prompt template.

---

## Workflow (stop where marked and wait for the user)

1. **Topic.** If no topic is given, offer 8–10 ideas (see the topic bank below). Each idea needs a one-line hook and the psychology behind it. **Stop and wait for a pick.**
2. **Script.** Write it with the structure below and save `outputs/<slug>/script.md`. Include a narration-only block to paste into ElevenLabs, a scene plan, voice direction and a claims table. **Stop. The user records the voiceover.**
3. **Measure the voiceover.** Get the duration and the pauses between phrases (see *Timing*). Map every phrase of the script to its start and end times. The real audio always wins over the script's target times.
4. **Scene plan + render code.** Copy `templates/render_example.py` to `outputs/<slug>/render.py`. Keep the engine and replace `SEGS`, `GROUPS`, the scene functions, `SCENES`, `CAM_KEYS` and `HIGHLIGHTS`.
5. **Preview stills.** Render about 20 stills across the timeline and put them in a contact sheet. Check for overlaps, clipping, text running into the caption zone, empty frames between scenes, and numbers that are too small to read. Fix them before the full render.
6. **Full render** with the voiceover, as `<slug>.mp4`.
7. **Sound effects.** Copy `templates/sfx_example.py`, rewrite the cue sheet so it matches the new visual events, mix it under the voice, and save `<slug>_sfx.mp4`. Check that no effect is louder than the voice during speech.
8. **Background music prompt.** Fill in `templates/bgm-prompt.md` for this video's mood and timeline. When the user sends the Suno track, mix it in (see *Mixing*).

Never claim something was rendered, heard or checked unless you actually did it. You cannot hear audio, so say that level and sync checks are measurements, and ask the user to listen once.

---

## Script structure: "The Psychology Trick" (about 55–60 s, 140–160 spoken words)

| Beat | Time | Job |
|---|---|---|
| 1. Hook | 0–4 s | A moment the viewer has lived ("Ever bought something you couldn't afford…?") |
| 2. The trick | 4–13 s | Name what the seller is really doing, in plain words |
| 3. Why the brain falls for it | 13–27 s | The bias or emotion behind it, plus **one** real, sourced study or fact |
| 4. When it hits hardest | 27–38 s | The situations that make it stronger (stress, tiredness, money pressure, emotions) |
| 5. The twist | 38–45 s | Reframe: it's not a personal failure, the system is designed this way |
| 6. Defense + close | 45–58 s | One simple thing to try this week, and a memorable last line |

Writing rules:
- Calm, spoken English. Short sentences, concrete verbs, contractions. No greetings, no "follow for more", no copied creator lines.
- Write numbers and money the way they're spoken ("four ninety-nine", "twice as much").
- Mark caption emphasis in the scene plan. Use `^word` for BIG CAPS (1–2 per scene at most) and `*word*` for *italic serif*.
- **Ethics:** explain tricks so viewers can protect themselves. Never teach dark patterns or deceptive pricing. Never shame or stereotype people with low income.
- **Evidence:** every research claim gets a row in the claims table with author, year and publication. Use careful wording ("up to", "can", "often"). If you couldn't verify a source online, say so. Don't invent studies.

### Topic bank
Pain of paying (card vs cash, buy-now-pay-later) · payment splitting ("4 easy payments") · scarcity and money stress (tunneling) · free-shipping thresholds · decoy / middle option · left-digit pricing ($9.99) · fake urgency and countdowns · checkout-aisle impulse buys · free trials and defaults · retail therapy and mood · anchoring with "was $199" · bundles and "buy 2 get 1" · loyalty points as fake money · social proof ("1,000 people bought this").

---

## Visual style (keep it the same in every video)

- **Canvas:** 1080×1920, 30 fps, pure black background. Everything is grayscale: white = focus, gray 0.25–0.45 = dimmed/secondary.
- **Drawings:** simple flat line icons with a 5 px stroke and rounded ends. People are faceless: a filled circle head and a rounded-rect body. Objects are outlines with black fill so overlaps read cleanly.
- **Layout:** the caption zone is y 230–400. The graphics area is y ≈ 520–1300, with a ground line at **y = 1260** (gray 0.35). Keep the bottom 20% (y > 1530) empty for platform buttons. The small "illustrative" or source label sits at y ≈ 1490 and is drawn in screen space so zooms don't crop it.
- **Captions:** Segoe UI Bold 60 px, centered, max width 900. Each word blurs in (9 px blur → sharp, 0.24 s, rising 10 px). The caption blurs out over 0.16 s before the next one. `^BIG` words are 96 px caps that pop in from 1.35× scale. `*italic*` words use Georgia Italic 66 px.
- **Price tags / labels:** white rounded pills with black bold text. Outline pills are for negatives ("−$7") or secondary options.
- **Counters:** a small letter-spaced gray label above a big bold number that counts up with ease-out.
- **Glow:** a whole-frame bloom (downscale to ¼, Gaussian blur 5, add back at 0.55).
- **Rendering:** draw at 2× and downscale with LANCZOS, because PIL has no anti-aliasing. Graphics are faded out above y ≈ 410–470 so zoomed art never runs into the captions.

### Motion and effects
- **Pops:** new elements enter with an ease-out-back scale (0.35 s) and a brightness fade (0.15 s).
- **Camera:** `CAM_KEYS = (time, zoom, focus_x, focus_y, ease_seconds)`. Ease 0 means a hard cut, used at scene starts. Each scene opens close (zoom 1.2–1.35) on the main subject, then pulls back or pans to the next thing as it's mentioned. Push in to 1.3–1.5 on the key number. Add a slow drift of +1.2% zoom per second within each scene. On every emphasized word, add a small extra zoom of +4% that rises and falls back over 0.5 s.
- **Highlights:** `HIGHLIGHTS = (kind, start, end, x, y, r)`.
  - `ring` is a thin circle that draws itself clockwise in 0.45 s, around the exact thing the narrator is naming.
  - `spot` is a soft spotlight glow (fill 0.13, heavy blur) behind the current subject.
  - Dim everything that isn't the focus to about 0.3.
- **Scene changes:** hard cuts. Make sure every scene shows something from its first frame, with no empty gaps.
- **Numbers on screen:** if the numbers are made up, show a small "ILLUSTRATIVE NUMBERS" label. If they come from research, show a small source label (e.g. "Prelec & Simester, 2001").

---

## Timing from the voiceover

```bash
ffprobe -v error -show_entries format=duration -of csv=p=0 voiceover.mp3
ffmpeg -i voiceover.mp3 -af silencedetect=noise=-35dB:d=0.25 -f null - 2>&1 | grep silence_
```
The stretches between silences are the spoken phrases. Match them to the script in order. When the match isn't clear (e.g. a phrase seems too fast or too slow for its words), cut that stretch out and check it:
- **Windows:** `System.Speech.Recognition` with a `DictationGrammar` on a 16 kHz WAV clip gives a rough transcript, good enough to confirm.
- **Elsewhere:** use any local speech-to-text tool if one is installed.

Inside each phrase, spread the words out by character length. Video length = voice length + about 0.9 s tail, with the last 0.5 s fading to black.

---

## Sound effects (synthesized, so there are no copyright issues)

Map each visual event to a sound:

| Event | Sound |
|---|---|
| Tag / icon / label appears | `pop` (pitch 0.8–1.3) |
| Money stack builds, coin lands | `clink` (quiet, 0.07–0.1 s apart) |
| Big money moment / reveal | `cash` (cha-ching) |
| Counter counting | `ticks` (dense at first, then slowing) |
| Camera pan, scene change, things flying | `whoosh` |
| Sparkle, "good" moment, focus ring | `shimmer` / `ding` |
| Bars growing | `rise` (upward); money draining is a downward `rise` |
| "Nothing", empty, a no | `thud` |

Put the big sounds in the pauses between phrases. If a sound overlaps a word, turn it down to 0.6–0.7 or move it into the nearest pause. Check this by measuring: in 0.25 s windows, the sound effects should never be louder than the voice while someone is speaking.

---

## Mixing

- **Voice + sound effects:** effects peak about 9 dB under the voice peak. Final loudness `loudnorm=I=-14:TP=-1.5:LRA=11`, AAC 192 kbps, and `-c:v copy` so the video isn't re-encoded.
- **Background music:** keep it 18–22 dB under the voice. Duck it while the voice is speaking, e.g.
  `[music][voice]sidechaincompress=threshold=0.03:ratio=8:attack=20:release=300`
  Trim it to the video length, fade in 0.3 s, fade out over the last 1.5 s. If the music has a lift, line it up with the reveal or twist.
- **Rights:** Suno tracks need a paid plan for commercial use. Remind the user to check.

---

## Final checklist
- [ ] Script follows the 6 beats, is 140–160 words, has one sourced claim and no shaming
- [ ] Captions match the voiceover word for word, in order, with nothing missing
- [ ] Every scene has a visual change every 2–5 s, and no frame is empty
- [ ] Rings and spotlights land on the exact thing being said
- [ ] Nothing crosses into the caption zone or the bottom 20%
- [ ] Sound effects sit in the pauses and are never louder than the voice during words
- [ ] Output is 1080×1920, 30 fps, H.264 + AAC, about −14 LUFS
- [ ] The user has been told what was only measured, not heard
