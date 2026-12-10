#!/usr/bin/env python3
"""Move a reel.json's graphics, B-roll and sounds from one cut to a shorter re-cut of the same take.

    python3 scripts/remap_reel.py <old-take> <new-take>   # reads work/<old>/reel.json + both cut_map.json

Times that fall on dropped lines are removed; an end time on a dropped line snaps to the end of the line before it."""
import json, os, sys
os.chdir(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))  # paths below are relative to the kit root
old_t, new_t = sys.argv[1], sys.argv[2]
# Each take's own edl speed, so a re-cut at a different speed (1.2x -> 1.3x) still lines up. Assumes one speed for
# the whole cut (edl "speed"; reel.py's default is 1.0).
SP = json.load(open(f"work/{old_t}/edl.json")).get("speed", 1.0)
SP2 = json.load(open(f"work/{new_t}/edl.json")).get("speed", 1.0)
old = json.load(open(f"work/{old_t}/cut_map.json")); new = json.load(open(f"work/{new_t}/cut_map.json"))
def to_src(t):
    for s in old:
        d = (s["out"] - s["in"]) / SP
        if s["cut_at"] - 1e-3 <= t <= s["cut_at"] + d + 1e-3: return s["scene"], s["in"] + (t - s["cut_at"]) * SP
def to_new(t):
    r = to_src(t)
    if not r: return None
    sc, src = r
    for s in new:
        if s["scene"] == sc and s["in"] - 0.02 <= src <= s["out"] + 0.02: return round(s["cut_at"] + (src - s["in"]) / SP2, 2)
def prev_end(t):
    best = None
    for s in old:
        if s["cut_at"] <= t:
            v = to_new(s["cut_at"] + (s["out"] - s["in"]) / SP - 0.01)
            if v is not None: best = v
    return best
r = json.load(open(f"work/{old_t}/reel.json"))
eff = []
for e in r["effects"]:
    a = to_new(e["at"])
    if a is None:
        print("dropped", e["type"], e.get("payoff") or e.get("label") or e.get("target") or ""); continue
    e2 = dict(e, at=a)
    for k in ("until", "countAt", "payoffAt", "drawAt", "labelAt"):
        if k in e: e2[k] = to_new(e[k]) if to_new(e[k]) is not None else prev_end(e[k])
    if "items" in e: e2["items"] = [dict(i, at=to_new(i["at"]) or prev_end(i["at"])) for i in e["items"]]
    eff.append(e2)
br, keep_idx = [], {}
for i, b in enumerate(r["broll"]):
    a = to_new(b["at"])
    if a is None: print("dropped broll", b["src"]); continue
    keep_idx[i] = len(br); br.append(dict(b, at=a, until=to_new(b["until"]) or prev_end(b["until"])))
out = []
for e in eff:
    if e["type"] == "card-pop":
        n = int(e["target"].split("-")[1])
        if n not in keep_idx: continue
        e["target"] = f"broll-{keep_idx[n]}-wrap"
    out.append(e)
sfx = []
for x in r["sfx"]:
    k = "at" if "at" in x else "hit"; v = to_new(x[k])
    if v is not None: sfx.append(dict(x, **{k: v}))
r["effects"], r["broll"], r["sfx"] = out, br, sfx
r["captions"]["hide"] = [[to_new(a) or prev_end(a), to_new(b) or prev_end(b)] for a, b in r["captions"]["hide"]]
json.dump(r, open(f"work/{new_t}/reel.json", "w"), indent=1)
print(f"{len(out)} effects, {len(br)} broll, {len(sfx)} sfx -> work/{new_t}/reel.json")
