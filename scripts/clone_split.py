"""Clone split-screen builder: two takes from one locked camera, joined at a seam (see clone_comp.py).

Reads work/<reel>/clone.json (turns of [in, out] clips per side) and writes work/<reel>/cut.mp4 (1080x1920, -16 LUFS)
plus plan.json (what each output second shows). The talking side plays its line; the listening side plays its own
footage from between its lines, always moving forward, so props never jump back. When the listener's gap is shorter
than the talker's turn, the middle of the turn punches in on the talker (his half, cropped 1:1 from 4K).

Needs numpy + Pillow, and `npx hyperframes remove-background` for the AI cutout:
  python3 scripts/clone_split.py <reel> [--no-labels]"""
import json, subprocess, sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

sys.path.insert(0, str(Path(__file__).parent))
import clone_comp  # noqa: E402
from clone_comp import comp, match_gain, ml_matte, person_mask  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
FPS, W, H = 30, 1080, 1920
FONT = ROOT / "effects/ugc/fonts/TikTokSans-Variable.ttf"


def src(take):
    return ROOT / "work" / take / "scene00-sdr.mov"


def duration(path):
    return float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", path],
                                capture_output=True, text=True).stdout)


def silences(take, db, gap):
    """Silent intervals in a take's audio as [(start, end)], from 20 ms RMS windows. (silencedetect looks at sample
    peaks, so this room's noise floor kept breaking every pause into slivers.)"""
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", ROOT / "work" / take / "scene00.wav", "-f", "s16le", "-ac", "1",
                          "-ar", "16000", "-"], capture_output=True, check=True).stdout
    x = np.frombuffer(raw, np.int16).astype(np.float32) / 32768
    win = 320  # 20 ms
    n = len(x) // win
    rms = np.sqrt((x[: n * win].reshape(n, win) ** 2).mean(axis=1) + 1e-12)
    quiet = 20 * np.log10(rms) < db
    out, start = [], None
    for i, q in enumerate(np.append(quiet, False)):
        if q and start is None:
            start = i
        elif not q and start is not None:
            if (i - start) * 0.02 >= gap:
                out.append((start * 0.02, i * 0.02))
            start = None
    return out


def tighten(a, b, sil, keep, lead=None):
    """Split [a, b] at every pause, keeping `keep` seconds of each pause (no dead space, a breath between).
    lead: seconds kept before the next word (default keep/2). Raise it when soft first syllables ("where", "yeah")
    sit under the silence level and get chopped."""
    lead = keep / 2 if lead is None else lead
    out, cur = [], a
    for s, e in sil:
        if e <= a or s >= b:
            continue
        if s <= a + 0.01:   # never trim a clip's head: the clip edge was picked by hand, a soft first word lives here
            continue
        s, e = max(s, a), min(e, b)
        if e - s <= keep / 2 + lead:
            continue
        if s > cur:
            out.append([cur, s + keep / 2])
        cur = e - lead
    if b > cur:
        out.append([cur, b])
    return [c for c in out if c[1] - c[0] > 0.12]


NOISE = {"thank you.", "you", ".", "-", "*sigh*", "*sniff*", "pshh."}


def listen_avoid(cfg, side):
    """Source intervals the listening side must not show: script looks (clone.json "avoid") and any moment that
    take has a voice in it (it would play muted, so he'd be talking with no sound). Voice runs come from lines.json."""
    take = cfg["takes"][side]
    bad = [tuple(x) for x in take.get("avoid", [])]
    lines = ROOT / "work" / take["take"] / "lines.json"
    if lines.exists():
        for r in json.loads(lines.read_text()):
            if r["text"].strip().lower() not in NOISE and not r["text"].startswith("*"):
                bad.append((r["start"] - 0.25, r["end"] + 0.25))
    # "voice_ok": stretches a voice run covers but where he isn't actually talking (handling noise after a line)
    for a, b in take.get("voice_ok", []):
        bad = [p for x in bad for p in subtract(x[0], x[1], [(a, b)])]
    return sorted(bad)


def subtract(a, b, bad):
    out, cur = [], a
    for s, e in bad:
        if e <= cur or s >= b:
            continue
        if s > cur:
            out.append((cur, s))
        cur = max(cur, e)
    if b > cur:
        out.append((cur, b))
    return out


def voice_runs(take, ok=()):
    """Where a take has his voice (lines.json runs that aren't room noise), padded: a listener can't show these,
    or he'd be talking with no sound. ok: stretches a run covers where he isn't really talking."""
    bad = []
    lines = ROOT / "work" / take / "lines.json"
    if lines.exists():
        for r in json.loads(lines.read_text()):
            if r["text"].strip().lower() not in NOISE and not r["text"].startswith("*"):
                bad.append((r["start"] - 0.25, r["end"] + 0.25))
    for a, b in ok:
        bad = [q for x in bad for q in subtract(x[0], x[1], [(a, b)])]
    return sorted(bad)


def era_of(sources, take, t):
    eras = sources[take]["eras"]
    e = next((e for e in eras if e[0] <= t <= e[1]), None)
    return (e or min(eras, key=lambda e: min(abs(e[0] - t), abs(e[1] - t))))[2]


def reaction_windows(tk, main, prev_end, next_start, d_split, first=False, used=(), min_len=1.0, max_clips=3):
    """Listener windows from hand-checked reactions (looking at the other side, not reading), from any take of
    that side shot in the same locked setup: [(pos0, pos1, src0, take)] along the turn's split time. A reaction
    only plays where the table looks the same (its props era matches the era of his next line). Up to max_clips
    are chained, filling the turn from its end (from its start on the opening turn); what's left punches in on the
    talker. Reactions already used are picked last, so the same face doesn't keep coming back."""
    srcs = tk["sources"]
    want = era_of(srcs, main, next_start)
    voice = {k: voice_runs(k, tk.get("voice_ok", []) if k == main else ()) for k in srcs}
    cands = []
    for a, b, take in tk["good"]:
        for e0, e1, lab in srcs[take]["eras"]:
            if lab != want:
                continue
            x, y = max(a, e0), min(b, e1)
            cands += [(p[0], p[1], take) for p in subtract(x, y, voice[take]) if p[1] - p[0] >= min_len]
    if not cands:
        return []
    inside = lambda c: c[2] == main and prev_end - 0.3 <= c[0] and c[1] <= next_start + 0.3
    cands.sort(key=lambda c: ((c[0], c[2]) in used, not inside(c), c[2] != main, abs(c[1] - next_start)))
    wins, room = [], d_split
    for c in cands[:max_clips]:
        n = min(c[1] - c[0], room)
        if 0 < room - n < 0.6:   # nearly fills it: stretch rather than leave a split-second punch-in
            n = room
        if first:
            pos0 = d_split - room
            wins.append((pos0, pos0 + n, c[0], c[2]))
        else:
            wins.insert(0, (room - n, room, c[1] - n if n <= c[1] - c[0] else c[1] - n, c[2]))
        room -= n
        if room <= 1e-6:
            break
    return sorted(wins)


def listen_windows(prev_end, next_start, bad, d_split, min_len=1.0):
    """Where the listener shows during a turn's split time: [(pos0, pos1, src0)]. At most one window flowing out of
    his last line (start of the turn) and one flowing into his next line (end of the turn), both clean; the rest of
    the turn punches in on the talker, so the listener never jump-cuts mid-sentence."""
    good = [g for g in subtract(prev_end, next_start, bad) if g[1] - g[0] >= min_len]
    if not good:
        return []
    end_g = good[-1] if next_start - good[-1][1] < 0.3 else None
    start_g = good[0] if good[0][0] - prev_end < 0.3 else None
    if end_g and end_g[1] - end_g[0] >= d_split:
        return [(0.0, d_split, next_start - d_split)]
    wins = []
    if end_g:
        n = end_g[1] - end_g[0]
        wins.append((d_split - n, d_split, end_g[0]))
    if start_g and start_g is not end_g:
        room = (wins[0][0] if wins else d_split)
        n = min(start_g[1] - start_g[0], room)
        wins.insert(0, (0.0, n, start_g[0]))
    if not wins:  # no clean footage touching either line: use the longest clean stretch at the end of the turn
        g = max(good, key=lambda g: g[1] - g[0])
        n = min(g[1] - g[0], d_split)
        wins.append((d_split - n, d_split, g[1] - n))
    return wins


def plan(cfg):
    """Turn list -> output segments: dict(dur, talker, t_in, mode 'split'|'punch', listener t_in or None)."""
    pad0, pad1 = cfg["pad"]
    turns = cfg["turns"]
    tc = cfg.get("tighten", {"db": -40, "gap": 0.2, "keep": 0.14})  # example defaults (one room's noise floor): tune per shoot
    sil = {s: silences(cfg["takes"][s]["take"], tc["db"], tc["gap"]) for s in "LR"}
    for t in turns:
        t["c"] = []
        for c in t["clips"]:
            flags = c[2:]
            opts = next((f for f in flags if isinstance(f, dict)), {})   # cover: {"at": other take's time, "crop": 4K box}
            a, b = c[0] - pad0, c[1] + pad1
            pieces = [[a, b]] if "whole" in flags else tighten(a, b, sil[t["side"]], tc["keep"], tc.get("lead"))
            mode = "punch" if "punch" in flags else "cover" if "cover" in flags else None
            t["c"] += [(x, y, mode, opts) for x, y in pieces]
    ends = {s: duration(src(cfg["takes"][s]["take"])) - 0.3 for s in "LR"}
    avoid = {s: listen_avoid(cfg, s) for s in "LR"}
    prev_end = dict(cfg["start"])
    segs, used = [], set()
    for i, t in enumerate(turns):
        s = t["side"]
        o = "R" if s == "L" else "L"
        nxt = next((u for u in turns[i + 1:] if u["side"] == o), None)
        next_start = nxt["c"][0][0] if nxt else ends[o]
        d_split = sum(b - a for a, b, p, *_ in t["c"] if not p)
        d_cover = sum(b - a for a, b, p, *_ in t["c"] if p == "cover")
        tk = cfg["takes"][o]
        if "listen" in t:   # picked by hand for this turn (e.g. 2012 holding the jar during the jar line)
            windows, pos0 = [], 0.0
            for a, b, take in t["listen"]:
                n = min(b - a, d_split - pos0)
                windows.append((pos0, pos0 + n, a, take))
                pos0 += n
            used |= {(w[2], w[3]) for w in windows}
        elif "good" in tk:
            windows = reaction_windows(tk, tk["take"], prev_end[o], next_start, d_split, first=(i == 0), used=used)
            used |= {(w[2], w[3]) for w in windows}
        else:
            windows = [w + (tk["take"],) for w in listen_windows(prev_end[o], next_start, avoid[o], d_split)]
        pos = 0.0  # position along split time
        cover_pos = {}
        for a, b, p, opts in t["c"]:
            if p == "punch":
                segs.append(dict(dur=b - a, talker=s, t_in=a, mode="punch", l_in=None, beat=t["beat"], forced=True))
                continue
            if p == "cover" and "at" in opts:   # picked by hand: the other side at this time, own crop (e.g. a box close-up)
                k = id(opts)
                l0 = cover_pos.get(k, opts["at"])
                segs.append(dict(dur=b - a, talker=s, t_in=a, mode="cover", l_in=l0, l_src=tk["take"], crop=opts.get("crop"),
                                 beat=t["beat"], forced=True))
                cover_pos[k] = l0 + (b - a)
                continue
            if p == "cover":
                # he's looking away while he talks: his line plays over the other side reacting, zoomed in
                cw = reaction_windows(tk, tk["take"], prev_end[o], next_start, b - a, first=True, used=used) if "good" in tk else []
                used |= {(w[2], w[3]) for w in cw}
                cur = a
                for w0, w1, src0, take in cw:
                    segs.append(dict(dur=w1 - w0, talker=s, t_in=cur, mode="cover", l_in=src0, l_src=take,
                                     beat=t["beat"], forced=True))
                    cur += w1 - w0
                if b - cur > 1e-6:
                    segs.append(dict(dur=b - cur, talker=s, t_in=cur, mode="punch", l_in=None, beat=t["beat"], forced=True))
                continue
            cur = a
            while cur < b - 1e-6:
                w = next((w for w in windows if w[0] - 1e-6 <= pos < w[1] - 1e-6), None)
                if w:
                    step = min(b - cur, w[1] - pos)
                    segs.append(dict(dur=step, talker=s, t_in=cur, mode="split", l_in=w[2] + (pos - w[0]), l_src=w[3],
                                     beat=t["beat"]))
                else:
                    nxt_w = min((w[0] for w in windows if w[0] > pos + 1e-6), default=d_split)
                    step = min(b - cur, nxt_w - pos)
                    segs.append(dict(dur=step, talker=s, t_in=cur, mode="punch", l_in=None, beat=t["beat"]))
                cur += step
                pos += step
        if not t.get("keep_clock"):   # a line moved out of order doesn't move his footage clock on
            prev_end[s] = t["c"][-1][1]
    return no_flash(segs)


def no_flash(segs, min_shot=0.77):
    """A punch-in shorter than min_shot right after a split of the same talker reads as a flash: keep the split
    and let the listener's reaction run on a little instead (forced punch-ins are left alone)."""
    i = 0
    while i < len(segs):
        if segs[i]["mode"] == "punch" and i > 0 and segs[i - 1]["mode"] == "split" \
                and segs[i - 1]["talker"] == segs[i]["talker"]:
            j = i
            while j < len(segs) and segs[j]["mode"] == "punch" and segs[j]["talker"] == segs[i]["talker"] \
                    and not segs[j].get("forced"):
                j += 1
            run = sum(s["dur"] for s in segs[i:j])
            if j > i and run < min_shot:
                lt, ls = segs[i - 1]["l_in"] + segs[i - 1]["dur"], segs[i - 1]["l_src"]
                for s in segs[i:j]:
                    s["mode"], s["l_in"], s["l_src"] = "split", lt, ls
                    lt += s["dur"]
            i = max(j, i + 1)
        elif segs[i]["mode"] == "punch" and not segs[i].get("forced"):
            # short punch-in just before a split of the same talker: run the listener's reaction back into it
            j = i
            while j < len(segs) and segs[j]["mode"] == "punch" and segs[j]["talker"] == segs[i]["talker"] \
                    and not segs[j].get("forced"):
                j += 1
            run = sum(s["dur"] for s in segs[i:j])
            if j < len(segs) and segs[j]["mode"] == "split" and segs[j]["talker"] == segs[i]["talker"] and run < min_shot:
                lt, ls = segs[j]["l_in"] - run, segs[j]["l_src"]
                for s in segs[i:j]:
                    s["mode"], s["l_in"], s["l_src"] = "split", lt, ls
                    lt += s["dur"]
            i = max(j, i + 1)
        else:
            i += 1
    return segs


class Reader:
    """Raw RGB frames from one source, starting at t, as numpy arrays."""
    def __init__(self, path, t, n, vf):
        self.n, self.left = n, n
        self.p = subprocess.Popen(["ffmpeg", "-v", "error", "-ss", f"{t:.4f}", "-i", path, "-frames:v", str(n),
                                   "-vf", vf, "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE)
        self.last = None

    def next(self):
        buf = self.p.stdout.read(W * H * 3)
        if len(buf) == W * H * 3:
            self.last = np.frombuffer(buf, np.uint8).reshape(H, W, 3)
        return self.last

    def close(self):
        self.p.stdout.close()
        self.p.wait()


def side_reader(cfg, side, seg, n):
    """Frames for one half of a split segment: the talker's own take, or the listener's reaction take, shifted
    so it lines up with the main take (the phone got nudged a few pixels between some takes)."""
    tk = cfg["takes"][side]
    talking = seg["talker"] == side
    take = tk["take"] if talking else seg.get("l_src", tk["take"])
    t = seg["t_in"] if talking else seg["l_in"]
    sh = tk.get("sources", {}).get(take, {}).get("shift", 0)
    vf = f"scale={W}:{H}:flags=lanczos" + (f",pad={W + sh}:{H}:{sh}:0,crop={W}:{H}:0:0" if sh > 0 else "")
    return Reader(src(take), t, n, vf)


def frame_at(path, t):
    return Reader(path, t, 1, f"scale={W}:{H}:flags=lanczos").next()


def label_layer(labels, y=466, size=92):
    """RGBA overlay with the year labels (TikTok Sans Bold, white, soft shadow): labels = [(text, centre x)]."""
    font = ImageFont.truetype(str(FONT), size)
    try:
        font.set_variation_by_name("Bold")
    except Exception:
        pass
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    shadow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    imgs = [(t, cx) for t, cx in labels if str(t).endswith(".png")]   # image label (logo + price), centred at (cx, y)
    labels = [(t, cx) for t, cx in labels if not str(t).endswith(".png")]
    for txt, cx in labels:
        ImageDraw.Draw(shadow).text((cx, y + 4), txt, font=font, anchor="mm", fill=(0, 0, 0, 150))
        ImageDraw.Draw(layer).text((cx, y), txt, font=font, anchor="mm", fill=(255, 255, 255, 255))
    shadow = shadow.filter(ImageFilter.GaussianBlur(8))
    out = Image.alpha_composite(shadow, layer)
    for t, cx in imgs:
        im = Image.open(ROOT / t).convert("RGBA")
        out.alpha_composite(im, (round(cx - im.width / 2), round(y - im.height / 2)))
    return out


def apply_layer(frame, layer):
    a = np.asarray(layer, np.float32) / 255
    return (frame * (1 - a[..., 3:]) + a[..., :3] * 255 * a[..., 3:]).astype(np.uint8)


def main():
    reel = sys.argv[1]
    labels = "--no-labels" not in sys.argv
    wd = ROOT / "work" / reel
    cfg = json.loads((wd / "clone.json").read_text())
    clone_comp.configure(cfg.get("comp", {}))
    segs = plan(cfg)
    (wd / "plan.json").write_text(json.dumps(segs, indent=1))
    T = cfg["takes"]
    sl, sr = src(T["L"]["take"]), src(T["R"]["take"])
    # plate: a time in that take (its empty-room frame), or an image path (e.g. an empty room stitched from both
    # takes when he never left the seat: each take's empty chair fills the other's side)
    plate = {s: (np.asarray(Image.open(ROOT / T[s]["plate"]).convert("RGB").resize((W, H)))
                 if isinstance(T[s]["plate"], str) else frame_at(src(T[s]["take"]), T[s]["plate"])) for s in "LR"}
    lb = cfg.get("labels", {})  # year labels: centre x of each half, y in splits, y on punch-ins (above his head)
    # example defaults from one shoot: measure x/y/zoom_y for your framing and set them in clone.json "labels"
    lx, ly, ly_zoom = lb.get("x", [228, 768]), lb.get("y", 466), lb.get("zoom_y", 380)
    lab_split = label_layer([(T["L"]["label"], lx[0]), (T["R"]["label"], lx[1])], y=ly, size=lb.get("size", 92)) if labels else None
    # punch-ins keep the talker's year, centred and higher so it clears his head (the year stays on zooms)
    lab_punch = {k: label_layer([(T[k]["label"], W // 2)], y=ly_zoom, size=lb.get("size", 92)) for k in "LR"} if labels else None
    cx, cy, cw, ch = cfg["punch_crop_4k"]

    # audio: the talker's own sound for every segment, joined with 8 ms fades so joins don't click
    # seek in a plain wav when there is one: -ss into some re-encoded .mov files lands the audio ~0.6s late, which
    # chopped the first words off every line. Make it with:
    # ffmpeg -i work/<take>/scene00-sdr.mov -vn -ac 2 -ar 48000 -c:a pcm_s16le work/<take>/audio48.wav
    def aud(take):
        w = ROOT / "work" / take / "audio48.wav"
        return w if w.exists() else src(take)
    al, ar = aud(T["L"]["take"]), aud(T["R"]["take"])
    parts, filt = [], []
    for k, s in enumerate(segs):
        parts += ["-ss", f"{s['t_in']:.4f}", "-t", f"{s['dur']:.4f}", "-i", str(al if s["talker"] == "L" else ar)]
        f = min(0.008, s["dur"] / 4)
        filt.append(f"[{k}:a]aresample=48000,afade=t=in:d={f},afade=t=out:st={s['dur'] - f:.4f}:d={f}[a{k}]")
    filt.append("".join(f"[a{k}]" for k in range(len(segs))) + f"concat=n={len(segs)}:v=0:a=1,loudnorm=I=-16:TP=-1.5:LRA=11[a]")
    audio = wd / "clone-audio.wav"
    subprocess.run(["ffmpeg", "-v", "error", "-y", *parts, "-filter_complex", ";".join(filt), "-map", "[a]", audio], check=True)

    # frame count per segment, rounded on the running total so the video never drifts from the audio
    t_out, done = 0.0, 0
    for s in segs:
        t_out += s["dur"]
        s["n"] = round(t_out * FPS) - done
        done += s["n"]

    # AI cutout of 2027 over the middle strip, for every split frame, in one batch (the tool works on video)
    sx = clone_comp.BAND[0]
    sw = W - sx
    strip = wd / "strip27.mp4"
    alpha_mov = wd / "strip27-alpha.mov"
    enc_s = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{sw}x{H}",
                              "-r", str(FPS), "-i", "-", "-c:v", "h264_videotoolbox", "-b:v", "40M", "-pix_fmt", "yuv420p",
                              strip], stdin=subprocess.PIPE)
    n_strip = 0
    for s in segs:
        if s["mode"] != "split" or s["n"] <= 0:
            continue
        r = side_reader(cfg, "R", s, s["n"])
        for _ in range(s["n"]):
            enc_s.stdin.write(np.ascontiguousarray(r.next()[:, sx:]).tobytes())
            n_strip += 1
        r.close()
    enc_s.stdin.close()
    enc_s.wait()
    subprocess.run(["npx", "hyperframes", "remove-background", strip, "-o", alpha_mov], cwd=ROOT, check=True,
                   stdout=subprocess.DEVNULL)
    plate_png = wd / "plate27-strip.png"
    Image.fromarray(np.ascontiguousarray(plate["R"][:, sx:])).save(plate_png)
    plate_cut = wd / "plate27-strip-cut.png"
    subprocess.run(["npx", "hyperframes", "remove-background", plate_png, "-o", plate_cut], cwd=ROOT, check=True,
                   stdout=subprocess.DEVNULL)
    b0, b1 = clone_comp.BAND
    pa = np.asarray(Image.open(plate_cut).convert("RGBA"))[:, :, 3].astype(np.float32) / 255
    clutter = np.asarray(Image.fromarray(((pa > 0.3) * 255).astype(np.uint8)).filter(ImageFilter.MaxFilter(21)))
    clutter = (clutter > 0)[:, b0 - sx:b1 - sx]
    alpha_rd = subprocess.Popen(["ffmpeg", "-v", "error", "-i", alpha_mov, "-vf", "alphaextract", "-f", "rawvideo",
                                 "-pix_fmt", "gray", "-"], stdout=subprocess.PIPE)
    last_alpha = np.zeros((H, sw), np.float32)

    def next_alpha():
        nonlocal last_alpha
        buf = alpha_rd.stdout.read(sw * H)
        if len(buf) == sw * H:
            last_alpha = np.frombuffer(buf, np.uint8).reshape(H, sw).astype(np.float32) / 255
        return last_alpha[:, b0 - sx:b1 - sx]

    out_1x = wd / "cut-1x.mp4"
    enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                            "-r", str(FPS), "-i", "-", "-i", audio, "-map", "0:v", "-map", "1:a", "-c:v", "h264_videotoolbox",
                            "-b:v", "24M", "-pix_fmt", "yuv420p", "-color_primaries", "bt709", "-color_trc", "bt709",
                            "-colorspace", "bt709", "-c:a", "aac", "-b:a", "256k", "-shortest", out_1x],
                           stdin=subprocess.PIPE)
    gain, t_out = None, 0.0
    for s in segs:
        t_out += s["dur"]
        n = s["n"]
        if n <= 0:
            continue
        if s["mode"] in ("punch", "cover"):
            # punch: the talker alone; cover: the other side alone, reacting, while the talker's line plays
            who = s["talker"] if s["mode"] == "punch" else ("R" if s["talker"] == "L" else "L")
            take = T[who]["take"] if s["mode"] == "punch" else s["l_src"]
            t0 = s["t_in"] if s["mode"] == "punch" else s["l_in"]
            if s.get("crop"):
                x, y0, pw, ph = s["crop"]
            elif who == "L" and "punch_crop_4k_L" in cfg:   # own crop for the left side (e.g. a prop sitting at the edge of that half)
                x, y0, pw, ph = cfg["punch_crop_4k_L"]
            else:
                x, y0, pw, ph = (cx if who == "R" else 2160 - cx - cw), cy, cw, ch
            x = max(0, x - 2 * T[who].get("sources", {}).get(take, {}).get("shift", 0))  # shift is in 1080 px
            r = Reader(src(take), t0, n, f"crop={pw}:{ph}:{x}:{y0},scale={W}:{H}:flags=lanczos")
            for _ in range(n):
                f = r.next()
                enc.stdin.write((apply_layer(f, lab_punch[who]) if labels else f).tobytes())
            r.close()
            continue
        r12 = side_reader(cfg, "L", s, n)
        r27 = side_reader(cfg, "R", s, n)
        for _ in range(n):
            f12, f27 = r12.next(), r27.next()
            ml = next_alpha()
            m12 = np.zeros((H, W), np.float32)
            m27 = np.zeros((H, W), np.float32)
            m12[:, b0:b1] = person_mask(f12[:, b0:b1], plate["L"][:, b0:b1])
            m27[:, b0:b1] = ml_matte(ml, person_mask(f27[:, b0:b1], plate["R"][:, b0:b1]), clutter)
            g = match_gain(f12, f27, m12, m27)
            gain = g if gain is None else gain * 0.95 + g * 0.05   # slow, so light matching never flickers
            f = comp(f12, f27, plate["L"], plate["R"], gain=gain, ml27=ml, clutter=clutter)
            enc.stdin.write((apply_layer(f, lab_split) if labels else f).tobytes())
        r12.close()
        r27.close()
        print(f"{t_out:6.1f}s  beat {s['beat']}", file=sys.stderr)
    enc.stdin.close()
    enc.wait()
    alpha_rd.stdout.close()
    alpha_rd.wait()
    # overall speed-up (smoother, faster), pitch kept
    sp = cfg.get("speed", 1.0)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", out_1x, "-filter_complex",
                    f"[0:v]setpts=PTS/{sp},fps={FPS}[v];[0:a]atempo={sp}[a]", "-map", "[v]", "-map", "[a]",
                    "-c:v", "h264_videotoolbox", "-b:v", "24M", "-pix_fmt", "yuv420p", "-color_primaries", "bt709",
                    "-color_trc", "bt709", "-colorspace", "bt709", "-c:a", "aac", "-b:a", "256k", wd / "cut.mp4"], check=True)
    print(f"{wd.relative_to(ROOT)}/cut.mp4  {t_out / sp:.1f}s at {sp}x  ({n_strip} cutout frames, {len(segs)} segments)")


if __name__ == "__main__":
    main()
