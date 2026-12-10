"""Carry the approved box sounds from one reel to other reels cut from the same raw takes.

Each sound in the source reel is mapped back to its raw moment (scene + source time). Any target
reel whose segment shows that raw moment gets the same sound on the same frame. A sound that would
run past its segment is trimmed (per take) to end with the shot. Camera-audio treatment (gain/gate/hp)
is copied per raw range too; anything else is muted.

Per sound in the source reel.json "sfx": "whole": true spans the whole shot (e.g. a crinkle while something
rolls), "noTrim": true always plays in full (a rattle that keeps sounding after the hit). Hit offsets come from
a sounds.json next to the sound file, if there is one: {"<file stem>": {"hit_at_s": 0.12}}.

  python3 scripts/sfx_carry.py <source-take> <target-take> [<target-take> ...]
"""
import json, sys, wave, subprocess
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]

def segs(take):
    e = json.loads((ROOT / "work" / take / "edl.json").read_text()); t = 0; out = []
    for s in e["segments"]:
        if not s.get("keep", True): continue
        s.setdefault("speed", 1.0 if s.get("hook") else e.get("speed", 1.0))
        d = (s["out"] - s["in"]) / s["speed"]; out.append(dict(s, _t=t, _d=d)); t += d
    return e, out

def length(p):
    w = wave.open(str(p)); return w.getnframes() / w.getframerate()

def hit_offset(src, lib):
    n = Path(src).stem
    if n in lib: return lib[n]["hit_at_s"]
    return 0.0

def sound_lib(reel):
    """Every sounds.json next to the reel's sound files, merged ({"<stem>": {"hit_at_s": ...}})."""
    lib = {}
    for d in sorted({(ROOT / x["src"]).parent for x in reel.get("sfx", []) if x.get("src")}):
        if (d / "sounds.json").exists():
            lib.update(json.loads((d / "sounds.json").read_text()))
    return lib

def main(source, targets):
    _, S = segs(source)
    reel = json.loads((ROOT / "work" / source / "reel.json").read_text())
    lib = sound_lib(reel)
    raw_hits = []   # (scene, raw_time, src, volume, note, span_whole_segment)
    for x in reel.get("sfx", []):
        hit = x["at"] + hit_offset(x["src"], lib)
        s = next(s for s in S if s["_t"] - 1e-3 <= hit < s["_t"] + s["_d"] + 1e-3)
        raw = s["in"] + (hit - s["_t"]) * s["speed"]
        whole = bool(x.get("whole"))
        raw_hits.append((s["scene"], (s["in"], s["out"]) if whole else raw, x["src"], x.get("volume", 1.0), x.get("note", ""), whole, bool(x.get("noTrim"))))
    audio = [(s["scene"], s["in"], s["out"], {k: s[k] for k in ("gain", "gate", "hp") if k in s}) for s in S]
    for take in targets:
        e, T = segs(take)
        for s, orig in zip(T, e["segments"]):        # camera audio: copy treatment by raw overlap, else mute
            for k in ("gain", "gate", "hp"): orig.pop(k, None)
            best = None
            for sc, a, b, tr in audio:
                ov = min(b, orig["out"]) - max(a, orig["in"])
                if sc == orig["scene"] and ov > 0 and (best is None or ov > best[0]): best = (ov, tr)
            orig.update(best[1] if best and (best[1].get("gate") or best[1].get("gain", 1) != 0) else {"gain": 0})
        e.pop("gate", None)
        (ROOT / "work" / take / "edl.json").write_text(json.dumps(e, indent=1))
        out_dir = ROOT / "work" / take / "sfx"; out_dir.mkdir(exist_ok=True)
        sfx = []
        for sc, raw, src, vol, note, whole, no_trim in raw_hits:
            for s in T:
                if s["scene"] != sc: continue
                if whole:   # a whole-shot sound matches any segment showing the same stretch of raw footage
                    if min(raw[1], s["out"]) - max(raw[0], s["in"]) <= 0.3: continue
                elif not (s["in"] - 1e-3 <= raw <= s["out"] + 1e-3): continue
                hit = s["_t"] + ((raw[0] if whole else raw) - s["in"]) / s["speed"]; end_seg = s["_t"] + s["_d"]
                if whole:   # spans the whole shot
                    at, room, off = s["_t"], s["_d"], 0.0
                else:
                    off = hit_offset(src, lib); at = hit - off; room = end_seg - at
                if any(abs(z["at"] - at) < 0.02 and z["src"].endswith(Path(src).name) for z in sfx): continue
                L = length(ROOT / src); use = src
                # "noTrim": sounds that keep going after the hit (a rattle, a pour) play in full, like on the source cut.
                if L > room + 0.08 and not no_trim:   # would run past the shot: trim a copy for this take
                    keep = max(room, off + 0.08); fade = min(0.08, keep / 3)
                    dst = out_dir / f"{Path(src).stem}-{int(keep*1000)}ms.wav"
                    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(ROOT / src), "-af",
                                    f"atrim=end={keep:.3f},afade=t=out:st={keep-fade:.3f}:d={fade:.3f}", str(dst)], check=True)
                    use = str(dst.relative_to(ROOT))
                sfx.append({"src": use, "at": round(at, 3), "volume": vol, "note": note, **({"whole": True} if whole else {}),
                            **({"noTrim": True} if no_trim else {})})
        r = json.loads((ROOT / "work" / take / "reel.json").read_text())
        r["sfx"] = sorted(sfx, key=lambda z: z["at"])
        (ROOT / "work" / take / "reel.json").write_text(json.dumps(r, indent=1, ensure_ascii=False))
        print(f"{take}: {len(r['sfx'])} sounds, {sum(1 for z in r['sfx'] if '/sfx/' in z['src'] and 'work/' in z['src'])} trimmed to fit")

if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2:])
