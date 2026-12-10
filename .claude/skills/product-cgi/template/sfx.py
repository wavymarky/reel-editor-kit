"""Product CGI sound design: one sound per visible action, placed by its hit point.
Run from the project root:  python3 work/<p>-cgi/sfx.py  -> work/<p>-cgi/sfx-mix.wav
Cue times below match the template's BEATS; edit them alongside index.html.
If the video was retimed (toA in index.html), map authored -> real time in real() below.

Sounds come from your own licensed library in assets/sfx/<category>/ (none ship with the kit; see the
product-sfx skill). Set the file names in SOUNDS. A missing file is skipped with a warning, so this runs
before the library is complete. hit_in_clip = seconds into the file where its loudest moment is.
"""
import subprocess
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]                      # project root (this folder lives in work/<p>-cgi/)
SR, DUR = 48000, 11.0
S = ROOT / "assets/sfx"

# role -> (file under assets/sfx/, hit_in_clip seconds)
SOUNDS = {
    "hook":  ("transition/slice.wav", 0.25),      # title pop
    "woosh": ("transition/whoosh.mp3", 0.14),     # turns, spins, slides
    "open":  ("click/latch-open.wav", 0.17),      # it opens
    "snap":  ("click/latch.wav", 0.11),           # magnetic snap: the loudest moment
    "shut":  ("lid/lid-shut.wav", 0.13),          # layered just after the snap
    "land":  ("sparkle/chime.mp3", 0.03),         # final land
}


def load(name):
    rel, hit = SOUNDS[name]
    path = S / rel
    if not path.exists():
        print(f"missing (skipped): assets/sfx/{rel}")
        return None, hit
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(path), "-f", "f32le", "-ac", "2", "-ar", str(SR), "-"],
                         capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.float32).reshape(-1, 2).copy(), hit


def ploop(i):
    """Soft rounded 'ploop' for a small item landing; pitch climbs a little per item."""
    n = int(0.16 * SR); t = np.arange(n) / SR
    f = 520 * (2 ** (i * 0.6 / 12)) * (0.55 + 0.45 * np.exp(-t / 0.03))
    ph = 2 * np.pi * np.cumsum(f) / SR
    env = (1 - np.exp(-t / 0.006)) * np.exp(-t / 0.045)
    x = np.sin(ph) * env + 0.25 * np.sin(2 * ph) * env * np.exp(-t / 0.02)
    x /= np.abs(x).max()
    return np.stack([x, x], 1).astype(np.float32)


def real(t):          # authored -> real seconds (identity unless retimed)
    return t


mix = np.zeros((int(DUR * SR) + SR, 2), np.float32)


def place(sound, hit, vol):
    clip, hit_in_clip = sound
    if clip is None:
        return
    start = int(round((real(hit) - hit_in_clip) * SR))
    if start < 0:
        clip, start = clip[-start:], 0
    end = min(len(mix), start + len(clip))
    mix[start:end] += clip[: end - start] * vol


woosh = load("woosh")
place(load("hook"), 0.3, 0.6)                                        # hook: the slice
place(woosh, 1.9, 0.18)                                              # tips toward camera
place(load("open"), 2.6, 0.7)                                        # opens
for i in range(10):                                                  # items land (DROP0 + i*GAP + FALL)
    place((ploop(i), 0.01), 3.3 + i * 0.1 + 0.42, 0.16)
place(load("snap"), 5.2, 1.0)                                        # the snap: loudest moment
place(load("shut"), 5.21, 0.35)
place(woosh, 6.7, 0.25)                                              # edge-on
place(woosh, 8.2, 0.2)                                               # back
place(woosh, 9.7, 0.22)                                              # hero
place(load("land"), 10.5, 0.4)                                       # lands

mix = mix[: int(DUR * SR)]
fade = int(0.25 * SR); mix[-fade:] *= np.linspace(1, 0, fade)[:, None]
peak = np.abs(mix).max(); mix *= 0.89 / peak if peak > 0.89 else 1.0
out = HERE / "sfx-mix.wav"
subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ar", str(SR), "-ac", "2", "-i", "-", str(out)],
               input=mix.astype(np.float32).tobytes(), check=True)
print(out)
