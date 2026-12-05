---
name: reel-editor
description: Edit a raw talking-head video into a finished 9:16 Reel/Short with this repo's local renderer. Trigger when someone wants cuts, word-synced captions, 3D scene effects, graphics, or a cover for a short vertical video, at $0.
---

# Reel editor

Turns a raw talking-head clip plus a script into a finished 1080x1920 reel. Everything runs locally with Python and ffmpeg. No paid editor, no API keys.

The plugin folder is `${CLAUDE_PLUGIN_ROOT}`. The entry point is `reel_engine/reel.py`.

## Setup (once)

```bash
pip install -r ${CLAUDE_PLUGIN_ROOT}/requirements.txt
ffmpeg -version   # must be installed
```

## What the person needs to give you

- A raw clip of them reading a short script (talking head, one speaker, clean audio).
- The script text they read, word for word. Alignment depends on it matching the audio.
- The topic and the comment keyword for the CTA.

If they have no script yet, write one first (rules below), let them read it, then edit.

## Script rules (these decide whether the reel works)

- 16 to 20 seconds. About 45 to 55 spoken words.
- Open on the hook. No greeting, no "in this video".
- Short sentences written for the ear.
- One concrete proof beat: a number, a before/after, or the exact prompt.
- End right after the payoff with one CTA: "Comment KEYWORD and I'll DM you the prompt."
- Never state a price, number or tool result the person has not verified. Mark unverified claims clearly.

Write three hook options (belief-breaker, peer-insider, concrete outcome) and let the person choose.

## Workflow

1. Make a work folder, for example `my_reel/`. Put the raw clip there as `raw.mp4` and the script as `script.txt`.
2. Copy the closest `examples/*/config.json` into the folder as `config.json` and edit it (see config fields below).
3. **Show the plan and wait for approval**: hook, effect, graphics style, cover headline.
4. Run the pipeline:
   ```bash
   python3 ${CLAUDE_PLUGIN_ROOT}/reel_engine/reel.py my_reel/config.json --orn
   ```
   Add `--plan` first to print the scene timeline without rendering. Run at most two renders at a time (memory).
5. If alignment reports unknown words, add them to `"pronunciations"` in `config.json` and re-run.
6. Check the result: sample frames at the hook, the prompt scene, the compare scene and the end card. Look for text overflow, captions covering the face, overlapping graphics.
7. Send the MP4. Offer the cover and the caption.

## config.json fields

| Field | Meaning |
|---|---|
| `fx` | Compare-scene effect: `tear`, `words`, `vertigo`, `fan`, `rabbit`, `lock`, `pull`, `stamp` |
| `style` | Graphics style: `pop`, `glitch`, `hud`, `film`, `scrap`, `blue`, `badge`, `tool` (use a different one per reel) |
| `kw` | Comment keyword shown on the end card |
| `hook` | Two lines for the opening hook bar |
| `raw` | Caption shown over the raw "before" scene |
| `same` | Line under the compare scene |
| `anch` | Four `[word, nth]` anchors from the script: scene 2 start, prompt scene, compare scene, end card. The scene changes when that word is spoken. |
| `share` | Two lines for the end card |
| `prompt` | Up to five lines typed in the prompt scene |
| `reply`, `items`, `cards` | The reply panel and the result cards |
| `face_shift` | Pixels to move the video up on the end card so the card does not cover the face (try 300 to 450) |
| `pronunciations` | Map of script words the aligner does not know to what they sound like |
| `video`, `script`, `out` | File names inside the work folder |

## Scene order

hook split (raw | edited) → "before" take → prompt scene → compare scene → share end card.

## Effects tied to spoken words

When the script says "cut" or "zoom", the CUT and ZOOM 3D words fire with a punch-in. Keep those words in the script where you want them.

## Do not

- Paste API keys anywhere. This pipeline needs none.
- Invent results. If the demo shows numbers (cuts, seconds saved), they come from the real alignment of the real clip.
- Publish or post anything. Deliver the file and stop.
