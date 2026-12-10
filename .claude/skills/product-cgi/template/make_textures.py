"""Photo -> texture tools for product CGI. Run with python3 (needs Pillow + numpy).

  warp  <photo> <out.jpg> <W> <H> x1,y1 x2,y2 x3,y3 x4,y4   # corners TL TR BR BL -> flat straight-on face
        [--bg r-b>38]                                          # optional: replace table showing in rounded corners
  flatten <in.jpg> <out.jpg>                                    # remove baked lighting (keep ~45%), calm saturation
  bump  <in.jpg> <out.jpg> [k=6] [gain=3]                       # high-pass bump map (fine, soft grain)
  tile  <photo> <out.jpg> x,y,size                             # crop a clean grain patch to repeat (MirroredRepeat)
  grid  <photo> <out.jpg> x1,y1 x2,y2 x3,y3 x4,y4              # draw the corner quad to check before warping
"""
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter


def pts(args):
    return [tuple(float(v) for v in a.split(",")) for a in args]


def coeffs(dst, src):
    """Perspective coefficients mapping output (dst) pixels to input (src) pixels for Image.transform."""
    A, b = [], []
    for (x, y), (u, v) in zip(dst, src):
        A += [[x, y, 1, 0, 0, 0, -u * x, -u * y], [0, 0, 0, x, y, 1, -v * x, -v * y]]
        b += [u, v]
    return np.linalg.solve(np.array(A, float), np.array(b, float)).tolist()


def warp(photo, out, W, H, quad, bg=None):
    W, H = int(W), int(H)
    im = Image.open(photo).convert("RGB")
    res = im.transform((W, H), Image.PERSPECTIVE, coeffs([(0, 0), (W, 0), (W, H), (0, H)], quad), Image.BICUBIC)
    if bg:  # e.g. wood table in the corners: mask by colour and fill with the material's mean colour
        a = np.asarray(res).astype(np.float32)
        mask = (a[..., 0] - a[..., 2]) > float(bg)
        a[mask] = a[~mask].reshape(-1, 3).mean(0)
        res = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))
    res.save(out, quality=95)


def flatten(inp, out):
    a = np.asarray(Image.open(inp).convert("RGB")).astype(np.float32)
    lum = Image.fromarray(np.clip(a.mean(2), 0, 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(160))
    blur = np.asarray(lum).astype(np.float32)
    a = a * (0.55 + 0.45 * blur.mean() / np.maximum(blur, 1))[..., None]
    g = a.mean(2, keepdims=True); a = g + (a - g) * 0.7
    Image.fromarray(np.clip(a * 1.06, 0, 255).astype(np.uint8)).save(out, quality=95)


def bump(inp, out, k=6, gain=3):
    g = np.asarray(Image.open(inp).convert("L")).astype(np.float32)
    hp = g - np.asarray(Image.fromarray(g.astype(np.uint8)).filter(ImageFilter.GaussianBlur(float(k)))).astype(np.float32)
    Image.fromarray(np.clip(128 + hp * float(gain), 0, 255).astype(np.uint8)).save(out, quality=95)


def tile(photo, out, spec):
    x, y, s = (int(v) for v in spec.split(","))
    Image.open(photo).convert("RGB").crop((x, y, x + s, y + s)).save(out, quality=95)


def grid(photo, out, quad):
    im = Image.open(photo).convert("RGB"); d = ImageDraw.Draw(im)
    d.line(quad + [quad[0]], fill=(255, 0, 80), width=max(3, im.width // 300))
    for i, (x, y) in enumerate(quad):
        d.text((x + 8, y + 8), "TL TR BR BL".split()[i], fill=(255, 0, 80))
    im.save(out, quality=90)


if __name__ == "__main__":
    cmd, *a = sys.argv[1:] or ["-h"]
    if cmd == "warp":
        bg = a[a.index("--bg") + 1] if "--bg" in a else None
        a = [x for x in a if x != "--bg" and x != bg]
        warp(a[0], a[1], a[2], a[3], pts(a[4:8]), bg)
    elif cmd == "flatten": flatten(*a)
    elif cmd == "bump": bump(*a)
    elif cmd == "tile": tile(*a)
    elif cmd == "grid": grid(a[0], a[1], pts(a[2:6]))
    else: print(__doc__)
