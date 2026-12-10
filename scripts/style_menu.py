#!/usr/bin/env python3
"""Visual style menu: one page with a still of every effect, caption style and grade, plus starter recipes.

    python3 scripts/style_menu.py --base <take>   # snap every still from your own cut -> effects/menu/index.html
    python3 scripts/style_menu.py --no-snap       # only rewrite the page (reuses effects/menu/thumbs/ if present)

The stills are made from YOUR footage and YOUR brand-kit/tokens.css, so the menu shows your look. --base names a take
that has already been cut (work/<take>/cut.mp4 + cut_words.json + cut_map.json): ideally 30s+ of face-to-camera talk
from --start onward. Showcase takes (work/_menu-*) reuse that cut and give every effect its own STEP-second window;
one HyperFrames snapshot per window becomes its thumbnail. Grades are applied to one frame of the same cut.
Add a new effect: give it a window in BRAND_FX or UGC_FX and a line in CATALOG, then rerun.
"""
import argparse
import html
import json
import shutil
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import reel as rp  # noqa: E402  (scripts/reel.py, the pipeline)

ROOT = rp.ROOT
MENU = ROOT / "effects" / "menu"
THUMBS = MENU / "thumbs"
STEP = 3.0          # seconds per showcase window
SAMPLE_IMG = "work/_menu-assets/sample.png"  # a plain placeholder still for image effects (made on the fly)

# Showcase windows: (thumb name, snap offset, effects). Times are relative to the window start.
BRAND_FX = [
    ("label-title", 1.7, [{"type": "label-title", "label": "Day 1 of 90", "script": "honestly", "text": "Worth it?", "y": 330}]),
    ("title-card", 1.7, [{"type": "title-card", "label": "The timeline", "script": "give it", "text": "90 days"}]),
    ("timecode", 1.7, [{"type": "timecode", "y": 660, "label": "Day 1"}]),
    ("punch", 1.7, [{"type": "punch", "scale": 1.2}]),
    ("struck-icon", 2.0, [{"type": "struck-icon", "icons": [{"name": "Pills", "letters": "Rx"}, {"name": "Hats", "letters": "Ht"}]}]),
    ("comment-card", 1.7, [{"type": "comment-card", "user": "jake.rivera", "ago": "3h", "text": "Does this actually work or is it placebo?", "likes": 214}]),
    ("cta-card", 1.7, [{"type": "cta-card", "keyword": "Guide", "text": "Comment {keyword} and I'll send you the link"}]),
    ("image-card", 1.7, [{"type": "image-card", "src": SAMPLE_IMG, "caption": "The product · Sage", "y": 360, "width": 620}]),
    ("acronym", 2.7, [{"type": "acronym", "hold": 0.4, "items": [
        {"letter": "F", "word": "Fast", "at": 0.2}, {"letter": "A", "word": "Affordable", "at": 0.7},
        {"letter": "S", "word": "Simple", "at": 1.2}, {"letter": "T", "word": "Tough", "at": 1.7}]}]),
    ("color-chip", 1.5, [{"type": "color-chip", "text": "Sage", "color": "#9CB59A", "y": 960}]),
    ("setup-payoff", 2.2, [{"type": "setup-payoff", "setup": "one color got", "payoff": "7× more *views.*", "aside": "can you see why?", "y": 400}]),
    ("stat", 2.2, [{"type": "focus"}, {"type": "stat", "value": 200, "suffix": "K+", "label": "views in a week", "countAt": 0.2}]),
    ("kinetic", 2.4, [{"type": "kinetic", "text": "small words\n*one big word*", "y": 640}]),
    ("scene", 2.0, [{"type": "scene", "look": "blue"}]),
]
UGC_FX = [
    ("ugc-hook", 1.4, [{"type": "ugc-hook", "text": "ranking every\nwater bottle color 👀", "y": "16%"}]),
    ("ugc-pop", 1.4, [{"type": "ugc-pop", "text": "leak proof lid 🔒"}]),
    ("ugc-cta", 1.4, [{"type": "ugc-cta", "text": "tap the link to shop"}]),
    ("ugc-offer", 1.6, [{"type": "ugc-offer", "kicker": "This week", "was": "$109", "price": "$89", "sub": "Code DEMO20"}]),
    ("ugc-check", 2.2, [{"type": "ugc-check", "at": 0.1 + i * 0.45, "text": t, "y": f"{20 + i * 7}%"}
                        for i, t in enumerate(["leak proof", "keeps it cold", "fits a cup holder"])]),
    ("ugc-acronym", 2.6, [{"type": "ugc-acronym", "y": "15%", "x": "9%", "items": [
        {"letter": "F", "text": "fast", "at": 0.2}, {"letter": "A", "text": "affordable", "at": 0.7},
        {"letter": "S", "text": "simple setup", "at": 1.2}, {"letter": "T", "text": "tough build", "at": 1.7}]}]),
    ("ugc-tag", 2.2, [{"type": "ugc-tag", "y": "17%", "size": 88, "stagger": 0.15, "chips": [
        {"text": "WHAT", "color": "#111111"}, {"text": "YOUR", "color": "#F59AC0"}, {"text": "BOTTLE", "color": "#2340C8"},
        {"text": "COLOR", "color": "#6F3FC8"}, {"text": "SAYS", "color": "#FFD60A"}]}]),
    ("ugc-image", 1.7, [{"type": "ugc-image", "src": SAMPLE_IMG, "width": "100%", "y": "11%", "aspect": "1 / 1",
                         "title": "Feature card", "body": "A short line on what this feature does for you.",
                         "stats": [["3", "levels"], ["99%", "say it works"]]}]),
    ("punch-ugc", 1.6, [{"type": "punch", "scale": 1.45, "origin": "50% 20%"}]),
]
# Caption styles: one take each (a reel has one caption style). (thumb, mode, captions block)
CAPTION_SHOTS = [
    ("captions-classic", "brand", {"style": "classic", "maxWords": 4}),
    ("captions-word", "brand", {"style": "word"}),
    ("captions-yellow", "brand", {"style": "yellow"}),
    ("captions-sleek", "brand", {"style": "sleek"}),
    ("captions-sleek-word", "brand", {"style": "sleek-word"}),
    ("captions-ugc", "ugc", {}),
]

# Layouts need a whole reel built around them (split is set once for the reel). Add your own:
# (thumb, take, snap time, title, what it is), e.g. ("layout-split-tier", "my-tier-list", 20.0, "Split + tier board", "...")
LAYOUTS = []

# Section, thumb, name, mode ("brand" | "ugc"), one line on what it is / when to use it.
CATALOG = [
    ("Captions", "captions-sleek-word", "Sleek word (default)", "brand", "`style: \"sleek-word\"`. One word at a time, TikTok Sans Bold, white, no outline, soft shadow. Config `default_caption_style`."),
    ("Captions", "captions-sleek", "Sleek", "brand", "`style: \"sleek\"`. 3-word line that fills dim to white as each word is spoken."),
    ("Captions", "captions-word", "Word (minimal)", "brand", "`style: \"word\"`. One word at a time in --font-body, white, soft shadow."),
    ("Captions", "captions-yellow", "Yellow (minimal)", "brand", "`style: \"yellow\"`. 3 words, spoken word in TikTok yellow."),
    ("Captions", "captions-classic", "Classic", "brand", "`style: \"classic\"`. Up to 4 words, spoken word in --accent."),
    ("Captions", "captions-ugc", "UGC captions", "ugc", "One word at a time, UPPERCASE, heavy TikTok Sans, black outline. Default for client talking ads."),
    ("Titles & cards", "setup-payoff", "setup-payoff", "brand", "Hook and mid-video titles: small setup line, big payoff, small aside; *word* in the accent. Words blur in. `font` looks: helv (default), serif, sans, display, pair, pairmix, interblack, playmont, brand."),
    ("Titles & cards", "label-title", "label-title", "brand", "Small serif intro line, optional Lobster word, display caps in --accent with an --accent-2 echo."),
    ("Titles & cards", "title-card", "title-card", "brand", "Same lockup on a full-frame --slate card. Chapter breaks; hide captions under it."),
    ("Titles & cards", "stat", "stat", "brand", "Count-up number on its word (\"200K+\") with a label after it. Shown with `focus`."),
    ("Titles & cards", "kinetic", "kinetic", "brand", "Poster-style phrase: small words + one big glowing serif/caps word, each word on its spoken time."),
    ("Titles & cards", "cta-card", "cta-card", "brand", "Closing \"Comment KEYWORD\" box: --accent fill, --ink border, --accent-2 echo."),
    ("Titles & cards", "comment-card", "comment-card", "brand", "Instagram-style comment on a paper card. Answer a question someone asked."),
    ("Titles & cards", "image-card", "image-card", "brand", "Product still on a paper card with an --accent-2 border and a caption line."),
    ("Titles & cards", "color-chip", "color-chip", "brand", "Color name on a pill filled with that color. Tier lists, colorways."),
    ("Titles & cards", "struck-icon", "struck-icon", "brand", "App/icon tiles that pop in and get an --accent-2 strike. \"Stop using X\"."),
    ("Titles & cards", "acronym", "acronym", "brand", "Letter stack that fills one letter per word (F / A / S / T)."),
    ("Titles & cards", "timecode", "timecode", "brand", "Running HH:MM:SS:FF counter, seconds in --accent. Day-X series, speed claims."),
    ("Camera", "punch", "punch", "brand", "Hard punch-in (reads as a second angle) or a slow push with `push`."),
    ("Camera", "scene", "scene", "brand", "Mood-picture beat: shot graded to an emotion (blue, green, red, mono, warm, cold) with rays, orbit lines, stars, light leak."),
    ("Camera", "punch-ugc", "punch (UGC)", "ugc", "Same effect in UGC mode, here at 1.45x framed high."),
    ("Native text (UGC)", "ugc-hook", "ugc-hook", "ugc", "Hook in native TikTok text, two short lines. Also allowed in brand mode."),
    ("Native text (UGC)", "ugc-pop", "ugc-pop", "ugc", "Mid-video label or quip. Also allowed in brand mode."),
    ("Native text (UGC)", "ugc-cta", "ugc-cta", "ugc", "Closing call to action from the brief."),
    ("Native text (UGC)", "ugc-offer", "ugc-offer", "ugc", "Price box: kicker, struck old price, price, code."),
    ("Native text (UGC)", "ugc-check", "ugc-check", "ugc", "✅ checklist, one line per benefit as it's said."),
    ("Native text (UGC)", "ugc-acronym", "ugc-acronym", "ugc", "Native-text letter stack; each line pops in and stays."),
    ("Native text (UGC)", "ugc-tag", "ugc-tag", "ugc", "TikTok color-block chips, tilted pop. Word-by-word color titles."),
    ("Native text (UGC)", "ugc-image", "ugc-image", "ugc", "Feature card: image, title, body and stats."),
]

# Starter recipes: effect combos that work well together. thumb = a showcase thumb name.
PRESETS = [
    {"name": "Talking Head Explainer", "mode": "brand", "thumb": "setup-payoff",
     "recipe": ["captions: sleek-word or word", "setup-payoff hook", "punch-ins on key lines",
                "comment-card for a viewer question", "title-card at a chapter", "cta-card to close", "no music"]},
    {"name": "Product Story", "mode": "brand", "thumb": "image-card",
     "recipe": ["quote hook in setup-payoff", "punch on the punchline", "mid-video titles in helv", "B-roll of the product",
                "image-card of the exact product to close", "speed 1.2x"]},
    {"name": "Big Number", "mode": "brand", "thumb": "stat",
     "recipe": ["focus + stat on the number as it's said", "kinetic for the one line that matters", "scene beat for the low point"]},
    {"name": "UGC Talking Ad", "mode": "ugc", "thumb": "ugc-offer",
     "recipe": ["no grade", "one-word UGC captions", "separate hook take + alt hooks", "ugc-pop on features", "punch-ins",
                "ugc-offer then ugc-cta", "deliver main + alt hooks"]},
    {"name": "Color Says About You", "mode": "ugc", "thumb": "ugc-tag",
     "recipe": ["ugc-tag title, one color chip per word", "3-word yellow-highlight captions after the title", "one color per beat"]},
    {"name": "Acronym Reveal", "mode": "ugc", "thumb": "ugc-acronym",
     "recipe": ["punch on the hook", "ugc-acronym, one letter per feature", "no captions", "ugc-pop closer"]},
    {"name": "Benefit Checklist", "mode": "ugc", "thumb": "ugc-check",
     "recipe": ["ugc-pop for the flavor/variant", "ugc-check list filling in line by line", "B-roll of the product", "ugc-cta with the offer"]},
]


def sh(cmd, cwd=ROOT):
    subprocess.run([str(c) for c in cmd], check=True, cwd=cwd)


def to_thumb(src, name, at=None):
    """Any PNG/video frame -> thumbs/<name>.jpg at 360x640."""
    cmd = ["ffmpeg", "-v", "error", "-y"]
    if at is not None:
        cmd += ["-ss", str(at)]
    cmd += ["-i", str(src), "-frames:v", "1", "-vf", "scale=360:640:force_original_aspect_ratio=increase,crop=360:640", "-q:v", "3", str(THUMBS / f"{name}.jpg")]
    sh(cmd)


def snap_file(d, t):
    return d / f"at-{t:g}s.png"


def base_files(take, base):
    wd = rp.WORK / take
    if wd.exists():
        shutil.rmtree(wd)
    wd.mkdir(parents=True)
    for f in ("cut.mp4", "cut_words.json", "cut_map.json", "edl.json"):
        if (rp.WORK / base / f).exists():
            rp.link(rp.WORK / base / f, wd / f)
    return wd


def showcase(prefix, base, start, windows, style, room):
    """Lay the windows end to end from `start`, as many per take as the base cut has room for; captions off."""
    per = max(1, int(room // STEP))
    for k in range(0, len(windows), per):
        chunk = windows[k:k + per]
        take = f"{prefix}-{k // per + 1}"
        wd = base_files(take, base)
        effects, snaps = [], []
        for i, (name, snap, fx) in enumerate(chunk):
            t0 = start + i * STEP
            for e in fx:
                e = dict(e, at=round(t0 + e.get("at", 0.1), 3), until=round(t0 + e.get("until", STEP - 0.1), 3))
                for key in ("items",):
                    if key in e and all("at" in it for it in e[key]):
                        e[key] = [dict(it, at=round(t0 + it["at"], 3)) for it in e[key]]
                if "countAt" in e:
                    e["countAt"] = round(t0 + e["countAt"], 3)
                effects.append(e)
            snaps.append((name, round(t0 + snap, 3)))
        rp.save(wd / "reel.json", {"style": style, "captions": False, "effects": effects})
        comp = rp.build(take)
        out = wd / "snaps"
        rp.npx_hf("snapshot", comp, "--at", ",".join(str(t) for _, t in snaps), "-o", out, "--no-end", "--keep", "--timeout", "20000")
        for name, t in snaps:
            to_thumb(snap_file(out, t), name)


def caption_shots(base, start):
    for name, mode, cap in CAPTION_SHOTS:
        take = f"_menu-{name}"
        wd = base_files(take, base)
        rp.save(wd / "reel.json", {"style": mode, "captions": cap, "effects": []})
        comp = rp.build(take)
        t = round(start + 1.7, 3)
        rp.npx_hf("snapshot", comp, "--at", str(t), "-o", wd / "snaps", "--no-end", "--keep", "--timeout", "20000")
        to_thumb(snap_file(wd / "snaps", t), name)


def snap_real(name, take, t):
    if not (rp.WORK / take / "reel.json").exists():
        print(f"skip layout {name}: no work/{take}/reel.json", file=sys.stderr)
        return
    comp = rp.build(take)
    out = rp.WORK / take / "snaps-menu"
    if out.exists():
        shutil.rmtree(out)
    rp.npx_hf("snapshot", comp, "--at", str(t), "-o", out, "--no-end", "--keep", "--timeout", "20000")
    to_thumb(snap_file(out, t), name)


def grade_names():
    gd = ROOT / "effects" / "grades"
    return ["none"] + sorted({p.stem for p in gd.glob("*") if p.suffix in (".txt", ".cube")})


def grades(base, at):
    wd = rp.take_dir("_menu-grades")
    for name in grade_names():
        vf = "scale=1080:1920"
        if name != "none":
            vf += "," + rp.grade_chain(name, wd)
        tmp = wd / f"grade-{name}.png"
        sh(["ffmpeg", "-v", "error", "-y", "-ss", str(at), "-i", rp.WORK / base / "cut.mp4", "-frames:v", "1", "-vf", vf, tmp], cwd=wd)
        to_thumb(tmp, f"grade-{name}")


def snap_all(base, start):
    cut = rp.WORK / base / "cut.mp4"
    if not cut.exists():
        sys.exit(f"no work/{base}/cut.mp4: run `reel.py ingest/analyze/cut {base}` first (a 30s+ face-to-camera take works best)")
    room = float(rp.probe(cut)["duration"]) - start - 0.3
    if room < STEP:
        sys.exit(f"work/{base}/cut.mp4 is too short: need at least {start + STEP:.0f}s")
    if THUMBS.exists():
        shutil.rmtree(THUMBS)
    THUMBS.mkdir(parents=True)
    sample = ROOT / SAMPLE_IMG
    sample.parent.mkdir(parents=True, exist_ok=True)
    sh(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "color=c=0x5CC8FF:s=800x800", "-frames:v", "1", sample])
    showcase("_menu-brand", base, start, BRAND_FX, "brand", room)
    showcase("_menu-ugc", base, start, UGC_FX, "ugc", room)
    caption_shots(base, start)
    for name, take, t, _, _ in LAYOUTS:
        snap_real(name, take, t)
    grades(base, start + 1.0)


def slug(s):
    return "-".join("".join(c if c.isalnum() else " " for c in s.lower()).split())


def page():
    e = html.escape
    fx_json = {name: fx for name, _, fx in BRAND_FX + UGC_FX}

    def card(thumb, title, mode, body, extra=""):
        snippet = fx_json.get(thumb)
        code = ""
        if snippet:
            code = f'<details><summary>reel.json (times relative to the window)</summary><pre>{e(json.dumps(snippet, indent=1, ensure_ascii=False))}</pre></details>'
        return (f'<article class="card" data-mode="{mode}"><div class="shot"><img loading="lazy" src="thumbs/{thumb}.jpg" alt="{e(title)}"'
                f' onerror="this.parentNode.classList.add(\'missing\');this.remove()"><span>no still yet</span></div>'
                f'<div class="meta"><div class="row"><h3>{e(title)}</h3><span class="tag {mode}">{"Brand" if mode == "brand" else "UGC"}</span></div>'
                f'<p>{fmt(body)}</p>{extra}{code}</div></article>')

    sections = []
    presets = "".join(card(p["thumb"], p["name"], p["mode"], "",
                           "<ul>" + "".join(f"<li>{fmt(r)}</li>" for r in p["recipe"]) + "</ul>"
                           f'<p class="order">Order it: <code>preset: {e(p["name"])}</code></p>') for p in PRESETS)
    sections.append(("presets", "Starter recipes", "Effect combos that work together. Name one in the edit request and the storyboard starts from it.", presets))
    by = {}
    for sec, thumb, name, mode, body in CATALOG:
        by.setdefault(sec, []).append(card(thumb, name, mode, body))
    for sec, cards in by.items():
        sections.append((slug(sec), sec, "", "".join(cards)))
    if LAYOUTS:
        sections.append(("layouts", "Layouts", "Whole-frame arrangements, snapped from the reels that use them.",
                         "".join(card(n, t, "brand", d) for n, _, _, t, d in LAYOUTS)))
    sections.append(("grades", "Grades", "Same frame through each grade in effects/grades/ (.txt filter chains or .cube LUTs).",
                     "".join(card(f"grade-{n}", "No grade" if n == "none" else n, "ugc" if n == "none" else "brand",
                                  "Straight off the phone (UGC default)." if n == "none" else f"`--grade {n}`, or config `default_grade`.")
                             for n in grade_names())))

    nav = "".join(f'<a href="#{i}">{e(t)}</a>' for i, t, _, _ in sections)
    body = "".join(f'<section id="{i}"><h2>{e(t)}</h2>{f"<p class=sub>{e(s)}</p>" if s else ""}<div class="grid">{c}</div></section>'
                   for i, t, s, c in sections)
    return TEMPLATE.replace("{{nav}}", nav).replace("{{body}}", body)


def fmt(s):
    """Escape, then turn `code` spans into <code>."""
    parts = html.escape(s).split("`")
    return "".join(f"<code>{p}</code>" if i % 2 else p for i, p in enumerate(parts))


TEMPLATE = """<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Style Menu</title>
<style>
:root{--bg:#F5F5F2;--card:#FFFFFF;--ink:#1A1A1A;--muted:#666660;--line:#E2E2DC;--hi:#5CC8FF;--slate:#2C3540}
@media (prefers-color-scheme:dark){:root{--bg:#15171B;--card:#1E2127;--ink:#F1F1EE;--muted:#A0A09A;--line:#2D3138}}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--ink);font:15px/1.45 -apple-system,BlinkMacSystemFont,Inter,sans-serif}
header{position:sticky;top:0;z-index:2;background:var(--bg);border-bottom:1px solid var(--line);padding:16px 24px 12px}
h1{margin:0 0 4px;font:700 28px/1.1 -apple-system,BlinkMacSystemFont,Inter,sans-serif}h1 span{color:var(--hi)}
.intro{margin:0 0 10px;color:var(--muted);max-width:760px}
nav{display:flex;flex-wrap:wrap;gap:6px;align-items:center}
nav a{color:var(--ink);text-decoration:none;padding:4px 10px;border:1px solid var(--line);border-radius:999px;font-size:13px}
nav a:hover{border-color:var(--hi)}
.filter{margin-left:auto;display:flex;gap:4px}.filter button{font:inherit;font-size:13px;padding:4px 10px;border-radius:999px;border:1px solid var(--line);background:none;color:var(--ink);cursor:pointer}
.filter button.on{background:var(--ink);color:var(--bg)}
main{padding:8px 24px 64px}section{padding-top:20px}h2{font:700 22px -apple-system,BlinkMacSystemFont,Inter,sans-serif;margin:0 0 2px}.sub{margin:0 0 12px;color:var(--muted)}
.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(220px,1fr));gap:16px;margin-top:10px}
.card{background:var(--card);border:1px solid var(--line);border-radius:12px;overflow:hidden;display:flex;flex-direction:column}
.shot{position:relative;aspect-ratio:9/16;background:#000}.shot img{width:100%;height:100%;object-fit:cover;display:block;cursor:zoom-in}
.shot span{display:none}.shot.missing{background:repeating-linear-gradient(135deg,var(--line) 0 12px,transparent 12px 24px);display:flex;align-items:center;justify-content:center}
.shot.missing span{display:block;color:var(--muted);font-size:13px;background:var(--card);padding:4px 10px;border-radius:999px}
.meta{padding:10px 12px 12px}.row{display:flex;flex-wrap:wrap;justify-content:space-between;gap:4px 8px;align-items:baseline}
h3{margin:0;font-size:15px}.meta p{margin:6px 0 0;color:var(--muted);font-size:13px}.meta p:empty{display:none}
.tag{font-size:11px;padding:1px 7px;border-radius:999px;white-space:nowrap}.tag.brand{background:var(--hi);color:#1A1A1A}.tag.ugc{background:var(--slate);color:#fff}
ul{margin:8px 0 0;padding-left:18px;font-size:13px}li{margin:2px 0}.order{color:var(--ink)!important}
code{font:12px ui-monospace,Menlo,monospace;background:var(--line);padding:1px 4px;border-radius:4px}
details{margin-top:8px;font-size:12px}summary{cursor:pointer;color:var(--muted)}pre{white-space:pre-wrap;word-break:break-word;font:11px/1.35 ui-monospace,Menlo,monospace;background:var(--bg);padding:8px;border-radius:6px;max-height:240px;overflow:auto}
.card.hide{display:none}
#zoom{position:fixed;inset:0;background:rgba(0,0,0,.85);display:none;align-items:center;justify-content:center;z-index:5;cursor:zoom-out}#zoom img{max-height:94vh;max-width:94vw;border-radius:10px}
@media (max-width:600px){header{position:static}h1{font-size:24px}header,main{padding-left:16px;padding-right:16px}.grid{grid-template-columns:repeat(2,1fr);gap:10px}.filter{margin-left:0}}
</style></head><body>
<header><h1>Reel Kit <span>Style Menu</span></h1>
<p class="intro">Every effect, caption style and grade the pipeline can build, plus starter recipes. Order from it: "preset: Talking Head Explainer, but with ugc-check". The stills are made from your own footage and <code>brand-kit/tokens.css</code>: run <code>python3 scripts/style_menu.py --base &lt;take&gt;</code> (any take you've already cut) to make or refresh them.</p>
<nav>{{nav}}<div class="filter"><button class="on" data-f="all">All</button><button data-f="brand">Brand</button><button data-f="ugc">UGC</button></div></nav></header>
<main>{{body}}</main><div id="zoom"><img alt=""></div>
<script>
const z=document.getElementById('zoom');
document.querySelectorAll('.card img').forEach(i=>i.onclick=()=>{z.firstChild.src=i.src;z.style.display='flex'});
z.onclick=()=>z.style.display='none';
document.querySelectorAll('.filter button').forEach(b=>b.onclick=()=>{
 document.querySelectorAll('.filter button').forEach(x=>x.classList.toggle('on',x===b));
 document.querySelectorAll('.card').forEach(c=>c.classList.toggle('hide',b.dataset.f!=='all'&&c.dataset.mode!==b.dataset.f));
 try{localStorage.setItem('menu-filter',b.dataset.f)}catch(e){}});
try{const f=localStorage.getItem('menu-filter');f&&document.querySelector(`[data-f="${f}"]`)?.click()}catch(e){}
</script></body></html>
"""


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--base", help="a take you've already cut (work/<take>/cut.mp4); required unless --no-snap")
    p.add_argument("--start", type=float, default=2.0, help="seconds into the base cut where face-to-camera talk starts (default 2)")
    p.add_argument("--no-snap", action="store_true", help="only rewrite the page")
    a = p.parse_args()
    if not a.no_snap:
        if not a.base:
            p.error("--base <take> is required to make stills (or pass --no-snap to only rewrite the page)")
        snap_all(a.base, a.start)
    MENU.mkdir(parents=True, exist_ok=True)
    (MENU / "index.html").write_text(page())
    print(f"wrote {(MENU / 'index.html').relative_to(ROOT)}")


if __name__ == "__main__":
    main()
