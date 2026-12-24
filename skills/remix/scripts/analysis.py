"""Measure tempo, meter, bar lines, chords and vocal activity of a song."""
import librosa
import numpy as np
from scipy.signal import butter, sosfilt, sosfiltfilt

from stems import SR, read

NAMES = "C C# D Eb E F F# G Ab A Bb B".split()
HOP = 64
BAR_SECONDS = (1.3, 2.6)
TARGET_BAR = 4 * 60 / 170
RATE_LIMITS = (1.05, 1.22)
SLOPES = 40


def band(x, low, high):
    return sosfiltfilt(butter(4, [low, high], "band", fs=SR, output="sos"), x, axis=0)


def level(x):
    return 20 * np.log10(np.sqrt((x**2).mean()) + 1e-6)


def onsets(y, low, high):
    mel = librosa.feature.melspectrogram(y=y, sr=SR, n_fft=1024, hop_length=HOP, n_mels=40, fmin=low, fmax=high)
    return librosa.onset.onset_strength(S=librosa.power_to_db(mel, ref=np.max, top_db=60), sr=SR, hop_length=HOP)


def pulse(strength, rates):
    """Fourier strength of the onsets at each rate per minute."""
    x = strength[::4] - strength[::4].mean()
    t = np.arange(len(x)) * 4 * HOP / SR
    return np.array([np.abs(np.sum(x * np.exp(-2j * np.pi * t * r / 60))) for r in rates])


def meters(strength):
    """Rank bar lengths, counted as 12 steps (three-feel) or 16 steps (four-feel)."""
    grid = np.arange(60 / BAR_SECONDS[1] * 2, 60 / BAR_SECONDS[0] * 16 + 2, 0.1)
    power = pulse(strength, grid)
    near = lambda r: power[max(0, int((r - grid[0]) / 0.1) - 2) : int((r - grid[0]) / 0.1) + 4].max()
    out = []
    for r in np.arange(60 / BAR_SECONDS[1], 60 / BAR_SECONDS[0], 0.05):
        out.append((near(2 * r) + near(4 * r) + near(8 * r) + 0.7 * near(16 * r), 16, r))
        lilt = min(1.0, 2.5 * near(2 * r) / (near(6 * r) + 1e-9))
        out.append((near(2 * r) + lilt * (2 * near(6 * r) + 0.7 * near(12 * r)), 12, r))
    best = []
    for score, steps, r in sorted(out, reverse=True):
        if all(steps != b[1] or abs(r / b[2] - 1) > 0.02 for b in best):
            best.append((score, steps, r))
        if len(best) == 6:
            break
    return best


def fine_rate(strength, steps, rate):
    """Sharpen the bar rate, and snap it when the tempo is a whole number."""
    fast = (6, 12) if steps == 12 else (8, 16)
    grid = rate * (1 + np.arange(-0.004, 0.004, 0.00004))
    rate = float(grid[int(np.argmax(sum(pulse(strength, grid * f) for f in fast)))])
    beats = 3 if steps == 12 else 4
    whole = round(rate * beats)
    return whole / beats if abs(rate * beats / whole - 1) < 5e-4 else rate


def attacks(y, start, step, count):
    """Time, lateness and strength of every sharp attack near a grid step."""
    e = sosfilt(butter(2, 5000, "high", fs=SR, output="sos"), y) ** 2
    e = np.log(np.convolve(e, np.ones(88) / 88)[: len(y)][::44] + 1e-9)
    reach, found = int(min(50, step * 500)), []
    for i in range(count):
        t = start + i * step
        j = int(t * SR / 44)
        if j - reach < 0 or j + reach + 5 > len(e):
            continue
        rise = e[j - reach + 5 : j + reach + 5] - e[j - reach : j + reach]
        k = int(np.argmax(rise))
        if rise[k] > 1.8:
            found.append((t, (k + 3 - reach) * 44 / SR, rise[k]))
    return np.array(found).reshape(-1, 3)


def mode(late, weight, width=0.003):
    grid = np.arange(-0.06, 0.06, 0.0005)
    return float(grid[int(np.argmax(np.exp(-(((late[None, :] - grid[:, None]) / width) ** 2)) @ weight))])


def refine(y, start, step):
    """Fit start and step to all sharp attacks at once; also return the share of them on the grid."""
    share, slopes = None, np.arange(-SLOPES, SLOPES + 1) * 1e-5
    for _ in range(3):
        hits = attacks(y, start, step, int((len(y) / SR - start) / step))
        if len(hits) < 24:
            return start, step, share
        time, late, weight = hits.T
        best = (0.0, 0.0, 0.0)
        for slope in slopes:
            rest = late - slope * (time - start)
            shift = mode(rest, weight)
            score = (weight * np.exp(-(((rest - shift) / 0.003) ** 2))).sum() * (1 - 40 * abs(slope))
            best = max(best, (float(score), shift, float(slope)))
        _, shift, slope = best
        share = round(float(weight[np.abs(late - shift - slope * (time - start)) < 0.01].sum() / weight.sum()), 2)
        start, step = start + shift, step * (1 + slope)
    return start, step, share


def comb(strength, step):
    """Coarse phase of the step grid."""
    tries = np.arange(0, step, 0.004)
    index = lambda p: (np.arange(p, len(strength) * HOP / SR - step, step) * SR / HOP).astype(int)
    return float(tries[int(np.argmax([strength[index(p)].mean() for p in tries]))])


def downbeat(song, low, high, chroma, start, step, steps):
    """Score each place the bar could begin by bass, backbeat and chord changes."""
    frames = lambda t: int(t * SR / HOP)
    cframes = lambda t: int(t * SR / 512)
    total = int((len(song) / SR - start) / step) - steps
    z = lambda v: (v - v.mean()) / (v.std() + 1e-9)
    peak = lambda o, i: o[max(0, frames(start + i * step) - 6) : frames(start + i * step) + 24].max()
    bass, back, change = (np.zeros(steps) for _ in range(3))
    lows, highs = np.array([peak(low, i) for i in range(total)]), np.array([peak(high, i) for i in range(total)])
    half = steps // 2 * step
    moves = np.zeros(total)
    for i in range(total):
        t = start + i * step
        a, b = chroma[:, max(0, cframes(t - half)) : cframes(t) + 1].mean(1), chroma[:, cframes(t) : cframes(t + half) + 1].mean(1)
        moves[i] = 1 - a @ b / (np.linalg.norm(a) * np.linalg.norm(b) + 1e-9)
    for o in range(steps):
        bass[o], change[o] = lows[o::steps].mean(), moves[o::steps].mean()
        back[o] = highs[o + steps // 2 :: steps].mean()
    return 0.7 * z(bass) + 0.7 * z(back) + 1.3 * z(change)


def roots(chroma, bass, a, b):
    """Best chord name and root for one half bar."""
    c, d = chroma[:, a:b].mean(1), bass[:, a:b].mean(1)
    c, d = c / (np.linalg.norm(c) + 1e-9), d / (d.max() + 1e-9)
    best = (-1.0, 0, "")
    for r in range(12):
        for tail, tones in (("", (0, 4, 7)), ("m", (0, 3, 7))):
            fit = sum(c[(r + n) % 12] for n in tones) / np.sqrt(3) + 0.35 * d[r] + 0.25 * c[r]
            best = max(best, (float(fit), r, tail))
    return NAMES[best[1]] + best[2], best[1]


def analyse(work, bar=None, steps=None, shift=0):
    """Return the measured song description that plans are written from."""
    song, vox, inst, harm = (read(work / f"{n}.wav") for n in ("song", "vox", "inst", "harm"))
    mono, voice, back = song.mean(1), vox.mean(1), inst.mean(1)
    low, mid, high = onsets(back, 30, 150), onsets(back, 150, 1500), onsets(back, 3000, 12000)
    ranked = meters(low + mid + high)
    if bar and steps:
        ranked = [(0, steps, 60 / bar)] + ranked
    _, steps, rate = ranked[0]
    rate = rate if bar else fine_rate(low + mid + high, steps, rate)
    step = 60 / rate / steps
    start, step, share = refine(mono, comb(low + mid + high, step), step)
    rate = 60 / step / steps
    tuning = librosa.estimate_tuning(y=harm.mean(1), sr=SR)
    chroma = librosa.feature.chroma_cqt(y=harm.mean(1), sr=SR, hop_length=512, tuning=tuning, fmin=65.4, n_octaves=5)
    bass = librosa.feature.chroma_cqt(y=back, sr=SR, hop_length=512, tuning=tuning, fmin=36.7, n_octaves=2)
    scores = downbeat(mono, low, high, chroma, start % step, step, steps)
    order = np.argsort(-scores)
    first = (start % step) + int((order[0] + shift) % steps) * step
    first = first - steps * step if first - steps * step > -0.02 else first
    bars, seconds = [], steps * step
    for i in range(int((len(mono) / SR - first) / seconds)):
        t = first + i * seconds
        halves = [roots(chroma, bass, int((t + h * seconds / 2) * SR / 512), int((t + (h + 1) * seconds / 2) * SR / 512)) for h in (0, 1)]
        part = lambda x, k, n: x[max(0, int((t + k * seconds / n) * SR)) : int((t + (k + 1) * seconds / n) * SR)]
        bars.append({"bar": i, "time": round(t, 2), "chords": [h[0] for h in halves], "roots": [NAMES[h[1]] for h in halves], "inst": round(level(part(back, 0, 1)), 1), "drums": round(level(band(part(back - harm.mean(1), 0, 1), 60, 12000)), 1), "voice": "".join("#" if v > -20 else "+" if v > -28 else "." for v in (level(part(voice, k, 8)) for k in range(8)))})
    wanted = float(np.clip(seconds / TARGET_BAR, *RATE_LIMITS))
    return {
        "steps": steps, "bar_seconds": round(seconds, 6), "first_bar": round(float(first), 4), "on_grid": share, "tuning_cents": round(float(tuning) * 100),
        "song_bpm": round(60 / seconds * (4 if steps == 16 else 3), 2), "rate256": int(round(wanted * 256)),
        "meter_candidates": [{"steps": s, "bar_seconds": round(float(60 / r), 4), "score": round(float(p), 1)} for p, s, r in ranked[:5]],
        "downbeat_candidates": [{"shift": int((o - order[0]) % steps), "score": round(float(scores[o]), 2)} for o in order[:4]],
        "bars": bars,
    }


def table(info):
    """Format the bar list in two columns for reading."""
    rows = [f"{b['bar']:3d} {int(b['time'] // 60)}:{b['time'] % 60:04.1f} {b['chords'][0]:4s}{b['chords'][1]:4s} inst{b['inst']:6.1f} drums{b['drums']:6.1f} [{b['voice']}]" for b in info["bars"]]
    half = (len(rows) + 1) // 2
    return "\n".join(f"{rows[i]:58s}{rows[i + half] if i + half < len(rows) else ''}" for i in range(half))
