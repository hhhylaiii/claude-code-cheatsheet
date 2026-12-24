"""Find a song on disk, split it into stems and change their tempo."""
import fcntl
import json
import os
import re
import subprocess
import time
import unicodedata
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
from scipy.io import wavfile
from scipy.signal import correlate

SR = 44100
HERE = Path(__file__).resolve().parent
CACHE = Path.home() / "Library/Caches/remix"
EXTENSIONS = {".mp3", ".m4a", ".wav", ".flac", ".aif", ".aiff"}
PLACES = ("Music", "Downloads", "Desktop")
OWN_FOLDERS = ("個人混音", "製作檔")
OWN_FILES = re.compile(r"-v\d+[a-z]?-|-v\d+[a-z]?\.mp3$|^0-")
MAX_DRIFT_MS = 4
KEEP_SECONDS = 3600


def tokens(text):
    text = unicodedata.normalize("NFKC", text).lower()
    return [w for w in re.split(r"[\W_]+", text) if w]


def find(query):
    """Return source files whose path holds every word of the query, skipping finished remixes."""
    words, hits = tokens(query), []
    for place in PLACES:
        for folder, dirs, files in os.walk(Path.home() / place):
            dirs[:] = [d for d in dirs if not d.startswith((".", *OWN_FOLDERS))]
            for name in files:
                path = Path(folder) / name
                if OWN_FILES.search(name):
                    continue
                text = " ".join(tokens(str(path.relative_to(Path.home()))))
                if path.suffix.lower() in EXTENSIONS and all(w in text for w in words):
                    hits.append(path)
    return sorted(hits, key=lambda p: -p.stat().st_mtime)


def store_links(query, country="tw"):
    """Look the song up in the iTunes Store, where files are sold without DRM."""
    params = urllib.parse.urlencode({"term": query, "country": country, "entity": "song", "limit": 5})
    with urllib.request.urlopen(f"https://itunes.apple.com/search?{params}", timeout=15) as reply:
        found = json.load(reply)["results"]
    return [{"song": r["trackName"], "artist": r["artistName"], "price": r.get("trackPrice"), "currency": r.get("currency"), "url": r["trackViewUrl"]} for r in found]


def read(path):
    return wavfile.read(path)[1].astype(float)


def write(path, x):
    wavfile.write(path, SR, x.astype(np.float32))


def tool(name):
    """Compile one of the bundled Swift helpers once and reuse it."""
    source, shared = HERE / f"{name}.swift", HERE / "render.swift"
    binary = CACHE / "bin" / f"{name}-{int(max(source.stat().st_mtime, shared.stat().st_mtime))}"
    if not binary.exists():
        binary.parent.mkdir(parents=True, exist_ok=True)
        main = binary.parent / name / "main.swift"
        main.parent.mkdir(exist_ok=True)
        main.write_text(source.read_text())
        subprocess.run(["swiftc", "-O", str(main), str(shared), "-o", str(binary)], check=True)
    return str(binary)


def fit(x, length):
    x = x[:length]
    return np.pad(x, ((0, length - len(x)), (0, 0)))


def split(source, work):
    """Write song, vocal, instrument and drum-reduced stems into the work folder."""
    import librosa

    work.mkdir(parents=True, exist_ok=True)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(source), "-map", "0:a:0", "-ac", "2", "-ar", str(SR), "-c:a", "pcm_f32le", str(work / "song.wav")], check=True)
    subprocess.run([tool("isolate"), str(work / "song.wav"), str(work / "vox_raw.wav")], check=True, stdout=subprocess.DEVNULL)
    song, raw = read(work / "song.wav"), read(work / "vox_raw.wav")
    second = np.add.reduceat((raw**2).mean(1), np.arange(0, len(song) - 31 * SR, SR))
    start = int(np.argmax(np.convolve(second, np.ones(30), "valid"))) * SR if len(second) > 30 else 0
    a, b = song[start : start + 30 * SR].mean(1), raw[start : start + 31 * SR].mean(1)
    vox = fit(raw[int(np.argmax(np.abs(correlate(b, a, "valid", method="fft")))) :], len(song))
    inst = song - vox
    harmonic, _ = librosa.decompose.hpss(librosa.stft(inst.T, n_fft=4096, hop_length=1024))
    write(work / "vox.wav", vox)
    write(work / "inst.wav", inst)
    write(work / "harm.wav", librosa.istft(harmonic, hop_length=1024, length=len(inst)).T)
    (work / "vox_raw.wav").unlink()


def envelope(x):
    return np.log(np.convolve(x**2, np.ones(441) / 441, "same")[::44] + 1e-6)


def offsets(reference, x):
    """Lag of x behind the reference, in 1 ms frames, for each 15 s window."""
    a, b, lags = envelope(reference), envelope(x), []
    for i in range(500, min(len(a), len(b)) - 15500, 15000):
        window = a[i : i + 15000] - a[i : i + 15000].mean()
        if window.std() > 0.3:
            area = b[i - 400 : i + 15400]
            lags.append(int(np.argmax(correlate(area - area.mean(), window, "valid"))) - 400)
    return lags


def stretch(work, steps):
    """Speed the stems up by steps/256 at the original pitch, plus a low octave voice."""
    rate = steps / 256

    def job(item):
        name, source, cents = item
        target, raw = work / f"{steps}_{name}.wav", work / f"{steps}_{name}_raw.wav"
        if target.exists():
            return
        subprocess.run([tool("stretch"), str(work / f"{source}.wav"), str(raw), str(cents), str(rate)], check=True)
        original, x = read(work / f"{source}.wav"), read(raw)
        length = int(len(original) / rate)
        lags = offsets(np.interp(np.arange(length) * rate, np.arange(len(original)), original.mean(1)), x.mean(1))
        lag = int(np.median(lags)) if lags else 0
        if lags and max(abs(v - lag) for v in lags) > MAX_DRIFT_MS:
            print(f"warning: {name} drifts after stretching, offsets in ms {lags}")
        x = x[lag * 44 :] if lag >= 0 else np.pad(x, ((-lag * 44, 0), (0, 0)))
        write(target, fit(x, length))
        raw.unlink()

    with open(work / "lock", "w") as lock, ThreadPoolExecutor(4) as pool:
        fcntl.flock(lock, fcntl.LOCK_EX)
        for old in work.glob("[0-9]*_*.wav"):
            if not old.name.startswith(f"{steps}_") and time.time() - old.stat().st_mtime > KEEP_SECONDS:
                old.unlink()
        tool("stretch")
        list(pool.map(job, (("vox", "vox", 0), ("low", "vox", -1200), ("inst", "inst", 0), ("harm", "harm", 0))))
