"""Build work/<take>/sfx/sfx-plan.json (boosts) from RAW times, for an ASMR-style demo cut.

Copy to work/<take>/sfx/make_plan.py, fill in EVENTS, run from the project root:
    python3 work/<take>/sfx/make_plan.py <take>
then mix:
    python3 scripts/sfx_mix.py work/<take>/sfx/sfx-plan.json --variant 0 --out output/<take>-options/<take>-v1_boost-0.mp4

Why raw times: you find each action once in the raw footage; the script maps it through cut_map.json to every
place that raw moment appears in the cut (the hook copy included), corrects for cut drift (cut_drift.json from
scripts/cut_drift.py), and snaps real-sound boosts to the camera's own onset in the cut audio.
"""
import json
import os
import subprocess
import sys

import numpy as np

take = sys.argv[1]
W = f"work/{take}/"
VIDEO = W + ("cut_clean.mp4" if os.path.exists(W + "cut_clean.mp4") else "cut.mp4")   # cleaned camera audio if made
CAMERA_GAIN = 1.5            # camera ASMR is the base; 0 = replace it with foley

# (raw_time, kind, pick, [alts], volume, "what's on screen", extra keys)
# pick/alts: a path from the project root (always resolves) or a name sfx_mix.py can find.
# extra keys: "len" (trim seconds), "align": "hit" (peak on t), "start": True (file start on t), "scene": n
EVENTS = [
    (8.22, "finger snap", "assets/sfx/finger-snap/snap-01.wav", ["assets/sfx/finger-snap/snap-02.wav"], 0.5, "finger snap (hook)", {}),
    (20.36, "rustle", "assets/sfx/rustle/rustle-01.wav", ["assets/sfx/transition/whoosh-short.mp3"], 0.35, "box scooted away", {}),
    (66.73, "thud", "assets/sfx/thud/thud-01.wav", ["assets/sfx/thud/thud-02.wav"], 0.4, "panel set down", {}),
    (89.6, "transition", "assets/sfx/transition/whoosh.mp3", ["assets/sfx/rustle/rustle-02.wav"], 0.3, "cut into the next section", {"align": "hit", "len": 0.8}),
    (164.0, "zipper", "assets/sfx/zipper/zip-close-01.wav", ["assets/sfx/zipper/zip-close-02.wav"], 0.5, "case zips shut", {"len": 1.2, "start": True}),
    (175.37, "click", "assets/sfx/click/dial-01.wav", ["assets/sfx/click/click.mp3"], 0.5, "lock dial click", {"len": 0.25}),
]
# Kinds placed by time instead of snapped to a camera onset (no real sound in the camera, or the cut itself is the cue)
BY_TIME = {"transition", "finger snap", "flip", "sparkle", "pop", "sub", "reveal", "bristle", "brush"}

cm = json.load(open(W + "cut_map.json"))              # one entry per kept shot: scene, in, out, speed, cut_at
DR = json.load(open(W + "cut_drift.json")) if os.path.exists(W + "cut_drift.json") else {"a": 0, "b": 0}


def to_cut_all(t, scene=None):
    """Every cut time where raw time t is on screen (a raw moment can appear twice, e.g. the hook copy)."""
    starts = DR.get("starts")
    out = []
    for i, s in enumerate(cm):
        if scene is not None and s.get("scene", 0) != scene:
            continue
        if s["in"] <= t <= s["out"]:
            start = starts[i] if starts else s["cut_at"] * (1 + DR["a"]) + DR["b"]
            out.append(round(start + (t - s["in"]) / s.get("speed", 1.0), 3))
    return out


raw = subprocess.run(["ffmpeg", "-v", "error", "-i", VIDEO, "-vn", "-ac", "1", "-ar", "16000", "-f", "s16le", "-"],
                     capture_output=True).stdout
cam = np.convolve(np.abs(np.frombuffer(raw, dtype=np.int16).astype(np.float32)), np.ones(80) / 80, mode="same")


def refine(ct):
    """Snap to the camera's own onset: first point above 20% of the local peak, from 0.15s before to 0.35s after."""
    a, b = int(max(0, ct - 0.15) * 16000), int((ct + 0.35) * 16000)
    seg = cam[a:b]
    if len(seg) == 0 or seg.max() < 30:
        return ct
    return round((a + int(np.argmax(seg > 0.2 * seg.max()))) / 16000, 3)


events = []
for (t, kind, pick, alts, vol, action, extra) in EVENTS:
    for p in [pick] + alts:
        if os.path.sep in p and not os.path.exists(p):
            sys.exit(f"sound not found: {p}")
    cts = to_cut_all(t, extra.get("scene"))
    if not cts:
        print("not in the cut:", t, action)
        continue
    for ct in cts:
        if kind not in BY_TIME:
            ct = refine(ct)
        e = {"id": len(events) + 1, "t": ct, "raw": t, "action": action, "kind": kind,
             "pick": pick, "alts": alts, "volume": vol}
        e.update({k: v for k, v in extra.items() if k != "scene"})
        if ct < 2.5 and e.get("len", 9) > 0.5:          # keep the hook tight
            e["len"] = 0.5
        events.append(e)

# Drop near-duplicates (a late shot reusing hook footage can double a boost)
events.sort(key=lambda e: e["t"])
clean = []
for e in events:
    if clean and e["pick"] == clean[-1]["pick"] and e["t"] - clean[-1]["t"] < 0.2:
        continue
    clean.append(e)
for i, e in enumerate(clean, 1):
    e["id"] = i

os.makedirs(W + "sfx", exist_ok=True)
json.dump({"video": VIDEO, "camera_gain": CAMERA_GAIN, "events": clean}, open(W + "sfx/sfx-plan.json", "w"), indent=1)
dur = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", VIDEO],
                           capture_output=True, text=True).stdout or 1)
print(f"{len(clean)} boosts, {len(clean) / dur:.2f}/s over {dur:.1f}s -> {W}sfx/sfx-plan.json")
