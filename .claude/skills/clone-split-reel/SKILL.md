---
name: clone-split-reel
description: The clone split-screen comparison format. The creator plays two versions of themselves at one table from one locked phone (old self on the left with the old way, new self on the right with the product); they talk back and forth and the new self shows why the product wins. Covers scripting and shooting, picking takes, the seamless composite, side labels, two-color captions, the color-burst overlay, loudness and delivery. Use when the user says "clone video", "clone comparison", "split-screen me vs me", "old me vs new me", "old setup vs new", or drops two or more takes of themselves shot in the same spot for any brand.
---

# Clone split reel

Run from the project root. Python scripts need numpy and Pillow (see `SETUP.md`). Before starting, read `EDITING-RULES.md` (a "Clone split" section, if the user has one) and the `reel-edit` skill: its ingest, storyboard stop, `always_banned` check, delivery and learn steps all apply here. For client work, read the brand's brief too. Start a new reel's `clone.json` from the schema at the bottom (or copy the user's last clone reel's `clone.json` once there is one).

## 1. Script and shoot (before any footage)
- **Script.** Write it as a back-and-forth. Old self: "I've got X." New self: "Oh yeah? Mine does X *and* Y" while showing it. Each product feature gets one short exchange. It ends with old self asking "where'd you get that?", then the brand, then the options (colors, sizes), then old self throwing the old gear away. Use the `script-writing` skill's line rules: the creator's own words, fifth-grade reading level.
- **Hand over the new-self lines first** (the right side), with cues for each line: where to pause and react, and where to look toward the other seat. The new self is usually shot first because it has the demos.
- **Labels.** Big labels over each half name the two selves: two years ("2012" vs "2099"), "before" vs "after", "me last year" vs "me now". The new self is on the **right**, since viewers read left to right. Ask the user which labels to use.
- **Locked phone.** The phone must not move between takes, not even a nudge. Any take shot after the phone moved can't be used for the split. Both seated; never stand up or leave the seat on camera.
- **Shared props.** Keep props the same in both takes where they overlap, especially anything that crosses the middle (a tray, an arm). Reaching past the middle is fine; the composite handles it (step 3).
- **Empty frame at the start.** Start each take with about 1s of the empty set before sitting down, or at least a still moment. This is the "plate" (the empty-room frame) the matte needs.
- **Tops.** A different color for each self (black vs white). A white top against a white wall is the hard case; the AI cutout handles it, but avoid it when possible.
- **Reading the script.** The creator will glance at the script between lines. Ask them to hold a reaction toward the other seat for 2–3s after each line, because listening footage is what the split runs on.
- **Extra takes help.** Earlier or later takes in the exact same setup give more listening reactions. Ask for them.

## 2. Ingest and pick takes
```bash
python3 scripts/reel.py ingest clone-<n>      # each raw take as its own take folder (HDR is converted automatically)
```
- **Joined takes drift.** Concatenated iPhone clips gain ~0.05s of audio per join. Before picking times, build `work/<take>/audio48.wav` clip by clip from the originals (each padded/trimmed to its clip's video length) and remake `scene00.wav` from it. Otherwise lips drift out of sync late in the reel.
- For each line, keep the **last clean version**; the second try is usually better. Cut stutters and restarts.
- Fill in `clone.json` (schema below): `turns` are the lines in order. Each turn has a side and one or more `[in, out]` clips in that take's own source seconds.
- Write `work/<reel>/STORYBOARD.md` (one row per beat: side, line, source times, length, what's on screen) and **stop for the user's OK**.

## 3. Build the split
```bash
python3 scripts/clone_split.py <reel>     # -> work/<reel>/cut.mp4 + plan.json (~25 min for 75s of 4K)
```
How it works, and the rules each part enforces:
- **Seam** (`clone_comp.py`). A soft split at a fixed column in the background (`comp.seam`: a pillar or any vertical edge in the middle of the set). Near the seam, a difference matte against each take's plate works out whose body is where. The right side comes from an AI cutout (`npx hyperframes remove-background` on the middle strip), so it sits **solidly on top**, never a see-through blend. Overlap is fine.
- **Listening side.** While one side talks, the other plays its own footage from between its lines. That footage always moves forward in time, so props never jump back. It never shows the creator reading the script (head turned away), and never shows them mouthing a line with no sound. Script looks go in the take's `avoid`. `python3 scripts/clone_gaze.py <take> x y w h` finds head turns when there are many to check.
- **Reactions from other takes.** List them in `sources` with a pixel `shift` (how far that take sits from the main one). Use them only where the props on the table match. `eras` marks when the table changed (before and after a product comes out), so a reaction never shows a prop before the line that introduces it. Each reaction is held for at least 1s so nothing flashes.
- **Punch-ins.** When there's no clean listening footage, or on a demo moment, zoom in on the talker's half (`punch` on a clip, crops `punch_crop_4k` / `punch_crop_4k_L`). Use them **as an accent: about 2/3 of the reel stays side by side.** All solo shots kills the format.
- **Cover.** When the talker looks down while talking, `cover` cuts to the other side reacting.
- **Pace.** Every pause is cut to about 0.08s (`tighten`), and the whole reel runs at 1.1x (`speed`). Open with both already seated, mid-line. End on old self staying in the seat, still looking at the product. Never show anyone walking off.
- **Shoot geometry goes in `clone.json`, not the code.** `comp` takes `seam`, `feather`, `band` (columns where either side can reach across), `table_y` (below this row, only props move), and `tray` (`[row start, row full, seam x]`: a prop on the left that reaches past the seam keeps the left take there, or `null` for none). `labels` takes `x` (the center of each half), `y`, and `zoom_y`. For every new shoot, measure them from a plate frame; the script defaults are only placeholders.

**Audio check before the render.** Plan and assemble the audio only, then transcribe it beat by beat. Clipped words show up in a minute instead of after a 30 min render. Other options: `comp.l_reach` (the left take's props on the right side never win), `cover` clips with `{"at", "crop"}` (zoom on the listener's prop), `keep_clock` on a turn moved out of order, image labels (`label: "<path>.png"`, e.g. a logo + price).

**Check before captions.** Grab frames wherever an arm or prop crosses the middle, then zoom in. Look for ghosting (the right take's own copy of a prop blending over the left one) and see-through edges. If the user says "it's distorted", it's almost always the comp, not the footage: find which take each pixel came from (`clone_comp.py … --debug` writes the alpha) and fix the seam or the `tray` zone. Don't blame glare in the footage first.

## 4. Captions, labels, overlay, loudness
```bash
ffmpeg -v error -y -i work/<reel>/cut.mp4 -ar 16000 -ac 1 work/<reel>/cut16k.wav
tools/whisper.cpp/build/bin/whisper-cli -m models/ggml-large-v3-turbo.bin -f work/<reel>/cut16k.wav -l en -ojf \
  -of work/<reel>/capwords -ml 1 -sow --dtw large.v3.turbo -np
python3 scripts/clone_captions.py <reel> <output-name>    # -> output/<output-name>.mp4 at -14 LUFS
```
Set these in the `captions` block of `clone.json`:
- **Captions.** One word at a time, in the user's caption style (`default_caption_style`, fonts from `brand-kit/` in brand mode, native UGC style for client work). **Two colors, one per self** (`colors`), so viewers always know who's talking. Neutral default: old self in a warm highlight color (yellow), new self in white; use the brand's `--accent` instead if the user prefers. In splits, each side's words sit under its own half (`split_x`, `split_y`); on zooms they're centered (`zoom_y`). `fixes` corrects words whisper misheard; `keepCase` keeps names capitalized. If the brief has an `## Algospeak` list, apply those swaps too.
- **Side labels.** `label_outline: 6`, `label_style: "shadow"`: white text with a soft dark shadow behind it, not a hard black outline (clean, but it still reads over a busy set). The label stays on punch-ins, above the talker's head.
- **Color burst** (`burst`). For the "comes in so many colors" line: every product option pops in as a white-edged sticker cutout, 0.09s apart, with one pop sound each at volume 0.3 (from `assets/sfx/pop/`), then they all pop out together. Make transparent cutouts of each option (`npx hyperframes remove-background` on product photos) into `assets/<product>-colors/cutout/`, list them as `items`, retime them to the line's words, and keep the grid clear of the side labels.
- **Loudness.** The script ends with a two-pass loudnorm to **-14 LUFS** (`lufs`; `null` to skip). -16 tends to sound quiet next to other reels in the feed.

## 5. Check and deliver
- Frames at the burst, at every punch-in, and wherever an arm crosses the middle. Then the banned-word check: no `always_banned` word (`config/project.json`) or brief-banned word in `work/<reel>/captions.json`, `clone.json` or anything on screen (`grep -i <word> work/<reel>/captions.json work/<reel>/clone.json`).
- Deliver: open the master for the user (macOS: `open -a "QuickTime Player" output/<name>.mp4; open -R output/<name>.mp4`). No chat copies.
- When the user keeps one version ("just focus on that one"), all later notes go to that version only.
- New lessons from each clone reel go in `EDITING-RULES.md` under "Clone split" (dated); general technique changes go into this file.
- Then do "After every video: learn" (step 5 of `reel-edit`): log the reel in `reference/video-log/<brand>.md` (both sides' lines as the final script, labels, framework "Clone split-screen", the user's notes), writing lessons to `script-writing/LESSONS.md`, results when posted.

## clone.json at a glance
```
note, speed (1.1), pad [in, out], start {L: s, R: s}  (where each side's footage begins)
tighten {db, gap, keep}                                (pause cutting; keep 0.08)
punch_crop_4k / punch_crop_4k_L [x, y, w, h]           (zoom crops in 4K source pixels, right / left)
comp {seam, feather, band, thresh, table_y, tray}      (shoot geometry; measure per shoot)
labels {x: [L, R], y, zoom_y}                          (side label positions)
takes.L / takes.R: take, label, plate (s), good [[in, out, take]...] (clean listening stretches),
                   avoid [[in, out]...], voice_ok [[in, out]...] (noise that isn't speech),
                   sources {take: {shift, eras [[in, out, "A"]...]}}
turns [{side, beat, clips [[in, out, "punch"|"cover"?]...], listen? [[in, out, take]]}]
captions {size, colors {L, R}, split_x {L, R}, split_y, zoom_y {L, R}, keepCase, fixes,
          label_outline, label_style, burst {at, until, items [...]}, lufs}
```
