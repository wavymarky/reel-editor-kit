#!/usr/bin/env python3
"""Contact sheet with a time label on every frame (this ffmpeg has no drawtext).
  python3 scripts/time_sheet.py <video> <start> <end> <step> <out.jpg> [cols] [width]
"""
import sys, subprocess, tempfile, os, glob
from PIL import Image, ImageDraw, ImageFont
v, a, b, st, out = sys.argv[1], float(sys.argv[2]), float(sys.argv[3]), float(sys.argv[4]), sys.argv[5]
cols = int(sys.argv[6]) if len(sys.argv) > 6 else 7
w = int(sys.argv[7]) if len(sys.argv) > 7 else 216
d = tempfile.mkdtemp()
subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", str(a), "-t", str(b - a), "-i", v, "-vf", f"fps=1/{st},scale={w}:-1", f"{d}/f%04d.jpg"], check=True)
fs = sorted(glob.glob(f"{d}/f*.jpg"))
ims = [Image.open(f) for f in fs]
h = ims[0].size[1]
rows = (len(ims) + cols - 1) // cols
sheet = Image.new("RGB", (cols * w, rows * h))
dr = ImageDraw.Draw(sheet)
try:
    ft = ImageFont.truetype("/System/Library/Fonts/Helvetica.ttc", 26)
except Exception:
    ft = None
for i, im in enumerate(ims):
    x, y = (i % cols) * w, (i // cols) * h
    sheet.paste(im, (x, y))
    dr.text((x + 6, y + 4), f"{a + i * st:.1f}", fill=(255, 255, 0), font=ft, stroke_width=2, stroke_fill=(0, 0, 0))
sheet.save(out, quality=85)
print(out, len(ims))
