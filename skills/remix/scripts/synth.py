"""Synthesised drums, bass and hits; every sound is made here, nothing is sampled."""
from functools import lru_cache

import numpy as np
from scipy.signal import butter, lfilter, sosfilt, sosfiltfilt

SR = 44100
R = np.random.default_rng(11)
BRASS_SEED = 18


def hz(m):
    return 440 * 2 ** ((np.asarray(m, float) - 69) / 12)


def tt(d):
    return np.arange(int(d * SR)) / SR


def db(x):
    return 10 ** (x / 20)


@lru_cache(None)
def _sos(kind, f, o):
    return butter(o, f, kind, fs=SR, output="sos")


def flt(x, kind, f, o=2, zero=False):
    f = tuple(f) if isinstance(f, (list, tuple)) else f
    return (sosfiltfilt if zero else sosfilt)(_sos(kind, f, o), x, axis=0)


def noise(d):
    return R.standard_normal(int(d * SR))


def fade(x, a=0.003, r=0.01):
    n, na, nr = len(x), max(1, int(a * SR)), max(1, int(r * SR))
    e = np.minimum(1, np.arange(n) / na) * np.minimum(1, np.arange(n, 0, -1) / nr)
    return x * (e if x.ndim == 1 else e[:, None])


def saw(f, d, ph=0.0):
    f = np.broadcast_to(f, int(d * SR))
    dt = f / SR
    p = (ph + np.cumsum(dt)) % 1
    x = 2 * p - 1
    lo, hi = p < dt, p > 1 - dt
    u = p[lo] / dt[lo]
    x[lo] -= u + u - u * u - 1
    u = (p[hi] - 1) / dt[hi]
    x[hi] -= u * u + u + u + 1
    return x


def supersaw(m, d, det=0.14, n=7):
    out = np.zeros((int(d * SR), 2))
    for i in range(n):
        k = 2 * i / (n - 1) - 1
        x = saw(hz(m + det * k), d, R.random())
        out += x[:, None] * np.array([1 - 0.7 * k, 1 + 0.7 * k]) / n
    return out


def morph(x, cuts, lfo):
    """Fake a moving low-pass by blending fixed ones."""
    bank = [flt(x, "low", c, 4) for c in cuts]
    pos = np.clip(lfo, 0, 1) * (len(cuts) - 1)
    out = np.zeros_like(x)
    for i, b in enumerate(bank):
        w = np.clip(1 - np.abs(pos - i), 0, 1)
        out += b * (w if x.ndim == 1 else w[:, None])
    return out


@lru_cache(None)
def club(base=56, dec=9.5, punch=0.55, click=0.5):
    """A layered club kick: body, chest punch and beater click."""
    t = tt(0.27)
    x = np.sin(2 * np.pi * np.cumsum(base + 210 * np.exp(-t * 40)) / SR) * np.exp(-t * dec)
    x += punch * np.sin(2 * np.pi * np.cumsum(108 + 160 * np.exp(-t * 70)) / SR) * np.exp(-t * 26)
    x = np.tanh(2.3 * x) + click * flt(noise(0.27), "band", [1800, 6500]) * np.exp(-t * 170)
    return fade(x / np.abs(x).max(), 0.0004, 0.04)


@lru_cache(None)
def clap(tone=0.0, dec=16.0, lo=900, hi=8500):
    t = tt(0.34)
    e = sum(np.where(t >= o, np.exp(-np.maximum(0, t - o) * 110), 0) for o in (0, 0.010, 0.021)) + 0.75 * np.where(t > 0.026, np.exp(-t * dec), 0)
    x = flt(noise(0.34), "band", [lo, hi]) * e
    return fade(x / np.abs(x).max() + tone * np.sin(2 * np.pi * np.cumsum(185 + 90 * np.exp(-t * 60)) / SR) * np.exp(-t * 24), 0.0005, 0.05)


@lru_cache(None)
def snare(body=200, dec=13.0, bright=0.8):
    t = tt(0.3)
    x = np.sin(2 * np.pi * np.cumsum(body * (1 + 0.9 * np.exp(-t * 90))) / SR) * np.exp(-t * 20) + 0.4 * np.sin(2 * np.pi * body * 1.62 * t) * np.exp(-t * 28)
    n = flt(noise(0.3), "band", [1200, 11000]) * np.exp(-t * dec)
    x = np.tanh(2.2 * (0.8 * x + bright * n))
    return fade(x / np.abs(x).max(), 0.0005, 0.04)


@lru_cache(None)
def hat(dec=75.0, d=0.07, lo=7500, seed=0):
    t = tt(d)
    m = sum(np.sign(np.sin(2 * np.pi * f * t + seed)) for f in (3140, 4210, 5330, 6470, 7920, 9130))
    x = flt(0.35 * m + noise(d), "high", lo, 4) * np.exp(-t * dec)
    return fade(x / np.abs(x).max(), 0.0004, 0.01)


@lru_cache(None)
def crash(d=2.2, dec=2.4):
    t = tt(d)
    x = np.stack([flt(noise(d), "high", 3800, 2) for _ in "LR"], 1) * (np.exp(-t * dec) + 0.6 * np.exp(-t * 14))[:, None]
    return fade(x / np.abs(x).max(), 0.0005, 0.3)


def riser(d, tone=True):
    t = tt(d)
    x = morph(noise(d), (400, 1200, 3500, 11000), t / d) * (t / d) ** 2
    y = saw(hz(45) * 2 ** (2 * (t / d) ** 1.6), d) * (t / d) ** 2 * 0.25 if tone else 0
    return fade(flt(x / np.abs(x).max() + y, "high", 250), 0.01, 0.004)


@lru_cache(None)
def boom(d=2.0):
    t = tt(d)
    x = np.tanh(2.2 * np.sin(2 * np.pi * np.cumsum(36 + 70 * np.exp(-t * 7)) / SR) * np.exp(-t * 2.6)) + 0.25 * flt(noise(d), "low", 900) * np.exp(-t * 5)
    return fade(x / np.abs(x).max(), 0.0005, 0.3)


def sub808(path, d, drive=3.0, dec=1.0, grit=0.25):
    """A gliding 808; path is [(fraction, midi), ...]."""
    t = tt(d)
    f = hz(np.interp(t / d, [p[0] for p in path], [p[1] for p in path])) + 60 * np.exp(-t * 55)
    ph = 2 * np.pi * np.cumsum(f) / SR
    x = np.tanh(drive * np.sin(ph) * np.exp(-t * dec)) + grit * flt(np.tanh(9 * np.sin(ph + 0.4) * np.exp(-t * dec)), "band", [180, 2600])
    return fade(x, 0.002, 0.025)


@lru_cache(None)
def hey(seed=0, d=0.3):
    """A small shouting crowd made with vowel formants."""
    g, t, out = np.random.default_rng(seed), tt(d), np.zeros((int(d * SR), 2))
    for _ in range(9):
        f0 = g.uniform(115, 235) * (1 + 0.16 * np.exp(-t * 9) - 0.22 * t / d)
        src = saw(f0 * (1 + 0.012 * np.cumsum(g.standard_normal(len(t))) / 40), d, g.random()) + 0.25 * g.standard_normal(len(t))
        a = sum(flt(src, "band", [c * 0.88, c * 1.12]) * k for c, k in ((560, 1), (1780, 0.8), (2550, 0.5)))
        b = sum(flt(src, "band", [c * 0.88, c * 1.12]) * k for c, k in ((330, 0.9), (2150, 0.7), (2950, 0.45)))
        w = np.clip((t - 0.09) / 0.12, 0, 1)
        h = flt(g.standard_normal(len(t)), "band", [900, 5000]) * np.exp(-t * 45) * 0.5
        v = np.roll((a * (1 - w) + b * w) * np.minimum(1, t / 0.018) * np.exp(-np.maximum(0, t - 0.1) * 13) + h, int(g.uniform(0, 0.014) * SR))
        pan = g.uniform(-0.8, 0.8)
        out += v[:, None] * np.array([1 - pan, 1 + pan])
    out = np.tanh(1.6 * out / np.abs(out).max())
    return fade(out, 0.001, 0.05)


def heavy():
    """A dark half-time snare: low body, clap and a rough tail."""
    a, c = snare(158, 9.5, 0.55), clap(0.6, 9, 700, 6500)
    x = np.zeros(max(len(a), len(c)))
    x[: len(a)] += a
    x[: len(c)] += 0.8 * c
    x = np.tanh(1.8 * x)
    return x / np.abs(x).max()


def deep(d=0.34):
    """A lower, dirtier kick than the club one."""
    t = tt(d)
    x = np.sin(2 * np.pi * np.cumsum(46 + 170 * np.exp(-t * 36)) / SR) * np.exp(-t * 7.5) + 0.5 * np.sin(2 * np.pi * np.cumsum(92 + 130 * np.exp(-t * 60)) / SR) * np.exp(-t * 22)
    x = np.tanh(3.4 * x) + 0.4 * flt(noise(d), "band", [1500, 5000]) * np.exp(-t * 150)
    return fade(x / np.abs(x).max(), 0.0004, 0.05)


def crew(q):
    """The shouting crowd, slowed down so it sounds bigger and lower."""
    x = hey(q)
    i = np.arange(0, len(x) - 1, 0.8)
    return np.stack([np.interp(i, np.arange(len(x)), x[:, c]) for c in (0, 1)], 1)


def braam(d, shift=0, seed=BRASS_SEED):
    """A dark, growling low brass hit that sags in pitch at the end."""
    t, phase = tt(d), np.random.default_rng(seed)
    f = lambda n, c: hz(n + shift + c - 1.6 * np.clip((t / d - 0.55) / 0.45, 0, 1) ** 2)
    x = np.stack([sum(w * saw(f(n, side * c), d, phase.random()) for n, w in ((27, 0.8), (39, 1), (46, 0.7), (51, 0.6)) for c in (0.05, 0.13)) for side in (-1, 1)], 1)
    x = morph(x, (260, 900, 2600), np.minimum(1, t / 0.05) * np.exp(-t * 0.8))
    x = np.tanh(3.2 * x / np.abs(x).max()) * np.exp(-t * 0.7)[:, None]
    return fade(x, 0.002, 0.12)


def anvil(d=0.9):
    """A cold metal strike."""
    t = tt(d)
    x = sum(w * np.sin(2 * np.pi * f * t) * np.exp(-t * q) for f, w, q in ((311, 1, 7), (524, 0.8, 9), (873, 0.7, 11), (1410, 0.5, 14), (2290, 0.35, 18)))
    x = np.tanh(2 * x) + 0.6 * flt(noise(d), "band", [900, 4200]) * np.exp(-t * 60)
    return fade(x / np.abs(x).max(), 0.0004, 0.1)


def comp(x, thr, ratio, att=0.004, rel=0.12):
    p = (x**2).mean(1) if x.ndim > 1 else x**2
    a, r = np.exp(-1 / (att * SR)), np.exp(-1 / (rel * SR))
    fast, slow = lfilter([1 - a], [1, -a], p), lfilter([1 - r], [1, -r], p)
    e = np.sqrt(np.maximum(fast, slow)) + 1e-9
    g = np.minimum(1, (db(thr) / e) ** (1 - 1 / ratio))
    return x * (g[:, None] if x.ndim > 1 else g)
