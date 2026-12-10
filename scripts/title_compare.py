#!/usr/bin/env python3
"""Storyboard helper: every setup-payoff title in a take, snapped in each accent side by side, so you can pick
highlighter swipe or plain per title based on the copy.

    python3 scripts/title_compare.py <take>                       # swipe vs plain -> work/<take>/title-compare.jpg
    python3 scripts/title_compare.py <take> --accents swipe,text,marker

Reads the titles from work/<take>/reel.json (a draft with just the titles is enough at the storyboard stage; the
cut must exist). Each accent gets a scratch take work/_tc-<take>-<accent>/ that shares the cut and shows only the
titles, with captions off. Titles that set their own `accent` are overridden here so every option is shown.
"""
import argparse
import glob
import html
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import reel as rp  # noqa: E402  (scripts/reel.py, the pipeline)

NAMES = {"swipe": "Highlighter swipe", "text": "Plain (accent word)", "marker": "Marker block", "italic": "Italic word"}


def chrome():
    hits = sorted(glob.glob(str(Path.home() / ".cache/hyperframes/chrome/chrome-headless-shell/*/*/chrome-headless-shell")))
    if not hits:
        sys.exit("no chrome-headless-shell under ~/.cache/hyperframes (run any reel.py snap once to install it)")
    return hits[-1]


def snap_time(e):
    # After the payoff has blurred in, before the exit fade.
    return round(min(e["at"] + 1.8, e.get("until", e["at"] + 3) - 0.3), 3)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("take")
    p.add_argument("--accents", default="swipe,text")
    a = p.parse_args()
    wd = rp.WORK / a.take
    reel = rp.load(wd / "reel.json")
    titles = [e for e in reel.get("effects", []) if e["type"] == "setup-payoff"]
    if not titles:
        sys.exit(f"no setup-payoff titles in {wd / 'reel.json'}")
    accents = a.accents.split(",")
    times = [snap_time(e) for e in titles]

    shots = {}
    for acc in accents:
        d = rp.WORK / f"_tc-{a.take}-{acc}"
        if d.exists():
            shutil.rmtree(d)
        d.mkdir()
        for f in wd.iterdir():
            if f.is_file() and (f.name.startswith("cut") or f.name in ("edl.json", "scenes.json")):
                os.link(f, d / f.name)
        r = {k: v for k, v in reel.items() if k not in ("effects", "broll", "sfx", "music", "hook")}
        r.update(captions=False, effects=[dict(e, accent=acc) for e in titles])
        rp.save(d / "reel.json", r)
        comp = rp.build(d.name)
        rp.npx_hf("snapshot", comp, "--at", ",".join(str(t) for t in times), "-o", d / "snaps", "--no-end", "--keep", "--timeout", "20000")
        shots[acc] = [d / "snaps" / f"at-{t:g}s.png" for t in times]

    # Labelled board: one row per title, one column per accent.
    board = wd / "title-compare"
    if board.exists():
        shutil.rmtree(board)
    board.mkdir()
    rows = []
    for i, e in enumerate(titles):
        cells = ""
        for acc in accents:
            img = board / f"{i}-{acc}.jpg"
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(shots[acc][i]), "-vf", "scale=360:-1", "-q:v", "3", str(img)], check=True)
            cells += f'<div><div class="c">{html.escape(NAMES.get(acc, acc))}</div><img src="{img.name}"></div>'
        label = f'{e.get("setup", "")} / {e.get("payoff", "")}'.replace("\n", " ").replace("*", "")
        rows.append(f'<div class="row"><div class="lab"><b>{i + 1}</b><h2>{html.escape(label)}</h2>'
                    f'<p>{e["at"]:.1f}s{" · hook" if i == 0 and e["at"] < 1 else ""}</p></div>{cells}</div>')
    width = 300 + 380 * len(accents)
    (board / "index.html").write_text(
        f'<!doctype html><meta charset="utf-8"><style>body{{margin:0;background:#15171A;color:#F3F3F0;'
        f'font:16px -apple-system,sans-serif;width:{width}px;padding:24px 28px;box-sizing:border-box}}'
        'h1{font:700 30px -apple-system,sans-serif;margin:0 0 14px}h1 span{color:#5CC8FF}'
        '.row{display:flex;gap:18px;align-items:center;padding:12px 0;border-top:1px solid #2d3138}'
        '.lab{width:250px;flex:none}.lab b{display:inline-block;background:#5CC8FF;color:#15171A;border-radius:8px;padding:2px 10px;font:800 22px -apple-system,sans-serif}'
        '.lab h2{margin:8px 0 4px;font:700 19px -apple-system,sans-serif}.lab p{margin:0;color:#A8ACB3;font-size:14px}'
        '.c{font-size:13px;color:#A8ACB3;margin-bottom:6px}img{width:360px;border-radius:8px;display:block}</style>'
        f'<h1>{html.escape(a.take)} titles · <span>pick per title</span></h1>' + "".join(rows))
    out = wd / "title-compare.jpg"
    png = board / "shot.png"
    subprocess.run([chrome(), "--headless", "--disable-gpu", "--hide-scrollbars", f"--window-size={width},{100 + 690 * len(titles)}",
                    f"--screenshot={png}", f"file://{board / 'index.html'}"], check=True, capture_output=True)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(png), "-q:v", "3", str(out)], check=True)
    print(f"wrote {out.relative_to(rp.ROOT)}  ({len(titles)} titles x {len(accents)} accents)")


if __name__ == "__main__":
    main()
