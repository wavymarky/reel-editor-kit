#!/usr/bin/env python3
"""Pull the raw facts for a video-log entry out of a project's work folder.

    python3 scripts/video_log.py <take>                   # one project, printed as markdown
    python3 scripts/video_log.py <take> --append          # ...and appended to reference/video-log/<brand>.md
    python3 scripts/video_log.py <take> --brand acme --append
    python3 scripts/video_log.py --all --json             # every project (skips _ folders), as JSON

There is one log per brand: reference/video-log/<brand>.md. The brand comes from --brand, else reel.json "brand",
else the brief's file name (briefs/acme.md -> acme), else "own" (your own channel).

It reads what the pipeline already saved: the spoken script (cut_words*.json),
on-screen text (reel.json), the storyboard title, the brief, and the files in
output/. The framework and structure lines are written by hand (or by Claude)
into the log entry afterwards ("Framework: (fill in)").
"""
import json
import os
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WORK = os.path.join(ROOT, "work")
OUT = os.path.join(ROOT, "output")
LOGS = os.path.join(ROOT, "reference", "video-log")
GAP = 0.7  # seconds of silence that starts a new script line


def script_from_words(path):
    try:
        words = json.load(open(path))
    except Exception:
        return ""
    lines, cur, last_end = [], [], None
    for w in words:
        t = (w.get("text") or "").strip()
        if not t:
            continue
        if last_end is not None and w.get("start", 0) - last_end > GAP and cur:
            lines.append(" ".join(cur))
            cur = []
        cur.append(t)
        last_end = w.get("end", last_end)
    if cur:
        lines.append(" ".join(cur))
    return "\n".join(lines)


def on_screen_text(reel):
    """Every 'text' value in reel.json except captions, with where it sits."""
    found = []

    def walk(node, path):
        if isinstance(node, dict):
            if isinstance(node.get("text"), str) and node["text"].strip():
                found.append({"where": path, "text": node["text"], "at": node.get("at")})
            for k, v in node.items():
                if k == "captions":
                    continue
                walk(v, f"{path}.{k}" if path else k)
        elif isinstance(node, list):
            for v in node:
                walk(v, path)

    walk(reel, "")
    return found


def storyboard_title(d):
    p = os.path.join(d, "STORYBOARD.md")
    if not os.path.exists(p):
        return ""
    for line in open(p, errors="ignore"):
        if line.startswith("#"):
            return line.lstrip("# ").strip()
    return ""


def collect(take):
    d = os.path.join(WORK, take)
    info = {"take": take, "work": f"work/{take}/"}
    info["date"] = time.strftime("%Y-%m-%d", time.localtime(os.path.getmtime(d)))
    reel = {}
    if os.path.exists(os.path.join(d, "reel.json")):
        try:
            reel = json.load(open(os.path.join(d, "reel.json")))
        except Exception:
            reel = {}
    info["brief"] = reel.get("brief", "")
    info["mode"] = "ugc" if reel.get("style") == "ugc" else "brand"  # "wavymarky" is the old name for brand
    brief_stem = os.path.splitext(os.path.basename(info["brief"]))[0] if info["brief"] else ""
    info["brand"] = slug(reel.get("brand") or (brief_stem if brief_stem and not brief_stem.startswith("_") else "") or "own")
    info["storyboard"] = storyboard_title(d)
    info["has_storyboard"] = os.path.exists(os.path.join(d, "STORYBOARD.md"))
    scripts = {}
    for name in sorted(os.listdir(d)):
        if name.startswith("cut_words") and name.endswith(".json"):
            variant = name[len("cut_words"):-len(".json")].lstrip("-") or "main"
            s = script_from_words(os.path.join(d, name))
            if s:
                scripts[variant] = s
    info["script"] = scripts
    info["on_screen"] = on_screen_text(reel)
    outs = []
    if os.path.isdir(OUT):
        for name in sorted(os.listdir(OUT)):
            if name == take or name.startswith(take + "-") or name.startswith(take + "_") or name.startswith(take + "."):
                outs.append(f"output/{name}")
    info["outputs"] = outs
    info["other_files"] = sorted(n for n in os.listdir(d) if n.endswith((".md", ".txt")) and n != "STORYBOARD.md")
    return info


def slug(s):
    return "-".join("".join(c if c.isalnum() else " " for c in str(s).lower()).split()) or "own"


def append_log(i):
    """Add the entry to reference/video-log/<brand>.md (created with a title on first use)."""
    os.makedirs(LOGS, exist_ok=True)
    path = os.path.join(LOGS, f"{i['brand']}.md")
    new = not os.path.exists(path)
    with open(path, "a") as f:
        if new:
            f.write(f"# Video log: {i['brand']}\n\nOne entry per video, newest last.\n")
        f.write("\n" + as_markdown(i) + "\n")
    return os.path.relpath(path, ROOT)


def as_markdown(i):
    out = [f"### {i['take']} ({i['date']}, {i['mode']} mode)", ""]
    out.append(f"- **Files:** `{i['work']}`" + (" · " + ", ".join(f"`{o}`" for o in i["outputs"]) if i["outputs"] else ""))
    if i["storyboard"]:
        out.append(f"- **Storyboard:** {i['storyboard']}")
    out.append("- **Framework:** _(fill in)_")
    hooks = [t for t in i["on_screen"] if "hook" in t["where"].lower()]
    for h in hooks:
        out.append(f"- **Hook text ({h['where']}):** {h['text']}")
    others = [t for t in i["on_screen"] if "hook" not in t["where"].lower()]
    if others:
        out.append("- **Other on-screen text:** " + " / ".join(t["text"] for t in others))
    for variant, s in i["script"].items():
        out.append(f"- **Script ({variant}):**")
        out.append("")
        out.extend("  > " + line for line in s.splitlines())
        out.append("")
    return "\n".join(out)


def main(argv):
    as_json = "--json" in argv
    brand = None
    if "--brand" in argv:
        k = argv.index("--brand")
        if k + 1 >= len(argv):
            print("--brand needs a name")
            return 1
        brand = argv[k + 1]
        argv = argv[:k] + argv[k + 2:]
    args = [a for a in argv if not a.startswith("--")]
    if "--all" in argv:
        takes = sorted(t for t in os.listdir(WORK) if os.path.isdir(os.path.join(WORK, t)) and not t.startswith("_"))
    elif args:
        takes = args
    else:
        print(__doc__)
        return 1
    missing = [t for t in takes if not os.path.isdir(os.path.join(WORK, t))]
    if missing:
        print(f"no work folder for: {', '.join(missing)}")
        return 1
    data = [collect(t) for t in takes]
    if brand:
        for i in data:
            i["brand"] = slug(brand)
    if "--append" in argv:
        for i in data:
            print(f"appended {i['take']} to {append_log(i)}")
        return 0
    if as_json:
        json.dump(data, sys.stdout, indent=1, ensure_ascii=False)
    else:
        print("\n\n".join(as_markdown(i) for i in data))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
