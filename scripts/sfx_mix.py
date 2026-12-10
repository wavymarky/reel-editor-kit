#!/usr/bin/env python3
"""Mix an sfx-plan.json onto a video so you can listen and swap options. Needs numpy.

  python3 scripts/sfx_mix.py work/<take>/sfx/sfx-plan.json [--variant 0] [--out output/x.mp4]

sfx-plan.json:
{
  "video": "raw/take01.mov",
  "camera_gain": 0.0,                      // 0 = mute camera audio, 1 = keep it
  "events": [
    {"t": 3.20, "action": "pulls the zipper open", "kind": "snap",
     "pick": "snap-03", "alts": ["snap-01", "snap-07"], "volume": 0.5, "len": 0.4}   // len (optional) trims a long sound
  ]
}
--variant 0 uses every event's "pick". --variant 1 uses each event's first alt, 2 the second, and so on
(an event with no such alt keeps its pick). --only 4=2 overrides one event: event id 4 uses variant 2.
Sounds are found by name (with or without .wav/.mp3) in assets/sfx/ and every folder under it (folders in
name order, so prefix a folder with 0- to search it first), or by a path relative to the kit root.
Each sound is placed so its ONSET (where it starts) lands on "t", which should be the onset of the real sound in the camera audio. "align": "hit" lands the loudest moment on t instead; "align": "start" (or "start": true) plays from the file's first sample.
"""
import argparse, json, os, subprocess
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SFX_ROOT = os.path.join(ROOT, "assets", "sfx")
DIRS = [SFX_ROOT] + sorted(os.path.join(d, s) for d, subs, _ in os.walk(SFX_ROOT) for s in subs)


def find(name):
    if os.path.exists(name):
        return name
    if os.path.exists(os.path.join(ROOT, name)):
        return os.path.join(ROOT, name)
    for d in DIRS:
        for ext in ("", ".wav", ".mp3"):
            p = os.path.join(ROOT, d, name + ext)
            if os.path.exists(p):
                return p
    raise SystemExit(f"sound not found: {name}")


def hit_offset(path):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-ac", "1", "-ar", "16000", "-f", "s16le", "-"],
                         capture_output=True).stdout
    a = np.abs(np.frombuffer(raw, dtype=np.int16).astype(np.float32))
    if len(a) == 0:
        return 0.0
    s = np.convolve(a, np.ones(80) / 80, mode="same")
    return float(np.argmax(s) / 16000)


def vid_duration(path):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", path],
                       capture_output=True)
    return float(r.stdout.decode().strip() or 0)


def onset_offset(path):
    """Seconds into the file where the sound starts (first point above 20% of its peak envelope)."""
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-ac", "1", "-ar", "16000", "-f", "s16le", "-"],
                         capture_output=True).stdout
    a = np.abs(np.frombuffer(raw, dtype=np.int16).astype(np.float32))
    if len(a) == 0:
        return 0.0
    s = np.convolve(a, np.ones(80) / 80, mode="same")
    i = int(np.argmax(s > 0.2 * s.max()))
    return max(0.0, i / 16000 - 0.005)


def has_audio(path):
    r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "a", "-show_entries", "stream=codec_type",
                        "-of", "csv=p=0", path], capture_output=True)
    return bool(r.stdout.strip())


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("plan")
    ap.add_argument("--variant", type=int, default=0)
    ap.add_argument("--only", action="append", default=[], help="id=variant, e.g. 4=2")
    ap.add_argument("--out", default=None)
    a = ap.parse_args()
    plan = json.load(open(a.plan))
    video = plan["video"]
    only = {int(k): int(v) for k, v in (s.split("=") for s in a.only)}
    stem = os.path.splitext(os.path.basename(video))[0]
    out = a.out or os.path.join("output", f"{stem}-sfx-v{a.variant}.mp4")
    os.makedirs(os.path.dirname(out) or ".", exist_ok=True)

    cmd = ["ffmpeg", "-v", "error", "-y", "-i", video]
    filt, labels, n = [], [], 1
    cg = float(plan.get("camera_gain", 0.0))
    if has_audio(video) and cg > 0:
        filt.append(f"[0:a]volume={cg}[cam]")
        labels.append("[cam]")
    for i, e in enumerate(plan["events"], 1):
        v = only.get(e.get("id", i), a.variant)
        names = [e["pick"]] + list(e.get("alts", []))
        name = names[v] if v < len(names) else e["pick"]
        p = find(name)
        align = e.get("align") or ("start" if e.get("start") else "onset")
        off = {"start": 0.0, "hit": hit_offset(p) if align == "hit" else 0.0, "onset": onset_offset(p) if align == "onset" else 0.0}[align]
        delay = max(0, int(round((e["t"] - off) * 1000)))
        cmd += ["-i", p]
        trim = ""
        if e.get("len"):
            L = float(e["len"])
            trim = f"atrim=0:{L},afade=t=out:st={max(0.0, L - 0.05):.3f}:d=0.05,"
        filt.append(f"[{n}:a]{trim}adelay={delay}:all=1,volume={float(e.get('volume', 0.5))}[s{n}]")
        labels.append(f"[s{n}]")
        n += 1
    if not labels:
        raise SystemExit("nothing to mix")
    filt.append("".join(labels) + f"amix=inputs={len(labels)}:normalize=0:duration=longest,loudnorm=I=-14:TP=-1.5:LRA=11,apad,alimiter=limit=0.95[m]")
    cmd += ["-filter_complex", ";".join(filt), "-map", "0:v", "-map", "[m]", "-c:v", "copy", "-c:a", "aac",
            "-b:a", "192k", "-t", f"{vid_duration(video):.3f}", out]
    r = subprocess.run(cmd, capture_output=True)
    if r.returncode:
        raise SystemExit(r.stderr.decode()[-1500:])
    print("wrote", out)


if __name__ == "__main__":
    main()
