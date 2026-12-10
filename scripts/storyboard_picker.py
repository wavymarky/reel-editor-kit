#!/usr/bin/env python3
"""Storyboard picker: turn a storyboard's per-line visual options into one page where you click the option you want
for each scene and type a note under it. The picks and notes live in the published page's db (collection "picks",
one doc per scene id: {choice, note}), which Claude reads back with ArtifactData before building.

    python3 scripts/storyboard_picker.py <take>      # reads work/<take>/picker.json -> work/<take>/picker/

picker.json:
    {"title": "Alarm clock pilot", "take": "alarm-pilot",
     "scenes": [{"id": "s1", "time": "0:08–0:12", "line": "I've set five alarms…",
                 "options": [{"key": "B", "name": "Board", "desc": "Phone with alarms + missed meeting",
                              "cost": "free", "img": "path/to/still.jpg"},
                             {"key": "AI", "name": "AI clip", "idea": "Guy asleep at dawn, phone buzzing", "cost": "≈11 credits", "credits": 11}]}]}
    An option with "video" (plus optional "from"/"len" seconds) plays that clip as a muted loop ("sound": true: with audio and controls); one without "img" or
    "video" shows as an idea card (words only): AI options start that way so nothing is spent until one is picked.
Then publish work/<take>/picker/index.html with its thumbs/ as `files` and capabilities {db: {}, user: {}, comments: {}}
(comments lets "Done picking" send the picks straight to the Claude session watching the page).
"""
import html
import json
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

PAGE = r"""<title>{title}</title>
<meta name="claude:viewport-fit-sides" content="cover">
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Instrument+Serif:ital@0;1&display=swap">
<style>
/* Layout: one column of scenes; each scene = its line, a row of option stills to click, a note box under it. */
:root {
  --bg: #F3F1EC; --panel: #FFFFFF; --ink: #17191E; --muted: #6B6A66; --line: #DEDAD2;
  --accent: #FFB817; --accent-ink: #17191E; --pick: #1F7A4D;
  --sans: "Helvetica Neue", Helvetica, Arial, sans-serif; --serif: "Instrument Serif", Georgia, serif;
}
@media (prefers-color-scheme: dark) { :root:not([data-theme="light"]) {
  --bg: #15171B; --panel: #1E2127; --ink: #F2EFE8; --muted: #A09C94; --line: #2E323A; --accent: #FFB817; --accent-ink: #17191E; --pick: #4FD08C; color-scheme: dark } }
:root[data-theme="dark"] { --bg: #15171B; --panel: #1E2127; --ink: #F2EFE8; --muted: #A09C94; --line: #2E323A; --accent: #FFB817; --accent-ink: #17191E; --pick: #4FD08C; color-scheme: dark }
* { box-sizing: border-box; }
body { background: var(--bg); color: var(--ink); font: 15px/1.45 var(--sans); }
.wrap { max-width: 1180px; margin: 0 auto; padding-block: 28px 80px;
  padding-left: max(16px, env(safe-area-inset-left, 0px)); padding-right: max(16px, env(safe-area-inset-right, 0px)); }
header { display: flex; flex-wrap: wrap; align-items: end; justify-content: space-between; gap: 12px 24px; margin-bottom: 22px; }
h1 { margin: 0; font: 700 30px/1.05 var(--sans); letter-spacing: -0.03em; text-wrap: balance; }
h1 em { font: italic 400 1.15em var(--serif); color: var(--ink); }
.sub { margin: 6px 0 0; color: var(--muted); max-width: 60ch; }
.status { display: flex; gap: 10px; align-items: center; flex-wrap: wrap; }
.chip { padding: 6px 12px; border-radius: 999px; border: 1px solid var(--line); background: var(--panel); font-size: 13px; font-variant-numeric: tabular-nums; }
.chip.save { color: var(--muted); }
.legend { display: flex; flex-wrap: wrap; gap: 8px 18px; margin: 0 0 18px; color: var(--muted); font-size: 13px; }
.legend b { display: inline-grid; place-items: center; min-width: 26px; height: 22px; padding: 0 6px; border-radius: 6px; background: var(--accent); color: var(--accent-ink); font-size: 12px; margin-right: 6px; }
.scene { background: var(--panel); border: 1px solid var(--line); border-radius: 16px; padding: 18px; margin-bottom: 16px; }
.scene-head { display: flex; gap: 14px; align-items: baseline; margin-bottom: 14px; flex-wrap: wrap; }
.num { font: 700 13px var(--sans); letter-spacing: 0.08em; text-transform: uppercase; color: var(--muted); }
.time { font-size: 13px; color: var(--muted); font-variant-numeric: tabular-nums; }
.quote { font: italic 400 24px/1.2 var(--serif); flex: 1 1 320px; min-width: 0; }
.opts { display: grid; grid-template-columns: repeat(auto-fill, minmax(170px, 1fr)); gap: 12px; }
.opt { all: unset; cursor: pointer; display: flex; flex-direction: column; gap: 8px; padding: 8px; border-radius: 12px; border: 2px solid transparent; }
.opt:focus-visible { outline: 3px solid var(--accent); outline-offset: 2px; }
.opt:hover { border-color: var(--line); }
.opt img, .opt video { width: 100%; aspect-ratio: 9 / 16; object-fit: cover; border-radius: 8px; display: block; background: var(--line); }
.idea { aspect-ratio: 9 / 16; border-radius: 8px; border: 2px dashed var(--line); display: flex; flex-direction: column; gap: 10px; padding: 14px;
  background: repeating-linear-gradient(135deg, transparent 0 12px, color-mix(in srgb, var(--accent) 7%, transparent) 12px 24px); }
.idea-tag { font: 700 11px var(--sans); letter-spacing: 0.08em; text-transform: uppercase; color: var(--muted); }
.idea-text { font: italic 400 20px/1.25 var(--serif); color: var(--ink); flex: 1; overflow: auto; }
.idea-foot { font-size: 12px; color: var(--muted); }
.opt .name { display: flex; align-items: center; gap: 8px; font-weight: 700; }
.opt .name b { display: inline-grid; place-items: center; min-width: 26px; height: 22px; padding: 0 6px; border-radius: 6px; background: var(--line); font-size: 12px; }
.opt .desc { color: var(--muted); font-size: 13px; line-height: 1.35; }
.opt .cost { font-size: 12px; color: var(--muted); }
.opt[aria-pressed="true"] { border-color: var(--pick); background: color-mix(in srgb, var(--pick) 8%, transparent); }
.opt[aria-pressed="true"] .name b { background: var(--pick); color: #fff; }
.opt[aria-pressed="true"] .name::after { content: "Picked"; margin-left: auto; font-size: 12px; color: var(--pick); }
label.note { display: block; margin-top: 14px; font-size: 13px; color: var(--muted); }
textarea { display: block; width: 100%; min-height: 64px; margin-top: 6px; padding: 10px 12px; border-radius: 10px; border: 1px solid var(--line);
  background: var(--bg); color: var(--ink); font: 15px/1.4 var(--sans); resize: vertical; }
textarea:focus { outline: 2px solid var(--accent); outline-offset: 1px; }
.copy { font: 600 13px var(--sans); padding: 7px 14px; border-radius: 999px; border: 0; background: var(--accent); color: var(--accent-ink); cursor: pointer; }
.copy:focus-visible { outline: 3px solid var(--ink); outline-offset: 2px; }
#copyout { width: 100%; min-height: 120px; margin: 0 0 16px; }
#copyout[hidden] { display: none; }
.done { margin-top: 24px; padding: 22px; border-radius: 16px; background: var(--panel); border: 2px solid var(--accent); }
.done h2 { margin: 0 0 4px; font: 700 24px var(--sans); letter-spacing: -0.02em; }
.done h2 em { font: italic 400 1.15em var(--serif); }
.donebtn { margin-top: 14px; font: 700 17px var(--sans); padding: 14px 26px; border-radius: 12px; border: 0; background: var(--accent); color: var(--accent-ink); cursor: pointer; }
.donebtn:focus-visible { outline: 3px solid var(--ink); outline-offset: 2px; }
.donebtn.sent { background: var(--pick); color: #fff; }
.summary { margin: 16px 0 0; padding-left: 22px; display: grid; gap: 4px; }
.summary .miss { color: #C0392B; }
.ro { margin: 0 0 16px; padding: 10px 14px; border-radius: 10px; background: color-mix(in srgb, var(--accent) 18%, var(--panel)); font-size: 14px; }
@media (prefers-reduced-motion: no-preference) { .opt { transition: border-color .15s, background .15s; } }
</style>
<div class="wrap">
  <header>
    <div><h1>{title_html}</h1><p class="sub">Click the version you want for each scene, then type any change under it. Picks save as you go; tell Claude "build it" when you're done.</p></div>
    <div class="status"><span class="chip" id="count">0 of {n_scenes} picked</span><span class="chip" id="credits">AI: 0 credits</span><span class="chip save" id="save">Loading picks…</span><button class="copy" id="copy" type="button">Copy my picks</button></div>
  </header>
  <div class="legend"><span><b>F</b>Face</span><span><b>B</b>Board, code graphic, free</span><span><b>S</b>Scene, your footage restyled, free</span><span><b>AI</b>Higgsfield clip: shown as an idea first (free), still 2 credits, clip ~9 more</span></div>
  <p class="ro" id="ro" hidden>You can look, but your picks won't save from this view. Use "Copy my picks" and paste them to Claude.</p>
  <textarea id="copyout" hidden readonly aria-label="Your picks as text"></textarea>
  <main id="scenes">{scenes_html}</main>
  <section class="done" id="donebox">
    <h2>Done <em>picking?</em></h2>
    <p class="sub" id="donehint">One click sends your picks and notes to Claude, and it starts building.</p>
    <button class="donebtn" id="done" type="button">Done picking</button>
    <ol class="summary" id="summary" hidden></ol>
  </section>
</div>
<script>
const SCENES = {scenes_json};
const picks = {};
const $ = (s, r = document) => r.querySelector(s);
// By id, not $: option keys like "S+B" are not valid CSS selectors.
const byId = (id) => document.getElementById(id);
function render() {
  let n = 0, credits = 0;
  SCENES.forEach((sc) => {
    const p = picks[sc.id] || {};
    sc.options.forEach((o) => {
      const b = byId(`opt-${sc.id}-${o.key}`);
      const on = p.choice === o.key;
      b.setAttribute("aria-pressed", on ? "true" : "false");
      if (on) { n++; credits += o.credits || 0; }
    });
    const t = byId(`note-${sc.id}`);
    if (document.activeElement !== t && typeof p.note === "string" && t.value !== p.note) t.value = p.note;
  });
  $("#count").textContent = `${n} of ${SCENES.length} picked`;
  $("#credits").textContent = `AI: ${credits} credits`;
}
let db = null, canWrite = true;
function setSave(msg) { $("#save").textContent = msg; }
async function save(id, patch) {
  picks[id] = Object.assign({}, picks[id] || {}, patch);
  render();
  if (!db) { setSave("Not saved (no connection to the page's storage)"); return; }
  if (!canWrite) return;
  setSave("Saving…");
  try { await db.doc("picks/" + id).set(Object.assign({}, picks[id], { updatedAt: new Date().toISOString() })); setSave("Saved"); }
  catch (e) { const code = (e && (e.code || e.message)) || "unknown"; setSave("Not saved (" + code + ")"); if (e && (e.code === "not_granted" || e.code === "forbidden")) { canWrite = false; $("#ro").hidden = false; } }
}
const timers = {};
SCENES.forEach((sc) => {
  sc.options.forEach((o) => byId(`opt-${sc.id}-${o.key}`).addEventListener("click", () => save(sc.id, { choice: (picks[sc.id] || {}).choice === o.key ? null : o.key })));
  const t = byId(`note-${sc.id}`);
  t.addEventListener("input", () => { clearTimeout(timers[sc.id]); timers[sc.id] = setTimeout(() => save(sc.id, { note: t.value }), 700); });
  t.addEventListener("blur", () => { clearTimeout(timers[sc.id]); if ((picks[sc.id] || {}).note !== t.value) save(sc.id, { note: t.value }); });
});
// The picks and notes as one message to paste to Claude (works even when saving doesn't).
function pickLines() {
  return SCENES.map((sc, i) => {
    const p = picks[sc.id] || {}, note = (p.note || byId(`note-${sc.id}`).value || "").trim();
    return { text: `Scene ${i + 1}: ${p.choice || "no pick"}${note ? " (note: " + note + ")" : ""}`, missing: !p.choice };
  });
}
// Done: save every note now, mark the storyboard submitted, show the summary and copy a "build it" message.
$("#done").addEventListener("click", async () => {
  const lines = pickLines();
  const sum = $("#summary");
  sum.replaceChildren(...lines.map((l) => { const li = document.createElement("li"); li.textContent = l.text; if (l.missing) li.className = "miss"; return li; }));
  sum.hidden = false;
  const missing = lines.filter((l) => l.missing).length;
  for (const sc of SCENES) { const t = byId(`note-${sc.id}`); if ((picks[sc.id] || {}).note !== t.value && t.value) await save(sc.id, { note: t.value }); }
  const text = "Build it. My storyboard picks:\n" + lines.map((l) => l.text).join("\n");
  let saved = false;
  if (db && canWrite) {
    try { await db.doc("status/submitted").set({ at: new Date().toISOString(), missing }); saved = true; } catch (e) { /* the copied message still works */ }
  }
  // First choice: send it straight to the Claude session watching this page ("Send to Claude").
  let sent = false, why = "";
  try {
    const comments = await window.claude?.use?.("comments");
    if (comments) {
      const can = await comments.canSendToClaude();
      if (can === "available") {
        const anchor = await comments.anchorFor($("#donebox"));
        await comments.sendToClaude({ anchor, text });
        sent = true;
      } else why = { no_session: "Claude's chat isn't open right now", writers_only: "only the page's owner can send", off: "sending isn't available here" }[can] || "";
    }
  } catch (e) { why = e && e.code === "consent_required" ? "allow commenting when asked, then press again" : ""; }
  const btn = $("#done");
  btn.classList.add("sent");
  if (sent) {
    btn.textContent = "Sent to Claude";
    $("#donehint").textContent = "Claude has your picks and starts building now. Its reply shows up in the comment thread here and in chat.";
    return;
  }
  try { await navigator.clipboard.writeText(text); } catch (e) { const out = $("#copyout"); out.hidden = false; out.value = text; out.select(); }
  btn.textContent = missing ? `Saved with ${missing} scene${missing > 1 ? "s" : ""} unpicked` : "Picks locked in";
  $("#donehint").textContent = (saved ? "Saved. " : "") + (why ? "Couldn't send to Claude (" + why + "). " : "") + "The message is copied: paste it to Claude in chat.";
});
$("#copy").addEventListener("click", () => {
  const text = "My storyboard picks:\n" + pickLines().map((l) => l.text).join("\n");
  const out = $("#copyout");
  const show = () => { out.hidden = false; out.value = text; out.focus(); out.select(); };
  try {
    navigator.clipboard.writeText(text).then(() => { $("#copy").textContent = "Copied"; setTimeout(() => { $("#copy").textContent = "Copy my picks"; }, 1500); }, show);
  } catch (e) { show(); }
});
render();
(async () => {
  try {
    db = await window.claude?.use?.("db");
    if (!db) { setSave("Saving is off in this view"); return; }
    const user = await window.claude.use("user");
    if (user && user.can && user.can("data.write") === false) { canWrite = false; $("#ro").hidden = false; }
    db.collection("picks").onSnapshot((snap) => {
      snap.docs.forEach((d) => { if (d.exists) picks[d.id] = Object.assign({}, d.data()); });
      render(); setSave(canWrite ? "Saved" : "View only");
    }, () => setSave("Couldn't load picks"));
  } catch (e) { setSave("Saving is off in this view"); }
})();
</script>
"""


def main():
    take = sys.argv[1]
    wd = ROOT / "work" / take
    spec = json.loads((wd / "picker.json").read_text())
    out = wd / "picker"
    if out.exists():
        shutil.rmtree(out)
    (out / "thumbs").mkdir(parents=True)
    e = html.escape
    blocks = []
    for i, sc in enumerate(spec["scenes"], 1):
        opts = []
        for o in sc["options"]:
            o["credits"] = o.get("credits", 0)
            if o.get("video"):
                # Already-generated clip: a small muted loop (from/len trim the part the reel uses).
                name = f'{sc["id"]}-{o["key"]}'.replace("+", "_")
                trim = ["-ss", str(o.get("from", 0)), "-t", str(o.get("len", 4))]
                # "sound": true keeps the audio (e.g. comparing two sounds): tap-to-play with controls instead of a muted loop.
                audio = ["-c:a", "aac", "-b:a", "128k"] if o.get("sound") else ["-an"]
                subprocess.run(["ffmpeg", "-v", "error", "-y", *trim, "-i", str(ROOT / o["video"]), *audio, "-vf", "scale=360:-2,fps=24",
                                "-c:v", "libx264", "-crf", "28", "-preset", "fast", "-pix_fmt", "yuv420p", "-movflags", "+faststart",
                                str(out / "thumbs" / f"{name}.mp4")], check=True)
                subprocess.run(["ffmpeg", "-v", "error", "-y", *trim, "-i", str(ROOT / o["video"]), "-frames:v", "1", "-vf", "scale=360:-2",
                                "-q:v", "4", str(out / "thumbs" / f"{name}.jpg")], check=True)
                play = "controls playsinline preload=\"metadata\"" if o.get("sound") else "muted autoplay loop playsinline"
                pic = (f'<video src="thumbs/{name}.mp4" poster="thumbs/{name}.jpg" {play} '
                       f'aria-label="{e(o["name"])} for scene {i}"></video>')
            elif o.get("img"):
                name = f'{sc["id"]}-{o["key"]}'.replace("+", "_") + ".jpg"
                subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(ROOT / o["img"]), "-vf", "scale=360:-1", "-q:v", "4",
                                str(out / "thumbs" / name)], check=True)
                pic = f'<img src="thumbs/{name}" alt="{e(o["name"])} for scene {i}" loading="lazy">'
            else:
                # No still yet (an AI idea): show the shot in words, generated only if it's picked.
                pic = (f'<span class="idea"><span class="idea-tag">Idea, not generated yet</span>'
                       f'<span class="idea-text">{e(o.get("idea", o.get("desc", "")))}</span>'
                       f'<span class="idea-foot">'
                       f'{"Pick it and Claude makes the still first (2 credits)" if o["credits"] else "Free: you shoot it or it is built in code"}'
                       f'</span></span>')
            opts.append(f'<button class="opt" id="opt-{sc["id"]}-{o["key"]}" aria-pressed="false" type="button">'
                        f'{pic}'
                        f'<span class="name"><b>{e(o["key"])}</b>{e(o["name"])}</span>'
                        f'<span class="desc">{e(o.get("desc", ""))}</span><span class="cost">{e(o.get("cost", ""))}</span></button>')
        blocks.append(f'<section class="scene" id="{sc["id"]}"><div class="scene-head"><span class="num">Scene {i}</span>'
                      f'<span class="time">{e(sc.get("time", ""))}</span><span class="quote">“{e(sc["line"])}”</span></div>'
                      f'<div class="opts">{"".join(opts)}</div>'
                      f'<label class="note" for="note-{sc["id"]}">Notes for scene {i}</label>'
                      f'<textarea id="note-{sc["id"]}" placeholder="e.g. use B but make it 7 alarms, or AI but darker"></textarea></section>')
    title = spec.get("title", f"{take} storyboard")
    words = title.split(" ", 1)
    title_html = e(words[0]) + (f" <em>{e(words[1])}</em>" if len(words) > 1 else "")
    scenes_json = json.dumps([{"id": s["id"], "options": [{"key": o["key"], "credits": o["credits"]} for o in s["options"]]}
                              for s in spec["scenes"]])
    page = (PAGE.replace("{title}", e(title)).replace("{title_html}", title_html).replace("{n_scenes}", str(len(spec["scenes"])))
            .replace("{scenes_html}", "".join(blocks)).replace("{scenes_json}", scenes_json))
    (out / "index.html").write_text(page)
    print(f"wrote {out.relative_to(ROOT)}/index.html  ({len(spec['scenes'])} scenes, {sum(len(s['options']) for s in spec['scenes'])} options)")


if __name__ == "__main__":
    main()
