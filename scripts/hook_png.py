#!/usr/bin/env python3
"""Native-style hook text: a PNG (1080x1920, transparent) and, optionally, the same text laid over the first
seconds of a video. Needs Pillow.

  python3 scripts/hook_png.py --lines "line one|line two" --emoji 👀 --out work/x/hook.png
  python3 scripts/hook_png.py --preset quote-me --video work/x/cut.mp4 --out-video work/x/cut_text.mp4

Presets (optional) live in reference/hook-formats/presets.json: {"quote-me": {"lines": [...], "style": "shadow", ...}}.
Flags override a preset.
Styles: "outline" = white text with a black border (the classic meme-caption look),
        "shadow"  = white text with a soft drop shadow, no border (ugc-hook default).
Rules baked in: emoji on its own line and about the text size, text kept inside the Instagram safe area
(175px each side, top 330px). Config "lowercase_first_letter" lowercases the first letter (names in "keep_case" and
all-caps words keep theirs). Write any filter-dodging spellings (algospeak) into the text by hand.
"""
import argparse, json, os, subprocess, sys
from PIL import Image, ImageDraw, ImageFont, ImageFilter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from reel import CFG  # noqa: E402  (config/project.json)

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FONT = os.path.join(ROOT, "effects/ugc/fonts/TikTokSans-Variable.ttf")
W, H = 1080, 1920
SAFE_W = 730


def font(size, weight=600):
    f = ImageFont.truetype(FONT, size)
    try:
        f.set_variation_by_axes([36, 100, weight, 0])
    except Exception:
        pass
    return f


KEEP_CAPS = tuple(CFG["keep_case"])  # brand names that keep their capitals


def lower_first(t):
    """Opt-in (config "lowercase_first_letter"): the hook starts with a lowercase letter for a casual native look.
    Brand names (config "keep_case") and all-caps words (POV, BOGO) keep their capitals."""
    if not t or not CFG["lowercase_first_letter"]:
        return t
    w = t.split()[0]
    if w.isupper() or any(w.startswith(k) for k in KEEP_CAPS):
        return t
    return t[0].lower() + t[1:]


def build(lines, tail, emoji, style, size, stroke, top, emoji_px, out, weight=600, tail_gap=1.0, shadow=1.0, tail_align="center"):
    lines = [lower_first(lines[0])] + list(lines[1:]) if lines else lines
    f = font(size, weight)
    d = ImageDraw.Draw(Image.new("RGBA", (1, 1)))
    lh = int(size * 1.22)
    rows = list(lines)
    ys = [top + i * lh for i in range(len(rows))]
    if tail:
        rows.append(tail)           # the tail ("me:"), tail_gap line heights under the last line (1.0 = a blank line)
        ys.append(ys[-1] + int(lh * (1 + tail_gap)))
    widths = [d.textlength(t, font=f) for t in rows if t]
    if max(widths) > SAFE_W:
        sys.exit(f"a line is {max(widths):.0f}px wide, over the {SAFE_W}px safe width: shorten it or lower --size")
    sh = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    tx = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    sd, td = ImageDraw.Draw(sh), ImageDraw.Draw(tx)
    for i, t in enumerate(rows):
        if not t:
            continue
        x = (W - d.textlength(t, font=f)) / 2
        if tail and tail_align == "left" and i == len(rows) - 1:
            x = (W - d.textlength(rows[0], font=f)) / 2     # the tail starts flush with the left edge of the first line
        y = ys[i]
        if style == "outline":
            td.text((x, y), t, font=f, fill=(255, 255, 255, 255), stroke_width=stroke, stroke_fill=(0, 0, 0, 255))
        else:
            sd.text((x, y + int(4 * shadow)), t, font=f, fill=(0, 0, 0, min(255, int(170 * shadow))))
            td.text((x, y), t, font=f, fill=(255, 255, 255, 255))
    if style != "outline":
        sh = sh.filter(ImageFilter.GaussianBlur(7 + 2 * (shadow - 1)))
        if shadow > 1.2:
            sh = Image.alpha_composite(sh, sh)   # denser shadow (--shadow above 1)
        if shadow > 1.6:
            sh = Image.alpha_composite(sh, sh)
    base = Image.alpha_composite(sh, tx)
    if emoji:
        ef = ImageFont.truetype("/System/Library/Fonts/Apple Color Emoji.ttc", 160)
        em = Image.new("RGBA", (200, 200), (0, 0, 0, 0))
        ImageDraw.Draw(em).text((0, 0), emoji, font=ef, embedded_color=True)
        em = em.crop(em.getbbox())
        sc = emoji_px / max(em.size)            # keep the emoji's real proportions (the handshake is wider than tall)
        em = em.resize((max(1, round(em.size[0] * sc)), max(1, round(em.size[1] * sc))), Image.LANCZOS)
        base.alpha_composite(em, ((W - em.size[0]) // 2, ys[-1] + lh + 4 + (emoji_px - em.size[1]) // 2))
    base.save(out)
    return [round(w) for w in widths]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--preset")
    ap.add_argument("--lines", help='hook lines separated by "|"')
    ap.add_argument("--tail", help='line under a blank gap, e.g. "me:"')
    ap.add_argument("--emoji")
    ap.add_argument("--style", choices=["outline", "shadow"])
    ap.add_argument("--size", type=int)
    ap.add_argument("--stroke", type=int)
    ap.add_argument("--top", type=int)
    ap.add_argument("--emoji-px", type=int)
    ap.add_argument("--shadow", type=float, help="shadow strength, 1.0 = default, 1.5 = a little more")
    ap.add_argument("--out", default="hook.png")
    ap.add_argument("--video")
    ap.add_argument("--out-video")
    ap.add_argument("--dur", type=float, default=3.2)
    a = ap.parse_args()
    cfg = {"lines": [], "tail": "", "emoji": "", "style": "outline", "size": 64, "stroke": 5, "top": 390,
           "emoji_px": None, "weight": 600, "tail_gap": 1.0, "shadow": 1.0}
    if a.preset:
        path = os.path.join(ROOT, "reference/hook-formats/presets.json")
        if not os.path.exists(path):
            sys.exit(f"--preset needs {os.path.relpath(path, ROOT)}; use --lines instead or create it")
        presets = json.load(open(path))
        if a.preset not in presets:
            sys.exit(f"no preset '{a.preset}' (have: {', '.join(presets)})")
        cfg.update(presets[a.preset])
    if a.lines:
        cfg["lines"] = a.lines.split("|")
    for k in ("tail", "emoji", "style", "size", "stroke", "top", "shadow"):
        v = getattr(a, k)
        if v is not None:
            cfg[k] = v
    if a.emoji_px:
        cfg["emoji_px"] = a.emoji_px
    cfg["emoji_px"] = cfg["emoji_px"] or int(cfg["size"] * 0.97)
    if not cfg["lines"]:
        sys.exit("no text: use --preset or --lines")
    ws = build(cfg["lines"], cfg["tail"], cfg["emoji"], cfg["style"], cfg["size"], cfg["stroke"], cfg["top"],
               cfg["emoji_px"], a.out, cfg["weight"], cfg["tail_gap"], cfg["shadow"], cfg.get("tail_align", "center"))
    print("wrote", a.out, "line widths", ws)
    if a.video:
        out = a.out_video or os.path.splitext(a.video)[0] + "_text.mp4"
        fo = a.dur - 0.2
        fc = (f"[1:v]format=rgba,fade=t=in:st=0:d=0.1:alpha=1,fade=t=out:st={fo}:d=0.2:alpha=1[h];"
              f"[0:v][h]overlay=0:0:enable='between(t,0,{a.dur + 0.1})':eof_action=pass,format=yuv420p[v]")
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", a.video, "-loop", "1", "-framerate", "30", "-t",
                        str(a.dur + 0.3), "-i", a.out, "-filter_complex", fc, "-map", "[v]", "-map", "0:a?",
                        "-c:v", "libx264", "-crf", "14", "-preset", "medium", "-c:a", "copy", out], check=True)
        print("wrote", out)


if __name__ == "__main__":
    main()
