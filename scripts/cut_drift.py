#!/usr/bin/env python3
"""Measure how far the real shot boundaries in work/<take>/cut.mp4 sit from cut_map.json's cut_at, and write
work/<take>/cut_drift.json = {"a":..,"b":..} so that  real_time = cut_at + a*cut_at + b.

Why: reel.py's cut can run about 0.6% longer than cut_map says (0.2s late at 31s), so any boost
placed straight from cut_map (everything the plan does not snap to a camera onset) played up to 0.2s EARLY late in the video.
Usage: python3 scripts/cut_drift.py <take>     (needs numpy)
"""
import json, subprocess, sys
import numpy as np

take = sys.argv[1]
W = f"work/{take}/"
cm = json.load(open(W + "cut_map.json"))
raw = subprocess.run(["ffmpeg", "-v", "error", "-i", W + "cut.mp4", "-vf", "fps=30,scale=54:96,format=gray", "-f", "rawvideo", "-"], capture_output=True).stdout
a = np.frombuffer(raw, dtype=np.uint8).reshape(-1, 96, 54).astype(np.float32)
d = np.abs(np.diff(a, axis=0)).mean((1, 2))          # d[j] = change between frame j and j+1 (30 fps grid)
pts = []
ka, kb = 0.0, 0.0
for it in range(3):
    xs, ys = [], []
    for m in cm[1:]:
        pred = m["cut_at"] + ka * m["cut_at"] + kb
        wl, wh = (0.1, 0.45) if it == 0 else (0.12, 0.12)
        lo, hi = max(0, int((pred - wl) * 30)), min(len(d) - 1, int((pred + wh) * 30))
        if hi <= lo:
            continue
        j = lo + int(np.argmax(d[lo:hi]))
        if d[j] < 12:
            continue
        xs.append(m["cut_at"]); ys.append((j + 1) / 30 - m["cut_at"])
    xs, ys = np.array(xs), np.array(ys)
    if it:
        keep = np.abs(ys - (ka * xs + kb)) < 0.06
        xs, ys = xs[keep], ys[keep]
    ka, kb = np.polyfit(xs, ys, 1)
    print(f"pass {it}: matched {len(xs)} boundaries, shift = {ka:.5f}*t + {kb:.4f}")
res = ys - (ka * xs + kb)
print(f"fit residual: mean abs {np.abs(res).mean():.3f}s, max {np.abs(res).max():.3f}s; shift at 10s {ka*10+kb:.3f}, 20s {ka*20+kb:.3f}, 30s {ka*30+kb:.3f}")
starts = [0.0]
for m in cm[1:]:
    pred = m["cut_at"] + ka * m["cut_at"] + kb
    lo, hi = max(0, int((pred - 0.07) * 30)), min(len(d) - 1, int((pred + 0.07) * 30))
    j = lo + int(np.argmax(d[lo:hi])) if hi > lo else None
    starts.append(round((j + 1) / 30, 3) if (j is not None and d[j] >= 12) else round(pred, 3))
json.dump({"a": float(ka), "b": float(kb), "starts": starts}, open(W + "cut_drift.json", "w"))
print("wrote per-shot measured starts (fit used where the boundary is weak)")
