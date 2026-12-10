#!/usr/bin/env python3
"""Real shot start times of work/<take>/cut.mp4, measured from the PICTURE (hard-cut frame differences), written to
work/<take>/cut_drift.json ("starts", same shape the sfx plans read). Use instead of cut_drift.py when its audio/frame fit has a
constant offset (e.g. the fit says +0.12s at the start where the picture shows +0.01s, which puts early sounds
0.1s late). Boundaries with a weak picture change (same scene, small punch-in) fall back to a robust line
fitted through the strong ones.
  python3 scripts/cut_starts_pic.py <take>     (needs numpy)
"""
import json, os, subprocess, sys
import numpy as np
take = sys.argv[1]
W = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "work", take) + "/"
r = subprocess.run(["ffmpeg", "-v", "error", "-i", W + "cut.mp4", "-vf", "fps=30,scale=54:96,format=gray", "-f", "rawvideo", "-"], capture_output=True).stdout
a = np.frombuffer(r, dtype=np.uint8).reshape(-1, 96, 54).astype(np.float32)
d = np.abs(np.diff(a, axis=0)).mean(axis=(1, 2))
S = [s for s in json.load(open(W + "edl.json"))["segments"] if s.get("keep", True)]
nom, t = [], 0.0
for s in S:
    nom.append(t); t += (s["out"] - s["in"]) / s.get("speed", 1.0)
real, strong = [0.0], [True]
for i in range(1, len(nom)):
    lo, hi = int((nom[i] - 0.12) * 30), int((nom[i] + 0.3) * 30)
    seg = d[max(0, lo):hi]
    k = int(np.argmax(seg)) + max(0, lo)
    real.append((k + 1) / 30); strong.append(float(d[k]) >= 15)
x = np.array(nom); y = np.array(real) - x
ok = np.array(strong)
for _ in range(3):   # robust line through the strong boundaries
    A = np.vstack([x[ok], np.ones(ok.sum())]).T
    m, c = np.linalg.lstsq(A, y[ok], rcond=None)[0]
    res = np.abs(y - (m * x + c)); ok = ok & (res < 0.1)
starts = [float(real[i]) if ok[i] else float(nom[i] + m * nom[i] + c) for i in range(len(nom))]
starts[0] = 0.0
json.dump({"a": float(m), "b": float(c), "starts": starts, "method": "picture"}, open(W + "cut_drift.json", "w"))
print(f"picture starts: {int(ok.sum())}/{len(nom)} boundaries measured, line shift = {m:.5f}*t + {c:.3f}; first shots real-nominal:",
      [round(starts[i] - nom[i], 3) for i in range(1, 6)])
