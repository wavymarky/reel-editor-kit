"""Captions for a clone split reel (after clone_split.py): one word at a time in the sleek-word look (TikTok Sans
Bold 72, soft shadow, no outline), coloured and placed by who's talking. In split shots each side's words sit under
that side, low and clear of the box; on zooms they're centred between chin and box.

Reads work/<reel>/cut.mp4, plan.json, clone.json ("captions" block) and capwords.json (whisper.cpp -ml 1 -ojf on the
cut's audio). Writes output/<name>.mp4 with the cut's audio copied.
Usage: python3 scripts/clone_captions.py <reel> <output name>     (needs numpy + Pillow)"""
import json, re, subprocess, sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parent.parent
W, H, FPS = 1080, 1920, 30
FONT = ROOT / "effects/ugc/fonts/TikTokSans-Variable.ttf"
SAFE_X = (175, W - 175)  # Instagram side button zones


def load_words(wd, fixes):
    d = json.loads((wd / "capwords.json").read_text())
    words = [[s["offsets"]["from"] / 1000, s["offsets"]["to"] / 1000, s["text"].strip()]
             for s in d["transcription"] if s["text"].strip() and not s["text"].strip().startswith("[")]
    out = []
    prev = ""
    for a, b, t in words:
        bare = re.sub(r"[.,]", "", t)
        for f in fixes:  # {"heard", "said", "after" (optional: only when the word before is this)}
            if bare == f["heard"] and (f.get("after") is None or prev.lower() == f["after"]):
                bare = f["said"]
                break
        prev = re.sub(r"[.,?!]", "", t)
        parts = bare.split()  # a fix can put back a word whisper dropped ("Girl" -> "my girl"): split the time
        step = (b - a) / len(parts)
        out += [[a + k * step, a + (k + 1) * step, w] for k, w in enumerate(parts)]
    return sorted(out)


def case(word, keep):
    if word in keep or word == "I" or word.startswith("I'") or any(c.isupper() for c in word[1:]):
        return word
    return word[:1].lower() + word[1:]


def shots(plan, speed):
    t, out = 0.0, []
    for s in plan:
        d = s["dur"] / speed
        shown = s["talker"] if s["mode"] != "cover" else ("R" if s["talker"] == "L" else "L")
        out.append((t, t + d, s["talker"], s["mode"], shown))
        t += d
    return out


def at(shot_list, t):
    return next((s for s in shot_list if s[0] <= t < s[1]), shot_list[-1])


def word_layer(text, color, cx, cy, font):
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    wdt = font.getbbox(text)[2]
    cx = min(max(cx, SAFE_X[0] + wdt / 2), SAFE_X[1] - wdt / 2)
    soft = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(soft).text((cx, cy + 4), text, font=font, anchor="mm", fill=(0, 0, 0, 115))
    soft = soft.filter(ImageFilter.GaussianBlur(11))
    tight = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(tight).text((cx, cy + 1), text, font=font, anchor="mm", fill=(0, 0, 0, 140))
    tight = tight.filter(ImageFilter.GaussianBlur(1))
    ImageDraw.Draw(layer).text((cx, cy), text, font=font, anchor="mm", fill=color)
    return Image.alpha_composite(Image.alpha_composite(soft, tight), layer)


def label_outline_layer(labels, y, stroke, style="outline", size=92):
    """The year labels again, same font/size/spot as clone_split.py, drawn exactly over the baked-in labels so they
    read over a busy background. "outline": a black stroke; "shadow": a deep soft shadow instead."""
    font = ImageFont.truetype(str(FONT), size)
    try:
        font.set_variation_by_name("Bold")
    except Exception:
        pass
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    if style == "shadow":
        wide, tight = (Image.new("RGBA", (W, H), (0, 0, 0, 0)) for _ in range(2))
        for txt, cx in labels:
            ImageDraw.Draw(wide).text((cx, y + 4), txt, font=font, anchor="mm", fill=(0, 0, 0, 255),
                                      stroke_width=stroke, stroke_fill=(0, 0, 0, 255))
            ImageDraw.Draw(tight).text((cx, y + 2), txt, font=font, anchor="mm", fill=(0, 0, 0, 255))
        wide = wide.filter(ImageFilter.GaussianBlur(16))
        tight = tight.filter(ImageFilter.GaussianBlur(3))
        wide.putalpha(wide.getchannel("A").point(lambda v: min(255, int(v * 1.6))))
        tight.putalpha(tight.getchannel("A").point(lambda v: int(v * 0.7)))
        layer = Image.alpha_composite(wide, tight)
        stroke = 0
    for txt, cx in labels:
        ImageDraw.Draw(layer).text((cx, y), txt, font=font, anchor="mm", fill=(255, 255, 255, 255),
                                   stroke_width=stroke, stroke_fill=(0, 0, 0, 255))
    return np.asarray(layer, np.float32) / 255


def sticker(src, width):
    """A cutout as a TikTok sticker: white 5px edge and a soft drop shadow (same look as ugc-burst's ugc-sticker-cut)."""
    im = Image.open(ROOT / src).convert("RGBA")
    im = im.resize((width, round(im.height * width / im.width)), Image.LANCZOS)
    pad = 60
    a = Image.new("L", (im.width + 2 * pad, im.height + 2 * pad), 0)
    a.paste(im.getchannel("A"), (pad, pad))
    edge = a.filter(ImageFilter.MaxFilter(11))
    out = Image.new("RGBA", a.size, (0, 0, 0, 0))
    sh = Image.new("RGBA", a.size, (0, 0, 0, 0))
    sh.putalpha(edge.point(lambda v: int(v * 0.45)))
    out.alpha_composite(sh.filter(ImageFilter.GaussianBlur(13)), (0, 14))
    white = Image.new("RGBA", a.size, (255, 255, 255, 0))
    white.putalpha(edge)
    out.alpha_composite(white)
    out.alpha_composite(im, (pad, pad))
    return out


def back_out(t, s=2.4):
    t -= 1
    return t * t * ((s + 1) * t + s) + 1


def burst_layer(items, t, until, cache):
    """ugc-burst in PIL: each sticker pops in at its `at` (0.2s, back.out 2.4, turning in from rot-18), all pop out
    over the last 0.12s before `until` (back.in 2). e.g. every colour of a product popping in, each with a sound."""
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    out_k = min(1.0, max(0.0, (until - t) / 0.12))
    out_s = 1 - back_out(1 - out_k, 2.0) if out_k < 1 else 1.0
    for it in items:
        if t < it["at"]:
            continue
        k = min(1.0, (t - it["at"]) / 0.2)
        sc = back_out(k) * out_s
        if sc <= 0.01:
            continue
        rot = it.get("rotate", 0) - 18 * (1 - k)
        key = it["src"]
        if key not in cache:
            cache[key] = sticker(it["src"], it.get("width", 300))
        im = cache[key]
        im = im.resize((max(1, round(im.width * sc)), max(1, round(im.height * sc))), Image.BILINEAR)
        im = im.rotate(-rot, resample=Image.BICUBIC, expand=True)  # CSS rotation is clockwise
        if k < 1:
            im.putalpha(im.getchannel("A").point(lambda v, k=k: int(v * min(1, k * 2))))
        cx = float(it["x"].rstrip("%")) / 100 * W
        cy = float(it["y"].rstrip("%")) / 100 * H
        layer.alpha_composite(im, (round(cx - im.width / 2), round(cy - im.height / 2)))
    return np.asarray(layer, np.float32) / 255


def main():
    reel, name = sys.argv[1], sys.argv[2]
    wd = ROOT / "work" / reel
    cfg = json.loads((wd / "clone.json").read_text())
    cap = cfg["captions"]
    plan = json.loads((wd / "plan.json").read_text())
    sl = shots(plan, cfg.get("speed", 1.0))
    words = load_words(wd, cap.get("fixes", []))
    font = ImageFont.truetype(str(FONT), cap.get("size", 72))
    try:
        font.set_variation_by_name("Bold")
    except Exception:
        pass
    keep = set(cap.get("keepCase", []))
    T = cfg["takes"]
    stroke = cap.get("label_outline", 0)
    lstyle = cap.get("label_style", "outline")
    lab = {}
    lb = cfg.get("labels", {})  # same block clone_split.py reads, so the redrawn labels land exactly on the baked ones
    lx, ly, ly_zoom = lb.get("x", [228, 768]), lb.get("y", 466), lb.get("zoom_y", 380)
    if stroke:
        lab["split"] = label_outline_layer([(T["L"]["label"], lx[0]), (T["R"]["label"], lx[1])], ly, stroke, lstyle, lb.get("size", 92))
        for k in "LR":
            lab[k] = label_outline_layer([(T[k]["label"], W // 2)], ly_zoom, stroke, lstyle, lb.get("size", 92))
    # each word shows from its start until the next word (or a short hold), never across a change of speaker
    cues = []
    for i, (a, b, t) in enumerate(words):
        sh = at(sl, (a + b) / 2)
        nxt = words[i + 1][0] if i + 1 < len(words) else b + 0.4
        end = min(nxt, b + 0.4)
        spk_end = next((s[1] for s in sl if s[0] <= a < s[1]), end)
        if at(sl, end - 0.01)[2] != sh[2]:
            end = min(end, spk_end)
        talker, mode, shown = sh[2], sh[3], sh[4]
        color = tuple(int(cap["colors"][talker].lstrip("#")[k:k + 2], 16) for k in (0, 2, 4)) + (255,)
        if mode == "split":
            cx, cy = cap["split_x"][talker], cap["split_y"]
        else:
            cx, cy = W // 2, cap["zoom_y"][shown]
        cues.append((a, end, case(t, keep), color, cx, cy, mode))
    (wd / "captions.json").write_text(json.dumps([c[:3] + (c[6],) for c in cues], indent=0))

    out = ROOT / "output" / f"{name}.mp4"
    dec = subprocess.Popen(["ffmpeg", "-v", "error", "-i", wd / "cut.mp4", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
                           stdout=subprocess.PIPE)
    audio = wd / "cut.mp4"
    if cap.get("burst"):   # one pop per sticker, under the voice (volume 0.3)
        pops = [it["at"] for it in cap["burst"]["items"]]
        pop = next((p for p in (ROOT / "assets/sfx/pop.mp3", ROOT / "assets/sfx/pop.wav",
                                ROOT / ".claude/skills/media-use/audio/assets/sfx/pop.mp3",
                                ROOT / ".agents/skills/media-use/audio/assets/sfx/pop.mp3") if p.exists()), None)
        if pop is None:
            sys.exit("burst needs a pop sound: put pop.mp3 (or pop.wav) in assets/sfx/")
        ins = ["-i", wd / "cut.mp4"] + sum([["-i", pop] for _ in pops], [])
        fl = [f"[{k + 1}:a]aresample=48000,volume=0.3,adelay={round(t * 1000)}|{round(t * 1000)}[p{k}]"
              for k, t in enumerate(pops)]
        fl.append("[0:a]aresample=48000[v0]")
        fl.append("[v0]" + "".join(f"[p{k}]" for k in range(len(pops)))
                  + f"amix=inputs={len(pops) + 1}:normalize=0:duration=first[a]")
        audio = wd / "captions-audio.wav"
        subprocess.run(["ffmpeg", "-v", "error", "-y", *ins, "-filter_complex", ";".join(fl), "-map", "[a]", audio],
                       check=True)
    enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                            "-r", str(FPS), "-i", "-", "-i", audio, "-map", "0:v", "-map", "1:a",
                            "-c:v", "h264_videotoolbox", "-b:v", "24M", "-pix_fmt", "yuv420p", "-color_primaries", "bt709",
                            "-color_trc", "bt709", "-colorspace", "bt709", "-c:a", "aac" if cap.get("burst") else "copy", "-b:a", "256k",
                            "-shortest", out],
                           stdin=subprocess.PIPE)
    burst = cap.get("burst")
    bcache = {}
    cache, i = {}, 0
    while True:
        buf = dec.stdout.read(W * H * 3)
        if len(buf) < W * H * 3:
            break
        t = i / FPS
        f = np.frombuffer(buf, np.uint8).reshape(H, W, 3)
        if lab:
            sh = at(sl, t)
            a = lab["split"] if sh[3] == "split" else lab[sh[4]]
            f = (f * (1 - a[..., 3:]) + a[..., :3] * 255 * a[..., 3:]).astype(np.uint8)
        if burst and burst["at"] <= t < burst["until"]:
            a = burst_layer(burst["items"], t, burst["until"], bcache)
            f = (f * (1 - a[..., 3:]) + a[..., :3] * 255 * a[..., 3:]).astype(np.uint8)
        cue = next((c for c in cues if c[0] <= t < c[1]), None)
        if cue:
            key = cue[2:6]
            if key not in cache:
                cache = {key: np.asarray(word_layer(cue[2], cue[3], cue[4], cue[5], font), np.float32) / 255}
            a = cache[key]
            f = (f * (1 - a[..., 3:]) + a[..., :3] * 255 * a[..., 3:]).astype(np.uint8)
        enc.stdin.write(f.tobytes())
        i += 1
    enc.stdin.close()
    enc.wait()
    if cap.get("lufs", -14) is not None:
        loudness(out, cap.get("lufs", -14))
    print(f"{out.relative_to(ROOT)}  {i / FPS:.1f}s  {len(cues)} words")


def loudness(out, target):
    """Two-pass loudnorm to `target` LUFS, video copied (-14 LUFS is where Reels/TikTok play)."""
    norm = f"loudnorm=I={target}:TP=-1:LRA=11"
    r = subprocess.run(["ffmpeg", "-hide_banner", "-i", out, "-af", norm + ":print_format=json", "-f", "null", "-"],
                       capture_output=True, text=True).stderr
    m = json.loads(r[r.rindex("{"):r.rindex("}") + 1])
    norm += (f":measured_I={m['input_i']}:measured_TP={m['input_tp']}:measured_LRA={m['input_lra']}"
             f":measured_thresh={m['input_thresh']}:offset={m['target_offset']}:linear=true")
    tmp = out.with_suffix(".loud.mp4")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", out, "-af", norm, "-ar", "48000", "-c:v", "copy", "-c:a", "aac",
                    "-b:a", "256k", "-movflags", "+faststart", tmp], check=True)
    tmp.replace(out)


if __name__ == "__main__":
    main()
