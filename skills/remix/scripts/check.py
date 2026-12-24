"""Measure a finished remix, because nobody on the machine can listen to it."""
import subprocess

import numpy as np

from analysis import attacks, level, mode
from mixer import LEAD
from polish import EDGES, MIX, goal, powers
from synth import SR, flt

LIMITS = dict(grid=6.0, loudness=0.6, roll=2.0, jump=3.0, mid=-0.5, empty=-12.0, hold=(-1.5, 2.0), boxy=-4.5, bright=1.5, width=(-9.0, -2.0), tone=4.0, grows=1.0)


def clock(t):
    return f"{int(t // 60)}:{t % 60:04.1f}"


def loudness(path):
    text = subprocess.run(["ffmpeg", "-hide_banner", "-i", str(path), "-af", "ebur128=peak=true", "-f", "null", "-"], capture_output=True, text=True).stderr
    pick = lambda key: float([line.split()[1] for line in text.splitlines() if line.strip().startswith(key)][-1])
    return pick("I:"), pick("Peak:")


def decode(path):
    raw = subprocess.run(["ffmpeg", "-loglevel", "error", "-i", str(path), "-ac", "2", "-ar", str(SR), "-f", "f32le", "-"], check=True, capture_output=True).stdout
    return np.frombuffer(raw, np.float32).reshape(-1, 2).astype(float)


def grid_error(song):
    """How late the original drums land on the remix grid, in ms."""
    inst = song.stem("inst").mean(1)
    hits = attacks(inst, LEAD, song.BAR / 4, song.NB * 4)
    return round(1000 * mode(hits[:, 1], hits[:, 2]), 1) if len(hits) > 12 else None


def landing(x, song, b):
    """The groove itself is the hit; the limits are the usual range of 75 drops in liked remixes."""
    lows, boxy, highs, mids = (flt(x, "band", band, 4, True) for band in ([28, 150], [150, 500], [5000, 15000], [300, 4000]))
    part = lambda y, a, z: level(y[song.at(b, a * song.M / 4) : song.at(b, z * song.M / 4)])
    hit = part(x, 0, 2)
    jump, over, mid = hit - part(x, -1, 0), hit - part(x, -4, -1), part(mids, 0, 1) - part(mids, -4, -1)
    empty, bright = (part(y, -4, 0) - part(y, 8, 28) for y in (lows, highs))
    hold, mud = part(x, 0, 4) - part(x, 8, 28), part(boxy, 0, 28) - part(lows, 0, 28)
    low, high = LIMITS["hold"]
    return [
        ("jump from the gap", jump, jump >= LIMITS["jump"]), ("louder than the roll", over, over >= LIMITS["roll"]), ("midrange jump", mid, mid >= LIMITS["mid"]),
        ("bass gone before it", empty, empty <= LIMITS["empty"]), ("no hiss before it", bright, bright <= LIMITS["bright"]),
        ("groove holds after it", hold, low <= hold <= high), ("not boxy", mud, mud <= LIMITS["boxy"]),
    ]


def finish(x, backing, song, drops):
    """Width, tone and growth of the choruses, against the same reference drops."""
    counts = {sec["start"]: sec["count"] for sec in song.sections}
    where = np.zeros((len(x), 1))
    for b in drops:
        where[song.at(b + 1) : song.at(b + min(8, counts[b]))] = 1
    side, middle = (flt(y, "band", [4000, 14000]) * where[:, 0] for y in ((x[:, 0] - x[:, 1]) / 2, x.mean(1)))
    width, p = 10 * np.log10((side**2).sum() / ((middle**2).sum() + 1e-12) + 1e-12), powers(x, where)
    off = 10 * np.log10(p / goal(p, MIX))
    worst = int(np.argmax(np.abs(off)))
    low, high = LIMITS["width"]
    results = [("highs are wide", f"{width:.1f} dB", low <= width <= high), ("tone against the references", f"{off[worst]:+.1f} dB around {EDGES[worst]}-{EDGES[worst + 1]} Hz", abs(off[worst]) <= LIMITS["tone"])]
    highs = flt(backing.mean(1), "band", [7000, 14000])
    for b in drops:
        if counts[b] >= 10:
            more = level(highs[song.at(b + 8) : song.at(b + counts[b])]) - level(highs[song.at(b) : song.at(b + 8)])
            results.append((f"drop at {clock(song.seconds(b))}: backing grows after eight bars", f"{more:.1f} dB", more >= LIMITS["grows"]))
    return results


def report(path, song, drops, lead, target, backing):
    """Print section times and a pass or fail line for every measured property."""
    stereo = decode(path)
    x = stereo.mean(1)
    for sec in song.sections:
        print(f"{clock(song.seconds(sec['start'])):>7s}  {sec['type']:6s} {sec['count']:3d} bars  source {sec['bars'][0]}-{sec['bars'][1]}  {level(x[song.at(sec['start']) : song.at(sec['start'] + sec['count'])]):6.1f} dB")
    total, peak = loudness(path)
    results = [("loudness", f"{total} LUFS", abs(total - target) <= LIMITS["loudness"]), ("clipped samples", int((np.abs(x) >= 0.999).sum()), bool((np.abs(x) < 0.999).all())), ("peak", f"{peak} dBFS", peak < 0)]
    results.append(("voice above backing", f"{lead} dB", 1.8 <= lead <= 4.5))
    error = grid_error(song)
    results.append(("original drums against grid", f"{error} ms", error is None or abs(error) <= LIMITS["grid"]))
    for b in drops:
        name = f"drop at {clock(song.seconds(b))}: "
        results += [(name + what, f"{value:.1f} dB", good) for what, value, good in landing(x, song, b)]
    results += finish(stereo, backing, song, drops) if drops else []
    for name, value, good in results:
        print(f"{'PASS' if good else 'FAIL'}  {name}: {value}")
    return all(good for *_, good in results)
