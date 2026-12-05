"""Forced alignment: script text + audio -> per-word timings (words.json).

Uses PocketSphinx with a JSGF grammar built from your script, so it aligns the
words you wrote instead of guessing what you said. Works best on a clean,
single-speaker take read from the script.
"""
import json, re, subprocess, sys, os, tempfile
from pocketsphinx import Decoder

# Words PocketSphinx's dictionary does not know. Add yours in config.json under "pronunciations".
SUB = {'broll': 'b roll', "reel's": 'reels', 'dm': 'd m', "i'll": 'i will', "it's": 'it is', 'claude': 'cloud',
       'salesforce': 'sales force', 'databricks': 'data bricks', 'sql': 'sequel', 'crm': 'c r m', 'bi': 'b i',
       'am': 'a m', 'ids': 'i d s', 'id': 'i d', 'dashboards': 'dash boards', 'dashboard': 'dash board',
       'screenshot': 'screen shot', 'umms': 'umm', 'ums': 'umm', "whoever's": 'whoever is', '2': 'two', 'roadmap': 'road map',
       "nobody's": 'nobody is', "you'd": 'you would', "you'll": 'you will'}


def toks(s):
    return re.findall(r"[A-Za-z0-9']+", s.replace('-', ' '))


def extract_audio(video, raw_out):
    os.makedirs(os.path.dirname(raw_out) or '.', exist_ok=True)
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', video, '-ac', '1', '-ar', '16000', '-f', 's16le', raw_out], check=True)


def align(script_path, raw_path, out_json, extra=None):
    sub = dict(SUB); sub.update({k.lower(): v for k, v in (extra or {}).items()})
    words = toks(open(script_path).read()); phon, owner = [], []
    for i, w in enumerate(words):
        for p in sub.get(w.lower(), w.lower()).split():
            phon.append(p); owner.append(i)
    probe = Decoder(samprate=16000)
    unknown = sorted({p for p in phon if not probe.lookup_word(p)})
    if unknown:
        raise SystemExit('Words missing from the pronunciation dictionary: ' + ', '.join(unknown) +
                         '\nAdd each one to "pronunciations" in config.json, e.g. {"pronunciations": {"word": "sounds like"}}')
    gram = os.path.join(tempfile.gettempdir(), 'reel_align.gram')
    open(gram, 'w').write("#JSGF V1.0;\ngrammar g;\npublic <s> = " + ' '.join(phon) + " ;\n")
    d = Decoder(samprate=16000, jsgf=gram, beam=1e-60, wbeam=1e-50, pbeam=1e-60)
    d.start_utt(); d.process_raw(open(raw_path, 'rb').read(), full_utt=True); d.end_utt()
    skip = ('<s>', '</s>', '<sil>', '[NOISE]', '[SPEECH]')
    segs = [(x.word.split('(')[0], x.start_frame / 100, (x.end_frame + 1) / 100) for x in d.seg() if x.word.split('(')[0] not in skip]
    ok = len(segs) == len(phon)
    res = [None] * len(words)
    for k, (w, a, b) in enumerate(segs[:len(phon)]):
        i = owner[k]
        if res[i] is None: res[i] = [a, b]
        else: res[i][1] = b
    out = [{'w': words[i], 's': round(r[0], 3), 'e': round(r[1], 3)} for i, r in enumerate(res) if r]
    json.dump(out, open(out_json, 'w'))
    return ok, len(segs), len(phon), out


if __name__ == '__main__':
    ok, n, m, out = align(sys.argv[1], sys.argv[2], sys.argv[3])
    print('ok' if ok else f'MISMATCH {n}/{m}: add the unknown word to "pronunciations" in your config', out[0]['s'], out[-1]['e'])
