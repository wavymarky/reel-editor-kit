#!/usr/bin/env python3
"""Find the moments in a product video where a sound could land.

Looks for three kinds of moments: a hand or object STOPS moving (contact, placing, landing),
a hard CUT, and a sound already in the camera audio. Writes events.json plus a numbered
contact sheet (needs numpy + Pillow) so the editor can look at each one, decide what it is, and pick a sound.

  python3 scripts/sfx_events.py <video> [--out work/<take>/sfx] [--max 60]

Nothing is decided here. The editor (Claude) reads the sheet, labels each moment, and writes sfx-plan.json
(see .claude/skills/product-sfx/SKILL.md), then scripts/sfx_mix.py renders it.
"""
import argparse, json, os, subprocess, sys
import numpy as np
from PIL import Image, ImageDraw

FPS = 20


def run(cmd):
    return subprocess.run(cmd, capture_output=True)


def duration(path):
    r = run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", path])
    return float(r.stdout.decode().strip() or 0)


def motion(path):
    raw = run(["ffmpeg", "-v", "error", "-i", path, "-vf", f"fps={FPS},scale=72:128,format=gray",
               "-f", "rawvideo", "-pix_fmt", "gray", "-"]).stdout
    fr = np.frombuffer(raw, dtype=np.uint8)
    n = len(fr) // (72 * 128)
    fr = fr[: n * 72 * 128].reshape(n, 128, 72).astype(np.float32)
    m = np.zeros(n, dtype=np.float32)
    m[1:] = np.abs(fr[1:] - fr[:-1]).mean(axis=(1, 2))
    return m


def audio_onsets(path):
    raw = run(["ffmpeg", "-v", "error", "-i", path, "-vn", "-ac", "1", "-ar", "16000", "-f", "s16le", "-"]).stdout
    if not raw:
        return []
    a = np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32768
    hop = 160
    n = len(a) // hop
    if n < 20:
        return []
    env = 20 * np.log10(np.sqrt((a[: n * hop].reshape(n, hop) ** 2).mean(axis=1)) + 1e-6)
    out, last = [], -9
    for k in range(3, n - 5):
        base = env[k - 3:k].mean()
        rise = env[k:k + 3].max() - base
        if rise >= 9 and env[k] > -45 and k * 0.01 - last >= 0.12:
            out.append((k * 0.01, float(env[k:k + 15].max())))
            last = k * 0.01
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("video")
    ap.add_argument("--out", default=None)
    ap.add_argument("--max", type=int, default=60)
    a = ap.parse_args()
    stem = os.path.splitext(os.path.basename(a.video))[0]
    out = a.out or os.path.join("work", stem, "sfx")
    os.makedirs(out, exist_ok=True)

    m = motion(a.video)
    k = np.ones(3) / 3
    ms = np.convolve(m, k, mode="same")
    base = float(np.median(ms)) + 0.3
    ev = []
    for i in range(3, len(m) - 3):
        t = i / FPS
        # cut: one frame jumps far above both neighbours
        if m[i] > 14 and m[i] > 4 * max(m[i - 2], m[i + 2], 0.5):
            ev.append({"t": t, "src": "cut", "s": float(m[i] / base)})
            continue
        # stop: was moving, now nearly still (contact, landing, hand lets go)
        before = ms[i - 3:i].max()
        after = ms[i:i + 3].mean()
        if before > 2.2 * base and after < 0.45 * before and ms[i] <= ms[i - 1]:
            ev.append({"t": t, "src": "stop", "s": float(before / base)})
    for t, pk in audio_onsets(a.video):
        ev.append({"t": t, "src": "camera-audio", "s": (pk + 45) / 10})

    # merge moments closer than 0.15s, keep the strongest
    ev.sort(key=lambda e: e["t"])
    merged = []
    for e in ev:
        if merged and e["t"] - merged[-1]["t"] < 0.15:
            merged[-1]["src"] = sorted(set(merged[-1]["src"].split("+") + [e["src"]]))
            merged[-1]["src"] = "+".join(merged[-1]["src"])
            if e["s"] > merged[-1]["s"]:
                merged[-1]["t"], merged[-1]["s"] = e["t"], e["s"]
        else:
            merged.append(dict(e))
    merged.sort(key=lambda e: -e["s"])
    merged = sorted(merged[: a.max], key=lambda e: e["t"])
    for i, e in enumerate(merged, 1):
        e["id"] = i
        e["t"] = round(e["t"], 2)
        e["s"] = round(e["s"], 1)
    json.dump({"video": a.video, "duration": round(duration(a.video), 2), "events": merged},
              open(os.path.join(out, "events.json"), "w"), indent=1)

    # numbered contact sheet
    tiles = []
    for e in merged:
        p = os.path.join(out, f"_f{e['id']:02d}.jpg")
        run(["ffmpeg", "-v", "error", "-y", "-ss", f"{e['t']:.2f}", "-i", a.video, "-frames:v", "1",
             "-vf", "scale=120:-1", "-q:v", "5", p])
        if os.path.exists(p):
            im = Image.open(p).convert("RGB")
            d = ImageDraw.Draw(im)
            d.rectangle([0, 0, 58, 16], fill=(0, 0, 0))
            d.text((3, 2), f"{e['id']} {e['t']:.1f}s", fill=(255, 220, 0))
            tiles.append(im)
            os.remove(p)
    if tiles:
        cols = 8
        w, h = tiles[0].size
        rows = (len(tiles) + cols - 1) // cols
        sheet = Image.new("RGB", (cols * w, rows * h), (255, 255, 255))
        for i, im in enumerate(tiles):
            sheet.paste(im, ((i % cols) * w, (i // cols) * h))
        sheet.save(os.path.join(out, "events.jpg"), quality=88)
    print(f"{len(merged)} moments -> {out}/events.json and events.jpg")


if __name__ == "__main__":
    main()
