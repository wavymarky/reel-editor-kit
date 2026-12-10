"""Clone split-screen compositor. Left half from the "2012" (old-self) take, right half from the "2027" (new-self)
take, joined at the pillar (a vertical edge in the room that hides the seam). The years are just the two sides' names.
Near the pillar a difference matte against each take's empty-room plate decides, per pixel, whose body is there,
so an arm that reaches past the pillar isn't chopped. Frames are 1080x1920 RGB.

Library use: comp(f12, f27, plate12, plate27) -> composite frame (numpy uint8 HxWx3).
CLI test:   clone_comp.py <f12.png> <f27.png> <plate12.png> <plate27.png> <out.png> [--debug]"""
import sys
import numpy as np
from PIL import Image, ImageFilter

# EXAMPLE DEFAULTS, measured on one real clone shoot (one room, one camera position). Re-measure every value below for
# your own shoot (from a 1080-wide frame of each take) and set them in clone.json "comp"; see configure().
SEAM = 455          # pillar centre at 1080 wide
FEATHER = 24        # half-width of the soft background blend at the seam
BAND = (360, 640)   # columns where either person can reach across
THRESH = 30         # per-pixel colour distance that counts as "a person is here"


def person_mask(frame, plate):
    """1.0 where frame differs from the empty-room plate (a person/prop moved in), 0.0 where it matches."""
    f = frame.astype(np.float32)
    p = plate.astype(np.float32)
    # match overall brightness so slow light changes (sun, clouds) don't read as a person
    p = p * (f.mean(axis=(0, 1)) / np.maximum(p.mean(axis=(0, 1)), 1))
    d = np.sqrt(((f - p) ** 2).sum(axis=2))
    m = Image.fromarray(((d > THRESH) * 255).astype(np.uint8))
    m = m.filter(ImageFilter.MinFilter(5)).filter(ImageFilter.MaxFilter(13))  # drop speckle, close holes
    m = m.filter(ImageFilter.GaussianBlur(4))
    return np.asarray(m, np.float32) / 255


def match_gain(f12, f27, m12, m27):
    """Per-channel gain that brings the 2027 frame's background near the pillar to the 2012 frame's (the sun moved
    during the long 2027 take). Measured only where neither person is."""
    b0, b1 = BAND
    bg = (m12[:, b0:b1] < 0.05) & (m27[:, b0:b1] < 0.05)
    if bg.sum() < 5000:
        return np.ones(3, np.float32)
    s12 = f12[:, b0:b1][bg].astype(np.float32).mean(axis=0)
    s27 = f27[:, b0:b1][bg].astype(np.float32).mean(axis=0)
    return np.clip(s12 / np.maximum(s27, 1), 0.7, 1.4)


TABLE_Y = 1270     # table top at 1080 wide: below it, only props move, and the difference matte handles those
TRAY = (1200, 1260, 545)  # the 2012 rolling tray reaches past the pillar: from row 1200 (ramping in by 1260) the
                          # seam moves right to 545 and 2027 can't pull in left of it, so his own copy of the tray
                          # (other props, other glare) never blends over the 2012 one


L_REACH = None   # "l_reach": column past which the left take's body mask is ignored


def configure(c):
    """Per-shoot geometry from clone.json "comp" (keys seam, feather, band, thresh, table_y, tray); anything left
    out keeps the defaults above, which were measured on one real clone shoot: re-measure them for your room."""
    g = globals()
    for k in ("seam", "feather", "band", "thresh", "table_y", "tray", "l_reach"):
        if k in c:
            g[k.upper()] = tuple(c[k]) if isinstance(c[k], list) else c[k]


def ml_matte(ml, diff, clutter):
    """2027 body from the AI cutout (it separates his white tee from the white pillar, which the difference matte
    can't). The cutout also grabs the hats/bag on the wall; there, keep only what also differs from the empty room."""
    m = ml * np.where(clutter, diff, 1.0)
    m[TABLE_Y:] = diff[TABLE_Y:]
    return m


def comp(f12, f27, plate12, plate27, gain=None, debug=False, ml27=None, clutter=None):
    """gain: per-channel multiplier for the 2027 frame; None = measure it from this frame (the video pipeline
    passes a smoothed value so it doesn't flicker). ml27/clutter: AI cutout alpha of the 2027 frame and of the
    empty room, over BAND columns (0..1). With them, 2027 sits solidly on top where the two overlap."""
    h, w, _ = f12.shape
    x = np.arange(w, dtype=np.float32)
    # base: straight feathered split (background only)
    y0, y1, tx = TRAY or (h, h + 1, SEAM)                 # "tray": null in clone.json = no tray zone
    ramp = np.clip((np.arange(h, dtype=np.float32) - y0) / (y1 - y0), 0, 1)[:, None]
    seam = SEAM + (tx - SEAM) * ramp                      # per-row seam: the pillar up top, past the tray below
    a = np.clip((x[None, :] - (seam - FEATHER)) / (2 * FEATHER), 0, 1)  # 0 = take 2012, 1 = take 2027
    keep12 = (x[None, :] < seam - FEATHER) & (ramp > 0)   # the tray zone stays 2012 whatever 2027's matte says
    b0, b1 = BAND
    m12 = np.zeros((h, w), np.float32)
    m27 = np.zeros((h, w), np.float32)
    m12[:, b0:b1] = person_mask(f12[:, b0:b1], plate12[:, b0:b1])
    if L_REACH:   # props sitting on the right side in the left take (e.g. a black box) must never win there
        m12[:, L_REACH:] = 0
    d27 = person_mask(f27[:, b0:b1], plate27[:, b0:b1])
    m27[:, b0:b1] = d27 if ml27 is None else ml_matte(ml27, d27, clutter)
    if gain is None:
        gain = match_gain(f12, f27, m12, m27)
    g27 = np.clip(f27.astype(np.float32) * gain, 0, 255)
    if ml27 is None:
        # a 2027 body pulls toward 2027; a 2012 body always wins (sun on the pillar can fake a 2027 "person")
        a = np.maximum(a, m27)
        a = np.minimum(a, 1 - m12)
    else:
        # solid cutout: 2012's body over the seam, then 2027 on top of everything (overlapping reads fine)
        a = np.minimum(a, 1 - m12)
        a = np.maximum(a, m27)
    a = np.where(keep12, a * (1 - ramp), a)
    out = f12 * (1 - a[..., None]) + g27 * a[..., None]
    out = out.astype(np.uint8)
    if debug:
        return out, (a * 255).astype(np.uint8)
    return out


if __name__ == "__main__":
    load = lambda p: np.asarray(Image.open(p).convert("RGB"))
    f12, f27, p12, p27 = (load(p) for p in sys.argv[1:5])
    out, a = comp(f12, f27, p12, p27, debug=True)
    Image.fromarray(out).save(sys.argv[5])
    if "--debug" in sys.argv:
        Image.fromarray(a).save(sys.argv[5].replace(".png", "-alpha.png"))
