# Psychology Reel skill (for Claude Code)

This skill makes faceless 9:16 business-psychology reels (sales tricks, why people buy, money habits): black background, white line drawings, captions that appear word by word, zooms, highlight rings and sound effects.

## Install
Copy this whole `psychology-reel` folder (not just SKILL.md) into one of these:
- **One project:** `<your project>/.claude/skills/psychology-reel/`
- **All your projects:** `~/.claude/skills/psychology-reel/`. On Windows that's `%USERPROFILE%\.claude\skills\psychology-reel\`.

Then open Claude Code in your project and type `/psychology-reel`.

## You need
- Python 3 with `pip install pillow numpy`
- ffmpeg on your PATH
- An ElevenLabs account (voiceover) and optionally Suno (background music)
- Fonts: the renderer uses Windows fonts (Segoe UI Bold, Georgia Italic) and falls back to Liberation Sans Bold / Liberation Serif Italic (Linux) or Arial Bold / Georgia Italic (macOS) automatically.

## How a video gets made
1. `/psychology-reel give me 10 topic ideas` → pick one
2. Claude writes the script → you record it in ElevenLabs and put the MP3 in the output folder
3. Claude times everything to your voice, renders the video and adds sound effects
4. Claude gives you a Suno prompt → you make the music → Claude mixes it in

Example requests:
- `/psychology-reel Write a script about why $9.99 feels cheaper than $10`
- `/psychology-reel Here's my voiceover (outputs/left-digit/voiceover.mp3), make the video`
- `/psychology-reel Add the Suno track music.mp3 under the voice`

## What's inside
- `SKILL.md`: the full instructions Claude follows (script structure, visual style, effects, timing, sound, mixing, checklist)
- `templates/render_example.py`: a working renderer from a finished reel, reused for each new video
- `templates/sfx_example.py`: sound effects generated in code (no copyright issues)
- `templates/bgm-prompt.md`: the Suno music prompt template

Always listen to the final video yourself. Claude can't hear audio and only measures levels and timing. Check any research claims before you post, and make sure your Suno plan allows commercial use.
