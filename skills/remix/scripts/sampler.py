"""Real instruments from the CC0 Versilian libraries, fetched once and tuned to the song."""
import re
import subprocess
import urllib.parse
import urllib.request
from functools import lru_cache

import numpy as np

from stems import CACHE
from synth import SR, fade, flt

HOME = "https://raw.githubusercontent.com/sgossner/"
STRUCK = "VCSL/master/Idiophones/Struck Idiophones/"
DRUMS = "VCSL/master/Membranophones/Struck Membranophones/"
CLAPS, SHAKER = STRUCK + "Claps/Clap_rr", STRUCK + "Shaker, Small/Mid_ShakerHighFaster_"
OLD = "VSCO-2-CE/master/VSCO 1 Percussion/drums/"
STRINGS, BRASS = "VSCO-2-CE/master/Strings/", "VSCO-2-CE/master/Brass/"
NAMES = "C C# D D# E F F# G G# A A# B".split()
ONE_SHOTS = dict(
    gran=DRUMS + "Bass Drum 2/bassdrum_hit_ff.wav",
    giant=OLD + "other/ethnic/giant/mallet/EthnicLargeMallet_hit_ff_1.wav",
    giant2=OLD + "other/ethnic/giant/mallet/EthnicLargeMallet_hit_ff_2.wav",
    sticks=OLD + "other/ethnic/giant/sticks/EthnicLargeSticks_hit_fff_1.wav",
    tenor=OLD + "tenor/tenor_lower/tenor_fff_1.wav",
    tenor2=OLD + "tenor/tenor_lower/tenor_fff_2.wav",
    gong=STRUCK + "Gong 1/gong_fff.wav",
    clash=STRUCK + "Clash Cymbals 2/cymbal_crash2_fff1.wav",
    swell=STRUCK + "Suspended Cymbal 2/susCymb2_cresc_2.5s2.wav",
    clap0=CLAPS + "1.wav",
    clap1=CLAPS + "3.wav",
    clap2=CLAPS + "4.wav",
    down0=SHAKER + "Down_rr1.wav",
    down1=SHAKER + "Down_rr2.wav",
    up0=SHAKER + "Up_rr1.wav",
    up1=SHAKER + "Up_rr2.wav",
    tamb0=STRUCK + "Tambourine 1/Tamb1_Hit_v2_rr1_Mid.wav",
    tamb1=STRUCK + "Tambourine 2/Tamb2_Hit_v2_rr2_Mid.wav",
    timpani_low=DRUMS + "Timpani 1/Hit/Timpani1_Hit_v4_rr1_Sum.wav",
)
PRE, TICK = 0.06, 0.02
PITCHED = dict(
    piano=("VCSL/master/Chordophones/Zithers/Grand Piano, Steinway B/Sus/JHPiano_Sus_Close_{}_vl4_rr1.wav", "C1 D1 E1 F#1 G#1 A#1 C2 D2 E2 F#2 G#2 A#2 C3 D3 E3 F#3 G#3 A#3"),
    cello=(STRINGS + "Cello Section/spic/spic_{}_v2_RR1.wav", "C1 E1 G1 B1 D2 F2 A2 C3 E3 G3"),
    viola=(STRINGS + "Viola Section/spic/Violas_spic_{}_v2_rr1.wav", "C2 E2 G2 B2 D3 F3 A3 C4"),
    violin=(STRINGS + "Violin Section/Spic/VlnEns_Spic_{}_v2_rr1.wav", "G2 B2 D3 F#3 A3 C4"),
    bass=(STRINGS + "Solo Contrabass/Spic/BKCtbss_Spic_{}_v3_rr1.wav", "E0 F#0 G0 A#0 C1 D1 E1"),
    tuba=(BRASS + "Tuba/stac/Tuba3_stac_{}_v2_rr1_Sum.wav", "A#0 D#1 F1 A#1 D2 F2"),
    trombone=(BRASS + "Tenor Trombone/stac/tenortbn_stac_{}_v4_rr1.wav", "F1 A#1 F2 A#2 D3 F3"),
    horn=(BRASS + "F Horn/stac/MOHorn_stac_{}_v3_rr1.wav", "A#1 D2 F2 A2 C3 D4"),
)


def fetch(path):
    """Return the local copy of a library file, downloading it the first time."""
    local = CACHE / "samples" / path
    if not local.exists():
        local.parent.mkdir(parents=True, exist_ok=True)
        part = local.with_suffix(".part")
        with urllib.request.urlopen(HOME + urllib.parse.quote(path), timeout=60) as reply:
            part.write_bytes(reply.read())
        part.rename(local)
    return local


@lru_cache(None)
def decode(path):
    raw = subprocess.run(["ffmpeg", "-loglevel", "error", "-i", str(fetch(path)), "-ac", "2", "-ar", str(SR), "-f", "f32le", "-"], check=True, capture_output=True).stdout
    return np.frombuffer(raw, np.float32).reshape(-1, 2).astype(float)


def midi(instrument, name):
    letter, octave = re.match(r"([A-G]#?)(\d)", name).groups()
    return NAMES.index(letter) + 12 * int(octave) + (12 if instrument == "piano" else 24)


def shifted(x, semitones):
    i = np.arange(0, len(x) - 1, 2 ** (semitones / 12))
    return np.stack([np.interp(i, np.arange(len(x)), x[:, c]) for c in (0, 1)], 1)


def placed(x, seconds):
    """Cut a recording so its attack peaks PRE seconds in, at an even loudness."""
    env = np.sqrt(np.convolve((x**2).mean(1), np.ones(441) / 441, "same"))
    start = env[: int(0.3 * SR) + int(np.argmax(env > 0.1 * env.max()))]
    top = int(np.argmax(start > 0.6 * start.max()))
    lead = int(PRE * SR)
    x = np.pad(x, ((lead, 0), (0, 0)))[top : top + lead + int(seconds * SR)]
    body = x[lead : lead + int(0.35 * SR)]
    return fade(x, 0.004, min(0.4, 0.3 * seconds)) / (np.sqrt((body**2).mean()) + 1e-9)


@lru_cache(None)
def note(instrument, pitch, seconds=2.0):
    """One note of an instrument, tuned from the nearest recorded pitch."""
    path, names = PITCHED[instrument]
    name = min(names.split(), key=lambda n: abs(midi(instrument, n) - pitch))
    return placed(shifted(decode(path.format(name)), pitch - midi(instrument, name)), seconds)


@lru_cache(None)
def shot(name, seconds=2.0, semitones=0.0):
    """One drum or gong hit; drums with a known pitch are tuned by the caller."""
    return placed(shifted(decode(ONE_SHOTS[name]), semitones), seconds)


@lru_cache(None)
def tick(name, seconds, highpass):
    """A small percussion hit whose loudest moment sits TICK seconds in."""
    x = flt(decode(ONE_SHOTS[name]), "high", highpass, 4)
    env = np.sqrt(np.convolve((x**2).mean(1), np.ones(132) / 132, "same"))
    lead = int(TICK * SR)
    top = int(np.argmax(env)) + lead
    x = fade(np.pad(x, ((lead, 0), (0, 0)))[top - lead : top + int(seconds * SR)], 0.004, 0.4 * seconds)
    return x / np.abs(x).max()


def swell(seconds):
    """A cymbal played louder and louder, cut at its peak."""
    x = decode(ONE_SHOTS["swell"])
    top = int(np.argmax(np.convolve((x**2).mean(1), np.ones(2205) / 2205, "same")))
    x = flt(x[max(0, top - int(seconds * SR)) : top], "low", 7000)
    return fade(x / np.abs(x).max(), 0.05, 0.012)
