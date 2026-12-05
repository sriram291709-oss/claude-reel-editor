"""Synthesized sound effects (whoosh, thud, pop, tick) and audio loading. No licensed audio needed."""
import numpy as np, subprocess, wave

SR = 48000
import os
D = os.path.dirname(os.path.abspath(__file__))
_cache = {}


def load(path):
    if path not in _cache:
        raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', path, '-ac', '1', '-ar', str(SR), '-f', 's16le', '-'], capture_output=True, check=True).stdout
        _cache[path] = np.frombuffer(raw, np.int16).astype(np.float32) / 32768
    return _cache[path]


def env(n, a=0.004, r=0.25):
    t = np.arange(n) / SR
    return np.minimum(1, t / a) * np.exp(-t / r)


rng = np.random.default_rng(11)


def lp(x, k):
    if k <= 1:
        return x
    return np.convolve(x, np.ones(k) / k, mode='same')


def sfx(kind):
    if kind == 'whoosh':
        n = int(0.45 * SR); x = rng.normal(0, 1, n)
        t = np.arange(n) / n
        y = np.zeros(n)
        for s, e, k in [(0, 0.5, 30), (0.5, 1, 12)]:
            pass
        y = lp(x, 18) - lp(x, 60)
        return 0.5 * y * np.sin(np.pi * t) ** 2
    if kind == 'thud':
        n = int(0.5 * SR); t = np.arange(n) / SR
        return 0.9 * np.sin(2 * np.pi * (90 - 50 * t) * t) * env(n, 0.002, 0.12) + 0.15 * lp(rng.normal(0, 1, n), 8) * env(n, 0.001, 0.03)
    if kind == 'stamp':
        n = int(0.6 * SR); t = np.arange(n) / SR
        return 0.9 * np.sin(2 * np.pi * (70 - 30 * t) * t) * env(n, 0.001, 0.15) + 0.45 * lp(rng.normal(0, 1, n), 3) * env(n, 0.001, 0.05)
    if kind == 'pop':
        n = int(0.12 * SR); t = np.arange(n) / SR
        return 0.5 * np.sin(2 * np.pi * (600 + 900 * t / 0.12) * t) * env(n, 0.002, 0.03)
    if kind == 'tick':
        n = int(0.05 * SR); t = np.arange(n) / SR
        return 0.35 * np.sin(2 * np.pi * 2200 * t) * env(n, 0.0005, 0.008)
    if kind == 'key':
        n = int(0.09 * SR); t = np.arange(n) / SR
        return 0.4 * (lp(rng.normal(0, 1, n), 2) * env(n, 0.0005, 0.012) + np.sin(2 * np.pi * 180 * t) * env(n, 0.001, 0.03))
    if kind == 'sizzle':                            # pan sizzle: crackles over hiss — the Data Kitchen signature
        n = int(1.1 * SR); t = np.arange(n) / n
        hiss = (rng.normal(0, 1, n) - lp(rng.normal(0, 1, n), 4)) * 0.08
        crk = np.zeros(n)
        for p in rng.integers(0, n - 400, 70):
            crk[p:p + 300] += rng.normal(0, 1, 300) * np.exp(-np.arange(300) / 40) * rng.uniform(0.1, 0.5)
        return (hiss + crk * 0.5) * np.sin(np.pi * t) ** 0.6
    if kind == 'bell':
        n = int(1.2 * SR); t = np.arange(n) / SR
        return 0.3 * (np.sin(2 * np.pi * 1320 * t) + 0.5 * np.sin(2 * np.pi * 2640 * t) + 0.25 * np.sin(2 * np.pi * 3960 * t)) * env(n, 0.002, 0.35)
    raise KeyError(kind)
