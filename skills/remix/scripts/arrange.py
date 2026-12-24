"""Turn a plan into a full arrangement in the drill or Jersey Club style."""
import numpy as np

from landings import HITS, PLAIN, drum, glue, room, stack
from mixer import DRUM_SPEED, Mix, squeeze, voice
from patterns import DRILL, JERSEY
from polish import clear, spread
from sampler import PRE, TICK, swell, tick
from synth import (
    SR,
    boom,
    car,
    clap,
    crash,
    crew,
    db,
    deep,
    fade,
    flt,
    hat,
    heavy,
    hz,
    morph,
    riser,
    snare,
    sub808,
    supersaw,
    wide,
)

LOUD = ("drop", "last")
GROOVES = ("verse", "post", "out", *LOUD)
LEVELS = dict(hit=4.5, vox=-14.9, low=-22, kick=-0.35, snr=-7, roll=-2.5, hat=-7.5, perc=-26, hey=-11, fx=-11, bass=-16.5, lead=-25, gtr=-21, bed=-22.8)
WET = dict(vox=0.12, snr=0.10, hey=0.18, lead=0.15, gtr=0.12, fx=0.2, hit=0.12)
RIDE = dict(drop=1.0, last=1.0, quiet=0.82, build=0.82, intro=1.0, calm=1.0)
VOICE_LEAD = 2.8
STYLE_LEVELS = dict(drill=dict(roll=-3.5), jersey={})


class Arrangement:
    def __init__(self, song):
        self.s, self.m, self.M = song, Mix(song), song.M
        self.style = song.plan.get("style", "drill")
        self.p = DRILL[self.M]
        self.gap = self.M // 4
        low = [r % 12 for b in self.drops() for r in song.roots(b)[:1]]
        self.kick = car(round(hz(29 + (max(low, key=low.count) - 29) % 12) / DRUM_SPEED, 2) if low else 41.0)

    def bars(self):
        for sec in self.s.sections:
            for i in range(sec["count"]):
                yield sec, i, sec["start"] + i

    def ranges(self, *kinds):
        return [(x["start"], x["start"] + x["count"]) for x in self.s.sections if x["type"] in kinds]

    def drops(self):
        """Loud sections that a build leads into."""
        pairs = zip(self.s.sections, self.s.sections[1:])
        return [b["start"] for a, b in pairs if b["type"] in LOUD and a["type"] not in LOUD and a["count"] >= 2]

    def stems(self):
        s, m = self.s, self.m
        inst, harm, vox, low = (s.stem(n) for n in ("inst", "harm", "vox", "low"))
        loud = s.span(*self.ranges(*LOUD)) if self.ranges(*LOUD) else np.zeros((s.N, 1))
        busy = np.zeros((s.N, 1))
        for x in s.sections:
            a, b = s.at(x["start"]), s.at(x["start"] + x["count"])
            share = np.sqrt(((inst - harm)[a:b] ** 2).mean() / ((inst[a:b] ** 2).mean() + 1e-12))
            busy += s.span((x["start"], x["start"] + x["count"])) * float(np.clip((share - 0.35) / 0.25, 0, 1))
        calm = inst * (1 - 0.8 * busy) + harm * 0.8 * busy
        m.put("gtr", flt(calm, "high", 170, 2, True) * (1 - loud))
        m.put("bed", flt(0.6 * harm + 0.55 * inst, "high", 240, 4, True) * loud)
        self.vox = clear(voice(vox), loud if loud.any() else np.ones((s.N, 1)))
        m.put("vox", spread(self.vox) * (1 + 0.16 * loud))
        gain = sum((s.span((x["start"], x["start"] + x["count"])) * x.get("low", {"last": 1.0, "drop": 0.75}.get(x["type"], 0)) for x in s.sections), np.zeros((s.N, 1)))
        m.put("low", flt(voice(low, 75), "low", 3500) * gain)
        self.loud = loud

    def echoes(self):
        """Answer the singer with the end of the same line, as heard through a phone."""
        s, M = self.s, self.M
        tone = lambda x: flt(np.tanh(1.5 * flt(x, "band", [320, 4200])), "high", 300)
        power = np.array([np.sqrt((self.vox[s.at(0, k) : s.at(0, k + 1)] ** 2).mean()) for k in range(s.NB * M)])
        on, done = power > db(-26), -99
        for sec in s.sections:
            if sec["type"] not in ("verse", "post", "out", "half"):
                continue
            k, stop = sec["start"] * M, (sec["start"] + sec["count"]) * M
            while k < stop:
                rest = next((j for j in range(k, stop) if on[j]), stop) - k
                sung = k - next((j for j in range(k - 1, -1, -1) if not on[j]), -1) - 1
                if rest >= 0.55 * M and sung >= 0.3 * M and k - done >= 3 * M:
                    length = int(min(sung, 0.55 * M, rest - 1))
                    piece = self.vox[s.at(0, k - length) : s.at(0, k + 0.5)].copy()
                    self.m.add("vox", tone(fade(piece, 0.015, 0.06)), 0, k + 1, 0.62)
                    done = k
                k += max(1, rest)

    def slide(self, bar, start, end, drive=4.6, grit=0.6, g=1.0):
        """One 808 note that glides towards the next bar when it closes this one."""
        r = self.s.roots(bar)[start >= self.M / 2]
        to = r
        if end == self.M:
            odd = r + 12 if r < 40 else r - 12
            to = odd if bar % 2 else self.s.roots(min(bar + 1, self.s.NB - 1))[0]
        self.m.add("bass", sub808([(0, r), (0.55, r), (0.85, to), (1, to)], (end - start) * self.s.S * 0.98, drive, 0.9, grit), bar, start, g)

    def hats(self, b, q, quiet=False):
        p, m = self.p, self.m
        rolls = () if quiet else p["rolls"][q]
        busy = [(a, a + n) for a, n, _ in rolls]
        for k in p["hats"]:
            if not any(a <= k < z for a, z in busy):
                m.add("hat", wide(60, 0.08), b, k, 0.42 if quiet else 0.75 if k in p["accents"] else 0.55, 0.2)
        for a, n, c in rolls:
            for j in range(c):
                m.add("hat", wide(100, 0.05), b, a + n * j / c, 0.35 + 0.35 * j / c, 0.35 - 0.7 * j / c)

    def drill(self, sec, i, b):
        """One half-time bar: few kicks, one heavy snare and a sliding 808."""
        p, m, M, kind, q = self.p, self.m, self.M, sec["type"], i % 4
        big = kind in LOUD
        kicks = p["thin"][q % 2] if kind in ("post", "out") else p["kicks"][q]
        for k in kicks:
            m.add("kick", deep(), b, k, 1.0 if k == 0 else 0.88)
        m.add("snr", heavy(), b, M / 2)
        if q == 3:
            for j, k in enumerate(p["fills"]):
                m.add("snr", heavy(), b, k, 0.45 + 0.15 * j)
        elif q == 1 and kind != "out":
            m.add("snr", clap(0.3, 20), b, p["ghost"], 0.3)
        self.hats(b, q)
        if big and q in p["open"]:
            m.add("hat", hat(14, 0.24), b, p["open"][q], 0.6, -0.2)
        for k, z in zip(kicks, [*kicks[1:], M]):
            self.slide(b, k, z, g=1.0 if k == 0 else 0.9)
        if big:
            for h, r in enumerate(self.s.roots(b)):
                x = sum(supersaw(r + n, 0.475 * M * self.s.S, 0.12) * w for n, w in ((0, 1), (7, 0.8), (12, 0.5)))
                m.add("lead", fade(morph(x, (350, 1700), np.linspace(1, 0.15, len(x))), 0.004, 0.08), b, h * M / 2)
        if q in (1, 3) and (big or (kind == "verse" and i >= 4 and q == 3)):
            m.add("hey", crew(b % 3), b, M / 2, 0.9)
        elif kind == "last":
            m.add("hey", crew((b + 1) % 3), b, M / 2, 0.6)

    def percussion(self, sec, i, b):
        """A real shaker keeps moving, and a tambourine joins after eight bars so a chorus grows."""
        m, kind = self.m, sec["type"]
        big, late = kind in LOUD, i >= 8
        early, size = TICK / self.s.S, (1.8 if late else 1.5 if kind == "last" else 1.2)
        if self.style == "jersey" or (big and late):
            for k, g in enumerate(JERSEY[self.M]["shake"]):
                m.add("perc", tick(f"{'up' if k % 2 else 'down'}{b % 2}", 0.12, 3000), b, k - early, g * size, 0.35 if k % 2 else -0.35)
        if big and (late or kind == "last"):
            for k in JERSEY[self.M]["open"] if self.style == "jersey" else (self.M / 2,):
                m.add("perc", tick(f"tamb{b % 2}", 0.3, 2500), b, k - early, 1.0 if late else 0.5, 0.2)

    def jersey(self, sec, i, b):
        """One bouncing bar: five kicks, two claps and off-beat open hats."""
        p, m, kind, q = JERSEY[self.M], self.m, sec["type"], i % 4
        big = kind in LOUD
        for k in p["thin"][q % 2] if kind in ("post", "out") else p["kicks"][q if big else 0]:
            m.add("kick", self.kick, b, k)
        for k in p["claps"]:
            m.add("snr", clap(0.35, 18), b, k, 0.7)
            m.add("snr", tick(f"clap{b % 3}", 0.25, 500), b, k - TICK / self.s.S, 0.5)
        for k in p["open"]:
            m.add("hat", wide(17, 0.2), b, k, 0.95 if big and i >= 8 else 0.6 if big else 0.8)
        for k, d in p["bass"]:
            r = self.s.roots(b)[k >= self.M / 2]
            m.add("bass", sub808([(0, r), (1, r)], d * self.s.S, 2.6, 2.2, 0.35), b, k)
        for k in p["stabs"] if big else p["open"]:
            r = self.s.roots(b)[k >= self.M / 2] + 24
            x = sum(supersaw(r + n, 0.75 * self.s.S) * w for n, w in ((0, 1), (7, 0.8), (12, 0.6)))
            m.add("lead", fade(morph(x, (900, 6000 if big else 3500), np.linspace(1, 0.2, len(x))), 0.002, 0.03), b, k, 1.4 if big and i >= 8 else 1.0 if big else 0.5)
        if big and q in (1, 3):
            m.add("hey", crew(b % 3), b, self.M / 2, 0.8)

    def quiet(self, sec, i, b, rolling):
        """Sparse, steady bars that keep the energy back before a drop."""
        p, m, M = self.p, self.m, self.M
        self.hats(b, 0, quiet=True)
        if rolling < 1:
            for k in p["quiet"]:
                m.add("roll", deep(), b, k, 0.6)
        if rolling < 0.5 and (i or sec["type"] == "build"):
            m.add("snr", heavy(), b, M / 2, 0.5)
        for h, r in enumerate(self.s.roots(b)):
            m.add("bass", sub808([(0, r), (1, r)], 0.48 * M * self.s.S, 2.2, 0.7, 0.3), b, h * M / 2, 0.5)

    def half(self, i, b):
        """A broken-down bar with long 808 notes and one shout."""
        p, m, M = self.p, self.m, self.M
        for k in p["half"][i % 2]:
            m.add("kick", deep(), b, k)
        m.add("snr", heavy(), b, M / 2)
        m.add("hey", crew(b % 3), b, M / 2)
        for k in range(M):
            m.add("hat", hat(75), b, k, 0.6 if k % 2 == 0 else 0.3, 0.2)
        for (k, d), r in zip(p["half_bass"], self.s.roots(b)):
            m.add("bass", sub808([(0, r), (0.7, r), (1, r + 5 * (k > 0))], d * self.s.S, 4.0, 0.6, 0.5), b, k, 1.1)

    def late_roll(self, b):
        """A short, dense snare roll that starts only a bar and a half before the drop."""
        m, M = self.m, self.M
        start, n, k, i = (b - 1.5) * M, 1.5 * M - self.gap, 0.0, 0
        steps = (1.5, 1, 0.5, 1 / 3) if M == 12 else (2, 1, 0.5, 0.5)
        while k < n - 2:
            p = k / n
            step = steps[0] if p < 0.2 else steps[1] if p < 0.47 else steps[2] if p < 0.7 else steps[3]
            g = 0.7 * (0.3 + 0.55 * p**1.2) * (1 if i % 2 == 0 else 0.75)
            m.add("roll", snare(170 + 70 * p, 16, 0.75), 0, start + k, g)
            if step >= 0.5:
                m.add("roll", clap(), 0, start + k, 0.45 * g)
            k, i = k + step, i + 1
        for j, f in enumerate((210, 165, 130, 98)):
            m.add("roll", snare(f, 11, 0.45), 0, start + n - 2 + j / 2, 0.665, 0.45 - 0.3 * j)
        for j in range(6):
            m.add("roll", deep(), b - 1, j * M / 8, 0.6 + 0.05 * j)

    def before(self, b):
        """Drain the bass, the width and the level out of the last two bars, then leave only the voice."""
        s, m = self.s, self.m
        i, j, w = s.at(b, -self.gap), s.at(b), 330
        hole = np.ones(s.N)
        hole[i:j] = 0
        hole[i - w : i] = np.linspace(1, 0, w)
        for k, x in m.b.items():
            if k in ("vox", "low", "bed"):
                continue
            if k in ("roll", "gtr", "bass", "hat", "perc", "snr", "fx"):
                for bar, cut, gain in ((b - 2, 130, 0.95), (b - 1, 260, 0.8)):
                    part = s.span((bar, bar + 1))
                    thin = flt(x, "high", cut, 2, True)
                    if k == "roll":
                        thin = 0.25 * thin + 0.75 * flt(thin, "low", 3000, 2, True)
                    x = x * (1 - part) + gain * (0.8 * thin.mean(1, keepdims=True) + 0.2 * thin) * part
            m.b[k] = x * hole[:, None]
        m.k = [(p, g) for p, g in m.k if not i - w <= p < j - 50]

    def landing(self, b, kind):
        """Empty the last beat, then bring the whole groove back at once with an instrument or a plain drum on top."""
        s, m = self.s, self.m
        self.before(b)
        j, r, n = s.at(b), s.roots(b)[0], int(self.gap * s.S * SR)
        minor, early = s.plan.get("minor"), PRE / s.S
        third = None if minor is None else 3 if s.source[b] in minor else 4
        if kind in PLAIN:
            m.add("hit", PLAIN[kind](r, squeeze(self.kick if self.style == "jersey" else deep())), b, -early)
            return
        duck = np.ones(s.N)
        duck[j : j + n] = 0.6 + 0.4 * np.linspace(0, 1, n) ** 2.5
        for k in ("bed", "lead"):
            if k in m.b:
                m.b[k] = m.b[k] * duck[:, None]
        blast = glue(HITS[kind](s.BAR, r, self.M, third))
        t = np.maximum(0, np.arange(len(blast)) / SR - PRE - 0.1)
        blast = flt(blast, "high", 120, 4) * np.exp(-t * 3.2)[:, None]
        pick = flt(glue(stack(1.0, *drum(r))), "high", 140, 4)
        m.add("hit", swell(1.4 * s.BAR), b, -1.4 * self.M - 0.015 / s.S, 0.17)
        m.add("hit", fade(pick[: int((self.gap * s.S + PRE - 0.02) * SR)], 0.001, 0.06), b, -self.gap - early, 0.45)
        m.add("hit", blast, b, -early, 0.55)
        m.add("hit", room(blast), b, -early, 0.2)

    def breaths(self, drops):
        """Take the kick and bass away for a moment every eight bars, briefly where nobody sings."""
        s, m, last = self.s, self.m, -99
        for sec in s.sections:
            for i in range(0, sec["count"], 8):
                b = sec["start"] + i
                if b in drops or sec["type"] not in GROOVES:
                    last = b if b in drops else last
                    continue
                if b - last < 6 or sec["start"] + sec["count"] - b < 3:
                    continue
                last, z = b, s.at(b)
                sung = lambda steps: np.sqrt((self.vox[s.at(b, -steps) : z] ** 2).mean()) > db(-26)
                steps = next((n for n in (self.M, self.M // 2)[i > 0 :] if sung(n)), self.gap)
                a = s.at(b, -steps)
                on = np.ones(s.N)
                on[a:z] = 0
                on = flt(on, "low", 60, zero=True)[:, None]
                for k in ("kick", "bass", "hat", "perc", "lead", "snr"):
                    if k in m.b:
                        m.b[k] = m.b[k] * (on if k in ("kick", "bass", "lead") else 0.35 + 0.65 * on)
                for k in ("bed", "gtr"):
                    m.b[k] = m.b[k] * on + flt(m.b[k], "high", 300, 2, True) * (1 - on)
                m.k = [(p, g) for p, g in m.k if not a - 330 <= p < z - 50]

    def accents(self, drops):
        """Crashes and booms that mark the sections, but never on top of a landing."""
        m, s = self.m, self.s
        for n, x in enumerate(s.sections):
            a = x["start"]
            if x["type"] in GROOVES and a not in drops and x["count"] > 1:
                m.add("fx", crash(), a, 0, 0.7)
            if x["type"] in LOUD:
                for i in range(4, x["count"], 4):
                    m.add("fx", crash(), a + i, 0, 0.65)
            if x["type"] == "verse" and n and s.sections[n - 1]["type"] == "post":
                m.add("fx", riser(s.BAR), a - 1, 0, 0.6)
                m.add("fx", boom(), a, 0, 0.85)
        m.add("fx", crash(), s.NB, 0, 0.8)
        m.add("fx", boom(), s.NB, 0, 0.85)

    def build(self):
        self.stems()
        self.echoes()
        drops = self.drops()
        for sec, i, b in self.bars():
            kind = sec["type"]
            if kind in GROOVES:
                getattr(self, self.style)(sec, i, b)
                self.percussion(sec, i, b)
            elif kind == "half":
                self.half(i, b)
            elif kind in ("quiet", "build"):
                nearest = min((d - b for d in drops if d > b), default=99)
                self.quiet(sec, i, b, 1 if nearest == 1 else 0.5 if nearest == 2 else 0)
        for b in drops:
            self.late_roll(b)
        hits = self.s.plan.get("hits") or ["orchestra"]
        for i, b in enumerate(drops):
            self.landing(b, hits[i % len(hits)])
        self.breaths(drops)
        self.accents(drops)
        if "snr" in self.m.b:
            self.m.b["snr"] = spread(self.m.b["snr"], 0.45, 3000)
        return self

    def render(self, path):
        """Mix twice if needed so the voice sits the usual distance above the backing."""
        s = self.s
        ride = sum((s.span((x["start"], x["start"] + x["count"])) * RIDE.get(x["type"], 0.88) for x in s.sections), np.zeros((s.N, 1)))
        for b in self.drops():
            ride = ride * (1 - 0.08 * s.span((b - 1, b)))
        ride[s.at(s.NB) - 2000 :] = 0.9
        ride[:2000] = ride[2000]
        levels = {**LEVELS, **STYLE_LEVELS[self.style], **s.plan.get("levels", {})}
        focus = self.loud if self.loud.any() else np.ones((s.N, 1))
        for _ in range(3):
            lead = self.m.render(path, levels, WET, ride, focus)
            if abs(lead - VOICE_LEAD) < 0.5:
                break
            levels["vox"] += float(np.clip(VOICE_LEAD - lead, -3, 3)) * 0.9
        return round(lead, 1), round(levels["vox"], 1)
