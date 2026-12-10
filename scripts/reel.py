#!/usr/bin/env python3
"""Reel pipeline: raw vertical phone takes -> finished 9:16 reels. Two modes: brand (your look from
brand-kit/tokens.css, 9:16) and ugc (native creator look, client briefs, extra aspects and alt hooks).

  reel.py ingest  <take> [--order name|time]     probe clips (HDR -> SDR), transcribe every scene (word timestamps)
  reel.py analyze <take> [--mode brand|ugc]      propose edl.json: dead air, fillers, retake candidates
  reel.py vo      <take>                         edl.json "vo" -> vo_cut.wav + vo_words.json (separate voiceover track)
  reel.py tighten <take> [--gap 0.2 --pad 0.06]  cut every pause in spoken segments + VO down to a breath (from the audio)
  reel.py realign <take>                         re-time captions: slice-transcribe kept segments + VO, snap words to voice onsets
  reel.py cut     <take> [--grade NAME|none]     edl.json -> cut.mp4 + cut_words.json (+ cut-<hook>.mp4 per alt hook)
  reel.py verify  <take> [--variant V]           re-transcribe cut.mp4 and flag words that didn't survive the cut
  reel.py words   <take> [--variant V]           cut-timeline words with indices (for storyboarding)
  reel.py build   <take> [variant options]       reel.json -> work/<take>/comp*/index.html (HyperFrames)
  reel.py snap    <take> --at 1,4.5 [variant]    still frames of a composition for review
  reel.py render  <take> --preview [variant]     draft render to output/
  reel.py render  <take> --final [--only X]      every deliverable (UGC: main + alt hooks; no-captions/no-text only if deliver asks)
  reel.py check   <take> [--brief briefs/x.md]   banned words (brief + config "always_banned"), required claims, length
  reel.py clips   <take> [--by sentence]         the cut as separate clean clips (no captions/graphics) in output/<take>-clips/
  reel.py share   <file> [--name N]              posting copy (untouched master) to config "finals_dir" + a small chat copy

  variant options: --variant B  --aspect 9:16|4:5|1:1|16:9  --no-captions  --no-text

A take is either raw/<take>/ (a folder of scene clips, played in order) or a single file raw/<take>.<ext>.
Everything intermediate lives in work/<take>/. Project settings: config/project.json (see config/README.md).
The old mode/style name "wavymarky" is still accepted as an alias for "brand".
"""
import argparse
import json
import os
import re
import shutil
import struct
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RAW, WORK, OUT, FX = ROOT / "raw", ROOT / "work", ROOT / "output", ROOT / "effects"
TOKENS = ROOT / "brand-kit" / "tokens.css"      # brand look: colours, fonts, motion (inlined into every composition)
BRAND_FONTS = ROOT / "brand-kit" / "fonts"      # optional: your own font files, copied next to each composition

# Project settings (config/project.json). A missing file or key falls back to these neutral defaults.
DEFAULT_CONFIG = {
    "spelling_fixes": {},              # Whisper mishearings fixed in every caption: {"chat gbt": "ChatGPT"}
    "always_banned": [],               # words `check` flags in every take, on top of the brief's banned words
    "keep_case": [],                   # names that keep their capitals when lowercase_first_letter is on
    "finals_dir": None,                # `share` copies the untouched master here (e.g. a synced folder); null = skip
    "chat_copy_max_mb": 29,            # size cap for the small copy `share` makes for chat/remote review
    "default_grade": None,             # grade for brand-mode cuts (a name in effects/grades/); null = no grade
    "default_caption_style": "sleek-word",
    "lowercase_first_letter": False,   # captions start each word lowercase ("thats", not "Thats")
    "strip_trailing_periods": True,    # on-screen text lines never end in a period
    "whisper_bin": "tools/whisper.cpp/build/bin/whisper-cli",
    "whisper_model": "models/ggml-large-v3-turbo.bin",
    "sfx_dirs": ["assets/sfx", ".claude/skills/media-use/audio/assets/sfx", ".agents/skills/media-use/audio/assets/sfx"],  # searched in order for reel.json "sfx" names
}


def load_config():
    cfg = dict(DEFAULT_CONFIG)
    path = ROOT / "config" / "project.json"
    if path.exists():
        try:
            user = json.loads(path.read_text())
        except json.JSONDecodeError as e:
            sys.exit(f"config/project.json is not valid JSON: {e}")
        # "_comment" keys are notes; null keeps the default, except for keys whose default is null anyway.
        cfg.update({k: v for k, v in user.items() if not k.startswith("_") and (v is not None or DEFAULT_CONFIG.get(k) is None)})
    if "keep_caps" in cfg:  # accepted alias for keep_case
        cfg["keep_case"] = list(cfg.get("keep_case") or []) + list(cfg.pop("keep_caps") or [])
    cfg["spelling_fixes"] = {k: v for k, v in (cfg.get("spelling_fixes") or {}).items() if not k.startswith("_")}
    return cfg


CFG = load_config()
WHISPER = ROOT / CFG["whisper_bin"]
MODEL = ROOT / CFG["whisper_model"]
SFX_DIRS = [ROOT / d for d in CFG["sfx_dirs"]]  # one-shots by name: pop, click, whoosh, sparkle, …


def norm_mode(m):
    """Mode/style name: "brand" or "ugc". The old name "wavymarky" (and a missing value) means "brand"."""
    return "ugc" if m == "ugc" else "brand"


def style_of(reel):
    return norm_mode(reel.get("style"))

VIDEO_EXT = {".mov", ".mp4", ".m4v", ".mkv", ".avi", ".webm"}
FPS = 30
W, H = 1080, 1920
RES = {"1080": (W, H), "4k": (2 * W, 2 * H)}  # 4k: 9:16 footage cut at 2160x3840, graphics rendered at 2x
FILLERS = {"um", "uh", "erm", "uhm", "ah", "hmm", "mm"}


def run(cmd, **kw):
    print("+", " ".join(str(c) for c in cmd)[:300], file=sys.stderr)
    return subprocess.run([str(c) for c in cmd], check=True, **kw)


def probe(path):
    out = subprocess.run(
        ["ffprobe", "-v", "error", "-print_format", "json", "-show_format", "-show_streams", str(path)],
        check=True, capture_output=True, text=True).stdout
    d = json.loads(out)
    v = next(s for s in d["streams"] if s["codec_type"] == "video")
    num, den = (v.get("avg_frame_rate") or v.get("r_frame_rate") or "30/1").split("/")
    rot = 0
    for sd in v.get("side_data_list", []):
        if "rotation" in sd:
            rot = int(sd["rotation"])
    return {
        "duration": float(d["format"]["duration"]),
        "width": v["width"], "height": v["height"],
        "fps": float(num) / float(den or 1),
        "transfer": v.get("color_transfer", ""),
        "rotation": rot,
        "has_audio": any(s["codec_type"] == "audio" for s in d["streams"]),
        "creation_time": d["format"].get("tags", {}).get("creation_time", ""),
    }


def take_dir(take):
    d = WORK / take
    d.mkdir(parents=True, exist_ok=True)
    return d


def load(path):
    return json.loads(Path(path).read_text())


def save(path, data):
    Path(path).write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n")


def find_clips(take, order):
    folder = RAW / take
    if folder.is_dir():
        clips = [p for p in folder.iterdir() if p.suffix.lower() in VIDEO_EXT]
    else:
        clips = [p for p in RAW.glob(take + ".*") if p.suffix.lower() in VIDEO_EXT]
    if not clips:
        sys.exit(f"No clips for take '{take}' (looked for raw/{take}/ and raw/{take}.*)")
    if order == "time":
        clips.sort(key=lambda p: (probe(p)["creation_time"], p.name))
    else:
        clips.sort(key=lambda p: [int(t) if t.isdigit() else t.lower() for t in re.split(r"(\d+)", p.name)])
    return clips


def to_sdr(src, dst):
    """iPhone HDR (HLG/PQ) -> SDR BT.709. Many ffmpeg builds have no zscale, and plain retagging gets the exposure
    wrong, so use Apple's own tone mapping (avconvert, macOS only, same as Photos export), then put the original
    audio back."""
    if dst.exists():
        return dst
    if not shutil.which("avconvert"):
        sys.exit(f"{src.name} is HDR and avconvert (macOS) isn't available: export it as SDR first")
    print(f"{src.name} is HDR: converting to SDR with avconvert", file=sys.stderr)
    tmp = dst.with_name(dst.stem + "-tmp.mov")
    # On Apple silicon, force the native arm64 avconvert: if Python runs under Rosetta, an x86 avconvert fails on HEVC HDR.
    arm = subprocess.run(["sysctl", "-n", "hw.optional.arm64"], capture_output=True, text=True).stdout.strip() == "1"
    run((["arch", "-arm64"] if arm else []) + ["avconvert", "-s", src, "-p", "PresetHighestQuality", "-o", tmp, "--replace"], stdout=subprocess.DEVNULL)
    run(["ffmpeg", "-v", "error", "-y", "-i", tmp, "-i", src, "-map", "0:v", "-map", "1:a?", "-c", "copy", dst])
    tmp.unlink()
    if probe(dst)["transfer"] in ("arib-std-b67", "smpte2084"):
        sys.exit(f"avconvert left {src.name} as HDR; export it as SDR by hand")
    return dst


# ---------------------------------------------------------------- ingest
def cmd_ingest(a):
    wd = take_dir(a.take)
    scenes = []
    words = []
    for i, clip in enumerate(find_clips(a.take, a.order)):
        info = probe(clip)
        if info["transfer"] in ("arib-std-b67", "smpte2084"):
            clip = to_sdr(clip, wd / f"scene{i:02d}-sdr.mov")
            info = probe(clip)
        if not info["has_audio"]:
            print(f"warning: {clip.name} has no audio; it will be treated as B-roll-like silent footage", file=sys.stderr)
        wav = wd / f"scene{i:02d}.wav"
        run(["ffmpeg", "-v", "error", "-y", "-i", clip, "-vn", "-ac", "1", "-ar", "16000", "-c:a", "pcm_s16le", wav])
        base = wd / f"scene{i:02d}.whisper"
        if info["has_audio"]:
            run([WHISPER, "-m", MODEL, "-f", wav, "-l", "en", "-ojf", "-of", base, "-ml", "1", "-sow",
                 "--dtw", "large.v3.turbo", "-np",
                 # A filler-heavy prompt nudges Whisper to keep "um"/"uh" instead of silently dropping them.
                 "--prompt", "Um, so, uh, I mean, like, you know, okay. Um, let me, uh, start over."],
                stdout=subprocess.DEVNULL)
            for seg in load(f"{base}.json")["transcription"]:
                text = seg["text"].strip()
                if not text:
                    continue
                toks = [t for t in seg.get("tokens", []) if not t["text"].startswith("[_")]
                p = sum(t["p"] for t in toks) / len(toks) if toks else 1.0
                words.append({"scene": i, "text": text,
                              "start": seg["offsets"]["from"] / 1000, "end": seg["offsets"]["to"] / 1000,
                              "p": round(p, 3)})
        scenes.append({"scene": i, "src": str(Path(clip).relative_to(ROOT)), **info})
        print(f"scene {i}: {clip.name}  {info['duration']:.1f}s  {info['width']}x{info['height']}  "
              f"{info['fps']:.2f}fps  rot={info['rotation']}", file=sys.stderr)
    save(wd / "scenes.json", scenes)
    save(wd / "words.json", words)
    print(f"{len(scenes)} scene(s), {len(words)} words -> {wd.relative_to(ROOT)}/words.json")


# ---------------------------------------------------------------- analyze
def norm(t):
    return re.sub(r"[^a-z0-9']", "", t.lower())


def sentences(ws):
    out, cur = [], []
    for w in ws:
        cur.append(w)
        if re.search(r"[.?!]$", w["text"]):
            out.append(cur)
            cur = []
    if cur:
        out.append(cur)
    return out


def cmd_analyze(a):
    wd = take_dir(a.take)
    scenes = load(wd / "scenes.json")
    words = load(wd / "words.json")
    a.mode = norm_mode(a.mode)
    ugc = a.mode == "ugc"
    # UGC is cut tighter: shorter allowed pauses and less breathing room around each run.
    max_gap = a.max_gap if a.max_gap is not None else (0.25 if ugc else 0.4)
    pre, post = (0.05, 0.08) if ugc else (0.08, 0.14)
    segments, flags = [], []
    for sc in scenes:
        ws = [w for w in words if w["scene"] == sc["scene"]]
        if not ws:
            segments.append({"scene": sc["scene"], "in": 0, "out": round(sc["duration"], 3), "keep": True,
                             "text": "", "note": "no speech: B-roll or product shot, keep or drop"})
            continue
        for s in sentences(ws):
            # Split a sentence wherever there is dead air or a filler word.
            runs, cur = [], []
            for w in s:
                if norm(w["text"]) in FILLERS:
                    flags.append({"type": "filler", "scene": sc["scene"], "t": w["start"], "text": w["text"]})
                    if cur:
                        runs.append(cur)
                    cur = []
                    continue
                if cur and w["start"] - cur[-1]["end"] > max_gap:
                    runs.append(cur)
                    cur = []
                cur.append(w)
            if cur:
                runs.append(cur)
            for r in runs:
                segments.append({
                    "scene": sc["scene"],
                    "in": round(max(0.0, r[0]["start"] - pre), 3),
                    "out": round(min(sc["duration"], r[-1]["end"] + post), 3),
                    "keep": True,
                    "text": " ".join(w["text"] for w in r),
                    "note": "",
                })
            for w in s:
                if w["p"] < 0.45:
                    flags.append({"type": "low-confidence", "scene": sc["scene"], "t": w["start"], "text": w["text"],
                                  "p": w["p"]})
    # Fix overlaps from padding, so adjacent runs share a boundary instead of repeating audio.
    for prev, seg in zip(segments, segments[1:]):
        if prev["scene"] == seg["scene"] and seg["in"] < prev["out"]:
            mid = round((prev["out"] + seg["in"]) / 2, 3)
            prev["out"], seg["in"] = mid, mid
    # Retake candidates: a sentence whose opening words reappear in a later sentence soon after.
    sents = [s for s in segments if s["text"]]
    for i, s in enumerate(sents):
        head = [norm(t) for t in s["text"].split()[:3]]
        if len(head) < 2:
            continue
        for later in sents[i + 1:i + 5]:
            if [norm(t) for t in later["text"].split()[:len(head)]] == head:
                s["note"] = (s["note"] + " RETAKE? same opening as a later line; probably drop this one").strip()
                flags.append({"type": "retake", "scene": s["scene"], "t": s["in"], "text": s["text"][:60]})
                break
    total = sum(sc["duration"] for sc in scenes)
    kept = sum(s["out"] - s["in"] for s in segments)
    edl = {"take": a.take, "mode": a.mode, "fixes": {}, "segments": segments, "hooks": {}, "flags": flags}
    save(wd / "edl.json", edl)
    print(f"raw {total:.1f}s -> proposed {kept:.1f}s across {len(segments)} segments; {len(flags)} flag(s)")
    for f in flags:
        print(f"  [{f['type']}] scene {f['scene']} @{f['t']:.2f}s  {f['text']}")


# ---------------------------------------------------------------- cut
def grade_chain(name, wd=None):
    """A grade is effects/grades/<name>.txt (ffmpeg filters, one per line, # comments) or <name>.cube (a 3D LUT).
    A LUT is copied into the take's work folder and referenced by a bare name (ffmpeg runs there), so paths with
    spaces or colons never need filtergraph escaping."""
    if not name or name == "none":
        return "null"
    txt, cube = FX / "grades" / f"{name}.txt", FX / "grades" / f"{name}.cube"
    if txt.exists():
        lines = [l.strip() for l in txt.read_text().splitlines() if l.strip() and not l.strip().startswith("#")]
        return ",".join(lines)
    if cube.exists():
        shutil.copy2(cube, wd / "grade.cube")
        return "lut3d=file=grade.cube"
    have = sorted(p.stem for p in (FX / "grades").glob("*") if p.suffix in (".txt", ".cube"))
    sys.exit(f"no grade '{name}' in effects/grades/ (have: {', '.join(have) or 'none'}); use --grade none")


def apply_fixes(words, fixes):
    """Transcript corrections from edl.json "fixes" ({"ChatGBT": "ChatGPT"}). Whisper often splits one
    spoken word into several ("chat" + "GBT,"), so a fix may swallow up to 3 neighbouring words."""
    # Project-wide spellings (config "spelling_fixes": brand and product names Whisper gets wrong) apply to every
    # take; the take's own edl.json "fixes" win.
    fixes = {**CFG["spelling_fixes"], **fixes}
    keys = {norm(k): v for k, v in fixes.items()}
    out, i = [], 0
    while i < len(words):
        for n in (3, 2, 1):
            group = words[i:i + n]
            joined = norm("".join(w["text"] for w in group))
            poss = joined.endswith("'s") and joined[:-2] in keys
            if len(group) == n and (joined in keys or poss):
                good = keys[joined[:-2] if poss else joined] + ("'s" if poss else "")
                tail = re.search(r"[.,?!;:]+$", group[-1]["text"])
                out.append({"text": good + (tail.group(0) if tail else ""),
                            "start": group[0]["start"], "end": group[-1]["end"]})
                i += n
                break
        else:
            out.append(dict(words[i]))
            i += 1
    for k, w in enumerate(out):
        w["i"] = k
    return [{"i": w["i"], "text": w["text"], "start": w["start"], "end": w["end"]} for w in out]


def suffix(variant):
    return "" if variant in (None, "main") else f"-{variant}"


def render_cut(wd, scenes, segs, edl, grade, variant):
    """Cut + conform + grade one list of segments -> cut<suffix>.mp4, cut_words<suffix>.json, cut_map<suffix>.json."""
    used = sorted({s["scene"] for s in segs})
    inputs, idx = [], {}
    for k, sc in enumerate(used):
        idx[sc] = k
        inputs += ["-i", ROOT / scenes[sc]["src"]]
    # Voiceover (edl "vo", assembled by `reel.py vo`): plays from the first "vo": true segment onward.
    vo = edl.get("vo") or {}
    vo_wav = wd / "vo_cut.wav"
    vo_on = bool(vo) and any(s.get("vo") for s in segs)
    if vo_on and not vo_wav.exists():
        sys.exit("edl.json has a voiceover: run `reel.py vo <take>` first")
    if vo_on:
        inputs += ["-i", vo_wav]
    # "voice": {"scene": 1, "in": 9.2, "out": 13.4} on a segment plays that line (from any scene, at the edl
    # speed) instead of the shot's own sound, and the shot is sped to fit it: e.g. a line over a stir time-lapse.
    # A list of pieces joins them, e.g. the clean half of one take + the end of another.
    n_in = len(used) + (1 if vo_on else 0)
    for s in segs:
        if s.get("voice"):
            s["_vp"] = s["voice"] if isinstance(s["voice"], list) else [s["voice"]]
            s["_vk"] = []
            for v in s["_vp"]:
                src = ROOT / v["src"] if v.get("src") else ROOT / scenes[v["scene"]]["src"]  # "src": a separate recording
                inputs += ["-ss", f"{v['in']:.3f}", "-t", f"{v['out'] - v['in']:.3f}", "-i", src]
                s["_vk"].append(n_in)
                n_in += 1
    # Every scene is conformed to CFR 30fps first, then segments are cut on whole output frames, and the
    # sound is cut at exactly the same frame times, so picture and sound never drift apart across joins.
    for s in segs:
        # Playback speed: edl "speed" (e.g. 1.2) applies to every non-hook segment; a segment's own "speed" wins.
        s["_sp"] = float(s.get("speed", 1.0 if s.get("hook") else edl.get("speed", 1.0)))
        s["_f0"] = round(s["in"] * FPS)
        s["_f1"] = max(s["_f0"] + 1, round(s["out"] * FPS))
        s["_in"], s["_out"] = s["_f0"] / FPS, s["_f1"] / FPS
        if s.get("voice"):
            s["_vsp"] = float(s["_vp"][0].get("speed", edl.get("speed", 1.0)))
            s["_sp"] = (s["_out"] - s["_in"]) / (sum(v["out"] - v["in"] for v in s["_vp"]) / s["_vsp"])
    # 1080 by default, even from 4K footage (zooms crop the source before the downscale, so they stay sharp);
    # edl "res": "4k" only when a 4K master is wanted. 4k needs 4K footage.
    native = min(min(scenes[sc]["width"], scenes[sc]["height"]) for sc in used)
    res = edl.get("res", "1080")
    if res == "4k" and native < 2 * W:
        sys.exit(f"edl res is 4k but the footage is only {native}px wide; use 1080")
    cw, ch = RES[res]
    counts = {sc: sum(1 for s in segs if s["scene"] == sc) for sc in used}
    fc = []
    for sc in used:
        k, n = idx[sc], counts[sc]
        fc.append(f"[{k}:v]setpts=PTS-STARTPTS,fps={FPS},split={n}" + "".join(f"[v{k}_{j}]" for j in range(n)))
        if scenes[sc]["has_audio"]:
            pan = "pan=stereo|c0=c0|c1=c0," if left_only(ROOT / scenes[sc]["src"]) else ""
            fc.append(f"[{k}:a]{pan}asplit={n}" + "".join(f"[a{k}_{j}]" for j in range(n)))
    seen = {sc: 0 for sc in used}
    pairs = []
    for i, s in enumerate(segs):
        k = idx[s["scene"]]
        j = seen[s["scene"]]
        seen[s["scene"]] += 1
        a0, a1 = s["_in"], s["_out"]
        d = a1 - a0
        sp = s["_sp"]
        vsp = f"setpts=(PTS-STARTPTS)/{sp},fps={FPS}," if sp != 1 else ""
        asp = f"atempo={sp}," if sp != 1 else ""
        # "deep": true with a "speed" below 1: tape-style slow-mo, the voice drops in pitch with the picture
        # (the "slowed + deep" punch-word trend) instead of atempo's pitch-kept slowdown.
        if s.get("deep") and sp != 1:
            asp = f"aresample=48000,asetrate={48000 * sp:.0f},aresample=48000,"
        d = d / sp
        # "freeze": true holds the segment's first frame for the whole length of its "voice" line (a label read over a
        # held frame, e.g. a product name before the pitch); the picture is one frame cloned to d.
        if s.get("freeze"):
            vsp = f"tpad=stop_mode=clone:stop_duration={d:.4f},fps={FPS},trim=duration={d:.4f},setpts=PTS-STARTPTS,"
        # "zoom": 1.3 (+ "origin": [x, y], 0-1, default centre) crops into the shot, e.g. to push burned-in text out of frame.
        zc = ""
        if s.get("zoom", 1) != 1:
            z = float(s["zoom"])
            ox, oy = s.get("origin", [0.5, 0.5])
            zc = f"crop=iw/{z}:ih/{z}:(iw-iw/{z})*{ox}:(ih-ih/{z})*{oy},"
        # "flip": true mirrors the shot left-right (only on shots with no readable text in frame).
        if s.get("flip"):
            zc += "hflip,"
        fc.append(f"[v{k}_{j}]trim=start_frame={s['_f0']}:end_frame={s['_f1']},setpts=PTS-STARTPTS,{vsp}{zc}"
                  f"scale={cw}:{ch}:force_original_aspect_ratio=increase:flags=lanczos,crop={cw}:{ch},setsar=1,"
                  f"format=yuv420p[vs{i}]")
        if s.get("voice"):
            vsp = s["_vsp"]
            if scenes[s["scene"]]["has_audio"]:
                fc.append(f"[a{k}_{j}]anullsink")
            n = len(s["_vk"])
            for q, vk in enumerate(s["_vk"]):
                # a voice line recorded on the left channel only (right is silent) is copied to both ears
                vsrc = ROOT / s["_vp"][q]["src"] if s["_vp"][q].get("src") else ROOT / scenes[s["_vp"][q]["scene"]]["src"]
                vpan = "pan=stereo|c0=c0|c1=c0," if left_only(vsrc) else ""
                fc.append(f"[{vk}:a]{vpan}asetpts=PTS-STARTPTS,aformat=sample_rates=48000:channel_layouts=stereo,"
                          f"afade=t=in:d=0.012,afade=t=out:st={max(0, s['_vp'][q]['out'] - s['_vp'][q]['in'] - 0.015):.4f}:d=0.015[vp{i}_{q}]")
            fc.append("".join(f"[vp{i}_{q}]" for q in range(n)) + f"concat=n={n}:v=0:a=1,"
                      f"asetpts=PTS-STARTPTS,{f'atempo={vsp},' if vsp != 1 else ''}"
                      f"aformat=sample_rates=48000:channel_layouts=stereo,apad,atrim=duration={d:.4f},"
                      f"afade=t=in:d=0.012,afade=t=out:st={max(0, d - 0.015):.4f}:d=0.015[as{i}]")
        elif scenes[s["scene"]]["has_audio"]:
            # Under a voiceover the scene's own sound (handling, clicks) drops to the "bed" level.
            gain = float(s.get("gain", vo.get("bed", 0.15) if s.get("vo") else 1.0))
            vol = f"volume={gain}," if gain != 1 else ""
            # "gate": true (or a threshold 0-1) on a segment or the whole edl: only sharp handling hits
            # (pops, smacks, clicks) get through; room tone and a TV in the background are cut.
            gate = s.get("gate", edl.get("gate"))
            # "hp": Hz on a segment high-passes it first (glass clicks, candy rattle) so voices underneath drop out.
            if s.get("hp") and gain:
                vol = f"highpass=f={s['hp']},highpass=f={s['hp']}," + vol
            if gate and gain:
                thr = 0.2 if gate is True else float(gate)
                vol += f"agate=threshold={thr}:ratio=9000:attack=0.3:release=70:range=0.0005,"
            # "voice_clean": true on a segment or the whole edl: cut rumble below 80 Hz and light hiss
            # (talking-head takes; can smear handling sounds, so leave it off for box demos).
            elif s.get("voice_clean", edl.get("voice_clean")) and gain:
                vol += "highpass=f=80,afftdn=nr=10:nf=-40,"
            # edl "fade": [in, out] seconds softens every join (default 12/15 ms; try 25/40 ms if cuts click)
            fi, fo = (float(x) for x in edl.get("fade", [0.012, 0.015]))
            fi, fo = min(fi, d / 3), min(fo, d / 3)
            fc.append(f"[a{k}_{j}]asetpts=PTS-STARTPTS,atrim=start={a0:.6f}:end={a1:.6f},asetpts=PTS-STARTPTS,{asp}{vol}"
                      f"aformat=sample_rates=48000:channel_layouts=stereo,"
                      f"afade=t=in:d={fi},afade=t=out:st={max(0, d - fo):.4f}:d={fo}[as{i}]")
        else:
            fc.append(f"anullsrc=r=48000:cl=stereo,atrim=duration={d:.4f}[as{i}]")
        pairs.append(f"[vs{i}][as{i}]")
    fc.append("".join(pairs) + f"concat=n={len(segs)}:v=1:a=1[cv][ca]")
    fc.append(f"[cv]{grade_chain(grade, wd)}[vout]")
    vo_t0 = 0.0
    if vo_on:
        for s in segs:
            if s.get("vo"):
                break
            vo_t0 += (s["_out"] - s["_in"]) / s["_sp"]
        pic = sum((s["_out"] - s["_in"]) / s["_sp"] for s in segs)
        vo_len = probe_audio_len(vo_wav)
        if vo_t0 + vo_len > pic + 0.05:
            print(f"warning: voiceover ends at {vo_t0 + vo_len:.2f}s but the picture ends at {pic:.2f}s; "
                  f"add {vo_t0 + vo_len - pic:.2f}s of footage", file=sys.stderr)
        ms = round(vo_t0 * 1000)
        fc.append(f"[{len(used)}:a]aformat=sample_rates=48000:channel_layouts=stereo,"
                  f"volume={float(vo.get('gain', 1.0))},adelay={ms}|{ms}[vo]")
        fc.append("[ca][vo]amix=inputs=2:duration=first:normalize=0[mix]")
    # edl "lufs" (default -16): overall loudness target, e.g. -14.4 when a VO reads quiet on a phone.
    lufs = float(edl.get("lufs", -16))
    fc.append(f"[{'mix' if vo_on else 'ca'}]loudnorm=I={lufs}:TP=-1.5:LRA=11,aresample=48000[aout]")
    sfx = suffix(variant)
    out = wd / f"cut{sfx}.mp4"
    run(["ffmpeg", "-v", "error", "-y", *inputs, "-filter_complex", ";".join(fc),
         "-map", "[vout]", "-map", "[aout]", "-c:v", "libx264", "-preset", "medium", "-crf", "16",
         "-pix_fmt", "yuv420p", "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709",
         "-c:a", "aac", "-b:a", "256k", "-movflags", "+faststart", out], cwd=wd)

    # Remap words onto the cut timeline.
    words = load(wd / "words.json")
    cut_words, t0 = [], 0.0
    for s in segs:
        voiced = s.get("_vp")
        vt = t0
        for v in voiced or []:  # captions come from the voiced line, not the shot
            for w in words:
                mid = (w["start"] + w["end"]) / 2
                if w["scene"] == v.get("scene", v.get("src")) and v["in"] <= mid < v["out"] and norm(w["text"]) not in FILLERS:
                    cut_words.append({
                        "i": len(cut_words), "text": w["text"],
                        "start": round(vt + max(0.0, w["start"] - v["in"]) / s["_vsp"], 3),
                        "end": round(vt + (min(v["out"], w["end"]) - v["in"]) / s["_vsp"], 3),
                    })
            vt += (v["out"] - v["in"]) / s["_vsp"]
        for w in [] if voiced else words:
            if w["scene"] != s["scene"]:
                continue
            mid = (w["start"] + w["end"]) / 2
            if s["_in"] <= mid < s["_out"] and norm(w["text"]) not in FILLERS:
                cut_words.append({
                    "i": len(cut_words), "text": w["text"],
                    "start": round(t0 + max(0.0, w["start"] - s["_in"]) / s["_sp"], 3),
                    "end": round(t0 + (min(s["_out"], w["end"]) - s["_in"]) / s["_sp"], 3),
                })
        s["cut_at"] = round(t0, 3)
        t0 += (s["_out"] - s["_in"]) / s["_sp"]
    if vo_on:
        # Scene sound is only a bed under the voiceover ("vo": true segments), so its words never become captions.
        # Segments without "vo" after it play at full level (live lines while the VO is silent) and keep theirs.
        bed = [(s["cut_at"], s["cut_at"] + (s["_out"] - s["_in"]) / s["_sp"]) for s in segs if s.get("vo")]
        cut_words = [w for w in cut_words if not any(a <= w["start"] < b for a, b in bed)]
        for w in load(wd / "vo_words.json"):
            if norm(w["text"]) not in FILLERS and vo_t0 + w["start"] < t0:
                cut_words.append({"i": 0, "text": w["text"], "start": round(vo_t0 + w["start"], 3),
                                  "end": round(min(t0, vo_t0 + w["end"]), 3)})
    cut_words = apply_fixes(cut_words, edl.get("fixes", {}))
    # "dropWords": [{"text": "Cheers.", "near": 18.97}]: words Whisper heard in a breath or a tail that nobody
    # said (they'd show as captions). Matched by text within 0.4s of `near` (cut time); re-check after a re-cut.
    # "addWords": [{"text": "50%", "start": 8.62, "end": 8.79}]: words that were said but Whisper's timing pass lost.
    drops, adds = edl.get("dropWords", []), edl.get("addWords", [])
    # A fix with "variant": "B" applies only to that hook's cut, at that cut's own times (its unique hook footage).
    own = [x for x in drops + adds if x.get("variant") == variant] if sfx else []
    drops = [x for x in drops if not x.get("variant")]
    adds = [x for x in adds if not x.get("variant")]
    if (drops or adds) and sfx:
        # Alt hooks share the main body, so the main cut's caption fixes apply there too, moved by the difference
        # in hook length. Fixes inside the main hook only carry over when the variant ends on the main hook line.
        sp = lambda x: x.get("speed") or (1.0 if x.get("hook") else edl.get("speed")) or 1.0  # hooks play at 1x unless they set a speed
        mh = [x for x in edl["segments"] if x.get("keep", True) and x.get("hook")]
        main_hook = sum((x["out"] - x["in"]) / sp(x) for x in mh)
        var_hook = sum((x["_out"] - x["_in"]) / x["_sp"] for x in segs if x.get("hook"))
        hs = [x for x in segs if x.get("hook")]
        ends_on_main = bool(mh) and len(hs) >= len(mh) and all(
            abs(a_["in"] - b_["in"]) < 0.02 and abs(a_["out"] - b_["out"]) < 0.02 and a_["scene"] == b_["scene"]
            for a_, b_ in zip(hs[-len(mh):], mh))
        d = var_hook - main_hook
        mv = lambda t: t + d if (t >= main_hook - 0.01 or ends_on_main) else None
        drops = [dict(x, near=mv(x["near"])) for x in drops if mv(x["near"]) is not None]
        adds = [dict(x, start=mv(x["start"]), end=mv(x["end"])) for x in adds if mv(x["start"]) is not None]
    drops += [x for x in own if "near" in x]
    adds += [x for x in own if "start" in x]
    if drops or adds:
        cut_words = [w for w in cut_words if not any(norm(w["text"]) == norm(d["text"]) and
                                                     abs(w["start"] - d["near"]) < 0.08 for d in drops)]
        cut_words = sorted(cut_words + [{k: v for k, v in w.items() if k != "variant"} for w in adds], key=lambda w: w["start"])
        for k, w in enumerate(cut_words):
            w["i"] = k
    # Whisper's timing pass can squeeze a short word to a few frames (0.05s before a longer word), so a
    # one-word caption flashes past unseen. Give each word at least 0.16s by pushing the next word's start.
    for w, nxt in zip(cut_words, cut_words[1:]):
        if nxt["start"] - w["start"] < 0.16 and nxt["end"] - w["start"] > 0.32:
            w["end"] = nxt["start"] = round(w["start"] + 0.16, 3)
    save(wd / f"cut_words{sfx}.json", cut_words)
    save(wd / f"cut_map{sfx}.json", [{k: v for k, v in s.items() if not k.startswith("_")} for s in segs])
    hook = sum((s["_out"] - s["_in"]) / s["_sp"] for s in segs if s.get("hook"))
    print(f"{out.name} {float(probe(out)['duration']):.2f}s ({len(segs)} segments, grade {grade}"
          f"{f', hook {hook:.2f}s' if hook else ''}); {len(cut_words)} words")


def left_only(path):
    """True when a clip's right channel is silent but the left carries sound (some mic setups record
    the voice on the left only, so it plays in one ear). Used by `cut` to copy left to both ears."""
    def mean(c):
        r = subprocess.run(["ffmpeg", "-hide_banner", "-i", str(path), "-af", f"pan=mono|c0=c{c},volumedetect",
                            "-vn", "-f", "null", "-"], capture_output=True, text=True).stderr
        m = re.search(r"mean_volume:\s*(-?[\d.]+|-inf)", r)
        return -99.0 if not m or m.group(1) == "-inf" else float(m.group(1))
    return mean(1) < -60 and mean(0) > -50


def cmd_cut(a):
    wd = take_dir(a.take)
    scenes = {s["scene"]: s for s in load(wd / "scenes.json")}
    edl = load(wd / "edl.json")
    mode = norm_mode(edl.get("mode"))
    # --grade wins, then edl "grade" (so a re-cut keeps the approved look), then the mode default (UGC: none;
    # brand: config "default_grade", none when unset).
    grade = "none" if a.no_grade else (a.grade or edl.get("grade") or ("none" if mode == "ugc" else (CFG["default_grade"] or "none")))
    if a.grade:
        edl["grade"] = a.grade
        save(wd / "edl.json", edl)
    main = [dict(s) for s in edl["segments"] if s.get("keep", True)]
    if not main:
        sys.exit("edl.json keeps no segments")
    render_cut(wd, scenes, main, edl, grade, "main")
    # Alternate hooks: each replaces the main cut's leading "hook": true segments with its own segments.
    body = [dict(s) for s in main if not s.get("hook")]  # a segment with "skipIn": ["B"] is left out of that hook's cut
    for name, hook_segs in (edl.get("hooks") or {}).items():
        if not hook_segs:
            continue  # text-only hook variant: same footage as main
        segs = [dict(s, hook=True, keep=True) for s in hook_segs] + [dict(s) for s in body if name not in s.get("skipIn", [])]
        render_cut(wd, scenes, segs, edl, grade, name)


def probe_audio_len(path):
    return float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0",
                                 str(path)], check=True, capture_output=True, text=True).stdout.strip())


def sfx_peak(path):
    """Seconds from the start of a sound effect to its loudest moment (the hit), so `"hit": t` lands it on t."""
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(path), "-ac", "1", "-ar", "8000", "-f", "s16le", "-"],
                         check=True, capture_output=True).stdout
    n, win = len(raw) // 2, 80
    s = struct.unpack(f"<{n}h", raw[: n * 2])
    env = [max((abs(x) for x in s[i:i + win]), default=0) for i in range(0, n, win)]
    return (max(range(len(env)), key=env.__getitem__) * win / 8000) if env else 0.0


def cmd_vo(a):
    """Voiceover recorded apart from the picture. edl.json "vo": {"src": "raw/vo/x.m4a", "segments": [{"in", "out", "src"?}],
    "bed": 0.15, "gain": 1.0, "speed": 1.0}: the kept segments are joined (dead air removed) -> vo_cut.wav, then transcribed ->
    vo_words.json. In `cut`, the voiceover starts at the first segment marked "vo": true and plays over the
    following segments, whose own sound drops to "bed"."""
    wd = take_dir(a.take)
    vo = load(wd / "edl.json").get("vo")
    if not vo:
        sys.exit('edl.json has no "vo" block')
    src = ROOT / vo["src"]
    segs = vo.get("segments") or [{"in": 0, "out": probe_audio_len(src)}]
    # A segment's own "src" splices in a pickup line recorded separately (e.g. a re-read sentence).
    srcs = [vo["src"]] + sorted({s["src"] for s in segs if s.get("src") and s["src"] != vo["src"]})
    inputs = [x for p in srcs for x in ("-i", ROOT / p)]
    fc = []
    for i, s in enumerate(segs):
        d = s["out"] - s["in"]
        k = srcs.index(s.get("src", vo["src"]))
        # "speed" (e.g. 1.2) speeds the voice up without changing pitch; match it with the edl "speed" for the
        # picture. A segment's own "speed" overrides it (e.g. the hook line at 1x, the rest at 1.2x).
        ssp = float(s.get("speed", vo.get("speed", 1.0)))
        stempo = f",atempo={ssp}" if ssp != 1 else ""
        fc.append(f"[{k}:a]atrim=start={s['in']:.4f}:end={s['out']:.4f},asetpts=PTS-STARTPTS,"
                  f"aformat=sample_rates=48000:channel_layouts=stereo,"
                  f"afade=t=in:d=0.015,afade=t=out:st={max(0, d - 0.02):.4f}:d=0.02{stempo}[s{i}]")
    tempo = ""
    # "even": true evens out a memo whose level drifts (mic distance changes mid-read).
    if vo.get("even"):
        tempo += ",dynaudnorm=f=300:g=15:m=8"
    fc.append("".join(f"[s{i}]" for i in range(len(segs))) + f"concat=n={len(segs)}:v=0:a=1{tempo}[out]")
    out = wd / "vo_cut.wav"
    run(["ffmpeg", "-v", "error", "-y", *inputs, "-filter_complex", ";".join(fc), "-map", "[out]",
         "-c:a", "pcm_s16le", out])
    wav = wd / "vo_cut16.wav"
    run(["ffmpeg", "-v", "error", "-y", "-i", out, "-ac", "1", "-ar", "16000", "-c:a", "pcm_s16le", wav])
    base = wd / "vo_cut.whisper"
    run([WHISPER, "-m", MODEL, "-f", wav, "-l", "en", "-ojf", "-of", base, "-ml", "1", "-sow",
         "--dtw", "large.v3.turbo", "-np", "--prompt", vo.get("prompt", "Um, so, uh, I mean, like, you know, okay.")],
        stdout=subprocess.DEVNULL)
    words = []
    for seg in load(f"{base}.json")["transcription"]:
        text = seg["text"].strip()
        if text:
            words.append({"text": text, "start": seg["offsets"]["from"] / 1000, "end": seg["offsets"]["to"] / 1000})
    save(wd / "vo_words.json", words)
    print(f"{out.name} {probe_audio_len(out):.2f}s from {len(segs)} segment(s); {len(words)} words")
    for w in words:
        print(f"  {w['start']:6.2f}-{w['end']:6.2f}  {w['text']}")


def _band_db(path, t0, t1, hz=None):
    """20 ms RMS levels (dB) of path[t0:t1], optionally only the band above `hz` (where s/t/k/f/sh live)."""
    import array, math
    t0 = max(0.0, t0)
    af = (f"highpass=f={hz},highpass=f={hz}," if hz else "") + "aformat=channel_layouts=mono"
    raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{t0:.3f}", "-t", f"{max(0.02, t1 - t0):.3f}", "-i", str(path),
                          "-af", af, "-ar", "16000", "-f", "s16le", "-"], capture_output=True).stdout
    a = array.array("h")
    a.frombytes(raw[:len(raw) // 2 * 2])
    hop = 320
    return [20 * math.log10(max(math.sqrt(sum(x * x for x in a[i:i + hop]) / hop), 1) / 32768)
            for i in range(0, len(a) - hop + 1, hop)]


def soft_edges(path, t_in, t_out, lo_limit=0.0, hi_limit=None, tail_max=0.35, head_max=0.25):
    """Word edges the silence detector can't hear (a cut placed on the silence detector's edge turns "all it takes"
    into "all it take"). Unvoiced sounds (the s in "takes", t, k, f, sh) sit far below the speech threshold in the full band
    but stand clear above 3 kHz, so a cut placed at the end of the vowel chops them. Push `t_out` later (and
    `t_in` earlier) while the >3 kHz band stays above its noise floor, stopping at the next voiced speech and
    never past lo_limit / hi_limit (the neighbouring run or segment). Returns (t_in, t_out)."""
    def walk(t, step, maxx, limit):
        lo, hi = (t - 0.8, t + maxx) if step > 0 else (t - maxx, t + 0.8)
        hf, full = _band_db(path, lo, hi, 3000), _band_db(path, lo, hi)
        if len(hf) < 5:
            return t
        thr = sorted(hf)[len(hf) // 10] + 12      # 12 dB over the high-band floor
        i = int(round((t - max(0.0, lo)) / 0.02)) if step > 0 else int(round((t - max(0.0, lo)) / 0.02)) - 1
        edge, miss, k = t, 0, 0
        while 0 <= i < len(hf) and k < int(maxx / 0.02):
            if k > 1 and i < len(full) and full[i] > -30:  # new voiced speech: the tail is over
                break
            if hf[i] > thr:
                edge = max(0.0, lo) + (i + 1) * 0.02 if step > 0 else max(0.0, lo) + i * 0.02
                miss = 0
            else:
                miss += 1
                if miss > 1:                             # 40 ms back at the floor
                    break
            i += step
            k += 1
        if step > 0:
            edge = edge + 0.03 if edge > t else t
            return round(min(edge, limit - 0.02) if limit is not None else edge, 3)
        edge = edge - 0.03 if edge < t else t
        return round(max(edge, limit + 0.02), 3)
    return walk(t_in, -1, head_max, lo_limit), walk(t_out, 1, tail_max, hi_limit)


def speech_runs(path, a, b, db=-35, gap=0.2, pad=0.06):
    """Speech runs inside [a, b] of an audio file, found from the audio itself (silencedetect), not from whisper
    word ends (they run long over pauses). Every pause >= gap shrinks to a breath (2 * pad)."""
    err = subprocess.run(["ffmpeg", "-v", "info", "-i", str(path), "-af",
                          f"atrim=start={a:.4f}:end={b:.4f},asetpts=PTS-STARTPTS,silencedetect=n={db}dB:d={gap}",
                          "-f", "null", "-"], capture_output=True, text=True).stderr
    starts = [float(x) for x in re.findall(r"silence_start: (-?[\d.]+)", err)]
    ends = [float(x) for x in re.findall(r"silence_end: (-?[\d.]+)", err)]
    ends += [b - a] * (len(starts) - len(ends))  # silence running to the end
    runs, t = [], 0.0
    for s0, s1 in zip(starts, ends):
        if s0 > t:
            runs.append([t, s0])
        t = s1
    if t < b - a:
        runs.append([t, b - a])
    out = []
    for r0, r1 in runs:
        r0, r1 = max(0.0, r0 - pad), min(b - a, r1 + pad)
        if r1 - r0 >= 0.08:  # a click, not a word
            out.append([round(a + r0, 3), round(a + r1, 3)])
    # keep the soft starts and tails of words (s, t, k, f, sh); the last run may reach a little past b
    for k, r in enumerate(out):
        lo = out[k - 1][1] if k else max(0.0, a - 0.25)
        hi = out[k + 1][0] if k + 1 < len(out) else None
        r[0], r[1] = soft_edges(path, r[0], r[1], lo, hi)
    return out


def cmd_tighten(a):
    """Continuous speech, no dead space (short-form viewers swipe on a pause): split every kept spoken segment, and every VO segment,
    at its pauses, keeping a breath. Talking-head segments after the VO starts are picture under the VO and stay
    whole; so does any segment marked "tight": false (a deliberate beat). Re-run `vo`, `realign`, `cut`, `verify`."""
    wd = take_dir(a.take)
    edl = load(wd / "edl.json")
    shutil.copy2(wd / "edl.json", wd / "edl.before-tighten.json")
    opts = dict(db=a.db, gap=a.gap, pad=a.pad)
    before = after = 0.0
    if edl.get("vo"):
        vo = edl["vo"]
        segs = vo.get("segments") or [{"in": 0, "out": probe_audio_len(ROOT / vo["src"])}]
        new = []
        for s in segs:
            src = ROOT / s.get("src", vo["src"])
            before += s["out"] - s["in"]
            if s.get("tight") is False:
                new.append(s)
                continue
            new += [dict(s, **{"in": r0, "out": r1}) for r0, r1 in speech_runs(src, s["in"], s["out"], **opts)]
        after += sum(s["out"] - s["in"] for s in new)
        vo["segments"] = new
    scenes = {s["scene"]: s for s in load(wd / "scenes.json")}
    new, under_vo = [], False
    for s in edl["segments"]:
        under_vo = under_vo or bool(s.get("vo"))
        wav = wd / f"scene{s['scene']:02d}.wav"
        if (not s.get("keep", True) or under_vo or s.get("tight") is False or s.get("voice")
                or not scenes[s["scene"]]["has_audio"] or not wav.exists()):
            new.append(s)
            continue
        runs = speech_runs(wav, s["in"], s["out"], **opts)
        before += s["out"] - s["in"]
        after += sum(r1 - r0 for r0, r1 in runs)
        new += [dict(s, **{"in": r0, "out": r1}) for r0, r1 in runs] or [s]
    kept = [s for s in new if s.get("keep", True) and not s.get("vo")]
    for cur, nxt in zip(kept, kept[1:]):
        if cur["scene"] == nxt["scene"] and cur["in"] < nxt["in"] < cur["out"]:
            cur["out"] = nxt["in"]
    edl["segments"] = new
    save(wd / "edl.json", edl)
    print(f"tightened: {before:.2f}s of speech -> {after:.2f}s ({before - after:.2f}s of pauses cut); "
          f"backup in edl.before-tighten.json. Next: vo (if any), realign, cut, verify.")


def _slice_words(wav, a, b, scene):
    """Transcribe wav[a:b] on its own (no DTW) -> words on the source timeline. Short slices time far better
    than one long DTW pass, which runs early and squeezes words to zero length."""
    tmp = wav.with_name("_slice.wav")
    run(["ffmpeg", "-v", "error", "-y", "-ss", f"{a:.3f}", "-t", f"{b - a:.3f}", "-i", wav, tmp])
    base = wav.with_name("_slice")
    run([WHISPER, "-m", MODEL, "-f", tmp, "-l", "en", "-ojf", "-of", base, "-ml", "1", "-sow", "-np",
         "--prompt", "Um, so, uh, I mean, like, you know, okay."], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    out = []
    for seg in load(f"{base}.json")["transcription"]:
        for t in seg.get("tokens", []):
            tx = t["text"]
            if not tx.strip() or tx.startswith("[_"):
                continue
            st, en = a + t["offsets"]["from"] / 1000, a + t["offsets"]["to"] / 1000
            if out and not tx.startswith(" "):  # sub-word piece or punctuation: glue onto the word before
                out[-1]["text"] += tx
                out[-1]["end"] = max(out[-1]["end"], en)
                continue
            w = {"text": tx.strip(), "start": st, "end": en, "p": round(t.get("p", 0.9), 3)}
            if scene is not None:
                w["scene"] = scene
            out.append(w)
    tmp.unlink(missing_ok=True)
    Path(f"{base}.json").unlink(missing_ok=True)
    return out


def _snap_onsets(words, wav, t0=0.0):
    """Move each word's start to where the voice actually starts inside it (first 20ms frame well above the
    noise floor), so the caption highlight never lands before the word is said. Words stay in order."""
    import array, math, wave
    with wave.open(str(wav)) as w:
        sr = w.getframerate()
        a = array.array("h", w.readframes(w.getnframes()))
    hop = int(sr * 0.02)
    db = [20 * math.log10(max(math.sqrt(sum(x * x for x in a[i:i + hop]) / hop), 1) / 32768)
          for i in range(0, len(a) - hop, hop)]
    if not db:
        return words
    floor = sorted(db)[int(len(db) * 0.1)]
    for w in words:
        i0 = max(0, int((w["start"] - t0) / 0.02))
        i1 = min(len(db), int((min(w["end"], w["start"] + 0.5) - t0) / 0.02) + 1)
        for i in range(i0, i1):
            if db[i] > floor + 14:
                w["start"] = round(max(w["start"], t0 + i * 0.02), 3)
                break
        w["end"] = round(max(w["end"], w["start"] + 0.08), 3)
    for prev, w in zip(words, words[1:]):
        if w["start"] < prev["start"] + 0.06:  # two words snapped onto one onset: keep them apart
            w["start"] = round(prev["start"] + 0.06, 3)
            w["end"] = round(max(w["end"], w["start"] + 0.08), 3)
        if prev["end"] > w["start"]:
            prev["end"] = w["start"]
    return words


def cmd_realign(a):
    """Re-time captions: every kept segment with its own sound is re-transcribed as a short slice, then every
    word (and the voiceover's) is snapped to its voice onset. Run after edl.json is final, before `cut`."""
    wd = take_dir(a.take)
    edl = load(wd / "edl.json")
    words = load(wd / "words.json")
    for s in edl["segments"]:
        if not s.get("keep", True) or s.get("vo"):
            continue
        wav = wd / f"scene{s['scene']:02d}.wav"
        if not wav.exists():
            continue
        lo, hi = max(0.0, s["in"] - 0.1), s["out"] + 0.1
        new = [w for w in _slice_words(wav, lo, hi, s["scene"]) if w["end"] > s["in"] and w["start"] < s["out"]]
        for w in new:  # a word that starts just before the in-point still belongs to this segment
            w["start"] = max(w["start"], s["in"] + 0.01)
        # Whisper sometimes skips the very first word of a slice ("I", "My", "But"): keep the old timing for
        # any word the old transcript has before the slice's first word.
        first = new[0]["start"] if new else hi
        new = [dict(w) for w in words if w["scene"] == s["scene"] and s["in"] <= w["start"] < first - 0.05
               and w["end"] <= first + 0.15] + new
        _snap_onsets(new, wav)
        words = [w for w in words if not (w["scene"] == s["scene"] and lo <= w["start"] < hi)] + new
        print(f"scene {s['scene']} {s['in']:.2f}-{s['out']:.2f}: " + " ".join(w["text"] for w in new))
    words.sort(key=lambda w: (str(w["scene"]), w["start"]))
    save(wd / "words.json", words)
    vo16 = wd / "vo_cut16.wav"
    if edl.get("vo") and vo16.exists():
        vw = _snap_onsets(_slice_words(vo16, 0.0, probe_audio_len(vo16), None), vo16)
        save(wd / "vo_words.json", [{"text": w["text"], "start": w["start"], "end": w["end"]} for w in vw])
        print("voiceover: " + " ".join(w["text"] for w in vw))


def cmd_verify(a):
    """Re-transcribe the finished cut and diff it against the words it should contain (cut_words), so a word
    chopped at a join (usually the last word of a line) shows up before the storyboard, not after posting."""
    wd = take_dir(a.take)
    sfx = suffix(a.variant)
    cut = wd / f"cut{sfx}.mp4"
    if not cut.exists():
        sys.exit(f"no {cut.relative_to(ROOT)}: run `reel.py cut {a.take}` first")
    want = [w for w in load(wd / f"cut_words{sfx}.json") if norm(w["text"]) and norm(w["text"]) not in FILLERS]
    joins = [s["cut_at"] for s in load(wd / f"cut_map{sfx}.json")][1:]
    wav = wd / f"_verify{sfx}.wav"
    run(["ffmpeg", "-v", "error", "-y", "-i", cut, "-vn", "-ac", "1", "-ar", "16000", "-c:a", "pcm_s16le", wav])
    heard = [w for w in _slice_words(wav, 0.0, probe_audio_len(wav), None)
             if norm(w["text"]) and norm(w["text"]) not in FILLERS]
    # Dead air: any stretch inside the cut quieter than speech for longer than a breath, measured as 50ms RMS
    # (a silent look at the camera between lines). silencedetect's peak test misses room tone.
    import array, math, wave as _wave
    with _wave.open(str(wav)) as wf:
        sr = wf.getframerate()
        pcm = array.array("h", wf.readframes(wf.getnframes()))
    win = sr // 20
    quiet = [math.sqrt(sum(x * x for x in pcm[i:i + win]) / win) < 32768 * 10 ** (-38 / 20) for i in range(0, len(pcm) - win, win)]
    # ...but a word's soft tail (the s of "takes") is quiet in the full band and loud above 3 kHz: not dead air
    hf = _band_db(wav, 0.0, len(pcm) / sr, 3000)
    if hf:
        hthr = sorted(hf)[len(hf) // 10] + 12
        quiet = [q and not any(hf[j] > hthr for j in range(2 * k, min(len(hf), 2 * k + 2))) for k, q in enumerate(quiet)]
    total = len(quiet) * 0.05
    gaps, run0 = [], None
    for k, q in enumerate(quiet + [False]):
        if q and run0 is None:
            run0 = k
        elif not q and run0 is not None:
            if (k - run0) * 0.05 >= 0.45:
                gaps.append((run0 * 0.05, k * 0.05))
            run0 = None
    wav.unlink()
    warns = 0
    for st, en in gaps:
        if st > 0.3 and en < total - 0.3:
            warns += 1
            print(f"  {st:6.2f}s  dead air {en - st:.2f}s (silent look or a take's tail): trim it unless it's a deliberate beat")
    # Restarts: the same word said twice in a row ("my, and literally, my"), usually a flub kept across a join.
    hw = [norm(w["text"]) for w in heard]
    for k in range(len(heard) - 1):
        for d in (1,):  # "she, she"; wider gaps flag normal speech ("day one and day five")
            if k + d < len(heard) and hw[k] == hw[k + d] and len(hw[k]) > 1 and heard[k + d]["start"] - heard[k]["start"] < 1.5:
                warns += 1
                print(f"  {heard[k]['start']:6.2f}s  repeat  \"{' '.join(w['text'] for w in heard[k:k + d + 1])}\": a restart? keep one clean try")
                break
    # dropWords only fix captions: a dropped word that is still heard is a flub left in the audio.
    edl = load(wd / f"edl{sfx}.json") if (wd / f"edl{sfx}.json").exists() else {}
    for dw in edl.get("dropWords", []):
        if any(norm(aw["text"]) == norm(dw["text"]) and abs(aw["start"] - dw["near"]) < 0.4 for aw in edl.get("addWords", [])):
            continue  # a mishear swapped for the right spelling, not a flub
        if any(norm(w["text"]) == norm(dw["text"]) and abs(w["start"] - dw["near"]) < 0.4 for w in heard):
            warns += 1
            print(f"  {dw['near']:6.2f}s  hidden  \"{dw['text']}\" is dropped from captions but still spoken: cut it from the audio if it's a flub")
    # Clipped endings: the out point lands inside a soft tail (the s of "takes"), which the transcript can't catch
    # because whisper still "hears" the word. Measured on the source audio of each kept segment.
    cmap = load(wd / f"cut_map{sfx}.json")
    for k, seg in enumerate(cmap):
        src = wd / f"scene{seg.get('scene', 0):02d}.wav"
        if seg.get("vo") or seg.get("voice") or not src.exists():
            continue
        nxt = cmap[k + 1] if k + 1 < len(cmap) else None
        hi = nxt["in"] if nxt and nxt.get("scene") == seg.get("scene") and nxt["in"] > seg["in"] else None
        # clipped = the cut lands inside the tail: the high band is still up right after the out point
        # clipped = a clear unvoiced tail (16 dB over the high-band floor, not new speech) starts within 0.1 s
        # after the out point and lasts 60 ms+: the s of "takes" left on the floor
        o = seg["out"]
        if hi is not None and hi - o < 0.25:  # the next kept segment picks the sound straight back up
            continue
        hf, full = _band_db(src, o - 0.8, o + 0.2, 3000), _band_db(src, o - 0.8, o + 0.2)
        if len(hf) < 20:
            continue
        thr, i0 = sorted(hf)[len(hf) // 10] + 16, int(round((o - max(0.0, o - 0.8)) / 0.02))
        tail = [j for j in range(i0, len(hf)) if hf[j] > thr and (j >= len(full) or full[j] < -30)]
        if len(tail) < 3 or tail[0] - i0 > 5:
            continue
        _, ext = soft_edges(src, seg["in"], seg["out"], 0.0, hi)
        last = [w["text"] for w in want if w["start"] < seg["cut_at"] + seg["out"] - seg["in"]]
        warns += 1
        print(f"  {seg['cut_at'] + seg['out'] - seg['in']:6.2f}s  clipped \"{last[-1] if last else '?'}\": the cut lands inside its tail: "
              f"set that segment's out to {ext:.2f} (or re-run tighten)")
    import difflib
    sm = difflib.SequenceMatcher(None, [norm(w["text"]) for w in want], [norm(w["text"]) for w in heard], autojunk=False)
    spoken = {"gonna": "goingto", "wanna": "wantto", "gotta": "gotto", "kinda": "kindof", "'s": "is", "'re": "are",
              "'ll": "will", "'ve": "have", "'d": "would", "'m": "am"}

    def flat(ws):  # "gonna" and "going to" are the same words said; so are "season's" and "season is"
        out = "".join(norm(w["text"]) for w in ws)
        for k, v in spoken.items():
            out = out.replace(k, v)
        return out.replace("'", "")
    missing = 0
    for op, i1, i2, j1, j2 in sm.get_opcodes():
        if op == "equal" or (op == "replace" and flat(want[i1:i2]) == flat(heard[j1:j2])):
            continue
        lost = " ".join(w["text"] for w in want[i1:i2])
        got = " ".join(w["text"] for w in heard[j1:j2])
        t = want[i1]["start"] if i1 < len(want) else heard[j1]["start"]
        end = want[i2 - 1]["end"] if i2 > i1 else t
        at_join = any(t - 0.05 <= j <= end + 0.25 for j in joins)  # the word ends right where a join starts
        if op == "insert":
            print(f"  {t:6.2f}s  extra   heard \"{got}\" (not in cut_words: a kept flub or restart? listen, and cut it from the audio)")
            continue
        missing += 1
        flag = "  <- at a join: check the pad" if at_join else ""
        heard_as = f" (heard \"{got}\")" if got else ""
        print(f"  {t:6.2f}s  missing \"{lost}\"{heard_as}{flag}")
    print(f"{'OK' if not missing else str(missing) + ' gap(s)'}: {len(want)} words expected, {len(heard)} heard "
          f"in {cut.name}. Listen to each flagged spot; a mishear is fine, a clipped word needs a bigger pad in edl.json."
          + (f" {warns} dead-air/restart warning(s): fix before review." if warns else ""))
    sys.exit(1 if missing else 0)


def cmd_words(a):
    wd = take_dir(a.take)
    for w in load(wd / f"cut_words{suffix(a.variant)}.json"):
        print(f"[{w['i']:>3}] {w['start']:6.2f}-{w['end']:6.2f}  {w['text']}")


# ---------------------------------------------------------------- build
ASPECTS = {"9:16": (1080, 1920), "4:5": (1080, 1350), "1:1": (1080, 1080), "16:9": (1920, 1080)}
# Text-safe insets (top, right, bottom, left) in px. 9:16 clears the TikTok and Reels UI (top bar,
# right action rail, bottom caption/CTA band); the feed ratios only need a margin.
# 9:16 matches the Instagram Edits safe-area overlay (top ~17%, ~16% each side) plus the IG caption band at the bottom.
SAFE = {"9:16": (330, 175, 500, 175), "4:5": (70, 70, 90, 70), "1:1": (70, 70, 90, 70), "16:9": (70, 120, 90, 120)}
UGC_FX = {"punch", "ugc-acronym", "ugc-list", "ugc-hook", "ugc-pop", "ugc-cta", "ugc-offer", "ugc-text", "ugc-check", "ugc-image", "ugc-tag", "ugc-timer", "ugc-reply", "ugc-review", "ugc-streak", "ugc-meter", "tier-board", "ugc-sticker", "shake", "ugc-frost", "ugc-tile", "ugc-count", "ugc-rain", "ugc-censor", "ugc-title", "ugc-burst", "ugc-lens", "ugc-circle", "ugc-flakes", "ugc-pore", "ugc-toon", "card-pop", "ugc-levels", "ugc-battery", "ugc-absorb", "ugc-body-absorb", "ugc-pill", "ugc-doodle"}
# Native TikTok text a brand-mode reel may mix in (e.g. a brand-look opener with TikTok-style text mid-video).
NATIVE_TEXT_FX = {"ugc-pop", "ugc-text", "ugc-hook"}
CAMERA_FX = {"punch", "ugc-censor", "ugc-toon", "ugc-burst", "ugc-sticker", "card-pop", "shake", "ugc-lens", "ugc-circle", "ugc-flakes", "ugc-pore", "ugc-frost", "ugc-rain"}  # effects that are not text; kept in the no-text version
TEXT_KEYS = ("text", "label", "script", "keyword", "kicker", "price", "was", "sub", "setup", "payoff", "aside", "caption")


def native_text_css():
    """The TikTok-text part of ugc.css (font, --ugc-* tokens, .ugc-* rules), safe to add on top of effects.css."""
    out = []
    for block in re.findall(r"[^{}]+\{[^{}]*\}", (FX / "ugc/ugc.css").read_text()):
        sel = block.split("{", 1)[0].strip()
        sel = re.sub(r"/\*.*?\*/", "", sel, flags=re.S).strip()
        if sel.startswith("@font-face") or (".ugc-" in sel and ".wm-" not in sel and "#" not in sel):
            out.append(block.strip())
        elif sel == ":root":
            vars_ = re.findall(r"--ugc-[\w-]+:[^;]+;", block)
            if vars_:
                out.append(":root { " + " ".join(vars_) + " }")
    return "\n".join(out)


def sleek_caption_css():
    """The sleek caption rules from ugc.css (TikTok Sans), for brand-mode reels whose captions use "sleek"/"sleek-word"."""
    out = [b.strip() for b in re.findall(r"[^{}]+\{[^{}]*\}", (FX / "ugc/ugc.css").read_text())
           if re.sub(r"/\*.*?\*/", "", b.split("{", 1)[0], flags=re.S).strip() in (
               "@font-face", ".ugc-cap-sleek .wm-cap-box", ".ugc-cap-sleek .wm-cap-word", ".ugc-cap-one .wm-cap-word")]
    out.append('.ugc-cap-sleek .wm-cap-box { font-family: "TikTok Sans", sans-serif; }')
    return "\n".join(out)


def link(src, dst):
    dst.parent.mkdir(parents=True, exist_ok=True)
    if dst.exists() or dst.is_symlink():
        dst.unlink()
    try:
        os.link(src, dst)
    except OSError:
        shutil.copy2(src, dst)


def attr(d):
    return " ".join(f"{k}='{v}'" if isinstance(v, str) and '"' in v else f'{k}="{v}"' for k, v in d.items())


def hook_len(wd, variant):
    p = wd / f"cut_map{suffix(variant)}.json"
    if not p.exists():
        p = wd / "cut_map.json"
    if not p.exists():  # a bare cut.mp4 dropped in by hand (no `reel.py cut`): no hook segments
        return 0.0
    segs = load(p)
    # Where the body starts on the cut timeline (counts any playback speed on the hook).
    body = next((s for s in segs if not s.get("hook")), None)
    if body is not None and "cut_at" in body:
        return body["cut_at"]
    return sum((round(s["out"] * FPS) - round(s["in"] * FPS)) / FPS for s in segs if s.get("hook"))


def comp_name(variant="main", aspect="9:16", captions=True, text=True):
    if variant == "main" and aspect == "9:16" and captions and text:
        return "comp"
    parts = [variant, aspect.replace(":", "x")]
    if not text:
        parts.append("notext")
    elif not captions:
        parts.append("nocaptions")
    return "comp-" + "-".join(parts)


def plan_reel(wd, reel, variant, captions, text, aspect="9:16"):
    """Resolve hooks, time shifts and text toggles into the reel the composition plays."""
    style = style_of(reel)
    own_cut = (wd / f"cut{suffix(variant)}.mp4").exists()
    delta = hook_len(wd, variant) - hook_len(wd, "main") if own_cut else 0.0
    main_hook = hook_len(wd, "main")
    shift = lambda t: t + delta if t >= main_hook - 0.01 else t

    hooks = reel.get("hook", {})
    if variant != "main" and variant not in hooks and not own_cut:
        sys.exit(f"unknown variant '{variant}': add it to reel.json \"hook\" or edl.json \"hooks\"")
    effects = [dict(e) for e in hooks.get(variant, hooks.get("main", []))]
    for e in reel.get("effects", []):
        e = dict(e)
        e["at"] = shift(e["at"])
        if e.get("until") is not None:
            e["until"] = shift(e["until"])
        # Inner cue times ("plugAt", "crackAt", "strikeAt"…) and nested cues (labels/circles/items "at") move too.
        for k, v in list(e.items()):
            if k.endswith("At") and isinstance(v, (int, float)):
                e[k] = shift(v)
            elif isinstance(v, list) and v and all(isinstance(x, dict) for x in v):
                e[k] = [dict(x, **{f: shift(x[f]) for f in ("at", "until") if isinstance(x.get(f), (int, float))}) for x in v]
        effects.append(e)
    if style == "ugc":
        bad = [e["type"] for e in effects if e["type"] not in UGC_FX]
        if bad:
            sys.exit(f"UGC mode can't use brand-mode effects: {sorted(set(bad))}. Allowed: {sorted(UGC_FX)}")
    elif any(e["type"].startswith("ugc-") and e["type"] not in NATIVE_TEXT_FX for e in effects):
        sys.exit("ugc-* effects belong to UGC mode (set \"style\": \"ugc\" in reel.json); a brand-mode reel may only "
                 f"mix in native TikTok text: {sorted(NATIVE_TEXT_FX)}")
    if not text:
        effects = [e for e in effects if e["type"] in CAMERA_FX]

    out = dict(reel, effects=effects)
    out.pop("hook", None)
    cap = reel.get("captions", {})
    if not (captions and text) or cap is False:
        out["captions"] = False
    else:
        cap = dict(cap)
        # Captions default to config "default_caption_style" ("sleek-word": one word at a time, TikTok Sans Bold,
        # white, no outline, soft shadow). A reel that names a style keeps it.
        cap.setdefault("style", CFG["default_caption_style"])
        if CFG["lowercase_first_letter"]:
            cap.setdefault("lowerFirst", True)
            cap.setdefault("keepCase", list(CFG["keep_case"]))
        if style == "ugc":
            # Feed crops (4:5, 1:1) push the subject down, so captions sit lower there.
            cap.setdefault("y", {"9:16": "72%", "4:5": "80%", "1:1": "80%", "16:9": "82%"})
        if isinstance(cap.get("y"), dict):  # per-aspect caption height: {"9:16": "62%", "4:5": "76%"}
            cap["y"] = cap["y"].get(aspect, next(iter(cap["y"].values())))
        cap["hide"] = [[shift(a), shift(b)] for a, b in cap.get("hide", [])]
        cap["yAt"] = [[shift(a), shift(b), y] for a, b, y in cap.get("yAt", [])]  # per-range caption height
        # Per-hook hides, timed from the variant's start (e.g. camera chatter over an alt cold open).
        cap["hide"] += [list(r) for r in cap.pop("hookHide", {}).get(variant, [])]
        out["captions"] = cap
    # On an alt hook with its own footage, main B-roll before the main hook ends belongs to the main hook: drop it,
    # and trim anything that runs across the hook's end so its footage ("from") still lines up with the body.
    # Without this, a cutout of the speaker spanning the hook plays from 0 under a longer hook and the lips run late.
    broll = []
    for b in reel.get("broll", []):
        b = dict(b)
        if own_cut and variant != "main" and b["at"] < main_hook - 0.01:
            if b["until"] <= main_hook + 0.01:
                continue
            b["from"] = b.get("from", 0) + (main_hook - b["at"])
            b["at"] = main_hook
        broll.append(dict(b, at=shift(b["at"]), until=shift(b["until"])))
    out["broll"] = broll
    # Per-hook B-roll, timed from the variant's start: "hookBroll": {"main": [...], "B": [...]} (hooks on different footage).
    out["broll"] += [dict(b) for b in reel.get("hookBroll", {}).get(variant, [])]
    out.pop("hookBroll", None)
    out["sfx"] = [dict(x, **{k: shift(x[k]) for k in ("at", "hit") if x.get(k) is not None}) for x in reel.get("sfx", [])]
    # Per-hook sounds, timed from the variant's start (e.g. the tube pop on an alt cold open's own footage).
    out["sfx"] += [dict(x) for x in reel.get("hookSfx", {}).get(variant, [])]
    out.pop("hookSfx", None)
    if reel.get("music"):
        m = dict(reel["music"])
        m["dropAt"] = shift(m.get("dropAt", 0))
        out["music"] = m
    return out, own_cut


def build_html(take, reel, words, duration, comp, aspect, cut_name):
    style = style_of(reel)
    cw, ch = ASPECTS[aspect]
    media = comp / "media"
    fit = cw / ch > 1.0  # landscape from vertical footage: fit it over a blurred fill
    timing = {"data-start": 0, "data-duration": f"{duration:.3f}", "data-media-start": 0, "data-track-index": 0}
    fill = ""
    if fit:
        fill = f'<video id="talk-fill" class="ugc-fill" src="media/{cut_name}" {attr(dict(timing, **{"data-track-index": 99}))} muted playsinline></video>'
    if reel.get("cameraVolume") is not None:  # e.g. 0.3: handling sounds under a trending sound
        timing["data-volume"] = reel["cameraVolume"]
    body = [f'<div id="cam"{" class=\"fit\"" if fit else ""}>{fill}<video id="talk" src="media/{cut_name}" {attr(timing)} playsinline data-has-audio="true"></video></div>']
    for i, b in enumerate(reel.get("broll", [])):
        src = ROOT / b["src"]
        name = f"broll{i}{src.suffix.lower()}"
        link(src, media / name)
        t = {"data-start": round(b["at"], 3), "data-duration": round(b["until"] - b["at"], 3), "data-track-index": 1 + i}
        if src.suffix.lower() in VIDEO_EXT:
            t["data-media-start"] = b.get("from", 0)
            el = f'<video id="broll-{i}" src="media/{name}" {attr(t)} muted playsinline></video>'
        else:
            el = f'<img id="broll-{i}" class="clip" src="media/{name}" {attr(t)} alt="" />'
        css = f"object-position:{b['position']};" if b.get("position") else ""
        if b.get("zoom"):  # crop in on the clip, e.g. {"zoom": 1.35, "origin": "50% 20%"} to keep the lower frame out
            el = el.replace(" muted", f' style="transform:scale({b["zoom"]});transform-origin:{b.get("origin", "50% 50%")}" muted', 1) if src.suffix.lower() in VIDEO_EXT \
                else el.replace(" alt=", f' style="transform:scale({b["zoom"]});transform-origin:{b.get("origin", "50% 50%")}" alt=', 1)
        cls = "wm-broll"
        if b.get("cutout"):  # transparent (background-removed) clip in a corner: {"cutout": true, "x": 40, "bottom": 0, "width": 520}
            cls += " ugc-cutout"
            css += f"left:{b.get('x', 0)}px;bottom:{b.get('bottom', 0)}px;--cut-w:{b.get('width', 520)}px;"
        if b.get("bubble"):  # round face-cam bubble of real footage (no matting): {"bubble": true, "x": 40, "y": 1100, "size": 320, "zoom": 1.7, "origin": "50% 32%"}
            cls += " ugc-bubble"
            css += f"left:{b.get('x', 40)}px;top:{b.get('y', 1100)}px;--bub:{b.get('size', 320)}px;"
        if b.get("card"):  # floats over the camera: {"card": true, "y": "11%", "width": 560}
            cls += " ugc-broll-card"
            css += f"top:{b.get('y', '11%')};--card-w:{b.get('width', 560)}px;"
            if b.get("side") in ("left", "right"):  # corner card: {"card": true, "side": "left", "x": 30}
                css += f"justify-content:flex-{'start' if b['side'] == 'left' else 'end'};padding:0 {b.get('x', 30)}px;"
        style_attr = f' style="{css}"' if css else ""
        body.append(f'<div class="{cls}" id="broll-{i}-wrap"{style_attr}>{el}</div>')
    m = reel.get("music")
    if m:
        src = ROOT / m["src"]
        link(src, media / ("music" + src.suffix.lower()))
        offset = m.get("drop", 0) - m.get("dropAt", 0)  # track time that plays at cut time 0
        start = max(0.0, -offset)
        mstart = max(0.0, offset)
        dur = duration - start
        vol = m.get("volume", 0.14)
        fade = min(1.2, dur / 3)
        lanes = {"version": 1, "lanes": [{"target": "volume", "points": [
            {"t": 0, "v": 0}, {"t": 0.4, "v": vol}, {"t": round(dur - fade, 3), "v": vol}, {"t": round(dur, 3), "v": 0}]}]}
        body.append(f'<audio id="music" src="media/music{src.suffix.lower()}" '
                    f'{attr({"data-start": round(start, 3), "data-duration": round(dur, 3), "data-media-start": round(mstart, 3), "data-track-index": 10})} '
                    f"data-automation='{json.dumps(lanes)}'></audio>")
    # Sound effects: short one-shots from the bundled library (or any file), under the voice.
    # reel.json "sfx": [{"name": "pop", "at": 23.0, "volume": 0.3}] or {"src": "path/to/file.mp3", ...}
    # "hit": t instead of "at" starts the sound early so its loudest moment lands on t (risers, impacts, reverse crash).
    for i, x in enumerate(reel.get("sfx", [])):
        src = ROOT / x["src"] if x.get("src") else next(
            (d / f"{x['name']}{ext}" for d in SFX_DIRS for ext in (".mp3", ".wav", ".m4a")
             if (d / f"{x['name']}{ext}").exists()), SFX_DIRS[0] / f"{x['name']}.mp3")
        if not src.exists():
            print(f"warning: sfx '{x.get('name') or x.get('src')}' not found, skipped", file=sys.stderr)
            continue
        if x.get("hit") is not None:
            x = dict(x, at=max(0.0, x["hit"] - sfx_peak(src)))
        name = f"sfx{i}{src.suffix.lower()}"
        link(src, media / name)
        dur = min(probe_audio_len(src), max(0.05, duration - x["at"]))
        body.append(f'<audio id="sfx-{i}" src="media/{name}" '
                    f'{attr({"data-start": round(x["at"], 3), "data-duration": round(dur, 3), "data-media-start": 0, "data-track-index": 20 + i, "data-volume": x.get("volume", 0.3)})}></audio>')
    body.append('<div id="fx"></div>')

    # reel "textFont": "clean" swaps the UGC text (hook, pops, CTA, captions) to the clean Inter look (ugc.css).
    body_cls = f' class="ugc-{reel["textFont"]}"' if reel.get("textFont") else ""
    if style == "ugc":
        css = (FX / "ugc/ugc.css").read_text()
        js = (FX / "effects.js").read_text() + "\n" + (FX / "ugc/ugc.js").read_text()
    else:
        css = (FX / "effects.css").read_text()
        js = (FX / "effects.js").read_text()
        if any(e["type"] in NATIVE_TEXT_FX for e in reel.get("effects", [])):
            css += "\n" + native_text_css()
            js += "\n" + (FX / "ugc/ugc.js").read_text()
        cap = reel.get("captions")
        if isinstance(cap, dict) and str(cap.get("style", "sleek-word")).startswith("sleek"):
            css += "\n" + sleek_caption_css()  # sleek captions use TikTok Sans from ugc.css
    if any(e["type"].startswith("board-") for e in reel.get("effects", [])):  # experimental boards pack (effects/boards/)
        css += "\n" + (FX / "boards/boards.css").read_text()
        js += "\n" + (FX / "boards/boards.js").read_text()
    # captions "stroke": px gives sleek captions a thin dark outline, for white backgrounds (site screens) where the
    # soft shadow alone washes out.
    if isinstance(reel.get("captions"), dict) and reel["captions"].get("stroke"):
        sw = float(reel["captions"]["stroke"])
        css += (f"\n.ugc-cap-sleek .wm-cap-box, .ugc-cap-sleek .wm-cap-word {{ -webkit-text-stroke: {sw}px #111 !important;"
                " paint-order: stroke fill !important; }")
    # captions "x": px where captions center (default the middle), "xw" the column width (default 520): keeps them on
    # the free side of a green-screen layout, clear of the speaker's cutout.
    if isinstance(reel.get("captions"), dict) and reel["captions"].get("x") is not None:
        cx, hw = float(reel["captions"]["x"]), float(reel["captions"].get("xw", 520)) / 2
        css += f"\n.wm-cap {{ left: {cx - hw}px !important; right: calc(100% - {cx + hw}px) !important; }}"
    st, sr, sb, sl = SAFE[aspect]
    root_style =f"--safe-top:{st}px;--safe-right:{sr}px;--safe-bottom:{sb}px;--safe-left:{sl}px;"
    if reel.get("accent"):
        root_style += f"--ugc-accent:{reel['accent']};"
    # Image overlays (ugc-image, image-card): link each still into media/ and point the effect at it.
    for i, e in enumerate(reel.get("effects", [])):
        if e["type"] in ("ugc-image", "image-card", "money-rain", "ugc-pill", "flag-pop") and e.get("src"):
            src = ROOT / e["src"]
            name = f"img{i}{src.suffix.lower()}"
            link(src, media / name)
            e["src"] = f"media/{name}"
            body.append(f'<img class="ugc-preload" src="media/{name}" alt="" />')
        # Boards pack: photos inside compare cards and the bubble centre; ugc-burst: its cutout items.
        for j, holder in enumerate((e.get("cards") or []) + ([e["center"]] if isinstance(e.get("center"), dict) else [])
                                   + (e.get("items") or [] if e["type"] == "ugc-burst" else [])):
            if holder.get("src") and not holder["src"].startswith("media/"):
                src = ROOT / holder["src"]
                name = f"img{i}-{j}{src.suffix.lower()}"
                link(src, media / name)
                holder["src"] = f"media/{name}"
                body.append(f'<img class="ugc-preload" src="media/{name}" alt="" />')
    data = json.dumps({k: v for k, v in reel.items() if k not in ("broll", "music", "sfx")}, ensure_ascii=False)
    wdata = json.dumps(words, ensure_ascii=False)
    title = "UGC reel" if style == "ugc" else "Brand reel"
    # Brand tokens go first so effects.css (and the UGC/boards packs) can read them; edit brand-kit/tokens.css to
    # change the look of every reel.
    if TOKENS.exists():
        css = TOKENS.read_text() + "\n" + css
    else:
        print("note: brand-kit/tokens.css not found; effects.css falls back to its built-in placeholder colours", file=sys.stderr)
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="UTF-8" />
<meta name="viewport" content="width={cw}, height={ch}" />
<title>{title} {take}</title>
<script src="vendor/gsap.min.js"></script>
<style>
{css}
</style>
</head>
<body{body_cls}>
<div id="root" style="{root_style}" data-composition-id="main" data-start="0" data-width="{cw}" data-height="{ch}" data-duration="{duration:.3f}">
{chr(10).join(body)}
</div>
<script>
{js}
const REEL = {data};
const WORDS = {wdata};
document.fonts.ready.then(() => {{
  const tl = gsap.timeline({{ paused: true }});
  WM.build(tl, REEL, WORDS);
  window.__timelines["main"] = tl;
}});
</script>
</body>
</html>
"""


def algospeak_map(reel):
    """'## Algospeak' in the reel's brief: lines like 'kill -> k1ll'. Applied to captions and on-screen text."""
    brief = reel.get("brief")
    if not brief:
        return {}
    pairs = {}
    for line in brief_sections(ROOT / brief).get("algospeak", []):
        if "`" in line:  # explanatory text (the template's example line), not a swap
            continue
        m = re.match(r"^(.+?)\s*(?:->|→)\s*(.+)$", line)
        if m:
            pairs[m.group(1).strip().lower()] = m.group(2).strip()
    return pairs


def apply_algospeak(text, pairs):
    def swap(m):
        word, new = m.group(0), pairs[m.group(0).lower()]
        if word.isupper() and len(word) > 1:
            return new.upper()
        return new[:1].upper() + new[1:] if word[:1].isupper() else new
    if not pairs:
        return text
    pattern = r"\b(" + "|".join(re.escape(k) for k in sorted(pairs, key=len, reverse=True)) + r")\b"
    return re.sub(pattern, swap, text, flags=re.I)


def build(take, variant="main", aspect="9:16", captions=True, text=True):
    wd = take_dir(take)
    reel = load(wd / "reel.json")
    style = style_of(reel)
    if style != "ugc" and aspect != "9:16":
        sys.exit("brand-mode reels are 9:16 only (UGC mode adds 4:5, 1:1, 16:9)")
    plan, own_cut = plan_reel(wd, reel, variant, captions, text, aspect)
    sfx = suffix(variant) if own_cut else ""
    wpath = wd / f"cut_words{sfx}.json"
    words = load(wpath) if wpath.exists() else []  # no transcript yet (e.g. a test clip): build without captions words
    pairs = algospeak_map(reel)
    if pairs:  # e.g. a brief that asks for a word to be spelled around platform filters on screen
        words = [dict(w, text=apply_algospeak(w["text"], pairs)) for w in words]
        for e in plan["effects"]:
            for k in TEXT_KEYS:
                if isinstance(e.get(k), str):
                    e[k] = apply_algospeak(e[k], pairs)
    # config "strip_trailing_periods": on-screen text reads like a sticker or a headline, not a sentence, and text
    # pasted from a script or dictation picks up a period on every line. Drop a period at the end of each line
    # (an ellipsis is kept).
    if CFG["strip_trailing_periods"]:
        for e in plan["effects"]:
            for k in TEXT_KEYS:
                if isinstance(e.get(k), str):
                    e[k] = re.sub(r"(?<!\.)\.(?=\n|$)", "", e[k])
    # config "lowercase_first_letter": titles and other on-screen text start lowercase too (captions get it in
    # effects.js). An all-caps first word (POV) or a name in "keep_case" keeps its capitals.
    if CFG["lowercase_first_letter"]:
        keep = {k.lower() for k in CFG["keep_case"]}
        def lower_first(t):
            m = re.match(r"^([*_#\s]*)(\S+)", t)
            if not m:
                return t
            w = m.group(2)
            if w.isupper() or re.match(r"^I(['’]|$)", w) or w.strip("*_#.,!?").lower() in keep or re.search(r".[A-Z]", w):
                return t
            return t[:m.start(2)] + w[0].lower() + t[m.start(2) + 1:]
        for e in plan["effects"]:
            for k in TEXT_KEYS:
                if isinstance(e.get(k), str):
                    e[k] = lower_first(e[k])
    cut = wd / f"cut{sfx}.mp4"
    if not cut.exists():
        sys.exit(f"no {cut.relative_to(ROOT)}: run `reel.py cut {take}` first (or drop a 9:16 clip there as cut.mp4 for a quick look test)")
    duration = float(probe(cut)["duration"])
    comp = wd / comp_name(variant, aspect, captions, text)
    if comp.exists():
        shutil.rmtree(comp)
    (comp / "vendor").mkdir(parents=True)
    font_dirs = [FX / "ugc/fonts"] if style == "ugc" else [FX / "fonts"]
    if style != "ugc" and any(e["type"] in NATIVE_TEXT_FX for e in plan.get("effects", [])):
        font_dirs.append(FX / "ugc/fonts")
    elif style != "ugc" and isinstance(plan.get("captions"), dict) and str(plan["captions"].get("style", "")).startswith("sleek"):
        font_dirs.append(FX / "ugc/fonts")  # sleek captions use TikTok Sans
    for fonts in font_dirs:
        for f in fonts.iterdir():
            link(f, comp / "fonts" / f.name)
    if BRAND_FONTS.is_dir():  # your own fonts, declared with @font-face in brand-kit/tokens.css
        for f in BRAND_FONTS.iterdir():
            if f.is_file() and not f.name.startswith("."):
                link(f, comp / "fonts" / f.name)
    if style == "ugc" and plan.get("textFont"):  # the clean text look uses Inter from effects/fonts
        link(FX / "fonts/Inter-Variable.ttf", comp / "fonts/Inter-Variable.ttf")
    link(FX / "vendor/gsap.min.js", comp / "vendor/gsap.min.js")
    link(cut, comp / "media" / cut.name)
    for e in plan.get("effects", []):
        for ic in e.get("icons", []):
            if ic.get("src") and not ic["src"].startswith(("media/", "http")):
                p = ROOT / ic["src"]
                link(p, comp / "media" / p.name)
                ic["src"] = "media/" + p.name
        if e.get("avatar") and not e["avatar"].startswith("media/"):
            p = ROOT / e["avatar"]
            link(p, comp / "media" / p.name)
            e["avatar"] = "media/" + p.name
    (comp / "index.html").write_text(build_html(take, plan, words, duration, comp, aspect, cut.name))
    print(f"built {comp.relative_to(ROOT)}/index.html  ({style}, {variant}, {aspect}, {duration:.2f}s, "
          f"{len(plan['effects'])} effects, captions {'on' if plan['captions'] is not False else 'off'})")
    return comp


def cmd_build(a):
    build(a.take, a.variant, a.aspect, not a.no_captions, not a.no_text)


def res_args(comp, aspect):
    """A 4K cut (edl "res": "4k") renders at 2160x3840: same layout, graphics drawn at 2x, footage at native 4K."""
    cut = next((comp / "media").glob("cut*.mp4"))
    return ["--resolution", "portrait-4k"] if aspect == "9:16" and probe(cut)["height"] >= 2 * H else []


def npx_hf(*args):
    env = dict(os.environ, PRODUCER_BROWSER_GPU_MODE="hardware")
    run(["npx", "hyperframes", *args], cwd=ROOT, env=env)


def cmd_snap(a):
    comp = build(a.take, a.variant, a.aspect, not a.no_captions, not a.no_text)  # always fresh: reel.json may have changed
    out = WORK / a.take / ("snaps" if comp.name == "comp" else "snaps-" + comp.name[5:])
    npx_hf("snapshot", comp, "--at", a.at, "-o", out, "--no-end")
    print(f"stills in {out.relative_to(ROOT)}")


def deliverables(take, reel):
    """Every file a final render produces: [(variant, aspect, captions, text, filename)]."""
    if style_of(reel) != "ugc":
        return [("main", "9:16", True, True, f"{take}.mp4")]
    d = reel.get("deliver", {})
    aspects = d.get("aspects", ["9:16"])
    primary = aspects[0]
    tag = lambda a: a.replace(":", "x")
    out = [("main", a, True, True, f"{take}/{take}_main_{tag(a)}.mp4") for a in aspects]
    if d.get("hooks", True):
        names = set(reel.get("hook", {})) | set(load(WORK / take / "edl.json").get("hooks") or {})
        out += [(h, primary, True, True, f"{take}/{take}_hook-{h}_{tag(primary)}.mp4") for h in sorted(names - {"main"})]
    if d.get("noCaptions", False):
        out.append(("main", primary, False, True, f"{take}/{take}_no-captions_{tag(primary)}.mp4"))
    if d.get("noText", False):
        out.append(("main", primary, False, False, f"{take}/{take}_no-text_{tag(primary)}.mp4"))
    return out


def cmd_render(a):
    OUT.mkdir(exist_ok=True)
    if a.preview:
        comp = build(a.take, a.variant, a.aspect, not a.no_captions, not a.no_text)
        name = comp.name.replace("comp", f"{a.take}-preview", 1)
        dst = OUT / f"{name}.mp4"
        npx_hf("render", comp, "-o", dst, "-q", "draft", "--fps", FPS)
        print(f"rendered {dst.relative_to(ROOT)}")
        return
    reel = load(WORK / a.take / "reel.json")
    jobs = deliverables(a.take, reel)
    if a.only:
        jobs = [j for j in jobs if a.only in j[4]]
    for variant, aspect, captions, text, fname in jobs:
        comp = build(a.take, variant, aspect, captions, text)
        dst = OUT / fname
        dst.parent.mkdir(parents=True, exist_ok=True)
        npx_hf("render", comp, "-o", dst, "-q", "delivery", "--fps", FPS, *res_args(comp, aspect))
        print(f"rendered {dst.relative_to(ROOT)}")


# ---------------------------------------------------------------- brief compliance
def brief_sections(path):
    """'## Heading' -> list of '- item' lines (or the paragraph text when there are no bullets)."""
    secs, cur = {}, None
    for line in Path(path).read_text().splitlines():
        m = re.match(r"^##\s+(.+?)\s*$", line)
        if m:
            cur = re.sub(r"\s*\(.*?\)\s*$", "", m.group(1)).strip().lower()  # "Banned words (checked)" -> "banned words"
            secs[cur] = []
        elif cur is not None and line.strip():
            secs[cur].append(re.sub(r"^\s*[-*]\s+", "", line).strip())
    return secs


def cmd_check(a):
    """Banned words (the brief's plus config "always_banned"), required claims, and length against the brief."""
    wd = WORK / a.take
    reel = load(wd / "reel.json")
    brief = a.brief or reel.get("brief")
    secs = brief_sections(ROOT / brief) if brief else {}
    banned = list(CFG["always_banned"]) + [b.strip('"“”') for b in secs.get("banned words", []) if not b.lower().startswith("none")]
    required = [r.strip('"“”') for r in secs.get("required claims", []) if not r.lower().startswith("none")]

    sources = {}
    for p in sorted(wd.glob("cut_words*.json")):
        sources[p.stem.replace("cut_words", "spoken") or "spoken"] = " ".join(w["text"] for w in load(p))
    on_screen = []
    for e in list(reel.get("effects", [])) + [e for v in reel.get("hook", {}).values() for e in v]:
        on_screen += [str(e[k]) for k in TEXT_KEYS if e.get(k)]
    sources["on-screen"] = " ".join(on_screen)

    problems = 0
    for word in banned:
        for src, text in sources.items():
            if re.search(r"\b" + re.escape(word) + r"\b", text, re.I):
                print(f"BANNED  '{word}' appears in {src}")
                problems += 1
    everything = " ".join(sources.values()).lower()
    for claim in required:
        if claim.lower() not in everything:
            print(f"MISSING required claim: '{claim}' (not said or shown word-for-word; check it's covered)")
            problems += 1
    for line in secs.get("length", []):
        nums = [float(n) for n in re.findall(r"(\d+(?:\.\d+)?)\s*s", line)]
        if nums:
            dur = float(probe(wd / "cut.mp4")["duration"])
            lo, hi = (min(nums), max(nums)) if len(nums) > 1 else (0, nums[0])
            if not lo <= dur <= hi:
                print(f"LENGTH  main cut is {dur:.1f}s; brief says '{line}'")
                problems += 1
            break
    print(f"{'OK' if not problems else str(problems) + ' issue(s)'}: checked {len(banned)} banned term(s), "
          f"{len(required)} required claim(s){' against ' + brief if brief else ' (no brief)'}")
    sys.exit(1 if problems else 0)


# ---------------------------------------------------------------- share
CHAT_CAP_MB = float(CFG["chat_copy_max_mb"])  # e.g. a chat or remote-review upload limit
CHAT_MIN_KBPS = 8000  # below this a 1080x1920 chat copy visibly smears: preview only


def cmd_share(a):
    """A chat upload cap forces a low bitrate on anything long (100s -> ~2 Mbps), and posting that file
    (even after a re-export) pixelates. So the copy to post is the master itself, byte for byte, in config
    "finals_dir" (e.g. a folder that syncs to your phone; skipped when unset); the chat copy is only a full-quality
    post copy when the clip is short enough."""
    src = Path(a.file).resolve()
    name = a.name or src.stem
    post = None
    if CFG["finals_dir"]:
        post_dir = Path(os.path.expanduser(CFG["finals_dir"]))
        if not post_dir.is_absolute():
            post_dir = ROOT / post_dir
        post_dir.mkdir(parents=True, exist_ok=True)
        post = post_dir / f"{name}{src.suffix}"
        shutil.copy2(src, post)
    info = probe(src)
    kbps = min(12000, int(CHAT_CAP_MB * 8 * 1000 / info["duration"]) - 200)  # 192k audio + container
    tag = "1080_share" if kbps >= CHAT_MIN_KBPS else "preview-only"
    chat = ROOT / "share" / f"{name}_{tag}.mp4"
    chat.parent.mkdir(exist_ok=True)
    down = ["-vf", f"scale={W}:-2:flags=lanczos"] if info["width"] > W and info["height"] > info["width"] else []
    run(["ffmpeg", "-v", "error", "-y", "-i", src, *down, "-c:v", "libx264", "-preset", "slow", "-b:v", f"{kbps}k",
         "-maxrate", f"{int(kbps * 1.1)}k", "-bufsize", f"{kbps * 2}k", "-pix_fmt", "yuv420p",
         "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", chat])
    if post:
        print(f"post this: {post}  (full quality master)")
    else:
        print(f"post this: {src}  (full quality master; set config \"finals_dir\" to copy finals somewhere)")
    print(f"chat copy: {chat.relative_to(ROOT)}  ({kbps / 1000:.1f} Mbps"
          + (")" if tag == "1080_share" else f", too long for the {CHAT_CAP_MB:g}MB cap at full quality: watch only, don't post it)"))


def cmd_clips(a):
    """The cut as separate clean clips (graded, no captions or graphics) for arranging by hand in another editor
    such as Instagram Edits. tighten splits speech at every breath, so neighbouring segments are merged: a new clip
    starts only where the source jumps (a different scene, or more than --gap seconds of the take was cut out,
    i.e. a retake or a dropped section); --by sentence also splits at each sentence end that falls on a join. Writes output/<take>-clips/NN.mp4 plus clips.txt (time + words per clip)."""
    wd = take_dir(a.take)
    sfx = suffix(a.variant)
    src = wd / f"cut{sfx}.mp4"
    if not src.exists():
        sys.exit(f"no {src.relative_to(ROOT)}: run `reel.py cut {a.take}` first")
    cmap = load(wd / f"cut_map{sfx}.json")
    words = load(wd / f"cut_words{sfx}.json") if (wd / f"cut_words{sfx}.json").exists() else []
    total = float(probe(src)["duration"])
    starts = [0.0]
    for prev, s in zip(cmap, cmap[1:]):
        if s["scene"] != prev["scene"] or s["in"] - prev["out"] > a.gap or s["in"] < prev["out"] - 0.01:
            starts.append(s["cut_at"])
        elif a.by == "sentence":
            before = [w for w in words if w["start"] < s["cut_at"] - 0.02]
            if before and before[-1]["text"].strip().endswith((".", "?", "!")):
                starts.append(s["cut_at"])
    bounds = [(t0, t1) for t0, t1 in zip(starts, starts[1:] + [total]) if t1 - t0 > 0.1]
    out = ROOT / "output" / f"{a.take}{sfx}-clips"
    if out.exists():
        shutil.rmtree(out)
    out.mkdir(parents=True)
    lines = []
    for n, (t0, t1) in enumerate(bounds, 1):
        name = f"{n:02d}.mp4"
        # Re-encode (not stream copy) so every clip starts on its exact frame, not the previous keyframe.
        run(["ffmpeg", "-v", "error", "-y", "-ss", f"{t0:.3f}", "-i", src, "-t", f"{t1 - t0:.3f}",
             "-c:v", "libx264", "-preset", "slow", "-crf", "16", "-pix_fmt", "yuv420p",
             "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", out / name])
        said = " ".join(w["text"].strip() for w in words if t0 - 0.02 <= w["start"] < t1 - 0.02)
        lines.append(f"{name}  {t0:6.2f}-{t1:6.2f}s  ({t1 - t0:.1f}s)  {said}")
    (out / "clips.txt").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))
    print(f"{len(bounds)} clip(s) in {out.relative_to(ROOT)}/  (clean: no captions or graphics)")


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)

    def variant_args(s):
        s.add_argument("--variant", default="main", help="hook variant name (default main)")
        s.add_argument("--aspect", default="9:16", choices=list(ASPECTS))
        s.add_argument("--no-captions", action="store_true")
        s.add_argument("--no-text", action="store_true", help="no captions and no on-screen text")

    s = sub.add_parser("ingest"); s.add_argument("take"); s.add_argument("--order", choices=["name", "time"], default="name")
    s = sub.add_parser("analyze"); s.add_argument("take")
    s.add_argument("--mode", choices=["brand", "ugc", "wavymarky"], default="brand",
                   help="brand (default) or ugc; \"wavymarky\" is an old alias for brand")
    s.add_argument("--max-gap", type=float, default=None)
    s = sub.add_parser("vo"); s.add_argument("take")
    s = sub.add_parser("realign"); s.add_argument("take")
    s = sub.add_parser("tighten"); s.add_argument("take")
    s.add_argument("--db", type=float, default=-35, help="silence threshold (dB)")
    s.add_argument("--gap", type=float, default=0.2, help="shortest pause to cut (s)")
    s.add_argument("--pad", type=float, default=0.06, help="kept each side of a pause (s); 2x = the breath left")
    s = sub.add_parser("cut"); s.add_argument("take"); s.add_argument("--no-grade", action="store_true")
    s.add_argument("--grade", default=None, help="grade name in effects/grades (.txt or .cube), or none "
                   "(default: config default_grade in brand mode, none in UGC)")
    s = sub.add_parser("verify"); s.add_argument("take"); s.add_argument("--variant", default="main")
    s = sub.add_parser("words"); s.add_argument("take"); s.add_argument("--variant", default="main")
    s = sub.add_parser("build"); s.add_argument("take"); variant_args(s)
    s = sub.add_parser("snap"); s.add_argument("take"); s.add_argument("--at", required=True); variant_args(s)
    s = sub.add_parser("render"); s.add_argument("take"); variant_args(s)
    g = s.add_mutually_exclusive_group(required=True)
    g.add_argument("--preview", action="store_true"); g.add_argument("--final", action="store_true")
    s.add_argument("--only", help="final: render only deliverables whose filename contains this")
    s = sub.add_parser("check"); s.add_argument("take"); s.add_argument("--brief", help="default: reel.json \"brief\"")
    s = sub.add_parser("clips"); s.add_argument("take"); s.add_argument("--variant", default="main")
    s.add_argument("--gap", type=float, default=1.0, help="start a new clip where more than this many seconds of the take were cut out (default 1.0)")
    s.add_argument("--by", choices=["section", "sentence"], default="section", help="section: split only where the take jumps; sentence: also at every sentence end between segments")
    s = sub.add_parser("share"); s.add_argument("file"); s.add_argument("--name", help="default: the file's name")
    a = p.parse_args()
    globals()["cmd_" + a.cmd](a)


if __name__ == "__main__":
    main()
