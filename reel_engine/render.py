import json, subprocess, sys, math, os, re, numpy as np, skia, wave
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); import audio as A
CFG = os.path.abspath(sys.argv[1]); os.chdir(os.path.dirname(CFG)); R = json.load(open(CFG)); key = R.get('preset', '')
W, H, FPS = 1080, 1920, 25
FD = os.path.join(HERE, 'fonts') + os.sep
def _font(p, fallback=None):
    return skia.Typeface.MakeFromFile(p) or fallback
DISP = _font(FD + 'ArchivoBlack-Regular.ttf'); SANS = _font(FD + 'FiraSans-Medium.ttf'); SANSB = _font(FD + 'FiraSans-Bold.ttf')
MONO = _font('/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf', SANSB)
OR = 0xFFF58A1F; WH = 0xFFFFFFFF; BK = 0xFF0A0A0A

CF = ('$0 / month', 'no editor needed')  # used by example configs
SRC = R.get('video', 'raw.mp4'); WS = json.load(open(R.get('words', 'words.json'))); SCRIPT = open(R.get('script', 'script.txt')).read()

# ---------- compaction + speed-up
runs = []
for w in WS:
    if runs and w['s'] - runs[-1][1] <= 0.10: runs[-1][1] = w['e']
    else: runs.append([w['s'], w['e']])
segs = [[max(0, a - 0.015), b + 0.02] for a, b in runs]
for i in range(len(segs) - 1): segs[i][1] = min(segs[i][1], segs[i + 1][0])
offs = []; acc = 0
for a, b in segs: offs.append(acc); acc += b - a
SP = min(1.15, max(1.0, acc / 16.0))
DUR = acc / SP
def mp(t):
    for (a, b), o in zip(segs, offs):
        if t <= b: return (o + max(0, t - a)) / SP
    return DUR
def seg_of(tc):
    for i, ((a, b), o) in enumerate(zip(segs, offs)):
        if o / SP <= tc < (o + b - a) / SP: return i
    return len(segs) - 1
NW = [{'w': w['w'], 's': mp(w['s']), 'e': mp(w['e'])} for w in WS]
def wstart(word, nth=1):
    k = 0
    for w in NW:
        if w['w'].lower().strip('.,') == word.lower():
            k += 1
            if k == nth: return w['s']
(bw, bn), (cw, cn), (dw, dn), (ew, en) = R['anch']
TC = wstart(cw, cn); TD = wstart(dw, dn) - R.get('dshift', 0); TE = wstart(ew, en)
TB = max((wstart(bw, bn) - 0.05) if bw else TC - 0.05, 1.8)
TC = max(TC, TB)
print(key, 'DUR', round(DUR, 2), 'speed', round(SP, 3), 'B', round(TB, 2), 'C', round(TC, 2), 'D', round(TD, 2), 'E', round(TE, 2))
if '--plan' in sys.argv: sys.exit()
fc = ''.join(f"[0:v]trim={a:.3f}:{b:.3f},setpts=PTS-STARTPTS,fps={FPS}[v{i}];[0:a]atrim={a:.3f}:{b:.3f},asetpts=PTS-STARTPTS[a{i}];" for i, (a, b) in enumerate(segs))
fc += ''.join(f"[v{i}][a{i}]" for i in range(len(segs))) + f"concat=n={len(segs)}:v=1:a=1[vv][aa];[vv]setpts=PTS/{SP:.4f}[v];[aa]atempo={SP:.4f}[a]"
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', SRC, '-filter_complex', fc, '-map', '[v]', '-map', '[a]', '-r', str(FPS), '-c:v', 'libx264', '-crf', '14', '-preset', 'veryfast', '-c:a', 'aac', '-b:a', '192k', 'compact.mp4'], check=True)
GRADE = "eq=contrast=1.12:saturation=1.12:gamma=0.93:brightness=0.01,colorbalance=rs=.03:rm=.05:rh=.07:bm=-.04:bh=-.09,vignette=angle=PI/4.5,unsharp=5:5:0.5"
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', 'compact.mp4', '-vf', GRADE, '-c:v', 'libx264', '-crf', '14', '-preset', 'veryfast', '-c:a', 'copy', 'graded.mp4'], check=True)

# ---------- helpers
def F(t, s): return skia.Font(t, s)
def P(color, style=None, sw=0):
    p = skia.Paint(AntiAlias=True, Color=color)
    if style: p.setStyle(style); p.setStrokeWidth(sw); p.setStrokeJoin(skia.Paint.kRound_Join)
    return p
def tw(f, s): return f.measureText(s)
def txt(c, s, x, y, f, col, al='c', stroke=0):
    w = tw(f, s); x0 = x - w / 2 if al == 'c' else (x - w if al == 'r' else x)
    if stroke: c.drawString(s, x0, y, f, P(BK, skia.Paint.kStroke_Style, stroke))
    c.drawString(s, x0, y, f, P(col))
def fit(s, size, maxw, face=DISP):
    f = F(face, size); w = tw(f, s)
    return F(face, int(size * maxw / w)) if w > maxw else f
def rr(c, x, y, w, h, r, p): c.drawRoundRect(skia.Rect.MakeXYWH(x, y, w, h), r, r, p)
def eo(x): x = min(1, max(0, x)); return 1 - (1 - x) ** 3
def M3(cx, cy, ry=0, rx=0, z=0, persp=1700):
    Pm = skia.M44(); Pm.setRC(3, 2, -1.0 / persp)
    m = skia.M44.Translate(cx, cy, 0); m.preConcat(Pm); m.preConcat(skia.M44.Translate(0, 0, z))
    m.preConcat(skia.M44.Rotate((0, 1, 0), ry)); m.preConcat(skia.M44.Rotate((1, 0, 0), rx)); m.preConcat(skia.M44.Translate(-cx, -cy, 0)); return m
def glow(c):
    sh = skia.GradientShader.MakeRadial((W * 0.92, H * 0.18), 900, [0x66F58A1F, 0x00F58A1F], None)
    c.drawRect(skia.Rect.MakeXYWH(0, 0, W, H), skia.Paint(Shader=sh, BlendMode=skia.BlendMode.kScreen))
    sh2 = skia.GradientShader.MakeRadial((W * 0.5, H * 0.40), 520, [0x30FFF1DC, 0x00FFF1DC], None)
    c.drawRect(skia.Rect.MakeXYWH(0, 0, W, H), skia.Paint(Shader=sh2, BlendMode=skia.BlendMode.kSoftLight))
def extruded(c, word, cx, cy, size, ry, rx, depth=70, layers=30):
    f = F(DISP, size); w = f.measureText(word)
    for i in range(layers, -1, -1):
        c.save(); c.concat(M3(cx, cy, ry, rx, -depth * i / layers))
        if i == 0:
            c.drawString(word, cx - w / 2, cy + size * 0.35, f, P(BK, skia.Paint.kStroke_Style, 16)); c.drawString(word, cx - w / 2, cy + size * 0.35, f, P(WH))
        else:
            c.drawString(word, cx - w / 2, cy + size * 0.35, f, P(0xFF000000 | (int(245 - 110 * i / layers) << 16) | (int(138 - 80 * i / layers) << 8) | int(31 - 20 * i / layers)))
        c.restore()

ORN_ON = '--orn' in sys.argv
# ---------- sentence groups, captions
_sents = [len(re.findall(r"[A-Za-z0-9']+", x)) for x in re.split(r'[.]', SCRIPT) if x.strip()]
G = []; _i = 0
for _n in _sents:
    for _j in range(0, _n, 2): G.append(NW[_i + _j:_i + min(_j + 2, _n)])
    _i += _n
CUTS = [(round(segs[i][1], 2), round(segs[i + 1][0], 2)) for i in range(len(segs) - 1) if segs[i + 1][0] - segs[i][1] > 0.15]
REMOVED = sum(b - a for a, b in CUTS) + segs[0][0]
ZK = [w['s'] for w in NW if w['w'].lower().strip('.,') in ('zoom', 'zooms')] if R['fx'] == 'words' or R.get('zoom_words') else []
CK = [w['s'] for w in NW if w['w'].lower().strip('.,') in ('cut', 'cuts')] if R['fx'] in ('words', 'stamp') else []
def PZ(t):
    for s0 in ZK:
        d = t - s0
        if -0.05 <= d < 0.5:
            x = (d + 0.05) / 0.55; return 1 + 0.22 * (x / 0.15 if x < 0.15 else (1 - x) / 0.85)
    return 1.0
def caption(c, t, y=1380, cx=W / 2, maxw=900):
    for gi, g in enumerate(G):
        s = g[0]['s']; e = (G[gi + 1][0]['s'] if gi + 1 < len(G) else g[-1]['e'] + 0.2); e = min(e, g[-1]['e'] + 0.35)
        if s <= t < e:
            k = 1 + 0.14 * max(0, 1 - (t - s) / 0.1)
            words = [w['w'].upper() for w in g]; fs = 104; f = F(DISP, fs); full = ' '.join(words); tot = tw(f, full)
            if tot > maxw: fs = int(fs * maxw / tot); f = F(DISP, fs); tot = tw(f, full)
            c.save(); c.translate(cx, y); c.scale(k, k); x = -tot / 2
            for j, wd in enumerate(words):
                act = (g[j]['s'] <= t < g[j]['e'] + 0.05)
                txt(c, wd, x, 0, f, OR if act else WH, 'l', stroke=22); x += tw(f, wd + ' ')
            if ORN_ON:
                p_ = eo((t - s) / 0.18); c.drawRoundRect(skia.Rect.MakeXYWH(-tot / 2, 34, tot * p_, 14), 7, 7, P(OR))
            c.restore(); return

# ---------- reply items
if key == 'r1': ITEMS = [(f"0:{int(g[0]['s']):02d}.{int((g[0]['s'] % 1) * 100):02d}", ' '.join(w['w'].upper() for w in g)) for g in G[:5]]
elif key == 'r2': ITEMS = [(f'{a:.2f}-{b:.2f} s', f'CUT {b - a:.2f} s') for a, b in CUTS[:5]]
elif key == 'r8': ITEMS = [('CUTS', f'{len(CUTS)} cut points'), ('CAPTIONS', f'{len(G)} lines, 2 words each'), ('ZOOMS', 'zoom on the key word')]
else: ITEMS = [tuple(x) for x in R['items']]
RF, RS = R['reply'][0], R['reply'][1]
STATUS = {'lines': f'{len(G)} lines · ready', 'cuts': f'{len(CUTS)} cuts · ready', 'items': '3 outputs · ready'}[RS]
CARDS = [(a.format(L=len(G), n=len(CUTS), r=REMOVED), b.format(L=len(G), n=len(CUTS), r=REMOVED)) for a, b in R['cards']]

def glass(c, x, y, w, h, title, sub, t0, t):
    a = eo((t - t0) / 0.35)
    if a <= 0: return
    c.save(); c.translate(0, (1 - a) * 70); c.saveLayerAlpha(None, int(255 * a))
    rr(c, x, y, w, h, 34, P(0x30FFFFFF)); rr(c, x, y, w, h, 34, P(0x66FFFFFF, skia.Paint.kStroke_Style, 3))
    rr(c, x + 24, y + h / 2 - 30, 60, 60, 18, P(OR)); pth = skia.Path(); pth.moveTo(x + 40, y + h / 2 + 2); pth.lineTo(x + 52, y + h / 2 + 16); pth.lineTo(x + 72, y + h / 2 - 14); c.drawPath(pth, P(BK, skia.Paint.kStroke_Style, 8))
    txt(c, title, x + 104, y + h / 2 - 4, F(SANSB, 40), WH, 'l'); txt(c, sub, x + 104, y + h / 2 + 40, F(SANS, 30), 0xFFC9C6C0, 'l')
    c.restore(); c.restore()

def split_scene(c, im, img, t, p):
    c.clear(0xFF1F1E1D)
    c.save(); c.clipRect(skia.Rect.MakeXYWH(0, 0, W, 960))
    rr(c, 50, 30, 980, 370, 32, P(0xFF2B2A28)); rr(c, 50, 30, 980, 370, 32, P(0xFF3F3D3A, skia.Paint.kStroke_Style, 3))
    txt(c, 'YOU', 90, 92, F(SANSB, 30), OR, 'l')
    full = '\n'.join(R['prompt']); n = int(len(full) * min(1, p / 0.42)); typed = full[:n].split('\n'); fs = F(SANS, 46)
    for i, l in enumerate(typed): txt(c, l, 90, 165 + i * 62, fs, WH, 'l')
    if p < 0.42 and int(t * 4) % 2 == 0 and typed:
        c.drawRect(skia.Rect.MakeXYWH(90 + tw(fs, typed[-1]) + 6, 165 + (len(typed) - 1) * 62 - 38, 6, 50), P(OR))
    if p > 0.48:
        a = eo((p - 0.48) / 0.1); c.save(); c.translate(0, (1 - a) * 40)
        c.drawCircle(78, 452, 16, P(OR)); txt(c, 'Claude', 108, 464, F(SANSB, 36), WH, 'l')
        rr(c, 50, 490, 980, 430, 32, P(0xFF2B2A28)); rr(c, 50, 490, 980, 430, 32, P(0xFF3F3D3A, skia.Paint.kStroke_Style, 3))
        txt(c, RF, 90, 552, F(SANSB, 36), OR, 'l'); txt(c, STATUS, 990, 552, F(SANS, 30), 0xFF9A9791, 'r')
        nl = min(len(ITEMS), int((p - 0.5) / 0.07) + 1)
        for i, (l_, r_) in enumerate(ITEMS[:nl]):
            txt(c, l_, 90, 640 + i * 62, F(MONO, 34), OR, 'l'); txt(c, r_, 400, 640 + i * 62, F(MONO, 34), WH, 'l')
        bp = min(1, max(0, (p - 0.86) / 0.12))
        rr(c, 90, 888, 900, 14, 7, P(0xFF3A3836)); rr(c, 90, 888, 900 * bp, 14, 7, P(OR))
        c.restore()
    c.restore()
    c.save(); c.clipRect(skia.Rect.MakeXYWH(0, 960, W, 960)); c.translate(0, 960 - 540)
    c.save(); c.translate(W / 2, H * 0.55); s_ = PZ(t); c.scale(s_, s_); c.translate(-W / 2, -H * 0.55); c.drawImage(img, 0, 0); c.restore(); glow(c); c.restore()
    c.save(); c.clipRect(skia.Rect.MakeXYWH(0, 960, W, 960)); caption(c, t, y=1760); c.restore()
    c.drawRect(skia.Rect.MakeXYWH(0, 954, W, 12), P(OR))

# ---------- stage effects (compare scene, area 0..1330)
STAGE_H = 1330; SHIFT = -300
def frame(c, im, img_is_graded=True):
    c.save(); c.translate(0, SHIFT); c.drawImage(im, 0, 0); c.restore()
def pills(c, tag1='BEFORE', tag2='AFTER', both=True):
    rr(c, 30, 40, 260, 84, 22, P(0xFF000000)); txt(c, tag1, 60, 100, F(DISP, 44), WH, 'l')
def stage_tear(c, im0, img, t, u):
    c.save(); c.translate(0, SHIFT); c.drawImage(img, 0, 0); glow(c); c.restore(); caption(c, t, y=1180)
    n = 9; sw_ = W / n
    for i in range(n):
        p = eo((u - 0.12 - 0.035 * i) / 0.5)
        if p >= 1: continue
        xc = i * sw_ + sw_ / 2
        c.save(); c.translate(0, p * 1000 * p); c.concat(M3(xc, 665, 0, math.radians(p * 80 * (1 if i % 2 else -1)), 0, 1400)); c.rotate(p * (6 if i % 2 else -6), xc, 665)
        c.clipRect(skia.Rect.MakeXYWH(i * sw_, 0, sw_ + 1, STAGE_H)); c.saveLayerAlpha(None, int(255 * (1 - p * 0.6))); c.translate(0, SHIFT); c.drawImage(im0, 0, 0); c.restore(); c.restore()
    rr(c, 30, 40, 260, 84, 22, P(0xFF000000 if u < 0.45 else OR)); txt(c, 'BEFORE' if u < 0.45 else 'AFTER', 60, 100, F(DISP, 44), WH if u < 0.45 else BK, 'l')
def stage_vertigo(c, im0, img, t, u):
    e = eo(u / 0.8)
    c.save(); c.translate(W / 2, 800 + SHIFT); s_ = 1 + 0.55 * e; c.scale(s_, s_); c.translate(-W / 2, -800); c.drawImage(img, 0, 0); c.restore()
    c.saveLayer(None, None)
    c.save(); c.translate(0, SHIFT); c.translate(W / 2, 800); sub_ = 1.0 - 0.02 * e; c.scale(sub_, sub_); c.translate(-W / 2, -800); c.drawImage(img, 0, 0); c.restore()
    sh = skia.GradientShader.MakeRadial((W / 2 + 20, 520), 560, [0xFF000000, 0xFF000000, 0x00000000], [0, 0.55, 1.0])
    c.drawRect(skia.Rect.MakeXYWH(0, 0, W, STAGE_H), skia.Paint(Shader=sh, BlendMode=skia.BlendMode.kDstIn)); c.restore()
    glow(c); caption(c, t, y=1180)
    rr(c, 30, 40, 430, 84, 22, P(OR)); txt(c, 'DOLLY ZOOM', 60, 100, F(DISP, 44), BK, 'l')
def stage_fan(c, im0, img, t, u):
    c.clear(0xFF101010); pv = (W / 2, 1380)
    for k in range(10):
        p = eo((u - 0.035 * k) / 0.4)
        if p <= 0: continue
        ang = (-58 + 116 * k / 9) * p
        c.save(); c.translate(pv[0], pv[1]); c.rotate(ang); c.translate(0, -700 * p)
        pw, ph = 250, 444; c.concat(M3(0, 0, math.radians(-25 + 50 * k / 9) * 0.4, 0, 0, 1800))
        rr(c, -pw / 2 - 6, -ph / 2 - 6, pw + 12, ph + 12, 36, P(0xFF000000)); rr(c, -pw / 2 - 6, -ph / 2 - 6, pw + 12, ph + 12, 36, P(OR, skia.Paint.kStroke_Style, 4))
        c.save(); c.clipRRect(skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(-pw / 2, -ph / 2, pw, ph), 30, 30), doAntiAlias=True)
        c.drawImageRect(img, skia.Rect.MakeXYWH(240, 340, 600, 1066), skia.Rect.MakeXYWH(-pw / 2, -ph / 2, pw, ph)); c.restore()
        rr(c, -pw / 2 + 14, -ph / 2 + 14, 58, 58, 16, P(OR)); txt(c, str(k + 1), -pw / 2 + 43, -ph / 2 + 58, F(DISP, 34), BK)
        c.restore()
    rr(c, 30, 40, 330, 84, 22, P(OR)); txt(c, '1 EPISODE', 60, 100, F(DISP, 44), BK, 'l')
    rr(c, W - 360, 40, 330, 84, 22, P(WH)); txt(c, '10 CLIPS', W - 330, 100, F(DISP, 44), BK, 'l')
def stage_rabbit(c, im0, img, t, u):
    c.clear(0xFF080808); g = 1 + (1 / 0.62 - 1) * eo(u / 0.9)
    for k in range(8):
        s_ = g * (0.62 ** k)
        if s_ < 0.03: break
        c.save(); c.translate(W / 2, 665); c.rotate(math.sin(t * 2 + k) * 2.2); c.scale(s_, s_)
        c.clipRRect(skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(-W / 2, -665, W, STAGE_H), 40 / s_, 40 / s_), doAntiAlias=True)
        c.translate(-W / 2, -665); c.translate(0, SHIFT); c.drawImage(img, 0, 0)
        c.translate(0, -SHIFT); c.drawRect(skia.Rect.MakeXYWH(0, 0, W, STAGE_H), P(OR, skia.Paint.kStroke_Style, 10 / s_)); c.restore()
    caption(c, t, y=1180)
    rr(c, 30, 40, 400, 84, 22, P(OR)); txt(c, 'SHOT IN SHOT', 60, 100, F(DISP, 44), BK, 'l')
def stage_lock(c, im0, img, t, u):
    c.clear(BK); c.save(); c.concat(M3(W / 2, 665, 0.07 * math.sin(t * 3), 0, 0, 1700)); frame(c, img); glow(c)
    e = eo(u / 0.45); bw = 1000 + (500 - 1000) * e; bh = 1250 + (640 - 1250) * e; bx = W / 2 + 10 - bw / 2; by = 500 - bh / 2 + 20; L = 90
    p_ = P(OR, skia.Paint.kStroke_Style, 12)
    for (x1, y1, dx, dy) in ((bx, by, 1, 1), (bx + bw, by, -1, 1), (bx, by + bh, 1, -1), (bx + bw, by + bh, -1, -1)):
        pth = skia.Path(); pth.moveTo(x1 + dx * L, y1); pth.lineTo(x1, y1); pth.lineTo(x1, y1 + dy * L); c.drawPath(pth, p_)
    c.restore()
    for j, (lab, v) in enumerate((('CUTS', 'EVERY 2 S'), ('CAPTIONS', '2 WORDS'), ('ZOOMS', '10%'))):
        a = eo((u - 0.4 - 0.12 * j) / 0.25)
        if a > 0:
            c.save(); c.translate((1 - a) * (80 if j % 2 else -80), 0); c.saveLayerAlpha(None, int(255 * a))
            xx = 40 if j % 2 == 0 else W - 440; yy = 300 + j * 190
            rr(c, xx, yy, 400, 120, 28, P(0xDD000000)); rr(c, xx, yy, 400, 120, 28, P(OR, skia.Paint.kStroke_Style, 4)); txt(c, lab, xx + 200, yy + 52, F(DISP, 40), OR); txt(c, v, xx + 200, yy + 98, F(SANSB, 38), WH)
            c.restore(); c.restore()
    if u > 0.45:
        rr(c, W / 2 - 250, 40, 500, 90, 24, P(OR)); txt(c, 'STYLE LOCKED', W / 2, 104, F(DISP, 46), BK)
def stage_pull(c, im0, img, t, u):
    c.clear(0xFF0E0E0E)
    for gy in range(3):
        for gx in range(3):
            rr(c, 40 + gx * 340, 70 + gy * 420, 320, 400, 26, P(0xFF1B1B1B)); rr(c, 60 + gx * 340, 90 + gy * 420, 200, 40, 14, P(0xFF2A2A2A)); rr(c, 60 + gx * 340, 140 + gy * 420, 140, 40, 14, P(0xFF2A2A2A))
    e = eo(u / 0.7); s_ = 1.9 + (0.78 - 1.9) * e
    c.save(); c.concat(M3(W / 2, 665, 0, math.radians(10 * e), 0, 1600)); c.translate(W / 2, 665); c.scale(s_, s_)
    pw, ph = 600, 1060; rr(c, -pw / 2 - 12, -ph / 2 - 12, pw + 24, ph + 24, 56, P(0xFF000000)); rr(c, -pw / 2 - 12, -ph / 2 - 12, pw + 24, ph + 24, 56, P(OR, skia.Paint.kStroke_Style, 8))
    c.clipRRect(skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(-pw / 2, -ph / 2, pw, ph), 46, 46), doAntiAlias=True)
    c.drawImageRect(img, skia.Rect.MakeXYWH(240, 300, pw, ph), skia.Rect.MakeXYWH(-pw / 2, -ph / 2, pw, ph))
    a = eo((u - 0.55) / 0.3); rr(c, -pw / 2 + 30, ph / 2 - 360, pw - 60, 300, 30, P(OR)); txt(c, 'COVERS IN', 0, ph / 2 - 245, F(DISP, 62), BK); txt(c, '8 SECONDS', 0, ph / 2 - 150, F(DISP, 62), WH, stroke=0)
    c.restore()
def stage_side(c, im0, img, t, u):
    c.clear(BK); sc = 0.48; pw = W * sc; ph = H * sc; y0 = 330
    for k2, x0 in enumerate((20, W - 20 - pw)):
        c.save(); c.translate(x0, y0); c.scale(sc, sc); c.clipRect(skia.Rect(0, 0, W, H)); c.drawImage(img if k2 else im0, 0, 0)
        if k2: glow(c); caption(c, t)
        c.restore(); c.drawRect(skia.Rect.MakeXYWH(x0, y0, pw, ph), P(OR if k2 else 0xFF444444, skia.Paint.kStroke_Style, 6))
    rr(c, 20, y0 - 110, 260, 84, 22, P(0xFF1E1E1E)); txt(c, 'BEFORE', 50, y0 - 50, F(DISP, 44), WH, 'l')
    rr(c, W - 20 - pw, y0 - 110, 230, 84, 22, P(OR)); txt(c, 'AFTER', W - 20 - pw + 30, y0 - 50, F(DISP, 44), BK, 'l')
    if key == 'r8':
        ts = wstart(R.get('stamp_word', 'invoice')) - 0.1; p = eo((t - ts) / 0.22)
        if p > 0:
            c.save(); cx_, cy_ = W - 20 - pw / 2, y0 + ph / 2; c.concat(M3(cx_, cy_, 0, math.radians((1 - p) * 60), 0, 1200)); c.translate(cx_, cy_); c.rotate(-14); s_ = 2.4 - 1.4 * p; c.scale(s_, s_)
            c.saveLayerAlpha(None, int(255 * p)); rr(c, -230, -64, 460, 128, 18, P(0xEE000000)); rr(c, -230, -64, 460, 128, 18, P(OR, skia.Paint.kStroke_Style, 10)); txt(c, 'NO INVOICE', 0, 24, F(DISP, 62), OR); c.restore(); c.restore()
STAGES = {'tear': stage_tear, 'vertigo': stage_vertigo, 'fan': stage_fan, 'rabbit': stage_rabbit, 'lock': stage_lock, 'pull': stage_pull, 'words': stage_side, 'stamp': stage_side}


# ---------- ornament layer (icons on spoken words, sparkles, beat pulse)
BPM = 108.0
def beat(t):
    ph = (t * BPM / 60.0) % 1.0
    return max(0.0, 1 - ph / 0.28)
def ic_scissors(c, r):
    p = P(WH, skia.Paint.kStroke_Style, 12)
    c.drawLine(-r * .55, -r * .6, r * .5, r * .55, p); c.drawLine(r * .55, -r * .6, -r * .5, r * .55, p)
    c.drawCircle(-r * .5, r * .62, r * .26, p); c.drawCircle(r * .5, r * .62, r * .26, p)
def ic_cc(c, r):
    rr(c, -r * .75, -r * .5, r * 1.5, r * 1.0, 20, P(WH, skia.Paint.kStroke_Style, 12)); f = F(DISP, int(r * .6)); txt(c, 'CC', 0, r * .2, f, WH)
def ic_mag(c, r):
    c.drawCircle(-r * .12, -r * .12, r * .46, P(WH, skia.Paint.kStroke_Style, 13)); c.drawLine(r * .24, r * .24, r * .68, r * .68, P(WH, skia.Paint.kStroke_Style, 15))
    c.drawLine(-r * .12, -r * .32, -r * .12, r * .08, P(OR, skia.Paint.kStroke_Style, 9)); c.drawLine(-r * .32, -r * .12, r * .08, -r * .12, P(OR, skia.Paint.kStroke_Style, 9))
def ic_doc(c, r):
    rr(c, -r * .5, -r * .68, r * 1.0, r * 1.36, 14, P(WH, skia.Paint.kStroke_Style, 12))
    for i in range(4): c.drawLine(-r * .28, -r * .35 + i * r * .3, r * .28 - (i == 3) * r * .2, -r * .35 + i * r * .3, P(OR, skia.Paint.kStroke_Style, 9))
def ic_film(c, r):
    rr(c, -r * .72, -r * .5, r * 1.44, r * 1.0, 14, P(WH, skia.Paint.kStroke_Style, 12)); pth = skia.Path(); pth.moveTo(-r * .16, -r * .22); pth.lineTo(r * .26, 0); pth.lineTo(-r * .16, r * .22); pth.close(); c.drawPath(pth, P(OR))
    for i in range(3): c.drawRect(skia.Rect.MakeXYWH(-r * .6 + i * r * .5, -r * .72, r * .2, r * .14), P(WH)); c.drawRect(skia.Rect.MakeXYWH(-r * .6 + i * r * .5, r * .58, r * .2, r * .14), P(WH))
def ic_watch(c, r):
    c.drawCircle(0, r * .1, r * .55, P(WH, skia.Paint.kStroke_Style, 12)); c.drawLine(0, -r * .6, 0, -r * .78, P(WH, skia.Paint.kStroke_Style, 12)); c.drawLine(0, r * .1, 0, -r * .26, P(OR, skia.Paint.kStroke_Style, 10)); c.drawLine(0, r * .1, r * .24, r * .22, P(OR, skia.Paint.kStroke_Style, 10))
def ic_clip(c, r):
    rr(c, -r * .55, -r * .62, r * 1.1, r * 1.3, 16, P(WH, skia.Paint.kStroke_Style, 12)); rr(c, -r * .26, -r * .76, r * .52, r * .26, 10, P(OR))
    c.drawLine(-r * .3, -r * .1, r * .3, -r * .1, P(WH, skia.Paint.kStroke_Style, 9)); c.drawLine(-r * .3, r * .2, r * .15, r * .2, P(WH, skia.Paint.kStroke_Style, 9))
def ic_spark(c, r):
    pth = skia.Path()
    for i in range(8):
        a = i * math.pi / 4; rad = r * (0.8 if i % 2 == 0 else 0.28); x, y = rad * math.cos(a), rad * math.sin(a)
        (pth.moveTo if i == 0 else pth.lineTo)(x, y)
    pth.close(); c.drawPath(pth, P(WH)); c.drawCircle(0, 0, r * .14, P(OR))
def ic_plane(c, r):
    pth = skia.Path(); pth.moveTo(-r * .75, -r * .1); pth.lineTo(r * .75, -r * .6); pth.lineTo(r * .2, r * .65); pth.lineTo(-r * .05, r * .1); pth.close(); c.drawPath(pth, P(WH)); c.drawLine(-r * .05, r * .1, r * .75, -r * .6, P(OR, skia.Paint.kStroke_Style, 8))
def ic_frame(c, r):
    rr(c, -r * .7, -r * .55, r * 1.4, r * 1.1, 14, P(WH, skia.Paint.kStroke_Style, 12)); c.drawCircle(-r * .32, -r * .15, r * .13, P(OR))
    pth = skia.Path(); pth.moveTo(-r * .6, r * .45); pth.lineTo(-r * .1, -r * .05); pth.lineTo(r * .2, r * .25); pth.lineTo(r * .4, r * .05); pth.lineTo(r * .62, r * .45); c.drawPath(pth, P(WH, skia.Paint.kStroke_Style, 10))
def ic_wand(c, r):
    c.drawLine(-r * .6, r * .6, r * .3, -r * .3, P(WH, skia.Paint.kStroke_Style, 16)); c.save(); c.translate(r * .42, -r * .42); ic_spark(c, r * .38); c.restore()
def ic_pause(c, r):
    rr(c, -r * .42, -r * .52, r * .3, r * 1.04, 8, P(WH)); rr(c, r * .12, -r * .52, r * .3, r * 1.04, 8, P(OR))
def ic_cam(c, r):
    rr(c, -r * .72, -r * .4, r * 1.44, r * .9, 16, P(WH, skia.Paint.kStroke_Style, 12)); c.drawCircle(0, r * .05, r * .26, P(OR, skia.Paint.kStroke_Style, 10)); rr(c, -r * .3, -r * .58, r * .6, r * .2, 6, P(WH))
ICON_OF = {}
for _ws, _fn in ((('cut', 'cuts'), ic_scissors), (('captions', 'caption'), ic_cc), (('zoom', 'zooms', 'punch'), ic_mag), (('transcript', 'script', 'words'), ic_doc),
                 (('clips', 'reels', 'clip', 'reel', 'podcast'), ic_film), (('seconds', 'second', 'four', 'eight'), ic_watch), (('prompt', 'paste', 'drop'), ic_clip),
                 (('claude',), ic_spark), (('send', 'tag'), ic_plane), (('cover', 'frame', 'headline'), ic_frame), (('style', 'edit', 'recipe'), ic_wand),
                 (('pauses', 'pause', 'dead', 'flat'), ic_pause), (('visual', 'shot', 'shots'), ic_cam), (('umm', 'umms', 'filler'), ic_pause)):
    for _w in _ws: ICON_OF[_w] = _fn
LABEL_OF = {}
ICONS = []; _side = 0; _last = -9
for w in NW:
    fn = ICON_OF.get(w['w'].lower().strip(".,:'"))
    if fn and w['s'] - _last > 0.9 and TB <= w['s'] < TE - 0.3:
        ICONS.append((w['s'], fn, _side)); LABEL_OF[w['s']] = w['w'].upper().strip(".,:'"); _side ^= 1; _last = w['s']
SPARK = [((i * 197) % 1000 / 1000.0, (i * 389) % 1000 / 1000.0, 0.6 + (i % 5) * 0.25, i * 0.7) for i in range(18)]
def orn_badge(c, t):
    if TB <= t < TC or TD <= t < TE or t >= TE: return
    top = 0 if t >= TB else 0
    bt = beat(t)
    # sparkles
    for (fx_, fy_, sz_, ph_) in SPARK:
        x = fx_ * W; y = (fy_ * H - t * 40 * sz_) % H
        a = 0.5 + 0.5 * math.sin(t * 3 + ph_); r_ = (6 + 8 * sz_) * (0.6 + 0.4 * a) * (1 + 0.5 * bt)
        c.save(); c.translate(x, y); c.rotate(45); c.drawRect(skia.Rect.MakeXYWH(-r_ / 3, -r_, r_ * 2 / 3, r_ * 2), P((int(200 * a) << 24) | 0xF58A1F)); c.drawRect(skia.Rect.MakeXYWH(-r_, -r_ / 3, r_ * 2, r_ * 2 / 3), P((int(200 * a) << 24) | 0xF58A1F)); c.restore()
    # progress bar + corner marks
    c.drawRect(skia.Rect.MakeXYWH(0, H - 10, W * min(1, t / DUR), 10), P(OR))
    for (x1, y1, dx, dy) in ((40, 40, 1, 1), (W - 40, 40, -1, 1), (40, H - 60, 1, -1), (W - 40, H - 60, -1, -1)):
        pth = skia.Path(); pth.moveTo(x1 + dx * 50, y1); pth.lineTo(x1, y1); pth.lineTo(x1, y1 + dy * 50); c.drawPath(pth, P(0xAAF58A1F, skia.Paint.kStroke_Style, 6))
    # light sweep on beat
    if bt > 0.6:
        c.save(); c.rotate(-18); x_ = ((t * 700) % (W + 800)) - 400; c.drawRect(skia.Rect.MakeXYWH(x_, -400, 90, H + 800), P(0x14FFFFFF)); c.restore()
    # equalizer (ready for music)
    for i_ in range(24):
        hh = 18 + 70 * (0.5 + 0.5 * math.sin(t * 7 + i_ * 0.9)) * (0.45 + 0.55 * bt) + 20 * math.sin(t * 3 + i_)
        c.drawRoundRect(skia.Rect.MakeXYWH(40 + i_ * 20, H - 40 - hh, 12, hh), 5, 5, P(0xCCF58A1F))
    # ticker band
    ty_ = 1018 if TC <= t < TD else 1530
    txt_ = (R['kw'] + '  \u2022  CLAUDE  \u2022  FREE  \u2022  1 PROMPT  \u2022  ') * 4; ft_ = F(DISP, 34); off_ = -(t * 220) % tw(ft_, (R['kw'] + '  \u2022  CLAUDE  \u2022  FREE  \u2022  1 PROMPT  \u2022  '))
    c.save(); c.rotate(-2.5, W / 2, ty_); c.clipRect(skia.Rect.MakeXYWH(-40, ty_ - 6, W + 80, 62)); c.drawRect(skia.Rect.MakeXYWH(-40, ty_ - 6, W + 80, 62), P(OR)); c.drawString(txt_, -40 + off_, ty_ + 38, ft_, P(BK)); c.restore()
    # word icons
    cy0 = 1180 if TC <= t < TD else 700
    for s0, fn, sd in ICONS:
        d = t - s0
        if 0 <= d < 1.6:
            pop = eo(d / 0.22); over = 1 + 0.18 * math.sin(min(1, d / 0.35) * math.pi) ; fade = 1 if d < 1.25 else (1.6 - d) / 0.35
            R_ = 165 * pop * over * (1 + 0.07 * bt); cx_ = 210 if sd == 0 else W - 210; cy_ = cy0 + 18 * math.sin(d * 4) - d * 30
            c.save(); c.translate(cx_, cy_); c.rotate((-8 if sd == 0 else 8) * (1 - eo(d / 0.4)) + 3 * math.sin(d * 5)); c.saveLayerAlpha(None, int(255 * max(0, fade)))
            rg = (d * 2.2) % 1.0; c.drawCircle(0, 0, R_ * (1 + 0.55 * rg), P((int(150 * (1 - rg)) << 24) | 0xF58A1F, skia.Paint.kStroke_Style, 6))
            for k_ in range(10):
                a_ = k_ * math.pi / 5 + d; r1 = R_ + 10 + 40 * eo(d / 0.5); c.drawLine(r1 * math.cos(a_), r1 * math.sin(a_), (r1 + 26) * math.cos(a_), (r1 + 26) * math.sin(a_), P(OR, skia.Paint.kStroke_Style, 8)) if d < 0.9 else None
            c.drawCircle(0, 0, R_ + 14, P(0x66F58A1F)); c.drawCircle(0, 0, R_, P(0xF0141414)); c.drawCircle(0, 0, R_, P(OR, skia.Paint.kStroke_Style, 10))
            c.save(); c.scale(R_ / 118, R_ / 118); fn(c, 82); c.restore()
            lab_ = LABEL_OF.get(s0, ''); f_ = F(DISP, 38); w_ = tw(f_, lab_) + 44
            rr(c, -w_ / 2, R_ + 22, w_, 62, 20, P(OR)); txt(c, lab_, 0, R_ + 66, f_, BK); c.restore(); c.restore()

ORN_STYLE = R.get('style', 'pop')
def starpath(r, n=16, k=0.8):
    pth = skia.Path()
    for i in range(n * 2):
        a = i * math.pi / n; rad = r if i % 2 == 0 else r * k; x, y = rad * math.cos(a), rad * math.sin(a)
        (pth.moveTo if i == 0 else pth.lineTo)(x, y)
    pth.close(); return pth
def hexpath(r):
    pth = skia.Path()
    for i in range(6):
        a = i * math.pi / 3 + math.pi / 6; (pth.moveTo if i == 0 else pth.lineTo)(r * math.cos(a), r * math.sin(a))
    pth.close(); return pth
def tag(c, lab, cx, cy, fillc=OR, txtc=BK, size=38, mono=False):
    f_ = F(MONO if mono else DISP, size); w_ = tw(f_, lab) + 44; rr(c, cx - w_ / 2, cy, w_, size + 26, 16, P(fillc)); txt(c, lab, cx, cy + size + 8, f_, txtc)
def each_icon(c, t, draw_badge, cy0=None):
    cy0 = cy0 or (1180 if TC <= t < TD else 700)
    for s0, fn, sd in ICONS:
        d = t - s0
        if 0 <= d < 1.6:
            pop = eo(d / 0.22); over = 1 + 0.18 * math.sin(min(1, d / 0.35) * math.pi); fade = 1 if d < 1.25 else (1.6 - d) / 0.35
            R_ = 160 * pop * over * (1 + 0.07 * beat(t)); cx_ = 210 if sd == 0 else W - 210; cy_ = cy0 + 16 * math.sin(d * 4) - d * 30
            c.save(); c.translate(cx_, cy_); c.saveLayerAlpha(None, int(255 * max(0, fade))); draw_badge(c, fn, R_, d, sd, LABEL_OF.get(s0, ''), t); c.restore(); c.restore()
def icon_in(c, fn, R_): c.save(); c.scale(R_ / 118, R_ / 118); fn(c, 82); c.restore()
# ---- 1 pop (comic)
def b_pop(c, fn, R_, d, sd, lab, t):
    c.rotate((-10 if sd == 0 else 10) * (1 - eo(d / 0.3)) + 4 * math.sin(d * 6)); c.save(); c.translate(10, 12); c.drawPath(starpath(R_ + 16), P(0xFF000000)); c.restore()
    c.drawPath(starpath(R_ + 16), P(OR)); c.drawPath(starpath(R_ * 0.86, 16, 0.9), P(0xFF141414)); icon_in(c, fn, R_ * 0.9); tag(c, lab + '!', 0, R_ + 24, WH, BK)
def o_pop(c, t, bt):
    for (x0, y0, dx, dy) in ((0, 0, 1, 1), (W, H, -1, -1)):
        for i in range(7):
            for j in range(7):
                r_ = max(0, 11 - (i + j) * 0.95) * (1 + 0.25 * bt)
                if r_ > 0.8: c.drawCircle(x0 + dx * (30 + i * 34), y0 + dy * (30 + j * 34), r_, P(0x99F58A1F))
    for k in range(4):
        ph = (t * 0.7 + k * 0.25) % 1.0
        if ph < 0.5: c.save(); c.translate(120 + k * 280 + 60 * math.sin(k), 300 + (k % 2) * 900); c.rotate(k * 20); c.scale(ph * 2.2, ph * 2.2); c.drawPath(starpath(34, 8, 0.45), P((int(220 * (1 - ph * 2)) << 24) | 0xFFFFFF)); c.restore()
# ---- 2 glitch / terminal
def b_glitch(c, fn, R_, d, sd, lab, t):
    jit = (6 if (d < 0.5 or beat(t) > 0.7) else 0)
    for col, ox in ((0x88FF2D55, -jit), (0x8800E5FF, jit)):
        c.save(); c.translate(ox, 0); rr(c, -R_, -R_, 2 * R_, 2 * R_, 14, P(col, skia.Paint.kStroke_Style, 8)); c.restore()
    rr(c, -R_, -R_, 2 * R_, 2 * R_, 14, P(0xF0101010)); rr(c, -R_, -R_, 2 * R_, 2 * R_, 14, P(OR, skia.Paint.kStroke_Style, 8)); icon_in(c, fn, R_ * 0.95); tag(c, '[' + lab + ']', 0, R_ + 20, 0xFF101010, OR, 34, True)
def o_glitch(c, t, bt):
    for y in range(0, H, 7): c.drawRect(skia.Rect.MakeXYWH(0, y, W, 2), P(0x12000000))
    if bt > 0.5:
        for k in range(3):
            y = (int(t * 25) * 131 + k * 337) % H; c.drawRect(skia.Rect.MakeXYWH(0, y, W, 5 + 8 * k), P(0x33F58A1F)); c.drawRect(skia.Rect.MakeXYWH(((int(t * 25) * 71) % 300), y + 6, 260, 4), P(0x5500E5FF))
    txt(c, ('> REC ' if int(t * 2) % 2 == 0 else '>     ') + f'00:{int(t):02d}.{int((t % 1) * 100):02d}', 56, 1110 if TC <= t < TD else 80, F(MONO, 30), OR, 'l')
    txt(c, 'cut --dead-air --umm', W - 56, 1110 if TC <= t < TD else 80, F(MONO, 28), 0xCCFFFFFF, 'r')
# ---- 4 hud
def b_hud(c, fn, R_, d, sd, lab, t):
    c.drawPath(hexpath(R_ + 14), P(0x55F58A1F)); c.drawPath(hexpath(R_), P(0xF0101010)); c.drawPath(hexpath(R_), P(OR, skia.Paint.kStroke_Style, 8))
    ring = P(WH, skia.Paint.kStroke_Style, 5); ring.setPathEffect(skia.DashPathEffect.Make([22, 16], t * 120)); c.drawCircle(0, 0, R_ + 38, ring); icon_in(c, fn, R_ * 0.9); tag(c, '>> ' + lab, 0, R_ + 40, 0xFF101010, WH, 32, True)
def o_hud(c, t, bt):
    for x in (28, W - 40):
        for i in range(0, 60): c.drawRect(skia.Rect.MakeXYWH(x, 200 + i * 28, 12 if i % 5 == 0 else 6, 3), P(0x88FFFFFF))
    cx_, cy_ = W / 2, (1450 if TC <= t < TD else 900)
    p_ = P(0x66F58A1F, skia.Paint.kStroke_Style, 3); c.drawLine(cx_ - 90, cy_, cx_ + 90, cy_, p_); c.drawLine(cx_, cy_ - 90, cx_, cy_ + 90, p_); c.drawCircle(cx_, cy_, 60 + 14 * bt, p_)
    txt(c, f'T+{t:05.2f}s', 60, H - 70, F(MONO, 30), OR, 'l'); txt(c, f'ID 0x{(int(t * 17) * 2654435) % 65535:04X}', W - 60, H - 70, F(MONO, 30), WH, 'r')
# ---- 5 film
def b_film(c, fn, R_, d, sd, lab, t):
    c.rotate((-6 if sd == 0 else 6)); rr(c, -R_, -R_ * 0.85, 2 * R_, 1.7 * R_, 16, P(0xF0101010)); rr(c, -R_, -R_ * 0.85, 2 * R_, 1.7 * R_, 16, P(WH, skia.Paint.kStroke_Style, 6))
    for i in range(6): c.save(); c.translate(-R_ + i * R_ / 3, -R_ * 0.85); c.drawPath(skia.Path().moveTo(0, 0).lineTo(R_ / 3, 0).lineTo(R_ / 3 - 20, 36).lineTo(-20, 36).close(), P(OR if i % 2 == 0 else WH)); c.restore()
    c.save(); c.translate(0, 14); icon_in(c, fn, R_ * 0.8); c.restore(); txt(c, 'SCENE ' + lab, 0, R_ * 0.85 - 12, F(MONO, 28), WH)
def o_film(c, t, bt):
    for x0 in (0, W - 46):
        c.drawRect(skia.Rect.MakeXYWH(x0, 0, 46, H), P(0xCC0A0A0A))
        for i in range(-1, 24): rr(c, x0 + 11, ((i * 90 + t * 160) % (H + 90)) - 45, 24, 40, 8, P(0xFF2C2C2C))
    f, sec = int((t % 1) * 25), int(t)
    txt(c, f'TC 00:00:{sec:02d}:{f:02d}', W / 2, 1110 if TC <= t < TD else 78, F(MONO, 32), OR)
    for i in range(46):
        hh = 8 + 60 * abs(math.sin(t * 6 + i * 0.5)) * (0.4 + 0.6 * bt); c.drawRoundRect(skia.Rect.MakeXYWH(70 + i * 20.5, H - 150 - hh / 2, 11, hh), 5, 5, P(0xAAFFFFFF))
# ---- 6 scrapbook
def b_scrap(c, fn, R_, d, sd, lab, t):
    c.rotate((-9 if sd == 0 else 9) * (1 - 0.4 * eo(d / 0.3))); w_, h_ = R_ * 1.7, R_ * 2.0
    c.save(); c.translate(8, 10); rr(c, -w_ / 2, -h_ / 2, w_, h_, 8, P(0x66000000)); c.restore(); rr(c, -w_ / 2, -h_ / 2, w_, h_, 8, P(0xFFF6F2EA)); rr(c, -w_ / 2 + 14, -h_ / 2 + 14, w_ - 28, w_ - 28, 6, P(0xFF141414))
    c.save(); c.translate(0, -h_ / 2 + 14 + (w_ - 28) / 2); icon_in(c, fn, (w_ - 28) / 2 * 0.95); c.restore(); txt(c, lab.lower(), 0, h_ / 2 - 24, F(SANSB, 40), 0xFF141414)
    c.save(); c.translate(0, -h_ / 2); c.rotate(-4); c.drawRect(skia.Rect.MakeXYWH(-60, -20, 120, 40), P(0xAAF58A1F)); c.restore()
def o_scrap(c, t, bt):
    for i in range(16):
        x = (i * 211 + 40) % W; y = ((i * 523) % H + t * (60 + (i % 4) * 25)) % H; c.save(); c.translate(x, y); c.rotate(t * 40 + i * 30)
        c.drawRect(skia.Rect.MakeXYWH(-9, -5, 18, 10), P((0xAAF58A1F if i % 3 else 0x99FFFFFF))); c.restore()
    for (x, y, a) in ((70, 70, -35), (W - 70, 70, 35), (70, H - 70, 35), (W - 70, H - 70, -35)):
        c.save(); c.translate(x, y); c.rotate(a); c.drawRect(skia.Rect.MakeXYWH(-90, -22, 180, 44), P(0xBBF58A1F)); c.restore()
# ---- 7 blueprint
def b_blue(c, fn, R_, d, sd, lab, t):
    ring = P(WH, skia.Paint.kStroke_Style, 5); ring.setPathEffect(skia.DashPathEffect.Make([14, 12], 0)); c.drawCircle(0, 0, R_ + 18, ring); c.drawCircle(0, 0, R_, P(0xE00B1F3A)); c.drawCircle(0, 0, R_, P(WH, skia.Paint.kStroke_Style, 6))
    c.drawLine(-R_ - 30, 0, R_ + 30, 0, P(0x66FFFFFF, skia.Paint.kStroke_Style, 2)); c.drawLine(0, -R_ - 30, 0, R_ + 30, P(0x66FFFFFF, skia.Paint.kStroke_Style, 2)); icon_in(c, fn, R_ * 0.85)
    c.drawLine(-R_, R_ + 40, R_, R_ + 40, P(OR, skia.Paint.kStroke_Style, 5)); c.drawLine(-R_, R_ + 28, -R_, R_ + 52, P(OR, skia.Paint.kStroke_Style, 5)); c.drawLine(R_, R_ + 28, R_, R_ + 52, P(OR, skia.Paint.kStroke_Style, 5)); tag(c, lab, 0, R_ + 58, 0xFF0B1F3A, WH, 32, True)
def o_blue(c, t, bt):
    c.drawRect(skia.Rect.MakeXYWH(0, 0, W, H), P(0x260B2A55))
    for x in range(0, W, 90): c.drawRect(skia.Rect.MakeXYWH(x, 0, 2, H), P(0x18FFFFFF))
    for y in range(0, H, 90): c.drawRect(skia.Rect.MakeXYWH(0, y, W, 2), P(0x18FFFFFF))
    done = [LABEL_OF[s0] for s0, _, _ in ICONS if s0 <= t][-4:]
    for i, l_ in enumerate(done):
        yy = 1500 + i * 56 if not (TC <= t < TD) else 1560 + i * 56; txt(c, '[x] ' + l_, 64, yy, F(MONO, 34), WH, 'l')
    txt(c, f'REV {int(t * 10):03d}', W - 60, H - 60, F(MONO, 28), OR, 'r')
# ---- 9 design tool
def b_tool(c, fn, R_, d, sd, lab, t):
    rr(c, -R_, -R_, 2 * R_, 2 * R_, 18, P(0xF0141414)); icon_in(c, fn, R_ * 0.9); dp = P(0xFF3B9BFF, skia.Paint.kStroke_Style, 5); dp.setPathEffect(skia.DashPathEffect.Make([16, 10], t * 40)); rr(c, -R_ - 8, -R_ - 8, 2 * R_ + 16, 2 * R_ + 16, 8, dp)
    for hx in (-R_ - 8, R_ + 8):
        for hy in (-R_ - 8, 0, R_ + 8): c.drawRect(skia.Rect.MakeXYWH(hx - 9, hy - 9, 18, 18), P(WH)); c.drawRect(skia.Rect.MakeXYWH(hx - 9, hy - 9, 18, 18), P(0xFF3B9BFF, skia.Paint.kStroke_Style, 3))
    c.drawRect(skia.Rect.MakeXYWH(-9, -R_ - 17, 18, 18), P(WH)); c.drawRect(skia.Rect.MakeXYWH(-9, R_ - 1, 18, 18), P(WH))
    pth = skia.Path(); pth.moveTo(R_ + 30, R_ + 20); pth.lineTo(R_ + 30, R_ + 90); pth.lineTo(R_ + 50, R_ + 72); pth.lineTo(R_ + 78, R_ + 78); pth.close(); c.drawPath(pth, P(WH)); c.drawPath(pth, P(BK, skia.Paint.kStroke_Style, 4)); tag(c, lab, R_ * 0.2, R_ + 100, 0xFF3B9BFF, WH, 30)
def o_tool(c, t, bt):
    c.drawRect(skia.Rect.MakeXYWH(0, 0, W, 34), P(0xAA0A0A0A)); c.drawRect(skia.Rect.MakeXYWH(0, 0, 34, H), P(0xAA0A0A0A))
    for i in range(0, W, 20): c.drawRect(skia.Rect.MakeXYWH(i, 20 if i % 100 else 8, 2, 14 if i % 100 else 26), P(0xAAFFFFFF))
    for i in range(0, H, 20): c.drawRect(skia.Rect.MakeXYWH(20 if i % 100 else 8, i, 14 if i % 100 else 26, 2), P(0xAAFFFFFF))
    for k, col in enumerate((OR, WH, BK, 0xFF3B9BFF, 0xFF9A9791)): c.drawCircle(W - 70 - k * 62, H - 80, 24, P(col)); c.drawCircle(W - 70 - k * 62, H - 80, 24, P(WH, skia.Paint.kStroke_Style, 3))
BADGE = {'pop': b_pop, 'glitch': b_glitch, 'hud': b_hud, 'film': b_film, 'scrap': b_scrap, 'blue': b_blue, 'tool': b_tool}
AMB = {'pop': o_pop, 'glitch': o_glitch, 'hud': o_hud, 'film': o_film, 'scrap': o_scrap, 'blue': o_blue, 'tool': o_tool}
def ornament(c, t):
    if not ORN_ON: return
    if TB <= t < TC: return
    if ORN_STYLE == 'badge': return orn_badge(c, t)
    if TD <= t < TE or t >= TE: return
    AMB[ORN_STYLE](c, t, beat(t)); each_icon(c, t, BADGE[ORN_STYLE])

def overlay(c, t):
    if not CK and not ZK: return
    cy_ = 1330 if TC <= t < TD else 800
    if TB <= t < TC: return
    for s0 in CK:
        d = t - s0
        if 0 <= d < 0.9:
            if d < 0.2:
                c.drawRect(skia.Rect.MakeXYWH(0, 0, W, H), P((int(150 * (1 - d / 0.2)) << 24) | 0xFFFFFF)); c.drawRect(skia.Rect.MakeXYWH(d / 0.2 * W - 6, 0, 12, H), P(OR))
            extruded(c, 'CUT', W / 2, cy_ + 40, 300 if not ORN_ON else 230, math.radians(-70 * (1 - eo(d / 0.35)) + 14 * math.sin(d * 5)), math.radians(-8)); break
    for s0 in ZK:
        d = t + 0.05 - s0
        if 0 <= d < 0.75:
            extruded(c, 'ZOOM', W / 2, cy_ + 40, 260 if not ORN_ON else 200, math.radians(-70 * (1 - eo(d / 0.3)) + 14 * math.sin(d * 5)), math.radians(-8)); break

def draw_frame(c, im0, img, t, k):
    seg = seg_of(t); z = 1.0 if seg % 2 == 0 else 1.05
    def vid(zz=1.0, g=True):
        c.save(); c.translate(W / 2, H * 0.55); sz = zz * (PZ(t) if g else 1); c.scale(sz, sz); c.translate(-W / 2, -H * 0.55); c.drawImage(img if g else im0, 0, 0)
        if g: glow(c)
        c.restore()
    if t < TB:
        c.save(); c.clipRect(skia.Rect.MakeXYWH(0, 0, W / 2, H)); c.drawImage(im0, 0, 0); c.restore()
        c.save(); c.clipRect(skia.Rect.MakeXYWH(W / 2, 0, W / 2, H)); c.save(); c.translate(W / 2, H * 0.55); s_ = PZ(t); c.scale(s_, s_); c.translate(-W / 2, -H * 0.55); c.drawImage(img, 0, 0); c.restore(); glow(c); caption(c, t, cx=W * 0.75, maxw=500, y=1380); c.restore()
        c.drawRect(skia.Rect.MakeXYWH(W / 2 - 4, 0, 8, H), P(OR))
        rr(c, 24, 470, 150, 64, 16, P(0xFF000000)); txt(c, 'RAW', 99, 516, F(DISP, 34), WH)
        rr(c, W - 24 - 190, 470, 190, 64, 16, P(OR)); txt(c, 'EDITED', W - 24 - 95, 516, F(DISP, 34), BK)
        f1 = fit(R['hook'][0], 78, 820); f2 = fit(R['hook'][1], 78, 820); fs2 = min(f1.getSize(), f2.getSize()); f1 = F(DISP, int(fs2)); f2 = F(DISP, int(fs2))
        rr(c, 90, 150, 900, 230, 30, P(OR)); txt(c, R['hook'][0], W / 2, 255, f1, BK); txt(c, R['hook'][1], W / 2, 345, f2, BK)
    elif t < TC:
        vid(z, False); c.drawRect(skia.Rect.MakeXYWH(0, 0, W, H), P(0x22000000))
        rr(c, 60, 130, 640, 92, 22, P(0xFF000000)); txt(c, 'BEFORE · RAW TAKE', 90, 196, F(DISP, 46), WH, 'l')
        txt(c, R['raw'], W / 2, 1380, fit(R['raw'], 96, 960), WH, stroke=22)
    elif t < TD:
        split_scene(c, im0, img, t, (t - TC) / (TD - TC))
    elif t < TE:
        c.clear(BK); u = (t - TD) / (TE - TD)
        c.save(); c.clipRect(skia.Rect.MakeXYWH(0, 0, W, STAGE_H)); STAGES[R['fx']](c, im0, img, t, u); c.restore()
        side = R['fx'] in ('words', 'stamp')
        ty = 330 + int(H * 0.48) + 110 if side else 1385
        yy = 330 + int(H * 0.48) + 170 if side else 1440
        txt(c, R['same'], W / 2, ty, fit(R['same'], 56, 1000), WH)
        for j, (a_, b_) in enumerate(CARDS): glass(c, 60, yy + j * (140 if side else 150), 960, 120, a_, b_, TD + 0.15 + 0.4 * j, t)
    else:
        c.clear(BK); c.save(); c.translate(0, -R.get('face_shift', 0)); vid(z); c.restore(); a = eo((t - TE) / 0.3); c.save(); c.translate(0, (1 - a) * 500)
        rr(c, 50, 1080, 980, 640, 40, P(0xF2000000)); rr(c, 50, 1080, 980, 640, 40, P(OR, skia.Paint.kStroke_Style, 6))
        s1 = fit(R['share'][0], 50, 900); s2 = fit(R['share'][1], 50, 900); sz_ = min(s1.getSize(), s2.getSize())
        txt(c, R['share'][0], W / 2, 1180, F(DISP, int(sz_)), WH); txt(c, R['share'][1], W / 2, 1250, F(DISP, int(sz_)), WH)
        rr(c, 110, 1310, 860, 190, 28, P(OR)); txt(c, 'COMMENT', W / 2, 1385, F(DISP, 50), BK); txt(c, R['kw'], W / 2, 1470, F(DISP, 92), BK)
        txt(c, "and I'll DM you the full prompt", W / 2, 1590, F(SANSB, 48), WH); c.restore()
    overlay(c, t); ornament(c, t)

pr = subprocess.Popen(['ffmpeg', '-v', 'error', '-i', 'compact.mp4', '-f', 'rawvideo', '-pix_fmt', 'rgba', '-'], stdout=subprocess.PIPE)
pg = subprocess.Popen(['ffmpeg', '-v', 'error', '-i', 'graded.mp4', '-f', 'rawvideo', '-pix_fmt', 'rgba', '-'], stdout=subprocess.PIPE)
out = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgba', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-', '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '18', '-pix_fmt', 'yuv420p', 'vid_noaudio.mp4'], stdin=subprocess.PIPE)
surf = skia.Surface(W, H); c = surf.getCanvas(); n = int(DUR * FPS)
for k in range(n):
    t = k / FPS; buf = pr.stdout.read(W * H * 4)
    if len(buf) < W * H * 4: break
    im = skia.Image.fromarray(np.frombuffer(buf, np.uint8).reshape(H, W, 4), colorType=skia.kRGBA_8888_ColorType)
    gb = pg.stdout.read(W * H * 4)
    img = skia.Image.fromarray(np.frombuffer(gb, np.uint8).reshape(H, W, 4), colorType=skia.kRGBA_8888_ColorType)
    draw_frame(c, im, img, t, k)
    out.stdin.write(surf.makeImageSnapshot().toarray(colorType=skia.kRGBA_8888_ColorType).tobytes())
out.stdin.close(); out.wait()
voice = A.load('compact.mp4'); N = int((DUR + 0.1) * A.SR); mix = np.zeros(N, np.float32); mix[:min(N, len(voice))] += voice[:N]
def put(kind, t, g):
    x = A.sfx(kind) * g; i = int(max(0, t) * A.SR); mix[i:i + len(x)] += x[:max(0, N - i)]
put('whoosh', TB - 0.05, 0.35); put('pop', TC, 0.3); put('whoosh', TD - 0.05, 0.35); put('thud', TE, 0.30)
for s0 in ZK: put('whoosh', s0 - 0.05, 0.35)
for s0 in CK: put('tick', s0, 0.6); put('thud', s0 + 0.02, 0.25)
if R['fx'] == 'stamp': put('thud', wstart(R.get('stamp_word', 'invoice')) + 0.1, 0.5)
if R['fx'] in ('tear', 'fan', 'rabbit', 'pull', 'vertigo', 'lock'): put('whoosh', TD + 0.2, 0.3)
mix = np.clip(mix, -1, 1); wav = wave.open('mix.wav', 'wb'); wav.setnchannels(1); wav.setsampwidth(2); wav.setframerate(A.SR); wav.writeframes((mix * 32767).astype(np.int16).tobytes()); wav.close()
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', 'vid_noaudio.mp4', '-i', 'mix.wav', '-t', f'{DUR:.3f}', '-c:v', 'copy', '-c:a', 'aac', '-b:a', '192k', R['out']], check=True)
print('done', round(DUR, 2), os.path.join(os.getcwd(), R['out']))
