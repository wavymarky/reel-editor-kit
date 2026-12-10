# UGC mode: paid client content

Trigger: "UGC edit for <Brand>: raw/<file>". This is client content in a native creator look. **Read `references/ugc-style.md` too**: the default native style (three formats, hook shot, native text, loop ending). It applies whenever the brief and the user's `EDITING-RULES.md` (UGC section) don't say otherwise. **Nothing from the brand kit:** no brand fonts, no brand colors, no color grade, no title lockups, no brand-mode effects. `reel.py build` refuses brand-mode effects when `"style": "ugc"`.

## 0. Brief first, before touching footage
1. Look for `briefs/<brand>.md` (lowercase brand name). If it exists, read all of it. If it has an `## Algospeak` section, set `"brief"` in reel.json so the build applies its swaps to captions and on-screen text.
2. If it doesn't exist, **stop and ask the user for the brief** (product, key benefits, required claims, banned words, offer, CTA, length, aspect ratios, deliverables, music, disclosure). Offer to save what they give you as `briefs/<brand>.md` from `briefs/_TEMPLATE.md`, so `check` can read it. Don't guess claims, prices, or CTAs.
3. For any VO or talk-through script: look at the brand's live ads first (e.g. the Meta Ad Library, searched by their page) for the emotional angle their headlines push, then write the script with the `script-writing` skill (Rule 2: a story, not a spec sheet: moment, stakes, failed fix, how it works, honest result, callback). Never a list of product facts.
4. Restate in one line what you'll follow: length, aspects, CTA, offer, banned words, required claims. Flag any conflict with what's said in the take (e.g. the creator says "cures acne" and "cure" is banned).

The brief wins over these defaults. Defaults when the brief is silent (the user can change them in `EDITING-RULES.md`): 9:16 only, no length target (value over length; only a brief or campaign listing sets one), no music, a plain CTA from the brief's product ("link's below" style only if the brief allows it).

## 1. Ingest + cut
```bash
python3 scripts/reel.py ingest <take>
python3 scripts/reel.py analyze <take> --mode ugc   # tighter: 0.25s pause limit, small pads; records mode=ugc
```
Cut harder than brand mode: every line earns its place, no setup, no repeats, no "so basically". Lines that break the brief (banned words, claims the brand didn't approve, competitor names) are cut, not covered with captions. If a required claim was never said, flag it; it can go on screen as a `ugc-pop` only if the brief allows text-only claims.

**Hook in the first 2 seconds.** The main hook is the leading segment(s) in `edl.json` marked `"hook": true`, usually the strongest line moved to the front. **Alternate hooks** (2–3) go in `edl.json` `"hooks"`:
```json
"hooks": {
  "B": [ { "scene": 0, "in": 31.2, "out": 33.0, "text": "I stopped buying …" } ],
  "C": []
}
```
- With segments: that footage replaces the main hook (any line from the take, e.g. the result or a bold claim moved up front). The body stays the same.
- Empty list: same footage as main, and the alt is only a different on-screen hook text (set in reel.json `hook.C`).

`cut` renders `cut.mp4` plus `cut-B.mp4` for each footage hook. `reel.py words <take> --variant B` lists that variant's words.

The cut is ungraded by default (`--grade none`): native phone look. If footage is badly exposed, fix exposure only. Never add a color grade or filter.

## 2. Storyboard, then STOP
Same stop as brand mode (`references/storyboard-template.md`). Name the format (A hook + satisfying demo, B voiceover listicle, C skit hook + talk-through) from `ugc-style.md` at the top. Columns:
- Shot: wide / **punch-in on key lines** (1.15–1.25) / **product close-up** (punch 1.4–1.7 with `origin` on the product, whenever it's shown or used; find the product position from frames).
- On-screen: hook text (native, casual, can end in one emoji; 2–3 options for the alt hooks), then only what the format uses. A: nothing after the hook. B: a label per item plus the odd quip. C: one-word captions. Add what the brief requires: benefit pop-ups in its wording, the offer with exact numbers, the CTA in exact wording.
- Music: what the brief says. Format A runs on a sound as the main audio (see Audio in `ugc-style.md`); ask the user which sound if they haven't put one in `music/`.
- Top of the storyboard: the brief summary line, and every hook option (A main, B, C) with its text and footage.
- Under the table: what you cut and why, and brief conflicts or gaps.
- The deliverables list with filenames (see 4).

## 3. Build
`work/<take>/reel.json`:
```json
{
  "style": "ugc",
  "brief": "briefs/acme-skincare.md",
  "accent": "#E4572E",
  "captions": {},
  "hook": {
    "main": [ { "type": "ugc-hook", "at": 0, "until": 3.0, "text": "POV: one bottle replaced my whole routine 👀" } ],
    "B":    [ { "type": "ugc-hook", "at": 0, "until": 3.0, "text": "my skin after 2 weeks of this" } ],
    "C":    [ { "type": "ugc-hook", "at": 0, "until": 3.0, "text": "“don't spend $40 on this”" } ]
  },
  "effects": [
    { "type": "punch", "at": 3.1, "until": 4.6, "scale": 1.2, "origin": "50% 35%" },
    { "type": "punch", "at": 8.0, "until": 10.4, "scale": 1.6, "origin": "50% 62%" },
    { "type": "ugc-pop", "at": 8.2, "until": 10.2, "text": "fragrance-free!!" },
    { "type": "ugc-offer", "at": 21.0, "until": 24.5, "kicker": "This week", "was": "$39", "price": "$29", "sub": "Code SAVE20" },
    { "type": "ugc-cta", "at": 25.0, "until": 27.4, "text": "tap the link to shop" }
  ],
  "deliver": { "aspects": ["9:16", "4:5"], "hooks": true, "noCaptions": false, "noText": false }   // three videos: main + hooks B, C
}
```
- `hook.<variant>` effects are timed from the variant's start. `effects` are on the **main** timeline; the build shifts them automatically when an alt hook is longer or shorter.
- UGC effects (see `effects/README.md`, UGC section): `ugc-hook`, `ugc-pop`, `ugc-offer`, `ugc-cta`, `ugc-text` (for a brief-required line like "#ad"), plus `punch` (its `push` option gives a slow push-in). Native text just cuts in and out like text placed in the platform's own editor; `"box": true` gives the white text-box look if a brief wants it. At most one text element on screen at a time besides captions.
- Captions: **format C only** (`"captions": false` for A and B). Style: `default_caption_style` in `config/project.json` if the user set a UGC one, otherwise the native UGC captions in `effects/ugc/`. `y` can be one value or per aspect (defaults 72% for 9:16, 80% for 4:5 and 1:1); feed crops push the product down, so check each aspect's snapshot.
- Punch-ins and product close-ups stay light in this style: the demo shots are long and continuous. Use them to land a key line, not for pace. Never alternate zoom on every jump cut, and prefer a slow push-in (`punch` with `push`) over a hard punch when there are several: 21 zoom changes in 68s gave a viewer a headache on an earlier edit. Turn `highlight` on only if the brief asks for word highlighting.
- Safe zones are applied per aspect (9:16 clears the TikTok and Reels UI: top 220px, right 160px, bottom 500px). Use `%` for `y` so layouts survive 4:5/1:1.
- Disclosure: follow the brief. If it says the creator turns on the platform's label at posting, don't put a label in the video; note the posting step once in the storyboard.

```bash
python3 scripts/reel.py build <take>                                   # main, 9:16
python3 scripts/reel.py snap <take> --at 0.5,1.8,...                   # every beat
python3 scripts/reel.py snap <take> --variant B --at 0.5,1.8           # each alt hook
python3 scripts/reel.py snap <take> --aspect 4:5 --at ...              # each extra aspect
python3 scripts/reel.py check <take>                                   # brief: banned words, required claims, length; always_banned
```
Check snapshots: text inside safe zones, nothing covering the product during close-ups, captions not colliding with pop-ups (move the pop-up to `"y": "24%"` or hide captions for that range), the exact offer and CTA wording.

## 4. Preview, notes, deliverables
`render <take> --preview` (main 9:16; add `--variant B` or `--aspect 4:5` to preview others). After approval and a passing `check`:
```bash
python3 scripts/reel.py render <take> --final
```
This renders, into `output/<take>/`:
- `<take>_main_9x16.mp4` (+ `_main_4x5`, … one per brief aspect)
- `<take>_hook-B_9x16.mp4`, `<take>_hook-C_9x16.mp4` (primary aspect)
- No no-captions or no-text versions by default. Turn them on in `deliver` only if a brief asks.

`--only hook-B` re-renders a single file after a note. Tell the user the disclosure step the brief expects at posting. Then do step 5 of the skill (learn): brand-only notes go in `briefs/<brand>.md`, the video goes in `reference/video-log/<brand>.md`.
