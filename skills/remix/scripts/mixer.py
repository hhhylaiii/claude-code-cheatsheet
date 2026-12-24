"""The song timeline built from a plan, and the mixing desk."""
import numpy as np
from scipy.io import wavfile
from scipy.signal import fftconvolve, lfilter, resample_poly

from polish import fill, pocket
from synth import SR, comp, db, fade, flt, limit, noise, tt

LEAD, RING, JOIN = 0.005, 3.0, 1764
PEAK_BUSES = ("kick", "snr", "roll", "hat", "fx", "hey", "hit")
UNDUCKED = ("kick", "snr", "roll", "vox", "low", "fx", "hey", "hit")
DRUM_BUSES = ("kick", "snr", "hat", "roll", "hey")
DRUM_SPEED = 150 / 140


class Song:
    """Lays source bars end to end, so a plan can cut, reorder or start anywhere."""

    def __init__(self, plan, work):
        self.plan, self.work, self.M = plan, work, plan["steps"]
        self.rate = plan["rate256"] / 256
        self.BAR = plan["bar_seconds"] / self.rate
        self.S = self.BAR / self.M
        self.first = plan["first_bar"] / self.rate
        self.sections, self.source = [], []
        for item in plan["sections"]:
            a, b = item["bars"]
            self.sections.append({**item, "start": len(self.source), "count": b - a + 1})
            self.source += range(a, b + 1)
        self.NB = len(self.source)
        self.N = int((LEAD + self.NB * self.BAR + RING) * SR)

    def at(self, bar, step=0.0):
        return int((LEAD + bar * self.BAR + step * self.S) * SR)

    def seconds(self, bar, step=0.0):
        return LEAD + bar * self.BAR + step * self.S

    def stem(self, name, tail=0.6):
        """Read a stretched stem and assemble it in plan order."""
        x = wavfile.read(self.work / f"{self.plan['rate256']}_{name}.wav")[1].astype(float)
        out, bar = np.zeros((self.N, 2)), 0
        while bar < self.NB:
            end = bar + 1
            while end < self.NB and self.source[end] == self.source[end - 1] + 1:
                end += 1
            lead = JOIN if bar else int(LEAD * SR)
            a = int((self.first + self.source[bar] * self.BAR) * SR) - lead
            length = self.at(end) - self.at(bar) + lead + (int(tail * SR) if end == self.NB else 0)
            piece = x[max(0, a) : a + length]
            piece = np.pad(piece, ((max(0, -a), 0), (0, 0)))
            piece = fade(piece.copy(), lead / SR, JOIN / SR if end < self.NB else tail)
            i = self.at(bar) - lead
            out[i : i + len(piece)] += piece[: self.N - i]
            bar = end
        return out

    def roots(self, bar):
        return [self.plan["midi_roots"][n] for n in self.plan["roots"][self.source[bar]]]

    def span(self, *bars):
        """A smooth on/off envelope over bar ranges of the remix."""
        e = np.zeros(self.N)
        for a, z in bars:
            e[self.at(a) : self.at(z)] = 1
        return flt(e, "low", 12, zero=True)[:, None]


def voice(x, highpass=120):
    """Gate, compress and brighten a separated vocal."""
    x = flt(x, "high", highpass, 4)
    e = np.sqrt(lfilter([0.0008], [1, -0.9992], (x**2).mean(1)))
    x = x * np.clip((e / db(-44)) ** 1.5, 0, 1)[:, None]
    x = comp(comp(x, -20, 3.5), -14, 6, 0.001, 0.06)
    return x + 0.55 * flt(x, "band", [2800, 7500]) + 0.25 * flt(x, "high", 9000)


def squeeze(x):
    """Play a drum hit slightly faster, which tightens it."""
    i = np.arange(0, len(x) - 1, DRUM_SPEED)
    pick = lambda c: np.interp(i, np.arange(len(x)), c)
    return pick(x) if x.ndim == 1 else np.stack([pick(x[:, c]) for c in (0, 1)], 1)


class Mix:
    """Buses with levels set by loudness, ducking and a reverb send; `backing` is the last mix without the voice."""

    def __init__(self, song):
        self.s, self.b, self.k = song, {}, []

    def add(self, bus, x, bar, step=0.0, g=1.0, pan=0.0):
        n = self.s.N
        y = self.b.setdefault(bus, np.zeros((n, 2)))
        i = self.s.at(bar, step)
        if i < 0 or i >= n:
            return
        x = squeeze(x) if bus in DRUM_BUSES else x
        if x.ndim == 1:
            x = x[:, None] * np.array([np.sqrt(1 - pan), np.sqrt(1 + pan)])
        x = x[: n - i]
        y[i : i + len(x)] += g * x
        if bus == "kick":
            self.k.append((i, g))

    def put(self, bus, x):
        self.b[bus] = self.b.get(bus, 0) + x

    def duck(self, depth=0.96, release=0.2):
        env = np.ones(self.s.N)
        for i, g in self.k:
            t = tt(release)[: self.s.N - i]
            env[i : i + len(t)] = np.minimum(env[i : i + len(t)], 1 - depth * min(1, g) * (1 - (t / release) ** 1.4))
        return env

    def leveled(self, name, target):
        x = self.b[name]
        if not np.abs(x).max():
            return x
        if name in PEAK_BUSES:
            return x * db(target) / np.abs(x).max()
        w = x if name == "bass" else flt(x, "high", 60) + 0.6 * flt(x, "high", 1500)
        p = np.add.reduceat((w**2).mean(1), np.arange(0, len(x), SR // 4)) / (SR // 4)
        return x * db(target) / np.sqrt(np.sort(p)[-len(p) // 3 :].mean())

    def render(self, path, levels, wet, ride, loud):
        """Mix to a file; returns how far the voice sits above the backing in loud bars."""
        n, env = self.s.N, self.duck()
        t = tt(1.2)
        ir = np.stack([flt(noise(1.2), "band", [350, 9000]) * np.exp(-t * 6.9 / 1.2) for _ in "LR"], 1)
        ir[: int(0.012 * SR)] = 0
        ir /= np.sqrt((ir**2).sum(0))
        stems, send = {}, np.zeros((n, 2))
        for name in self.b:
            x = self.leveled(name, levels[name])
            if name not in UNDUCKED:
                x = x * (env if name == "bass" else 1 - 0.75 * (1 - env))[:, None]
            stems[name] = x
        low = pocket(stems["vox"])
        movable = [k for k in ("bed", "lead") if k in stems]
        for name in {*movable, "gtr"} & {*stems}:
            stems[name] = stems[name] - low * flt(stems[name], "band", [400, 5000], 2, True)
        stems |= fill(stems, movable, [k for k in stems if k not in ("vox", "low", "hit", "roll", *movable)], loud)
        for name, x in stems.items():
            send += x * wet.get(name, 0)
        self.backing = sum(x for k, x in stems.items() if k not in ("vox", "low"))
        y = sum(stems.values()) + fftconvolve(send, ir, axes=0)[:n]
        tap, e = int(self.s.BAR / 4 * SR), flt(stems["vox"], "band", [500, 4500])
        y += sum(np.roll(e[:, ::-1] if j % 2 else e, tap * (j + 1), 0) * 0.07 * 0.5**j for j in range(3))
        y = comp(flt(y, "high", 30) * ride, -3, 2.0, 0.012, 0.16)
        y = limit(y, 1.4)
        y = resample_poly(np.tanh(0.95 * resample_poly(y, 2, 1)), 1, 2)[:n]
        y = fade(y[: self.s.at(self.s.NB) + int(1.9 * SR)], 0.001, 0.8)
        wavfile.write(path, SR, (0.9 * y / np.abs(y).max()).astype(np.float32))
        power = lambda x: 10 * np.log10((flt(x, "band", [400, 4000]) ** 2 * loud).sum() + 1e-12)
        return float(power(stems["vox"]) - power(self.backing))
