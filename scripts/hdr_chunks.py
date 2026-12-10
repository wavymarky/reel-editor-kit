#!/usr/bin/env python3
"""Convert a long iPhone HLG HDR clip to SDR in ~60s chunks (avconvert dies on a whole 4-minute 4K clip, exit 205).

  python3 scripts/hdr_chunks.py <take>          # raw/<take>.MOV -> work/<take>/scene00-sdr.mov (+ scenes.json)

Chunks are cut at keyframes, converted with Apple's avconvert, then rejoined with the concat demuxer using an exact
`outpoint` per chunk (without it every join adds 0.1 to 0.2s and the picture drifts from the sound), and the original audio
is put back. Check alignment afterwards (frame correlation at 5 points must be within one frame).
"""
import json, os, subprocess, sys

take = sys.argv[1]
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = f"{ROOT}/raw/{take}.MOV"
D = f"{ROOT}/work/{take}"
H = f"{D}/hdr"
os.makedirs(H, exist_ok=True)


def run(cmd, **kw):
    return subprocess.run(cmd, capture_output=True, text=True, **kw)


dur = float(run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=duration", "-of", "csv=p=0", SRC]).stdout.split(",")[0].split()[0])
out = run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "packet=pts_time,flags", "-of", "csv=p=0", SRC]).stdout
kf = sorted(float(l.split(",")[0]) for l in out.splitlines() if "," in l and "K" in l.split(",")[1])
bounds = [0.0]
t = 59.0
while t < dur - 20:
    bounds.append(min(k for k in kf if k >= t))
    t += 59.0
bounds.append(dur)
print("duration", dur, "bounds", bounds, flush=True)
lens, sdr = [], []
for i in range(len(bounds) - 1):
    a, b = bounds[i], bounds[i + 1]
    c, s = f"{H}/c{i}.mov", f"{H}/c{i}-sdr.mov"
    run(["ffmpeg", "-v", "error", "-y", "-ss", f"{a:.6f}", "-i", SRC, "-t", f"{b - a + (1 if i == len(bounds) - 2 else 0):.6f}", "-c", "copy", "-map", "0:v:0", c], check=True)
    r = run(["arch", "-arm64", "avconvert", "-s", c, "-p", "PresetHighestQuality", "-o", s, "--replace"])
    print(i, round(a, 2), round(b, 2), r.returncode, flush=True)
    if r.returncode:
        sys.exit(f"avconvert failed on chunk {i}: {r.stderr[-300:]}")
    os.remove(c)
    lens.append(b - a)
    sdr.append(s)
open(H + "/list.txt", "w").write("".join(f"file '{s}'\ninpoint 0\noutpoint {l:.6f}\n" for s, l in zip(sdr, lens)))
run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", H + "/list.txt", "-c", "copy", H + "/vid.mov"], check=True)
run(["ffmpeg", "-v", "error", "-y", "-i", H + "/vid.mov", "-i", SRC, "-map", "0:v", "-map", "1:a?", "-c", "copy", D + "/scene00-sdr.mov"], check=True)
info = json.loads(run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height,r_frame_rate", "-show_entries", "format=duration", "-of", "json", D + "/scene00-sdr.mov"]).stdout)
st = info["streams"][0]; n, d = st["r_frame_rate"].split("/")
json.dump([{"scene": 0, "src": f"work/{take}/scene00-sdr.mov", "duration": round(float(info["format"]["duration"]), 3), "width": st["width"], "height": st["height"],
            "fps": int(n) / int(d), "transfer": "bt709", "rotation": 0, "has_audio": True, "creation_time": ""}], open(D + "/scenes.json", "w"), indent=2)
for s in sdr:
    pass
print("done", flush=True)
