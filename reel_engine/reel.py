#!/usr/bin/env python3
"""One command: raw clip + script + config.json -> finished 9:16 reel.

    python reel_engine/reel.py my_reel/config.json [--orn] [--plan]

  --orn   add the animated graphics layer (badges, ambient style)
  --plan  only print the scene timeline (no render)
"""
import json, os, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import align as AL

def main():
    if len(sys.argv) < 2 or sys.argv[1].startswith('-'):
        print(__doc__); sys.exit(1)
    cfg_path = os.path.abspath(sys.argv[1]); wd = os.path.dirname(cfg_path); cfg = json.load(open(cfg_path))
    video = os.path.join(wd, cfg.get('video', 'raw.mp4')); script = os.path.join(wd, cfg.get('script', 'script.txt'))
    words = os.path.join(wd, cfg.get('words', 'words.json'))
    for p in (video, script):
        if not os.path.exists(p): sys.exit(f'Missing file: {p}')
    if not os.path.exists(words):
        raw = os.path.join(wd, 'fr', 'a16.raw'); AL.extract_audio(video, raw)
        ok, n, m, out = AL.align(script, raw, words, cfg.get('pronunciations'))
        print('aligned', len(out), 'words', '' if ok else f'(MISMATCH {n}/{m}: add unknown words to "pronunciations")')
        if not ok: sys.exit(2)
    r = subprocess.run([sys.executable, os.path.join(HERE, 'render.py'), cfg_path] + [a for a in sys.argv[2:] if a.startswith('--')])
    sys.exit(r.returncode)

if __name__ == '__main__': main()
