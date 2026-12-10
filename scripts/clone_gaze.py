"""Head-turn signal for a capped take: face (skin) centroid minus cap (cream) centroid, in pixels at 1080 wide.
Positive = face shifted toward frame right. Writes work/<take>/gaze.json [[t, dx, skin_px], ...] at 5 fps.
Usage: clone_gaze.py <take> <x> <y> <w> <h>   (face box in 1080x1920 coordinates)"""
import json, subprocess, sys
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parent.parent
take = sys.argv[1]
x, y, w, h = (int(v) for v in sys.argv[2:6])
src = ROOT / "work" / take / "scene00-sdr.mov"
p = subprocess.Popen(["ffmpeg", "-v", "error", "-i", src, "-vf", f"fps=5,scale=1080:1920,crop={w}:{h}:{x}:{y}",
                      "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE)
xs = np.arange(w)[None, :]
out, i = [], 0
while True:
    buf = p.stdout.read(w * h * 3)
    if len(buf) < w * h * 3:
        break
    f = np.frombuffer(buf, np.uint8).reshape(h, w, 3).astype(np.int16)
    r, g, b = f[..., 0], f[..., 1], f[..., 2]
    cap = (r > 200) & (g > 190) & (b > 160) & (r - b < 45)            # cream cap
    skin = (r > 95) & (r - g > 18) & (g - b > 5) & (r - b > 35) & (r < 245) & ~cap
    if cap.sum() > 200 and skin.sum() > 200:
        dx = float((xs * skin).sum() / skin.sum() - (xs * cap).sum() / cap.sum())
    else:
        dx = None
    out.append([round(i / 5, 2), None if dx is None else round(dx, 1), int(skin.sum())])
    i += 1
(ROOT / "work" / take / "gaze.json").write_text(json.dumps(out))
for t in (20, 40, 104, 112):
    print(t, out[t * 5])
