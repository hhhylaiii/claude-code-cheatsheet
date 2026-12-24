"""Command line for the remix skill: find, prepare, render, who, clip."""
import argparse
import json
import os
import random
import re
import subprocess
import sys
import time
from pathlib import Path

import numpy as np

import stems

KINDS = ("intro", "quiet", "build", "drop", "post", "verse", "half", "calm", "last", "out")
MIDI = {"C": 36, "C#": 37, "D": 38, "Eb": 39, "E": 40, "F": 41, "F#": 42, "G": 43, "Ab": 32, "A": 33, "Bb": 34, "B": 35}
TARGET = -11.0


def folder(title):
    root = Path(os.environ.get("REMIX_HOME", Path.home() / "Music"))
    return root / f"{re.sub(r'[\\/:*?\"<>|\s]+', '-', title).strip('-')}-remix"


def fresh_hits(home):
    """Pick the three landing hits that the other songs on this machine used least."""
    from landings import HITS

    plans = [p for p in home.parent.glob("*-remix/製作檔/plan.json") if p.parent.parent != home]
    used = [h for p in plans for h in json.loads(p.read_text()).get("hits", [])]
    return sorted(random.Random(home.name).sample(sorted(HITS), len(HITS)), key=used.count)[:3]


def cmd_find(args):
    """Print matching files, or shop links and optionally wait for the file."""
    query, end = " ".join(args.name), time.time() + args.wait
    hits = stems.find(query)
    if not hits:
        print(f"no file on disk matches '{query}'")
        try:
            print(json.dumps(stems.store_links(query), ensure_ascii=False, indent=1))
        except OSError as error:
            print(f"shop search failed: {error}")
    while not hits and time.time() < end:
        time.sleep(5)
        hits = stems.find(query)
    if hits:
        size = -1
        while size != hits[0].stat().st_size:
            size = hits[0].stat().st_size
            time.sleep(1)
    for path in hits[:8]:
        print(f"FILE {path}")
    return 0 if hits else 3


def cmd_prepare(args):
    """Split the song, measure it and write a plan without sections."""
    import analysis

    source = Path(args.file).expanduser()
    if not source.is_file():
        sys.exit(f"not a file: {source}")
    home = folder(args.title)
    work, notes = stems.CACHE / home.name, home / "製作檔"
    notes.mkdir(parents=True, exist_ok=True)
    stamp, state = work / "source.txt", source.stat()
    identity = f"{source} {state.st_size} {state.st_mtime_ns}"
    if not (stamp.exists() and stamp.read_text() == identity and (work / "harm.wav").exists()):
        for old in work.glob("*.wav"):
            old.unlink()
        stems.split(source, work)
        stamp.write_text(identity)
    info = analysis.analyse(work, args.bar, args.steps, args.shift)
    (notes / "analysis.json").write_text(json.dumps(info, ensure_ascii=False, default=float))
    plan = {"title": args.title, "artist": args.artist, "source": str(source), "work": str(work), "style": "drill", **{k: info[k] for k in ("steps", "bar_seconds", "first_bar", "rate256")}, "sections": [], "hits": fresh_hits(home), "levels": {}, "minor": [b["bar"] for b in info["bars"] if b["chords"][0].endswith("m")], "roots": {str(b["bar"]): b["roots"] for b in info["bars"]}}
    path = notes / "plan.json"
    if path.exists():
        path.rename(notes / f"plan-before-{int(time.time())}.json")
    path.write_text(json.dumps(plan, ensure_ascii=False, indent=1))
    print(analysis.table(info))
    print({k: v for k, v in info.items() if k != "bars"})
    speed = info["rate256"] / 256
    print(f"suggested speed x{speed:.3f}: drums at {240 / info['bar_seconds'] * speed:.0f} BPM\nplan: {path}")


def load(path):
    """Read a plan and stop with a clear message when it cannot be rendered."""
    from landings import HITS

    plan = json.loads(Path(path).read_text())
    last = max(int(k) for k in plan["roots"])
    problems = [] if plan["sections"] else ["sections is empty"]
    for sec in plan["sections"]:
        a, b = sec["bars"]
        if sec["type"] not in KINDS:
            problems.append(f"unknown type {sec['type']}, use one of {', '.join(KINDS)}")
        if not 0 <= a <= b <= last:
            problems.append(f"bars {a}-{b} are outside 0-{last}")
    problems += [f"unknown hit {h}, use one of {', '.join(HITS)}" for h in plan.get("hits", []) if h not in HITS]
    if plan.get("landing", "space") not in ("space", "run"):
        problems.append("landing must be space or run")
    if plan["steps"] not in (12, 16) or plan.get("style", "drill") not in ("drill", "jersey"):
        problems.append("steps must be 12 or 16 and style drill or jersey")
    if problems:
        sys.exit("plan problem: " + "; ".join(problems))
    return {**plan, "roots": {int(k): v for k, v in plan["roots"].items()}, "midi_roots": MIDI}


def master(raw, target, plan, name):
    """Bring the mix to the usual loudness and write a tagged mp3."""
    from check import loudness

    gain = TARGET - loudness(raw)[0]
    for _ in range(2):
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(raw), "-af", f"volume={gain:.2f}dB,alimiter=limit=0.87:attack=3:release=50:level=false", "-ar", "44100", "-b:a", "320k", "-metadata", f"title={plan['title']} ({name})", "-metadata", f"artist=個人混音（原曲 {plan['artist']}）", "-metadata", f"album={plan['title']} Remix", str(target)], check=True)
        miss = TARGET - loudness(target)[0]
        if abs(miss) < 0.3:
            break
        gain += miss


def cmd_render(args):
    """Render a plan to the next numbered version and measure it."""
    import check
    from arrange import Arrangement
    from mixer import Song

    plan = load(args.plan)
    work, notes = Path(plan["work"]), Path(args.plan).parent
    slug = notes.parent.name.removesuffix("-remix")
    names = [p.name for p in (*notes.glob("plan-v*.json"), *notes.parent.glob("*.mp3"))]
    used = [int(m.group(1)) for name in names if (m := re.search(r"-v(\d+)", name))]
    version = args.version or f"v{max(used, default=0) + 1}"
    target = notes.parent / f"{slug}-{version}-{args.tag or plan.get('style', 'drill').title()}.mp3"
    if target.exists():
        sys.exit(f"{target} already exists, choose another --version or --tag")
    stems.stretch(work, plan["rate256"])
    song = Song(plan, work)
    piece = Arrangement(song).build()
    raw = work / f"mix-{target.stem}.wav"
    lead, vox = piece.render(raw)
    master(raw, target, plan, f"{version} {args.tag or ''}".strip())
    (notes / f"plan-{version}.json").write_text(Path(args.plan).read_text())
    raw.unlink()
    good = check.report(target, song, piece.drops(), lead, TARGET)
    print(f"vocal fader {vox} dB, length {check.clock(song.seconds(song.NB))}\n{'ALL PASS' if good else 'SOME CHECKS FAILED'}\nFILE {target}")
    return 0 if good else 4


def cmd_who(args):
    """Show how loud each layer is over time, to find out which sound the listener means."""
    from analysis import level
    from arrange import LEVELS, Arrangement
    from mixer import Song
    from synth import SR, flt

    plan = load(args.plan)
    stems.stretch(Path(plan["work"]), plan["rate256"])
    piece = Arrangement(Song(plan, Path(plan["work"]))).build()
    levels, times = {**LEVELS, **plan["levels"]}, np.arange(args.start, args.end, 0.5)
    names = dict(vox="voice", low="low voice", kick="kick", snr="snare/clap", roll="build drums", hat="cymbals", hey="shouts", fx="riser/crash", bass="808 bass", lead="pads", gtr="song (quiet parts)", bed="song (loud parts)", hit="landing hit", sub="landing sub")
    print("seconds".ljust(20) + "".join(f"{t:6.1f}" for t in times))
    for bus in piece.m.b:
        x = piece.m.leveled(bus, levels[bus])
        x = flt(x, "high", 2500) if args.bright else x
        row = [level(x[int(t * SR) : int((t + 0.5) * SR)]) for t in times]
        print(names[bus].ljust(20) + "".join(f"{v:6.0f}" if v > -70 else "     ." for v in row))


def cmd_clip(args):
    """Join the same stretch of several versions into one short comparison file."""
    from check import clock, decode
    from synth import fade

    out, work = [], stems.CACHE
    work.mkdir(parents=True, exist_ok=True)
    for item in args.files:
        path, _, window = item.partition("@")
        a, b = (float(v) for v in window.split("-")) if window else (args.start, args.end)
        x = decode(path)[int(a * stems.SR) : int(b * stems.SR)]
        print(f"{clock(sum(map(len, out)) / stems.SR)}  {Path(path).name}")
        out += [fade(x.copy(), 0.05, 0.25), np.zeros((stems.SR // 2, 2))]
    stems.write(work / "clip.wav", np.concatenate(out))
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(work / "clip.wav"), "-b:a", "320k", args.out], check=True)
    print(f"FILE {args.out}")


def main():
    parser = argparse.ArgumentParser(prog="remix", description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    p = sub.add_parser("find")
    p.add_argument("name", nargs="+")
    p.add_argument("--wait", type=int, default=0)
    p = sub.add_parser("prepare")
    p.add_argument("file")
    p.add_argument("--title", required=True)
    p.add_argument("--artist", required=True)
    p.add_argument("--bar", type=float)
    p.add_argument("--steps", type=int, choices=(12, 16))
    p.add_argument("--shift", type=int, default=0)
    p = sub.add_parser("render")
    p.add_argument("plan")
    p.add_argument("--tag")
    p.add_argument("--version")
    p = sub.add_parser("who")
    p.add_argument("plan")
    p.add_argument("start", type=float)
    p.add_argument("end", type=float)
    p.add_argument("--bright", action="store_true")
    p = sub.add_parser("clip")
    p.add_argument("out")
    p.add_argument("files", nargs="+")
    p.add_argument("--start", type=float, default=0)
    p.add_argument("--end", type=float, default=12)
    args = parser.parse_args()
    return globals()[f"cmd_{args.command}"](args) or 0


if __name__ == "__main__":
    sys.exit(main())
