---
name: reel-edit
description: Edit raw vertical phone takes into finished 9:16 videos, in two modes. Brand mode (default) is the user's own videos in their brand kit (brand-kit/, EDITING-RULES.md). UGC mode is paid client content in a native creator look that follows briefs/<brand>.md and delivers the main cut plus two alternate hooks. Both run transcribe, clean cut, storyboard (stop for approval), build graphics, preview, notes, final render, then learn from the notes. Use when the user says "edit this", "take a pass at editing this", "UGC edit for <brand>: raw/<file>", drops footage in raw/, or gives notes on a video ("make this say X", "tighter cut", "bigger captions").
---

# Reel edit

## Pick the mode first
- **UGC mode** when the user says "UGC edit for <brand>" (or "UGC", "client", "brand deal" with a brand name). Read `references/ugc-mode.md` now and follow it; it overrides the brand-mode parts below (brand rules, grade, titles, music, deliverables). The shared mechanics below (ingest, cut, storyboard stop, build/snap/render, notes, learn) still apply.
- **Clone split reels** (two of the creator at one table, old self vs new self, "clone video"): use the `clone-split-reel` skill. It has its own pipeline (`scripts/clone_*.py`); the steps here only cover ingest, the storyboard stop, delivery and learning.
- **Fast hard-cut product demo with no talking** ("ASMR style", "make it satisfying"): use the `asmr-demo-edit` skill.
- **Brand mode** for everything else.
- **Algospeak:** if a brand needs word swaps to avoid suppression (its brief has an `## Algospeak` section), set `"brief": "briefs/<brand>.md"` in reel.json in either mode, so the build swaps those words in captions and on-screen text.
- **Both modes:** words in `always_banned` (`config/project.json`) must never be spoken in a kept line, captioned or shown. `python3 scripts/reel.py check <take>` must pass before any final render.

Pipeline: **ingest → clean cut → storyboard → STOP for approval → build graphics → preview → notes → final render → learn.**
All commands run from the project root. Tooling: `scripts/reel.py` (ffmpeg + whisper.cpp), the effects library in `effects/`, HyperFrames for rendering.

Before anything creative, read `EDITING-RULES.md` (the user's preferences), `brand-kit/DESIGN.md` (their look), `config/project.json` (defaults) and `effects/README.md` (what each effect takes). If `brand-kit/DESIGN.md` still says `status: template`, run the `brand-setup` skill first. New durable preferences go in `EDITING-RULES.md`, dated, newest first.

**Learning from outside sources:** when the user shares an editing tutorial, a kit or a reel to learn from, write `reference/playbooks/<source>.md` with three lists (Adopt / Try / Skip) holding only the transferable technique. Offer one or two `Try` ideas in a storyboard's Questions when they fit ("Want to test X on this one?"), and record the user's verdict after they watch. Their own rules always beat a playbook.

## Brand mode rules
The look comes from the user's files, never from this skill. Where this skill names a default, it's a neutral starting point the user can override in `EDITING-RULES.md`.
- **Fonts, colors, motion:** `brand-kit/DESIGN.md` and `brand-kit/tokens.css` (`--accent`, `--accent-2`, `--ink`, `--paper`, `--slate`, `--font-display`, `--font-serif`, `--font-body`). The effects read these tokens. Follow DESIGN.md's color balance per frame; don't stack several accent-colored cards at once.
- **Captions:** the style is `default_caption_style` in `config/project.json`; don't ask per reel once it's set. If it's empty, ask in the storyboard (show the options in `effects/menu/`). Whatever the style:
  - **One highlighted word at a time**, only the word being said. Don't use `captions.emphasis` to keep words highlighted (it reads as two highlights).
  - Always run `reel.py realign` before the final `cut`, so no word lights up before it's spoken.
  - No box and no outline unless DESIGN.md asks for one; a soft shadow keeps them readable.
  - `lowercase_first_letter` in `config/project.json` decides whether captions and titles start lowercase (names and all-caps words keep their capitals).
- **Hook title (first ~3s):** `setup-payoff`: a small setup line plus a big payoff line, in the brand fonts, exactly one key word as `*word*`. The hook may carry the one strong highlight in the reel (`"accent": "swipe"`), on its **power word**: the word that creates the curiosity (hidden, secret, mistake, banned, never, costly), not the topic noun. One strong highlight per reel, so it stands out. No power word? Rewrite the hook or leave it plain; never highlight a filler word. Don't pair a highlighted hook with captions that also color the spoken word (two highlights compete). Show the topic in the frame behind it, keep it clear of the face, and check it still reads on bright backgrounds.
- **Mid-video titles:** the same `setup-payoff` look as the hook, plain (key word in the accent style, no swipe), so the whole reel matches. End on a period or question mark.
- **Full-frame cards** (`title-card`, `cta-card`): the lockup in DESIGN.md. At most one decorative or script-font word on screen at a time.
- **Voice:** honest and plainspoken, real numbers. No hype copy ("INSANE", "GAME CHANGER"). On-screen numbers must be ones the user actually said or wrote down.
- **Disclosure:** ask the user once how they disclose paid content (the platform's own paid-partnership toggle, `#ad` on screen, nothing for organic) and save the answer in `EDITING-RULES.md`. A brief overrides it for client work. Don't add a disclosure label to the video unless that answer or a brief says so.
- **Emoji:** follow `EDITING-RULES.md`. Neutral default: none in brand-kit text; native-style UGC text may use them.

## 0. Inputs
- **Before the storyboard, learn from what's been made:** read `reference/video-log/<brand>.md` (every past video for this brand: scripts, hooks, frameworks, what the user changed, results; their own videos are logged under their brand name), `.claude/skills/script-writing/LESSONS.md` (writing lessons across all brands) and `EDITING-RULES.md`. Don't reuse a shipped hook on the same footage; bring the brand a framework it hasn't had when the take allows (`reference/video-log/FRAMEWORKS.md`, once it exists).
- `raw/<take>/` folder = one reel made of several scene clips (the creator moved spots or brought in a product); scenes play in file-name order (`--order time` to use recording time instead). A single file `raw/<take>.mov` = one-scene reel.
- `broll/`: optional clips and stills. If it has files, place them in the storyboard where they fit. Either way, flag beats where B-roll *would* help (`B-ROLL OPPORTUNITY`) so the user can decide to shoot it.
- `assets/sfx/<category>/`: the user's own licensed sound library (none ships with the kit; see the `product-sfx` skill). For product demos, layer real handling sounds onto the matching frames; each sound must match the visible action and its length. Approve them on one cut, then carry them to other cuts of the same raw footage with `python3 scripts/sfx_carry.py <approved-take> <other-takes…>`.
- `music/`: **neutral default is no music unless the user asks** (change it in `EDITING-RULES.md`). Never fall back to a placeholder track. Tracks have a sidecar `<name>.json` (`bpm`, `drops` in seconds). For a new track without one: `npx hyperframes beats music/<file>` for the beat grid, then pick the drops and write the sidecar. Use only music the user has rights to.
- iPhone HDR (HLG/PQ) is converted at ingest with macOS `avconvert` (Apple's tone mapping), keeping the original audio. Plain ffmpeg can't tone-map HDR, and retagging it gets the exposure wrong.

## 1. Ingest + clean cut
```bash
python3 scripts/reel.py ingest <take>      # probe + whisper word timestamps -> work/<take>/words.json
python3 scripts/reel.py analyze <take>     # proposes work/<take>/edl.json (UGC: add --mode ugc)
```
`analyze` splits speech at dead air (>0.4s) and fillers, pads each run, and flags `RETAKE?` lines (same opening as a later line) and low-confidence words. **It is a proposal; you make the editorial call.** Read `edl.json` and the transcript and:
- Retakes and flubs: keep the **last clean** version of a repeated line, set `"keep": false` on the others. Also catch restarts the heuristic misses ("So the — so the thing is…"), stumbles, and asides ("wait, let me redo that").
- Fix transcription errors in `"fixes"` (`{"ChatGBT": "ChatGPT"}`); split words are merged automatically. Fixes needed on every video go in `spelling_fixes` in `config/project.json`.
- Silent scenes (product shots) come through as one segment: keep, trim (`in`/`out`), or drop.
- Tighter cut = lower `--max-gap` (0.25) and smaller pads; looser = higher.
Then:
```bash
python3 scripts/reel.py tighten <take>     # REQUIRED: cut every pause in spoken segments + VO down to a breath, from the audio
python3 scripts/reel.py vo <take>          # only if edl.json has a "vo" block (re-run after tighten)
python3 scripts/reel.py realign <take>     # once edl.json (and any VO) is final: re-time every kept line + VO to the voice
python3 scripts/reel.py cut <take>         # -> work/<take>/cut.mp4 (1080x1920; 2160x3840 only with edl "res": "4k"; -16 LUFS; brand mode: default_grade; UGC: no grade) + cut_words.json
python3 scripts/reel.py words <take>       # cut-timeline words with indices: use these times in the storyboard
```
Then `python3 scripts/reel.py verify <take>`. It re-transcribes `cut.mp4` and lists every word that didn't survive (or a stray sliver that got in), flagging the ones at a join. Contractions and "gonna"/"going to" are ignored; a remaining mishear is fine, but listen at each join flag and fix the pad (`in`/`out`) in edl.json, re-cut, re-verify. Run it again after any re-cut. It also flags:
- `dead air`: a silent stretch of 0.45s or more (e.g. a take's tail where the creator just looks at the lens);
- `repeat`: a doubled word ("she, she");
- `hidden`: a word dropped from the captions but still spoken;
- `clipped`: a segment ends before a word's soft tail (the s of "takes"). Set its `out` to the time it gives, or re-run `tighten`, which keeps those tails on its own.

Clear every flag before showing the user. A restart gets one whole clean try of the phrase, never a leftover word spliced onto another take.
Spot-check the cut: grab frames around 2–3 joins (`ffmpeg -ss T -i work/<take>/cut.mp4 -frames:v 1 …`) and confirm no mid-word chops. `cut.mp4` is the rough cut the user can watch.

## 2. Storyboard, then STOP
Write `work/<take>/STORYBOARD.md` using `references/storyboard-template.md`. One row per beat, with **cut-timeline timecodes**, the shot (scene / punch-in / B-roll), on-screen text (hook, titles, cards), the words to emphasize, graphics from the effects library, the music cue only if the user asked for music, and B-roll opportunities. Under the table: what you cut and why, and open questions (paid or organic, any claim you can't verify, missing assets like app icons).

**Storyboard picker (optional, for reels with several visual options per line):** give the user a page to click their pick for each scene, with a note box under each option.
1. Write `work/<take>/picker.json` (scenes with `id`, `time`, `line`, `options` [{key, name, desc, cost, credits?, img}]). Offer only real alternatives per scene (2–3), not duplicates.
2. Make a preview per option. Footage options are ~3s muted looping clips (`video` + `from` + `len`). To make them, draft one reel.json per option set (e.g. `work/_opt-<take>-B/`, sharing the cut) and `reel.py snap` each scene's moment. Anything already made (an earlier AI clip, B-roll) goes in as `video`. AI options (only if the user has an AI video tool) start as idea cards or one generated still; never generate the clip before they pick it, and ask before spending credits.
3. Run `python3 scripts/storyboard_picker.py <take>`. It writes `work/<take>/picker/index.html`.
4. Show it. If your Claude app can publish artifact pages, publish it with `root` = the picker folder, `files` = everything in its `thumbs/`, and `capabilities: {db: {}, user: {}, comments: {}}`; the **Done picking** button then saves the picks (collection `picks`, one doc per scene: `choice`, `note`) and can send them to this session. Otherwise open the file locally; its **Copy my picks** button gives the user a "My storyboard picks: …" message to paste here.
5. Build only from the user's picks (the saved docs or their pasted message), following each note. Never build from guesses.

Visual codes per line: **F** face (+ captions/kinetic text) · **B** board (code-built graphic, free, exact text: `effects/boards/`) · **S** scene (their footage restyled + kinetic text, free) · **AI** an AI-generated clip (costs credits; approve the still first; never put exact text or numbers in an AI shot, captions go on top).

**Titles in the storyboard:** mid-video titles plain; name the hook's power word that gets the highlight, so the user can change it. `python3 scripts/title_compare.py <take>` shows each title with and without the highlight, only when the user wants to compare.

Hook rules: the first 1.5s needs a title or a punch-in; the first spoken line should already be under way at 0s (cut any lead-in). End on a CTA card only if the user gives a CTA (or ask what they want people to comment).

**Show the storyboard (paste the table in chat and link the file plus `work/<take>/cut.mp4`) and wait for approval. Do not build or render graphics before the user says go.** Apply storyboard notes by editing the storyboard (and `edl.json` + re-`cut` if the notes change the cut), and show it again.

## 3. Build (after approval)
Translate the approved storyboard into `work/<take>/reel.json` (schema in `effects/README.md`): `captions` (hide ranges during full-frame cards), `effects[]`, `broll[]`, `sfx[]`, and `music` only if the user asked for it (`drop` = track time of the drop, `dropAt` = cut time of the word it lands on).
```bash
python3 scripts/reel.py build <take>
npx hyperframes lint work/<take>/comp             # 0 errors (the file-size warning is expected)
python3 scripts/reel.py snap <take> --at 0.8,4,9.5,...   # one time per beat
```
Before snapping, run the self-check in `effects/MOTION.md` on every effect (one hero move, ease-out in, faster exit, lands on a word, real SFX, no fake UI). Then read `work/<take>/snaps/contact-sheet.jpg` and check every frame:
- no overlaps (keep cards out of the caption band, or hide captions under them);
- nothing in the platform UI zones (Instagram/TikTok on 1080x1920: roughly the top 330px, 175px each side, the bottom 500px; native text is clamped below the top line automatically);
- at most one decorative/script word per frame;
- legible over the footage;
- no `always_banned` word anywhere.

Fix and re-snap until clean.

## 4. Preview, notes, final
```bash
python3 scripts/reel.py render <take> --preview   # output/<take>-preview.mp4 (draft quality, ~1.5x realtime)
```
Send the preview. Notes in plain language map to edits:
| Note | Change |
|---|---|
| "make this say X" | the effect's `text` in `reel.json` (or a `fixes` entry for captions) → build |
| "tighter cut" / "cut the part about Y" | `edl.json` (`keep`, `in`/`out`, or `analyze --max-gap 0.25`) → cut → **re-time reel.json** (times shift! re-read `words`) → build |
| "punch in on Z" | add `punch` at that word's time (`punch` with `push` for a slow push-in if the reel already has several zooms) |
| "bigger captions" | `captions.size` in reel.json; change the default in `brand-kit/tokens.css` / `effects/effects.css` only if they want it on every reel |
| "move the drop" | `music.dropAt` |
| "warmer / colder" / "darker" | brand mode uses `default_grade` from `config/project.json` (a file in `effects/grades/`). Change that only if they want it on every reel; otherwise a new grade file + `cut --grade <name>` for this reel. Grade any B-roll clip the same way before using it (`cut` doesn't grade B-roll). |
| "only redo 0:04–0:07" | change just those beats; snap only those times; the rest stays as is |
| "voice sounds boomy / hissy" | `"voice_clean": true` in edl.json → cut (talking-head takes only) |

After each round: build → snap the changed beats → preview.

**Before you send the final** (phone check): watch the preview muted (does the story still read from text alone?) and with sound; nothing important under the platform buttons or caption (zones above); pick a cover frame with one big word on screen and export it with `ffmpeg -ss <t> -i output/<take>.mp4 -frames:v 1 output/<take>-cover.jpg`. When the user approves:
```bash
python3 scripts/reel.py check <take>              # always_banned words (+ brief rules in UGC); must say OK
python3 scripts/reel.py render <take> --final     # output/<take>.mp4, delivery quality (UGC: the whole deliverables set)
```
Open the master for the user (macOS: `open -a "QuickTime Player" output/<take>.mp4; open -R output/<take>.mp4`). If `finals_dir` is set in `config/project.json`, put the finals there. Several finals (alt-hook takes included) go in one folder holding only the final files: no previews or old rounds (move those to `output/_old/`). `reel.py share` only when the user asks.
Quality: 1080x1920 by default; 4K only on request, and then 4K end to end; keep the grade saved in the edl; never deliver a compressed chat copy as the master. 4K renders take roughly 12–14 min per 100s reel, so run them in the background.

### Finishing by hand in another editor (e.g. Instagram Edits)
The final is one flattened MP4: captions and graphics are baked in. If the user wants to finish by hand (rearrange, add native text, trending audio), offer either:
- **Clean clips:** `python3 scripts/reel.py clips <take>` writes the cut as separate graded clips with no captions or graphics to `output/<take>-clips/` (`01.mp4`, `02.mp4`, … plus `clips.txt` listing what's said in each). It splits where the take jumps (a retake or dropped section); `--by sentence` also splits at sentence ends for finer pieces. Run it after `cut`; it doesn't need a build.
- **Clean full video:** render with `--no-text` (or `--no-captions` to keep titles) so they add their own text.

If the Edits app's automation server is connected (`SETUP.md`, optional section), you can create the Edits project and load the clips in order for them. Ask before changing an existing Edits project.

## 5. After every video: learn (do not skip)
This is how the editor gets better with every video. Do it without being asked, at three moments:
1. **After each round of notes:** sort every note.
   - Editing (look, captions, cuts, sound, delivery) → `EDITING-RULES.md`, dated.
   - Writing (a line or hook they rewrote, a claim they cut, a story beat they moved) → `.claude/skills/script-writing/LESSONS.md` under "Rules that held up", in their words, with brand · take · date.
   - Only-this-brand notes → `briefs/<brand>.md`.
   - A rule a later video confirms gets "(2 videos)"; a note that contradicts a rule changes it, dated.
2. **When the user signs off:** run `python3 scripts/video_log.py <take>` and add or update the entry at the top of `reference/video-log/<brand>.md`: final script, hooks, framework, structure, files, and **the user's notes** (each round, one line: what they said → what changed). Add the framework to `reference/video-log/FRAMEWORKS.md` (create it if missing; a new framework gets a line). Add a Log row to `script-writing/LESSONS.md` for every line or hook they changed (from → to, lesson), and log shipped hooks in `reference/hook-bank.md` (create it if missing). Then check: would one of today's notes have been caught by a rule already written? If so, the step that should have caught it gets sharper.
3. **When the user shares numbers or says it's posted:** fill the entry's **Results** line (dated) and the Results table in `script-writing/LESSONS.md`, with one line on what it tells us (which hook, which framework, where people dropped). Promote what keeps winning into "Rules that held up"; demote what keeps losing.

Tell the user in one line what was added, so they can correct it.

## Variation B (mixed text)
A B version keeps the brand-mode hook (setup-payoff), then uses native platform-style text mid-video instead of brand title cards. A brand reel may mix in `ugc-pop`, `ugc-text`, `ugc-hook` (the build adds the native text styles). Build it as its own take folder sharing the cut (e.g. `work/<take>-b/` with `cut.mp4`, `cut_words.json`, `cut_map.json`, `scenes.json`, `edl.json` hard-linked).

## Growing the library
When a reel needs a graphic the library lacks, read `effects/MOTION.md` first, then add it to `effects/effects.js` as a new `FX["name"]` (pattern: create nodes in `#fx`, `inOut()` for enter/exit, motion tokens `DUR`/`EASE`), style it in `effects/effects.css` with the brand tokens (never hardcoded colors or fonts), document it in `effects/README.md`, and verify it with a snapshot. Rebuild the style menu with `python3 scripts/style_menu.py`. Don't hand-write one-off HTML into a reel's `comp/`; it's regenerated on every build.

## Gotchas
- Effects are timeline-driven nodes, not HyperFrames clips. Never add `data-start` to them, and never tween `#talk` itself (punch-ins scale `#cam`).
- Every reel.json time is on the **cut** timeline. Re-cutting invalidates them.
- whisper drops some fillers even with the filler prompt; listen around flagged spots.
- Don't upgrade ffmpeg, node, HyperFrames or whisper.cpp in the middle of a project; a dependency bump can break rendering.
