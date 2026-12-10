"""Quick native-style edits (CapCut look) straight from raw clips: full-frame or top/bottom split shots,
CapCut-style text cards, sound effects, no filter.

  python3 scripts/quick_edit.py work/<name>/edit.json        -> output/<name>/<name>.mp4

edit.json:
  {"name": "my-split",   (optional "out": "output/<folder>/<file>.mp4")
   "shots": [{"dur": 2.0, "full": SRC} | {"dur": 2.0, "top": SRC, "bottom": SRC}],
   "texts": [{"text": "line\\nline", "emoji": "👀", "t0": 0, "t1": 2, "y": 380, "size": 75}],
   "sfx":   [{"src": "assets/sfx/whoosh.wav", "at": 2.0, "vol": 0.6}]}
  SRC = {"src": "work/.../clip-sdr.mov", "in": 1.4, "cy": 0.5, "zoom": 1.0, "vol": 0.8}
    cy: vertical centre of the crop (0-1 of the source), zoom: crop width as a share of the source width
    (1.0 = full width), vol: the clip's own sound (0 mutes it), speed: 2.0 = twice as fast (dur stays on-screen time).
Clips must already be SDR (iPhone HDR goes through avconvert first, see reel.py to_sdr). Nothing is color graded.
"""
import json, subprocess, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
# caption_card.py needs Pillow: use the footage env if you made one, else this Python.
PY = ROOT / "tools/footage-env/bin/python" if (ROOT / "tools/footage-env/bin/python").exists() else Path(sys.executable)
W, H, FPS = 1080, 1920, 30


def run(cmd):
    subprocess.run([str(c) for c in cmd], check=True)


def clip_filter(i, s, dur, w, h):
    """Video: crop a w:h box (zoom = share of source width, centred on cy), scale to w x h."""
    zoom, cy = s.get("zoom", 1.0), s.get("cy", 0.5)
    cx = s.get("cx", 0.5)
    crop = (f"crop=iw*{zoom}:iw*{zoom}*{h}/{w}:"
            f"max(0\\,min(iw-ow\\,iw*{cx}-ow/2)):max(0\\,min(ih-oh\\,ih*{cy}-oh/2))")
    sp = s.get("speed", 1.0)  # dur is on-screen time; the source runs dur*speed, sound sped with pitch kept
    v = (f"[{i}:v]trim=start={s['in']}:duration={dur * sp},setpts=(PTS-STARTPTS)/{sp},{crop},"
         f"scale={w}:{h}:flags=lanczos,fps={FPS},setsar=1")
    a = (f"[{i}:a]atrim=start={s['in']}:duration={dur * sp},asetpts=PTS-STARTPTS,atempo={sp},"
         f"aformat=sample_rates=48000:channel_layouts=stereo,volume={s.get('vol', 0.8)}")
    return v, a


def render_shot(shot, out):
    dur = shot["dur"]
    srcs = [shot["full"]] if "full" in shot else [shot["top"], shot["bottom"]]
    ins = []
    for s in srcs:
        ins += ["-i", ROOT / s["src"]]
    parts = []
    if "full" in shot:
        v, a = clip_filter(0, srcs[0], dur, W, H)
        parts += [v + "[v]", a + "[a]"]
    else:
        for i, s in enumerate(srcs):
            v, a = clip_filter(i, s, dur, W, H // 2)
            parts += [v + f"[v{i}]", a + f"[a{i}]"]
        # thin white divider between the halves
        parts += ["[v0][v1]vstack,drawbox=x=0:y=ih/2-4:w=iw:h=8:color=white:t=fill[v]",
                  "[a0][a1]amix=inputs=2:normalize=0[a]"]
    run(["ffmpeg", "-v", "error", "-y", *ins, "-filter_complex", ";".join(parts), "-map", "[v]", "-map", "[a]",
         "-t", dur, "-c:v", "libx264", "-crf", 12, "-preset", "fast", "-pix_fmt", "yuv420p", "-c:a", "pcm_s16le", out])


def main(spec_path):
    spec = json.loads(Path(spec_path).read_text())
    name = spec["name"]
    wd = ROOT / "work" / name
    wd.mkdir(parents=True, exist_ok=True)
    shots = []
    for k, shot in enumerate(spec["shots"]):
        p = wd / f"shot{k:02d}.mov"
        render_shot(shot, p)
        shots.append(p)
    (wd / "shots.txt").write_text("".join(f"file '{p}'\n" for p in shots))
    joined = wd / "joined.mov"
    run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", 0, "-i", wd / "shots.txt", "-c", "copy", joined])
    total = sum(s["dur"] for s in spec["shots"])

    # text cards -> PNGs, overlaid for their time range
    ins, fc, last = ["-i", joined], [], "0:v"
    for k, t in enumerate(spec.get("texts", [])):
        png = wd / f"text{k:02d}.png"
        args = [PY, ROOT / "scripts/caption_card.py", png, t["text"]]
        for key in ("emoji", "y", "size"):
            if key in t:
                args += [f"--{key}", t[key]]
        run(args)
        ins += ["-i", png]
        fc.append(f"[{last}][{len(ins) // 2 - 1}:v]overlay=enable='between(t,{t['t0']},{t['t1'] - 0.001})'[t{k}]")
        last = f"t{k}"
    # sound effects on top of the clips' own sound, then loudness to -14 LUFS (TikTok/IG)
    mix = ["[0:a]"]
    for k, s in enumerate(spec.get("sfx", [])):
        ins += ["-i", ROOT / s["src"]]
        idx = len(ins) // 2 - 1
        ms = int(s["at"] * 1000)
        fc.append(f"[{idx}:a]aformat=sample_rates=48000:channel_layouts=stereo,volume={s.get('vol', 0.6)},"
                  f"adelay={ms}|{ms}[s{k}]")
        mix.append(f"[s{k}]")
    fc.append(f"{''.join(mix)}amix=inputs={len(mix)}:normalize=0:duration=first,loudnorm=I=-14:TP=-1.5:LRA=11,"
              f"aresample=48000[a]")
    out = ROOT / spec.get("out", f"output/{name}/{name}.mp4")
    out.parent.mkdir(parents=True, exist_ok=True)
    vmap = "0:v" if last == "0:v" else f"[{last}]"
    run(["ffmpeg", "-v", "error", "-y", *ins, "-filter_complex", ";".join(fc), "-map", vmap, "-map", "[a]",
         "-t", total, "-c:v", "libx264", "-crf", 16, "-preset", "slow", "-pix_fmt", "yuv420p",
         "-c:a", "aac", "-b:a", "256k", "-movflags", "+faststart", out])
    print(f"{out.relative_to(ROOT)}  {total:.2f}s, {len(shots)} shots")


if __name__ == "__main__":
    main(sys.argv[1])
