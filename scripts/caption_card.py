"""Render CapCut/TikTok-style native text (white, black outline, optional emoji line) as a transparent 1080x1920 PNG.

  python3 scripts/caption_card.py out.png "line one\\nline two" [--emoji 🤡] [--y 380] [--size 64]
Matches CapCut's default text style (size and outline calibrated against a CapCut export). Needs Pillow."""
import argparse
from PIL import Image, ImageDraw, ImageFont
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FONT = ROOT / "effects/ugc/fonts/TikTokSans-Variable.ttf"
EMOJI = "/System/Library/Fonts/Apple Color Emoji.ttc"

def render(text, emoji=None, y=374, size=75, weight=580, stroke=6, width=110, lead=1.13, emoji_size=70, emoji_gap=8, W=1080, H=1920):
    img = Image.new("RGBA", (W, H)); d = ImageDraw.Draw(img)
    f = ImageFont.truetype(str(FONT), size)
    f.set_variation_by_axes([36, width, weight, 0])  # opsz, wdth, wght, slnt
    lines = text.split("\n"); lh = size * lead
    for i, ln in enumerate(lines):  # y = vertical centre of the first line
        # outline first, then the fill on top, so the outline sits outside the letters like CapCut's
        d.text((W / 2, y + i * lh), ln, font=f, fill="black", anchor="mm", stroke_width=stroke, stroke_fill="black")
        d.text((W / 2, y + i * lh), ln, font=f, fill="white", anchor="mm")
    if emoji:
        ef = ImageFont.truetype(EMOJI, 160)  # Apple Color Emoji only has bitmap strikes (160 px)
        e = Image.new("RGBA", (200, 200)); ImageDraw.Draw(e).text((100, 100), emoji, font=ef, embedded_color=True, anchor="mm")
        e = e.crop(e.getbbox()); k = emoji_size / max(e.size); e = e.resize((round(e.width * k), round(e.height * k)), Image.LANCZOS)
        ey = y + (len(lines) - 1) * lh + size / 2 + emoji_gap
        img.alpha_composite(e, (round(W / 2 - e.width / 2), round(ey)))
    return img

if __name__ == "__main__":
    a = argparse.ArgumentParser(); a.add_argument("out"); a.add_argument("text"); a.add_argument("--emoji")
    for k, v in dict(y=374, size=75, width=110, weight=580, stroke=6, emoji_size=70, emoji_gap=8).items():
        a.add_argument("--" + k.replace("_", "-"), type=type(v), default=v)
    o = a.parse_args()
    render(o.text.replace("\\n", "\n"), o.emoji, o.y, o.size, o.weight, o.stroke, o.width, emoji_size=o.emoji_size, emoji_gap=o.emoji_gap).save(o.out)
