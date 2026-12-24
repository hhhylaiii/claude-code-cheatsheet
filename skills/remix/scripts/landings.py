"""What goes off when a chorus lands: real instruments playing one huge note in the key of the song."""
import numpy as np
from scipy.signal import fftconvolve

from sampler import PRE, note, shot
from synth import SR, comp, fade, flt, limit, tt

GRAN, TIMPANI = 29.0, 42.26


def near(target, pitch):
    """Semitones from a drum's own pitch to the closest octave of the target."""
    return (target - pitch + 6) % 12 - 6


def stack(size, *parts):
    """Mix (sound, gain, start in seconds) parts; everything is early by PRE seconds."""
    out = np.zeros((int(size * SR), 2))
    for x, g, at in parts:
        i = int(at * SR)
        x = x[: len(out) - i]
        out[i : i + len(x)] += g * x
    return out


def drum(r, at=0.0, g=1.0):
    """An orchestral bass drum and timpani tuned to the root, with a giant frame drum on top."""
    return [(shot("gran", 2.4, near(r, GRAN)), 0.5 * g, at), (shot("timpani_low", 2.0, near(r, TIMPANI)), 0.8 * g, at), (shot("giant", 1.2), 0.5 * g, at), (shot("sticks", 1.2), 0.5 * g, at)]


def chord(instrument, pitches, g, at=0.0, seconds=2.0):
    return [(note(instrument, p, seconds), g, at) for p in pitches]


def piano(bar, r, steps, third):
    """The lowest octaves of a concert grand, struck as hard as possible."""
    low = r - 12 if r >= 36 else r
    keys = [low, low + 12, low + 19, low + 24, *([low + 24 + third] if third else [])]
    return stack(2.4 * bar, *drum(r, g=0.8), *chord("piano", keys[:2], 1.0, seconds=2.2 * bar), *chord("piano", keys[2:], 0.7, seconds=2.2 * bar), (shot("gong", 2.0 * bar, -5.0), 0.25, 0.0))


def orchestra(bar, r, steps, third):
    """The whole orchestra on one short chord."""
    top, low = r + 24 + (third or 0), r - 12 if r >= 36 else r
    return stack(2.0 * bar, *drum(r), (shot("clash", 1.5), 0.2, 0.0), (shot("gong", 1.8 * bar, -4.0), 0.4, 0.0), *chord("piano", (low, low + 12), 0.6), *chord("tuba", (r,), 0.7), *chord("trombone", (r, r + 7, r + 12), 0.7), *chord("horn", (r + 12, r + 19, top), 0.6), *chord("bass", (r - 12 if r >= 40 else r,), 0.7), *chord("cello", (r, r + 12), 0.55), *chord("viola", (r + 19, r + 24), 0.5), *chord("violin", (r + 24, top + 12 if third else r + 31), 0.45))


def strings(bar, r, steps, third):
    """Low strings and timpani digging in three times."""
    unit, parts = bar / steps, []
    for k, g in zip((0, 3, 6) if steps == 16 else (0, 2, 4), (1.0, 0.75, 0.95)):
        at = k * unit
        parts += [*chord("bass", (r - 12 if r >= 40 else r,), 0.8 * g, at, 1.0), *chord("cello", (r, r + 7, r + 12), 0.65 * g, at, 1.0), *chord("viola", (r + 19, r + 24), 0.45 * g, at, 1.0), *chord("violin", (r + 24, r + 24 + (third or 7)), 0.4 * g, at, 1.0)]
        parts += drum(r, at, 0.8 * g)
    return stack(2.2 * bar, *parts)


def drums(bar, r, steps, third):
    """A line of giant drums playing one short phrase together."""
    unit, parts = bar / steps, []
    for k, g in zip((0, 3, 6, 7) if steps == 16 else (0, 2, 4, 5), (1.0, 0.6, 0.65, 0.9)):
        at = k * unit
        parts += [(shot("giant", 1.4, -2.0), 0.9 * g, at), (shot("giant2", 1.4, -3.5), 0.8 * g, at + 0.008), (shot("sticks", 1.4, -1.0), 1.0 * g, at + 0.004), (shot("tenor", 1.2, -5.0), 0.7 * g, at + 0.011), (shot("tenor2", 1.2, -4.0), 0.6 * g, at)]
    return stack(2.2 * bar, *drum(r, g=1.1), *parts, *chord("piano", (r - 12 if r >= 36 else r, r, r + 7), 0.9, seconds=1.8 * bar))


def gong(bar, r, steps, third):
    """A great gong with the bass drum and the bottom of the piano under it."""
    return stack(2.6 * bar, *drum(r), (shot("gong", 2.5 * bar, -4.0), 0.9, 0.0), *chord("piano", (r - 12 if r >= 36 else r, r), 0.6, seconds=2.0 * bar), *chord("bass", (r - 12 if r >= 40 else r,), 0.5))


def glue(x):
    """Press the players together a little without breaking up their sound."""
    x = flt(x, "high", 30)
    x = x - 0.45 * flt(x, "low", 62)
    x = comp(x / np.abs(x).max(), -15, 2.2, 0.015, 0.18)
    x = x / np.abs(x).max()
    x = limit(x, 0.5)
    first = flt(x, "high", 60)[int(PRE * SR) : int((PRE + 0.35) * SR)]
    return 0.25 * x / np.sqrt((first**2).mean())


def room(x, size=2.6):
    """A concert hall, whose treble dies away sooner than its bass."""
    t, g = tt(size), np.random.default_rng(21)
    raw = g.standard_normal((len(t), 2))
    ir = sum(flt(raw, "band", b) * np.exp(-t * 6.9 / d)[:, None] * w for b, d, w in (((90, 350), 2.6, 1.0), ((350, 1400), 2.1, 1.0), ((1400, 4500), 1.3, 0.8), ((4500, 9000), 0.7, 0.5)))
    ir[: int(0.022 * SR)] = 0
    for at, side in zip(g.uniform(0.012, 0.075, 14), g.uniform(0, 1, 14)):
        ir[int(at * SR)] += np.array([side, 1 - side]) * 14 * (0.08 - at) / 0.08
    tail = int(0.7 * size * SR)
    return fade(fftconvolve(np.pad(x, ((0, tail), (0, 0))), ir / np.sqrt((ir**2).sum(0)), axes=0)[: len(x) + tail], 0.001, 0.5)


HITS = dict(piano=piano, orchestra=orchestra, strings=strings, drums=drums, gong=gong)


def kick(r, own):
    """Nothing but the kick drum of the song."""
    return stack(0.5, (own[:, None], 1.0, PRE))


def bassdrum(r, own):
    """The kick drum of the song with one concert bass drum under it."""
    low = shot("gran", 1.2, near(r, GRAN))
    return stack(1.3, (own[:, None], 1.0, PRE), (low / np.abs(low).max(), 0.9, 0.0))


PLAIN = dict(kick=kick, bassdrum=bassdrum)
