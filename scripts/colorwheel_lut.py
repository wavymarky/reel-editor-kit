#!/usr/bin/env python3
"""Turn colour-wheel settings (a JSON of lift/gamma/gain wheels and sliders, see the keys read below) into a .cube LUT.

The settings came from a browser colour-wheel page (not included in the kit); any tool that writes the same JSON
works. Bake the LUT into a clip's log conversion, after the Apple Log -> 709 LUT (effects/grades/applelog-709.cube),
or use it as a grade on its own: drop it in effects/grades/ and `reel.py cut <take> --grade <name>`.

  python3 scripts/colorwheel_lut.py settings.json effects/grades/seated-fix.cube
"""
import json, math, sys


def clamp(x): return 0.0 if x < 0 else 1.0 if x > 1 else x


def sstep(a, b, x):
    t = clamp((x - a) / (b - a))
    return t * t * (3 - 2 * t)


def hue_rgb(a):
    h = ((a / (2 * math.pi)) % 1 + 1) % 1 * 6
    x = 1 - abs(h % 2 - 1)
    c = [1, x, 0] if h < 1 else [x, 1, 0] if h < 2 else [0, 1, x] if h < 3 else [0, x, 1] if h < 4 else [x, 0, 1] if h < 5 else [1, 0, x]
    m = sum(c) / 3
    return [v - m for v in c]


def wheel_off(w):
    r = math.hypot(w[0], w[1])
    if r < 1e-4: return [0, 0, 0]
    return [v * r * 0.18 for v in hue_rgb(math.atan2(-w[1], w[0]))]


def orange_mask(r, g, b):
    mx, mn = max(r, g, b), min(r, g, b)
    d = mx - mn
    if d < 1e-5: return 0
    if mx == r: h = math.fmod((g - b) / d, 6)
    elif mx == g: h = (b - r) / d + 2
    else: h = (r - g) / d + 4
    h *= 60
    if h < 0: h += 360
    if h > 330: return sstep(330, 360, h)
    if h <= 60: return 1
    if h < 90: return 1 - sstep(60, 90, h)
    return 0


def sat_adj(c, amt, mask):
    l = 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2]
    k = 1 + amt * mask
    return [l + (v - l) * k for v in c]


def grade(c, p, O):
    if p["exposure"]:
        k = 2 ** p["exposure"]
        c = [(max(v, 0) ** 2.2 * k) ** (1 / 2.2) for v in c]
    if p["temp"] or p["tint"]:
        c = [c[0] * (1 + p["temp"] * 0.12), c[1] * (1 + p["tint"] * 0.08), c[2] * (1 - p["temp"] * 0.12)]
    lo, hi = p["blacks"] * 0.06, 1 + p["whites"] * 0.15
    c = [lo + v * (hi - lo) for v in c]
    l = 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2]
    hm, sm = sstep(0.45, 1, l), 1 - sstep(0, 0.45, l)
    k = 1 + p["highlights"] * 0.35 * hm + p["shadows"] * 0.35 * sm
    c = [v * k for v in c]
    if p["contrast"]:
        c = [(v - 0.45) * (1 + p["contrast"] * 0.5) + 0.45 for v in c]
    l = clamp(0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2])
    sw, hw = (1 - l) ** 2, l * l
    mw = max(0, 1 - sw - hw)
    W = p["wheels"]
    c = [c[i] + O["s"][i] * sw + O["m"][i] * mw + O["h"][i] * hw
         + W["s"][2] * 0.15 * sw + W["m"][2] * 0.15 * mw + W["h"][2] * 0.15 * hw for i in range(3)]
    if p["saturation"]:
        c = sat_adj(c, p["saturation"], 1)
    c = [clamp(v) for v in c]
    if p["orange"]:
        c = sat_adj(c, p["orange"], orange_mask(*c))
    return [clamp(v) for v in c]


def main():
    p = json.load(open(sys.argv[1]))
    p = p.get("seatedColor", p)
    O = {k: wheel_off(p["wheels"][k]) for k in "smh"}
    N = 33
    lines = ['TITLE "colorwheel"', f"LUT_3D_SIZE {N}"]
    for b in range(N):
        for g in range(N):
            for r in range(N):
                lines.append(" ".join(f"{v:.6f}" for v in grade([r / (N - 1), g / (N - 1), b / (N - 1)], p, O)))
    open(sys.argv[2], "w").write("\n".join(lines) + "\n")
    print("wrote", sys.argv[2])


if __name__ == "__main__":
    main()
