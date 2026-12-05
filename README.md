# claude-reel-editor

Edit talking-head reels from inside Claude. Give it a raw clip and the script you read, and it returns a finished 1080x1920 reel: pause cuts, word-synced captions, a 3D scene effect, an animated graphics style and synthesized sound effects. It runs locally with Python and ffmpeg. No paid editor, no API keys, $0.

Built for [@sharath_edits_ai](https://instagram.com/sharath_edits_ai).

![Demo: a reel made with this repo](docs/demo.gif)

*A reel made with this repo from one raw take: hook split, prompt scene, before/after compare, share card.*

## What it does

- **Cuts dead air.** Pauses are removed, and the pace is nudged up to land near 16 seconds.
- **Syncs everything to the spoken word.** A forced aligner reads your script against the audio, so captions, scene changes and effects fire on the exact word. Say "cut" and a 3D CUT word slams in. Say "zoom" and the frame punches in.
- **8 scene effects:** `tear` (paper tear), `words` (3D words), `vertigo` (dolly zoom), `fan` (phone fan), `rabbit` (rabbit hole), `lock` (locked-on brackets), `pull` (pullback), `stamp` (3D stamp).
- **8 graphics styles**, one per reel so your feed never repeats: `pop`, `glitch`, `hud`, `film`, `scrap`, `blue`, `badge`, `tool`. Icons pop in on the spoken words and the ambient layer pulses on a beat.
- **Synthesized SFX** (whoosh, thud, pop, tick). No licensed audio. Add your own music afterwards.
- **A share end card** with your comment keyword, positioned so it never covers your face.

Every reel follows the same shape: hook split (raw | edited), a "before" take, a prompt scene, a before/after compare scene, then the share card.

## Install as a Claude plugin

In Claude Code:

```
/plugin marketplace add sriram291709-oss/claude-reel-editor
/plugin install reel-editor@claude-reel-editor
```

Then ask Claude: "Edit `raw.mp4` into a reel about stopping paying for captions", or run the slash command `/reel raw.mp4`.

Requirements:

```bash
pip install -r requirements.txt     # skia-python, numpy, pocketsphinx
ffmpeg -version                     # ffmpeg must be installed
```

## Use it without Claude

```bash
mkdir my_reel && cp examples/template/config.json my_reel/
# add my_reel/raw.mp4 (your clip) and my_reel/script.txt (the exact words you read)
python3 reel_engine/reel.py my_reel/config.json --orn
```

`--plan` prints the scene timeline without rendering. The first run aligns your script to the audio and saves `words.json`. Delete that file if you re-record.

Try an example: copy a folder from `examples/`, record yourself reading its `script.txt`, save it as `raw.mp4`, and run the command above. The examples are the exact configs behind the eight reels this repo was built for.

## How the config works

The most important field is `anch`: four `[word, nth]` anchors from your script that decide when each scene starts (scene 2, prompt scene, compare scene, end card). The full field list is in [`skills/reel-editor/SKILL.md`](skills/reel-editor/SKILL.md).

If the aligner says a word is unknown, add it to `"pronunciations"` in your config: `{"pronunciations": {"claude": "cloud"}}`.

## Script rules that make it work

- 16 to 20 seconds, about 45 to 55 spoken words.
- Open on the hook. No greeting.
- One concrete proof beat.
- Cut right after the payoff and give one CTA.

## Limitations

- One speaker, a clear take, read from the script. Alignment is only as good as your audio matches your script.
- The accent colour is orange. Changing it means editing the colour constants in `reel_engine/render.py`.
- The 3D effects are drawn with Skia and a soft oval, not a real person mask, so the vertigo effect is an approximation.
- Output is 25 fps, 1080x1920 H.264.
- Rendering takes about a minute and a half for a 16 second reel on a normal CPU. Run at most two at a time.
- Tested on Linux with Python 3.13. macOS should work. Windows is untested.

## Layout

```
.claude-plugin/     plugin + marketplace manifests
skills/reel-editor/ the Claude skill (workflow, rules, config reference)
commands/reel.md    the /reel slash command
reel_engine/        reel.py (CLI), align.py, render.py, audio.py, fonts/
examples/           8 ready configs + scripts, and a blank template
```

## License

MIT. Bundled fonts (Archivo Black, Fira Sans) are under the SIL Open Font License; see `reel_engine/fonts/`.
