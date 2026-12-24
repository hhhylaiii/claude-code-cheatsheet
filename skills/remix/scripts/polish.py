"""Mixing moves copied from the remixes the listener likes: tone, width and room for the voice."""
import numpy as np

from synth import SR, comp, db, flt

EDGES = (240, 450, 900, 1800, 3600, 7000, 14000)
VOICE = (-6.6, -5.1, -6.9, -10.1, -13.4, -13.4)
BACKING = (-4.5, -6.3, -7.3, -10.4, -11.8, -13.9)
MIX = (-6.2, -5.4, -6.9, -9.9, -12.8, -13.7)
POCKET = 4.0


def powers(x, where):
    """Energy per band of the parts of x that `where` keeps."""
    p = np.abs(np.fft.rfft(x.mean(1) * where[:, 0])) ** 2
    cuts = [int(f * len(x) / SR) for f in EDGES]
    return np.array([p[a:z].sum() for a, z in zip(cuts, cuts[1:])]) + 1e-9


def goal(p, shape):
    """The band energies p would have with the wanted balance at the same total."""
    want = 10 ** (np.array(shape) / 10)
    return want * p.sum() / want.sum()


def shaped(x, gains):
    """Apply one gain in dB per band, joined by smooth slopes, without moving anything in time."""
    centres = [EDGES[0] / 2, *np.sqrt(np.array(EDGES[:-1]) * EDGES[1:])]
    f = np.maximum(np.fft.rfftfreq(len(x), 1 / SR), 1)
    curve = db(np.interp(np.log(f), np.log(centres), [0, *gains]))
    return np.fft.irfft(np.fft.rfft(x, axis=0) * curve[:, None], len(x), axis=0)


def clear(x, where):
    """Pull a voice towards the reference tone, then calm the esses that the added air brings up."""
    if not x.any():
        return x
    p = powers(x, where)
    x = shaped(x, np.clip(10 * np.log10(goal(p, VOICE) / p), -4, [2, 7, 7, 7, 7, 7]) * 0.9)
    top = flt(x, "high", 5500, 2, True)
    loud = np.sqrt((top**2).mean(1))
    limit = 20 * np.log10(np.percentile(loud[loud > loud.max() * 0.02], 90))
    return x - top + comp(top, limit, 4, 0.001, 0.05)


def spread(x, amount=0.4, start=1500):
    """Widen a voice with a slowly drifting copy that cancels out on a mono speaker."""
    mono = flt(x.mean(1), "high", start)
    i = np.arange(len(x))
    late = np.interp(i - SR * (0.014 + 0.0025 * np.sin(2 * np.pi * 0.4 * i / SR)), i, mono, left=0)
    return x + amount * late[:, None] * np.array([1, -1])


def fill(stems, movable, fixed, where):
    """Shape the movable layers so that they and the fixed layers together get the reference tone."""
    ours, theirs = powers(sum(stems[k] for k in movable), where), powers(sum(stems[k] for k in fixed), where)
    need = np.maximum(goal(ours + theirs, BACKING) - theirs, ours * 0.1)
    gains = np.clip(10 * np.log10(need / ours), -4, [0, 8, 8, 8, 8, 8])
    return {k: shaped(stems[k], gains) for k in movable}


def pocket(voice, depth=POCKET):
    """Gain for the middle of the backing: lower while somebody sings, full in the pauses."""
    e = np.sqrt(np.maximum(flt((flt(voice, "band", [400, 4000]) ** 2).mean(1), "low", 12, zero=True), 0))
    on = np.clip((20 * np.log10(e / max(np.percentile(e, 90), db(-50)) + 1e-6) + 14) / 6, 0, 1)
    return (1 - db(-depth)) * np.clip(flt(on, "low", 5, zero=True), 0, 1)[:, None]
