"""Measure a finished remix, because nobody on the machine can listen to it."""
import subprocess

import numpy as np

from analysis import attacks, level, mode
from mixer import LEAD
from synth import SR, flt

LIMITS = dict(contrast=8.0, sub=3.0, roll=2.0, grid=6.0, loudness=0.6)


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


def report(path, song, drops, lead, target):
    """Print section times and a pass or fail line for every measured property."""
    x = decode(path).mean(1)
    part = lambda bar, a, b: level(x[song.at(bar, a) : song.at(bar, b)])
    for sec in song.sections:
        print(f"{clock(song.seconds(sec['start'])):>7s}  {sec['type']:6s} {sec['count']:3d} bars  source {sec['bars'][0]}-{sec['bars'][1]}  {level(x[song.at(sec['start']) : song.at(sec['start'] + sec['count'])]):6.1f} dB")
    total, peak = loudness(path)
    results = [("loudness", f"{total} LUFS", abs(total - target) <= LIMITS["loudness"]), ("clipped samples", int((np.abs(x) >= 0.999).sum()), bool((np.abs(x) < 0.999).all())), ("peak", f"{peak} dBFS", peak < 0)]
    results.append(("voice above backing", f"{lead} dB", 1.8 <= lead <= 4.5))
    error = grid_error(song)
    results.append(("original drums against grid", f"{error} ms", error is None or abs(error) <= LIMITS["grid"]))
    M = song.M
    for b in drops:
        hit = part(b, 0, M / 2)
        mids = flt(x, "band", [300, 4000], 4, True)
        gap, roll = part(b, -M // 4, 0), part(b, -M, -M // 4)
        results.append((f"drop at {clock(song.seconds(b))}: jump from the gap", f"{hit - gap:.1f} dB", hit - gap >= LIMITS["contrast"]))
        results.append((f"drop at {clock(song.seconds(b))}: louder than the roll", f"{hit - roll:.1f} dB", hit - roll >= LIMITS["roll"]))
        mid = level(mids[song.at(b) : song.at(b, M / 4)]) - level(mids[song.at(b, -M) : song.at(b, -M // 4)])
        results.append((f"drop at {clock(song.seconds(b))}: midrange jump", f"{mid:.1f} dB", mid >= 1.0))
        subs = flt(x, "band", [28, 65], 4, True)
        beat = lambda bar: level(subs[song.at(bar) + int(0.06 * SR) : song.at(bar) + int(0.5 * SR)])
        deep = beat(b) - np.mean([beat(b + n) for n in (1, 2, 3)])
        results.append((f"drop at {clock(song.seconds(b))}: sub above the groove", f"{deep:.1f} dB", deep >= LIMITS["sub"]))
    for name, value, good in results:
        print(f"{'PASS' if good else 'FAIL'}  {name}: {value}")
    return all(good for *_, good in results)
