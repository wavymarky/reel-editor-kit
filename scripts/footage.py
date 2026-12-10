#!/usr/bin/env python3
"""Searchable index of old footage: what was said (whisper.cpp) + which product is on screen (CLIP).

Needs its own Python env with osxphotos, open_clip_torch, torch and Pillow (macOS; Photos access via osxphotos), e.g.
  python3 -m venv tools/footage-env && tools/footage-env/bin/pip install osxphotos open_clip_torch torch pillow
  tools/footage-env/bin/python scripts/footage.py <command>

Products: one folder of reference images per product in assets/footage-refs/<product>/ (a few dozen clear shots each),
plus assets/footage-refs/none/ (frames with no product, including look-alikes). The folder names are the products.

  refs                         embed assets/footage-refs/<product>/* (rerun after adding reference images)
  scan [--limit N] [--since YYYY-MM-DD] [--until ...] [--download]
                               index Photos library videos, newest first; already-indexed ones are skipped.
                               iCloud-only originals are skipped unless --download.
  scan-files PATH...           index local video files/folders (raw/, broll/, ...)
  search [TEXT] [--product P] [--since D] [--until D] [--limit N]
                               TEXT matches the transcripts (FTS: words, "exact phrase", lock*)
  look "DESCRIPTION" | --like ID@SEC  [--product P] [--since D] [--limit N] [--sheet]
                               B-roll search by what's on screen; --sheet writes a contact sheet of the hits
  show ID                      transcript + product timeline for one video
  export ID... [--to DIR]      copy originals out of Photos (default broll/)
  stats

Photos access needs Full Disk Access for the app running this (System Settings > Privacy & Security).
"""
import argparse
import hashlib
import json
import re
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
WD = ROOT / "work/footage-index"
DB = WD / "index.db"
REFS_DIR = ROOT / "assets/footage-refs"
REFS = WD / "refs.pt"
THUMBS = WD / "thumbs"  # one small jpg per sampled frame, so results can be reviewed without re-downloading
WHISPER = ROOT / "tools/whisper.cpp/build/bin/whisper-cli"
MODEL = ROOT / "models/ggml-large-v3-turbo.bin"
OSXPHOTOS = [sys.executable, "-m", "osxphotos"]  # osxphotos installed in the env running this script
VIDEO_EXT = {".mov", ".mp4", ".m4v", ".mkv", ".avi", ".webm"}
CLIP_ARCH, CLIP_WEIGHTS = "ViT-L-14", "laion2b_s32b_b82k"
# One folder each in assets/footage-refs; "none" = frames with no product (incl. look-alikes).
PRODUCTS = sorted(p.name for p in REFS_DIR.iterdir() if p.is_dir() and p.name != "none") if REFS_DIR.is_dir() else []
CLASSES = PRODUCTS + ["none"]
NAMES = {p: p.replace("-", " ").replace("_", " ") for p in PRODUCTS}
FRAME_EVERY = 2.0      # seconds between sampled frames
MAX_FRAMES = 120
MIN_PROB = 0.6         # classifier confidence for a frame to count as showing a product
EXPORT_NAME = re.compile(r"_1080_share|_9x16|_hook-|_main\.", re.I)
MIN_FREE_GB = 15  # scan --download stops below this
SCAN_SINCE = None  # e.g. "2025-01-01": default --since for scan, to skip footage older than your content


def log(*a):
    print(*a, file=sys.stderr, flush=True)


def db():
    WD.mkdir(parents=True, exist_ok=True)
    c = sqlite3.connect(DB)
    c.executescript("""
    CREATE TABLE IF NOT EXISTS videos(id TEXT PRIMARY KEY, source TEXT, path TEXT, filename TEXT, date TEXT,
        duration REAL, place TEXT, albums TEXT, labels TEXT, status TEXT, indexed_at TEXT);
    CREATE TABLE IF NOT EXISTS segments(id TEXT, start REAL, end REAL, text TEXT);
    CREATE VIRTUAL TABLE IF NOT EXISTS seg_fts USING fts5(text, id UNINDEXED, start UNINDEXED, tokenize='porter');
    CREATE TABLE IF NOT EXISTS frames(id TEXT, t REAL, product TEXT, score REAL, emb BLOB, thumb TEXT);
    CREATE TABLE IF NOT EXISTS products(id TEXT, product TEXT, seconds REAL, best_t REAL, score REAL);
    """)
    return c


# ---------- CLIP ----------
_clip = None


def clip():
    global _clip
    if _clip is None:
        import open_clip
        import torch
        dev = "mps" if torch.backends.mps.is_available() else "cpu"
        model, _, pre = open_clip.create_model_and_transforms(CLIP_ARCH, pretrained=CLIP_WEIGHTS, device=dev)
        model.eval()
        _clip = (model, pre, open_clip.get_tokenizer(CLIP_ARCH), dev, torch)
    return _clip


def embed_images(paths):
    from PIL import Image
    model, pre, _, dev, torch = clip()
    out = []
    for i in range(0, len(paths), 32):
        batch = torch.stack([pre(Image.open(p).convert("RGB")) for p in paths[i:i + 32]]).to(dev)
        with torch.no_grad():
            e = model.encode_image(batch).float()
        out.append(e / e.norm(dim=-1, keepdim=True))
    return torch.cat(out).cpu()


def cmd_refs(_):
    """Embed the reference folders and fit a linear classifier (one class per product folder + none) on top of CLIP."""
    if not PRODUCTS:
        sys.exit("no product folders in assets/footage-refs/ (add assets/footage-refs/<product>/ and .../none/ with reference images)")
    _, _, _, _, torch = clip()
    xs, ys = [], []
    for k, name in enumerate(CLASSES):
        imgs = sorted(p for p in (REFS_DIR / name).iterdir() if p.suffix.lower() in {".jpg", ".jpeg", ".png"})
        xs.append(embed_images(imgs))
        ys += [k] * len(imgs)
        log(f"{name}: {len(imgs)} images")
    x, y = torch.cat(xs), torch.tensor(ys)
    counts = torch.bincount(y, minlength=len(CLASSES)).float()
    head = torch.nn.Linear(x.shape[1], len(CLASSES))
    opt = torch.optim.AdamW(head.parameters(), lr=1e-2, weight_decay=1e-3)
    loss_fn = torch.nn.CrossEntropyLoss(weight=counts.sum() / (len(CLASSES) * counts))  # small folders count as much
    for _ in range(300):
        opt.zero_grad()
        loss = loss_fn(head(x * 10), y)
        loss.backward()
        opt.step()
    acc = (head(x * 10).argmax(1) == y).float().mean()
    log(f"train accuracy {acc:.1%}")
    torch.save(head.state_dict(), REFS)


def load_refs():
    _, _, _, _, torch = clip()
    if not REFS.exists():
        cmd_refs(None)
    head = torch.nn.Linear(768, len(CLASSES))
    head.load_state_dict(torch.load(REFS))
    return head


def classify(emb, head):
    """Per frame: (product or None, confidence)."""
    import torch
    with torch.no_grad():
        prob = head(emb * 10).softmax(1)
    best, idx = prob.max(1)
    return [(CLASSES[i] if CLASSES[i] != "none" and b >= MIN_PROB else None, float(b))
            for b, i in zip(best.tolist(), idx.tolist())]


# ---------- media ----------
def probe(path):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration:stream=codec_type",
                        "-of", "json", str(path)], capture_output=True, text=True)
    j = json.loads(r.stdout or "{}")
    return float(j.get("format", {}).get("duration", 0) or 0), any(s.get("codec_type") == "audio" for s in j.get("streams", []))


def transcribe(path, tmp):
    wav = tmp / "a.wav"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(path), "-vn", "-ac", "1", "-ar", "16000", str(wav)], check=True)
    base = tmp / "a"
    subprocess.run([WHISPER, "-m", MODEL, "-f", wav, "-l", "en", "-ojf", "-of", base, "-np", "-sns"],
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=True)
    segs = []
    for s in json.loads((tmp / "a.json").read_text())["transcription"]:
        text = s["text"].strip()
        toks = [t for t in s.get("tokens", []) if not t["text"].startswith("[_")]
        p = sum(t["p"] for t in toks) / len(toks) if toks else 0
        if text and p >= 0.45:  # drops whisper's "Thank you." hallucinations over music/silence
            segs.append((s["offsets"]["from"] / 1000, s["offsets"]["to"] / 1000, text))
    return segs


def frames(path, dur, tmp):
    step = max(FRAME_EVERY, dur / MAX_FRAMES)
    fd = tmp / "f"
    fd.mkdir()
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(path), "-vf", f"fps=1/{step},scale=336:-2",
                    str(fd / "%04d.jpg")], check=True)
    imgs = sorted(fd.glob("*.jpg"))
    return [(i * step + step / 2, p) for i, p in enumerate(imgs)]


def index_one(c, vid, path, meta, refs):
    dur, has_audio = probe(path)
    with tempfile.TemporaryDirectory(dir=WD) as t:
        tmp = Path(t)
        segs = transcribe(path, tmp) if has_audio else []
        fr = frames(path, dur, tmp)
        emb = embed_images([p for _, p in fr]) if fr else None
        labels = classify(emb, refs) if fr else []
        from PIL import Image
        td = THUMBS / vid
        shutil.rmtree(td, ignore_errors=True)
        td.mkdir(parents=True)
        thumbs = []
        for i, (_, p) in enumerate(fr):
            im = Image.open(p)
            im.thumbnail((200, 200))
            im.save(td / f"{i:04d}.jpg", quality=80)
            thumbs.append(str((td / f"{i:04d}.jpg").relative_to(WD)))
    c.execute("DELETE FROM segments WHERE id=?", (vid,))
    c.execute("DELETE FROM seg_fts WHERE id=?", (vid,))
    c.execute("DELETE FROM frames WHERE id=?", (vid,))
    c.execute("DELETE FROM products WHERE id=?", (vid,))
    for a, b, text in segs:
        c.execute("INSERT INTO segments VALUES(?,?,?,?)", (vid, a, b, text))
        c.execute("INSERT INTO seg_fts VALUES(?,?,?)", (text, vid, a))
    step = fr[1][0] - fr[0][0] if len(fr) > 1 else FRAME_EVERY
    for (tt, _), (prod, score), e, th in zip(fr, labels, emb if fr else [], thumbs):
        c.execute("INSERT INTO frames VALUES(?,?,?,?,?,?)",
                  (vid, tt, prod, score, e.half().numpy().tobytes(), th))
    for p in PRODUCTS:
        hits = [(s, tt) for (tt, _), (prod, s) in zip(fr, labels) if prod == p]
        # One stray frame is usually a false match; need 2, or 1 in a very short clip.
        if len(hits) >= 2 or (hits and len(fr) <= 3):
            s, tt = max(hits)
            c.execute("INSERT INTO products VALUES(?,?,?,?,?)", (vid, p, len(hits) * step, tt, s))
    c.execute("INSERT OR REPLACE INTO videos VALUES(?,?,?,?,?,?,?,?,?,?,?)",
              (vid, meta["source"], str(path) if meta["source"] == "file" else None, meta["filename"], meta["date"],
               dur, meta.get("place"), meta.get("albums"), meta.get("labels"), "ok", time.strftime("%Y-%m-%d %H:%M")))
    c.commit()
    found = [NAMES.get(r[0], r[0]) for r in c.execute("SELECT product FROM products WHERE id=?", (vid,))]
    log(f"  {meta['filename']}  {dur:.0f}s  {len(segs)} lines  {', '.join(found) or 'no product'}")


# ---------- commands ----------
def cmd_scan(a):
    import osxphotos
    c = db()
    refs = load_refs()
    kw = {"movies": True, "images": False}
    if a.since:
        kw["from_date"] = __import__("datetime").datetime.fromisoformat(a.since)
    if a.until:
        kw["to_date"] = __import__("datetime").datetime.fromisoformat(a.until)
    log("reading Photos library…")
    vids = sorted(osxphotos.PhotosDB().photos(**kw), key=lambda p: p.date, reverse=True)
    if not a.include_exports:  # our own finished reels saved back to Photos aren't footage
        vids = [p for p in vids if not EXPORT_NAME.search(p.original_filename)]
    done = {r[0] for r in c.execute("SELECT id FROM videos WHERE status='ok'")}
    todo = [p for p in vids if p.uuid not in done][:a.limit]
    log(f"{len(vids)} videos in range, {len(vids) - len([p for p in vids if p.uuid not in done])} already indexed, doing {len(todo)}")
    cache = WD / "cache"
    for n, p in enumerate(todo, 1):
        meta = {"source": "photos", "filename": p.original_filename, "date": p.date.isoformat(timespec="seconds"),
                "place": p.place.name if p.place else None, "albums": ", ".join(p.albums), "labels": ", ".join(p.labels)}
        log(f"[{n}/{len(todo)}] {p.date:%Y-%m-%d} {p.original_filename}")
        path, tmp = p.path, None
        if not path or not Path(path).exists():
            if not a.download:
                c.execute("INSERT OR REPLACE INTO videos(id, source, filename, date, status) VALUES(?,?,?,?,?)",
                          (p.uuid, "photos", p.original_filename, meta["date"], "icloud"))
                c.commit()
                log("  in iCloud only, skipped (use --download)")
                continue
            # Photos keeps each original it downloads, so stop before the disk fills (downloads silently hang then).
            free_gb = shutil.disk_usage(Path.home()).free / 1e9
            if free_gb < MIN_FREE_GB:
                log(f"only {free_gb:.0f} GB free, stopping downloads; free up space and rerun to continue")
                break
            # Fresh folder per download: a leftover export db makes osxphotos stop at a y/N prompt.
            tmp = cache / p.uuid
            shutil.rmtree(tmp, ignore_errors=True)
            tmp.mkdir(parents=True)
            t0 = time.time()
            try:
                r = subprocess.run([*OSXPHOTOS, "export", tmp, "--uuid", p.uuid, "--download-missing",
                                    "--skip-live", "--skip-edited"], stdin=subprocess.DEVNULL, capture_output=True,
                                   text=True, timeout=300)
            except subprocess.TimeoutExpired:
                r = subprocess.CompletedProcess([], 1, "", "timed out")
            got = [f for f in tmp.iterdir() if f.suffix.lower() in VIDEO_EXT]
            if not got:
                log("  download failed, skipped: " + (r.stderr or r.stdout).strip().splitlines()[-1:][0] if (r.stderr or r.stdout).strip() else "  download failed, skipped")
                shutil.rmtree(tmp, ignore_errors=True)
                continue
            log(f"  downloaded in {time.time() - t0:.0f}s")
            path = got[0]
        try:
            index_one(c, p.uuid, Path(path), meta, refs)
        except subprocess.CalledProcessError as e:
            log(f"  failed: {e}")
        finally:
            if tmp:
                shutil.rmtree(tmp, ignore_errors=True)


def cmd_scan_files(a):
    c = db()
    refs = load_refs()
    files = []
    for x in a.paths:
        x = Path(x).resolve()
        files += sorted(f for f in x.rglob("*") if f.suffix.lower() in VIDEO_EXT) if x.is_dir() else [x]
    for n, f in enumerate(files, 1):
        vid = "f_" + hashlib.sha1(str(f).encode()).hexdigest()[:12]
        rel = f.relative_to(ROOT) if f.is_relative_to(ROOT) else f
        log(f"[{n}/{len(files)}] {rel}")
        meta = {"source": "file", "filename": str(rel),
                "date": time.strftime("%Y-%m-%dT%H:%M:%S", time.localtime(f.stat().st_mtime))}
        try:
            index_one(c, vid, f, meta, refs)
        except subprocess.CalledProcessError as e:
            log(f"  failed: {e}")


def fmt_t(s):
    return f"{int(s // 60)}:{int(s % 60):02d}"


def filters(a):
    where, args = ["v.status='ok'"], []
    if a.since:
        where.append("v.date >= ?"); args.append(a.since)
    if a.until:
        where.append("v.date <= ?"); args.append(a.until + "T23:59:59")
    if a.product:
        where.append("EXISTS(SELECT 1 FROM products p WHERE p.id=v.id AND p.product=?)"); args.append(a.product)
    return where, args


def cmd_search(a):
    c = db()
    where, args = filters(a)
    hits = {}
    if a.text:
        q = f"SELECT s.id, s.start, snippet(seg_fts, 0, '[', ']', '…', 12) FROM seg_fts s JOIN videos v ON v.id=s.id " \
            f"WHERE seg_fts MATCH ? AND {' AND '.join(where)} ORDER BY rank"
        for vid, st, snip in c.execute(q, [a.text] + args):
            hits.setdefault(vid, []).append(f"{fmt_t(st)} {snip}")
        ids = list(hits)
    else:
        ids = [r[0] for r in c.execute(f"SELECT v.id FROM videos v WHERE {' AND '.join(where)} ORDER BY v.date DESC", args)]
    if not ids:
        print("no matches")
        return
    for vid in ids[:a.limit]:
        _, src, path, fn, date, dur = c.execute("SELECT id, source, path, filename, date, duration FROM videos WHERE id=?", (vid,)).fetchone()[:6]
        prods = ", ".join(f"{NAMES.get(p, p)} {sec:.0f}s (best {fmt_t(bt)})" for p, sec, bt in
                          c.execute("SELECT product, seconds, best_t FROM products WHERE id=? ORDER BY seconds DESC", (vid,)))
        print(f"{vid}  {date[:10]}  {fn}  {dur:.0f}s" + (f"  | {prods}" if prods else ""))
        for line in hits.get(vid, [])[:3]:
            print(f"    {line}")
    if len(ids) > a.limit:
        print(f"…and {len(ids) - a.limit} more (--limit)")


def embed_text(texts):
    model, _, tok, dev, torch = clip()
    with torch.no_grad():
        e = model.encode_text(tok(texts).to(dev)).float()
    return (e / e.norm(dim=-1, keepdim=True)).cpu()


def cmd_look(a):
    """Visual search: rank videos by their best-matching frame for a description (or for a frame given by --like)."""
    import numpy as np
    c = db()
    where, args = filters(a)
    rows = c.execute(f"SELECT f.id, f.t, f.emb, f.thumb FROM frames f JOIN videos v ON v.id=f.id "
                     f"WHERE f.emb IS NOT NULL AND {' AND '.join(where)}", args).fetchall()
    if not rows:
        sys.exit("nothing indexed with frame fingerprints yet")
    E = np.stack([np.frombuffer(r[2], dtype=np.float16) for r in rows]).astype(np.float32)
    if a.like:
        vid, _, t = a.like.partition("@")
        t = float(t or 0)
        q = min((r for r in rows if r[0] == vid), key=lambda r: abs(r[1] - t), default=None)
        if q is None:
            sys.exit("unknown id for --like")
        q = np.frombuffer(q[2], dtype=np.float16).astype(np.float32)
    else:
        q = embed_text([f"a photo of {a.text}"])[0].numpy()
    sims = E @ q
    best = {}
    for i, r in enumerate(rows):
        if r[0] != (a.like or "").partition("@")[0] and sims[i] > best.get(r[0], (-1,))[0]:
            best[r[0]] = (float(sims[i]), r[1], r[3])
    durs = dict(c.execute("SELECT id, duration FROM videos"))
    ranked, seen = [], set()
    for vid, b in sorted(best.items(), key=lambda kv: -kv[1][0]):
        key = (round(durs[vid] or 0, 1), b[1], round(b[0], 3))  # the same clip copied into several folders
        if key not in seen:
            seen.add(key)
            ranked.append((vid, b))
        if len(ranked) == a.limit:
            break
    for n, (vid, (s, t, _)) in enumerate(ranked, 1):
        fn, date, dur = c.execute("SELECT filename, date, duration FROM videos WHERE id=?", (vid,)).fetchone()
        # Where else in the clip it matches about as well: the usable stretch for this shot.
        ts = sorted(r[1] for i, r in enumerate(rows) if r[0] == vid and sims[i] >= s - 0.015)
        span = f"{fmt_t(ts[0])}-{fmt_t(ts[-1])}" if len(ts) > 1 else fmt_t(t)
        print(f"{n:2d}. {vid}  {date[:10]}  {fn}  {dur:.0f}s  best {fmt_t(t)}  matches {span}  ({s:.3f})")
    if a.sheet:
        sheet(ranked, WD / "look.jpg")
        print(f"contact sheet: {WD / 'look.jpg'}")


def sheet(ranked, out, cols=5):
    from PIL import Image, ImageDraw
    tiles = [Image.open(WD / th) for _, (_, _, th) in ranked]
    w, h = 200, max(t.height for t in tiles)
    img = Image.new("RGB", (cols * w, -(-len(tiles) // cols) * (h + 18)), "white")
    d = ImageDraw.Draw(img)
    for n, (tile, (vid, (_, t, _))) in enumerate(zip(tiles, ranked)):
        x, y = n % cols * w, n // cols * (h + 18)
        img.paste(tile, (x + (w - tile.width) // 2, y))
        d.text((x + 4, y + h + 3), f"{n + 1}. {fmt_t(t)}", fill="black")
    img.save(out, quality=88)


def cmd_show(a):
    c = db()
    row = c.execute("SELECT filename, date, duration, place, albums, labels FROM videos WHERE id=?", (a.id,)).fetchone()
    if not row:
        sys.exit("unknown id")
    print(f"{row[0]}  {row[1]}  {row[2]:.0f}s  place={row[3]}  albums={row[4]}\nPhotos labels: {row[5]}")
    keys = {p: str(i + 1) if len(PRODUCTS) > 1 else "#" for i, p in enumerate(PRODUCTS)}
    tl = "".join(keys.get(p, "·") for p, in c.execute("SELECT product FROM frames WHERE id=? ORDER BY t", (a.id,)))
    legend = " ".join(f"{k}={NAMES[p]}" for p, k in keys.items())
    print(f"product timeline (one char per frame, {legend}): {tl}")
    for st, en, text in c.execute("SELECT start, end, text FROM segments WHERE id=? ORDER BY start", (a.id,)):
        print(f"  {fmt_t(st)}  {text}")


def cmd_export(a):
    to = (ROOT / a.to).resolve()
    to.mkdir(parents=True, exist_ok=True)
    c = db()
    for vid in a.ids:
        row = c.execute("SELECT source, path FROM videos WHERE id=?", (vid,)).fetchone()
        if row and row[0] == "file":
            shutil.copy2(row[1], to)
            continue
        subprocess.run([*OSXPHOTOS, "export", to, "--uuid", vid, "--download-missing", "--skip-live", "--skip-edited",
                        "--update", "--exportdb", WD / "export.db"], stdin=subprocess.DEVNULL, check=True)
    print(f"exported {len(a.ids)} to {to.relative_to(ROOT) if to.is_relative_to(ROOT) else to}")


def cmd_stats(_):
    c = db()
    for st, n in c.execute("SELECT status, count(*) FROM videos GROUP BY status"):
        print(f"{st}: {n}")
    for p, n in c.execute("SELECT product, count(*) FROM products GROUP BY product"):
        print(f"{NAMES.get(p, p)}: {n} videos")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("refs").set_defaults(fn=cmd_refs)
    s = sub.add_parser("scan"); s.set_defaults(fn=cmd_scan)
    s.add_argument("--limit", type=int, default=50); s.add_argument("--since", default=SCAN_SINCE)
    s.add_argument("--until"); s.add_argument("--download", action="store_true")
    s.add_argument("--include-exports", action="store_true", help="also index finished exports (*_1080_share, *_9x16, …)")
    s = sub.add_parser("scan-files"); s.set_defaults(fn=cmd_scan_files); s.add_argument("paths", nargs="+")
    s = sub.add_parser("search"); s.set_defaults(fn=cmd_search)
    s.add_argument("text", nargs="?"); s.add_argument("--product", choices=PRODUCTS)
    s.add_argument("--since"); s.add_argument("--until"); s.add_argument("--limit", type=int, default=20)
    s = sub.add_parser("look"); s.set_defaults(fn=cmd_look)
    s.add_argument("text", nargs="?"); s.add_argument("--like", help="ID@seconds: shots that look like this frame")
    s.add_argument("--product", choices=PRODUCTS); s.add_argument("--since"); s.add_argument("--until")
    s.add_argument("--limit", type=int, default=15); s.add_argument("--sheet", action="store_true")
    s = sub.add_parser("show"); s.set_defaults(fn=cmd_show); s.add_argument("id")
    s = sub.add_parser("export"); s.set_defaults(fn=cmd_export); s.add_argument("ids", nargs="+"); s.add_argument("--to", default="broll")
    sub.add_parser("stats").set_defaults(fn=cmd_stats)
    a = ap.parse_args()
    a.fn(a)


if __name__ == "__main__":
    main()
