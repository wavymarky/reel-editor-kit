---
name: asmr-demo-edit
description: The "ASMR style" product-demo edit. Turns one long handheld top-down take of a product (unboxing, setup, opening a bag or box) into a ~25s hard-cut video at about 2 cuts a second that keeps the creator's own camera ASMR as the base and boosts it with small real sounds matched to each visible action, then adds a text hook to the first 3 seconds. Use when the user says "ASMR style", "ASMR it", "fast satisfying cut", "make it satisfying", drops raw footage of a product being unboxed, opened or set up with no talking, or gives notes on one of these ("faster", "sound is early", "add a hook").
---

# ASMR-style demo edit

Run everything from the project root. Python scripts need numpy and Pillow (see `SETUP.md`).

## Read before you start
1. `EDITING-RULES.md`: the user's preferences (an SFX section, if any, beats the defaults here).
2. `references/recipe.md` (this skill: the format, the calibrated pace, the hook transition, endings, what notes mean) and `references/sound-map.md` (which sound category goes on which action, volumes, timing).
3. `reference/video-log/<brand>.md` for hooks already used on this product, and the brand's brief (`briefs/<brand>.md`) for client work: banned words, spelling, algospeak, anything that must be blurred or never shown.
4. Related skills: `product-sfx` (finding sound moments and the mixer), `reel-edit` (ingest, final render, sign-off logging).
5. The sound library: `assets/sfx/<category>/`. If it's empty, stop and help the user build a starter set first (`references/sound-map.md`, top). No sounds ship with the kit.

## What the format is (and is not)
- Top-down hands-only take, one angle, no talking, no captions. Music: none by default (neutral default; a music-led variant is in `recipe.md`).
- Hard cuts, about 2–2.3 cuts/s (faster in the opening). Fast comes from MORE CUTS and payoff-only windows, not just speed.
- The camera audio is the base (`camera_gain` 1.5). Added sounds are BOOSTS, not replacements. If the camera audio is unusable (room noise, TV, talking), set `camera_gain` 0 and build the full foley instead.
- Text hook on the first ~3s only, in native platform style, never brand-kit fonts (this is a native-looking format; the user can change that in `EDITING-RULES.md`).
- Not a talking-head reel: skip the caption and storyboard-picker steps. Don't skip showing the user versions: they decide by watching and listening.

## Workflow
1. **Ingest.** `python3 scripts/reel.py ingest <take>`. iPhone HDR converts through macOS `avconvert`; long 4K clips (over about 60s) must be converted in chunks with `python3 scripts/hdr_chunks.py <take>` (exact `outpoint` per chunk, or the picture drifts from the sound). Check alignment against the original at 5 points (within one frame).
2. **Find the moments.** `python3 scripts/sfx_events.py <video>` (visual stops, cuts, camera audio onsets). Also make an audio activity map of the whole raw (level per 0.1s) once and keep it; every boost will be placed on a real onset from it.
3. **Write the shot list** `work/<take>/edl.json` (`"mode": "ugc"`, plus `"brief"` for client work, `segments[]` of `{scene, in, out, speed, keep, note, zoom, origin}`). Shape:
   - Opening hook beat (the most satisfying action: lid lifts, cover slides, snap, item pops out) cut tight at about 1.8x. Keep it again later in story order (deliberate duplicate, same speed both times).
   - Then story order, payoff-only windows (about 0.5–1.3s of raw each). A shot starts at the action (or 0.15–0.3s before a click) and ends about 0.3s after. Never show approaches or fumbling.
   - Speeds 1.1–2.1x; ASMR actions (pops, lid swipes, dials) at 1x or close. Keep neighbouring speeds close.
   - Punch-ins: about 1 in 3 shots, a hard-cut 1.25–1.6x crop of the 4K source with `zoom` and `origin` (keep the key part in frame). Pattern: wide shot, then punch-in on the same moment. No animated zooms.
   - Any shot over about 0.8s gets split into wide plus punch-in.
   - Whole-video speed nudge only when asked ("speed it up a little" = every shot about 10% faster).
   - **Transition rule (every hand-triggered cut):** cut ON the frame where the action finishes (the pinch, the click, the tap), before the hand lifts or leaves; the trigger sound lands on or 1–2 frames before the cut and the effect sound (pop, whoosh) on the cut; the next shot starts already settled, same spot and size. Never show the exit.
   - **Snap hook (finger-snap or tap reveals):** start on the first movement, never a still product; speed up the setup (about 2.4x); show the snap at about real speed; end the snap shot about 0.25s after the snap onset and hard-cut to the finished product already out, in the same spot and size, with a pop on the cut. Don't show the opening in between. If the user sends a clip or screenshot of the moment they mean, locate it in the raw by frame matching instead of guessing from the audio.
   - **Ending:** end on motion, on the last action, earlier rather than later. No frozen hold unless the user asks for one.
4. **Cut.** `python3 scripts/reel.py cut <take>` makes `cut.mp4` and `cut_map.json` (real cut start of every shot). Look at a contact sheet of the shots, check for duplicate raw ranges after every edit (match on `in` as well as note), and measure cadence (below).
5. **Measure the cut drift right after every cut:** `python3 scripts/cut_drift.py <take>` (real shot starts can run up to ~0.2s later than `cut_map.json` by 30s; without the correction, unsnapped boosts play early). If its fit shows a constant offset at the start, use `python3 scripts/cut_starts_pic.py <take>` instead (measures shot starts from the picture). Both write `work/<take>/cut_drift.json`.
6. **Clean the camera audio before mixing.** Spectrogram the cut and apply the chains in `references/camera-audio-filters.md` (high-pass 220 Hz, notch any tone, denoise, gentle gate; a steady hiss gets the strong denoiser only over its stretch) to make `cut_clean.mp4`. Never gate hard: it chops the ASMR.
7. **Plan the boosts.** Copy `references/make_plan.py` to `work/<take>/sfx/`, list each action by its RAW time with a main pick and alternates from `references/sound-map.md`, and run it. It maps every raw time through `cut_map.json` to each place it appears in the cut (hook copy included), applies the drift, and snaps real-sound boosts to the camera's own onset (by-time kinds like transitions, snaps and sparkles are placed by time).
8. **Mix.** `python3 scripts/sfx_mix.py work/<take>/sfx/sfx-plan.json --variant 0 --out output/<take>-options/<take>-v1_boost-0.mp4`; variant 1 for the alternates; copy the camera-only cut as a third option. Sounds align by ONSET to the camera onset. Loudness goes to -14 LUFS.
9. **Hook.** Only once the body is approved (see Hook below).
10. **Send.** A light preview (libx264 `-b:v 5M`, `-movflags +faststart`, well under 30MB); keep full-quality masters in `output/<take>-options/` (version in every file name, older ones in a subfolder). At sign-off, open the master for the user (macOS: `open -a "QuickTime Player" <file>; open -R <file>`).
11. **Learn.** After each round of notes, add dated rules to `EDITING-RULES.md` (and update `references/recipe.md` or `sound-map.md` here if a general rule changed). At sign-off: `python3 scripts/video_log.py <take>`, a video-log entry in `reference/video-log/<brand>.md` (shot order, hook text, framework "ASMR demo", the user's notes per round), shipped hooks in `reference/hook-bank.md`. When results come in, fill the Results line and `script-writing/LESSONS.md`.

## Sound rules (in order of how often they get corrected)
1. **Match the sound to what it really is.** Zipper = zipper, jar lid = jar lid, dial = dial click, velcro = velcro, finger snap = finger snap, strap = cloth or whip, clip-on = a real click or snap. Not a generic whoosh on a product action.
2. **In sync, by onset.** Early boosts are the #1 complaint. Line up the sound's first transient with the camera sound's first transient, never its loudest point. After any speed change, rebuild the plan from the cut's audio. For hooks and clips, step frame by frame: a clip-on sound goes where the clip is seated, not where it first touches.
3. **Keep the creator's ASMR.** No boost where the camera already recorded a great sound (a cap pop, a lid swipe); at most a mini boost on the hook copy (0.35, max 0.5s). Boosts 0.25–0.55; clip-on hits up to 0.85.
4. **One sound per visible action**, and a "satisfying" extra only on an obvious beat (a chime when something shiny shows, a pop when something pops out, a swish on a flip). No brush or bristle sound unless the brush is used. No sound without a visible cause (no slide on hands reaching for a pocket).
5. **Clicks close together, shots cut to the click.** Lock dials and clip-ons about 0.5s apart or less, no approach.
6. **Fill quiet gaps:** about 1.2–1.5 boosts per second on top of the camera sound, every 5s window at 6+, so the middle doesn't feel slower. Transition whooshes soft (0.25–0.3) and few.
7. **Never double a sound the camera already did well**; boosts layer on it. Variants let the user swap (variant 0 mains, 1 alternates, camera-only to compare).

## Cadence check (before sending any version)
When the user says "this part feels different" or "slow", measure by section: cuts per second, shot length, speed per shot, punch-ins, sound events per second. Typical failures: a speed dip (1.8x, then three shots at 1.05x, then 2.1x), held shots with no cut inside, fewer sounds in the middle. Fix those, not the whole video. Targets are in `references/recipe.md` (Calibration).

## Hook
- `python3 scripts/hook_png.py --lines "line one|line two" --tail "me:" --style outline --top 300 --video work/<take>/cut_clean.mp4 --out-video work/<take>/cut_text_<name>.mp4`, then `sfx_mix.py` with a plan whose `video` is that text cut. `--style shadow` gives a soft drop shadow instead of a border; `--emoji` puts an emoji on its own line at about the text size.
- Formats that work: a quote someone in the creator's life would say, then `me:` under it (white, thick black border, about y 300); a POV line ("POV: a bag replaces your whole setup"); a gift line. Ask the user which hook formats have performed for them and save winners in `reference/hook-bank.md`.
- Text inside the 175px side margins (max line 730px), no trailing period. Hooks run 0–3.2s. Test several hooks on the same body, one body and many hooks.

## Pre-flight checklist (before every preview)
1. Shots listed by raw time: chronological, no overlaps, each labeled action visible in its frames (check frames, not just timestamps).
2. Every object's origin shown before it's used.
3. Hook starts on movement and cuts on the action's last frame; the landing shot is hands-free and the same size and place.
4. Cadence measured (cuts/s, speed by 5s window, boosts/s); no dead start before an action; no fumbling shown (jump-cut it).
5. Every boost on a real camera onset (activity map) or a by-time cue; nothing while a hand only carries; no two effect sounds within 0.5s; one ring-type sound per 4s; no doubled boost where a late shot reuses hook footage.
6. Camera audio cleaned (spectrogram), preview under 30MB, version in the file name, the edl and plan kept with the take.
7. Report plainly that you can't hear the audio; say what you changed and which sounds are the alternates.

Offer minor cuts as a list; apply none unasked. What notes like "almost there" or "a little faster" mean in frames and percent is in `references/recipe.md`.

## Don'ts
- No captions, no talking, no brand-kit fonts on the hook in this format (unless `EDITING-RULES.md` says otherwise). Music only when asked.
- No long zips or "not smooth" moments: a short fold, press and lock beats one long fast zip.
- No file over 30MB in chat. Don't post or send anything anywhere; the user posts.

## Ask, don't assume
- Which sounds does the user like after listening? Keep favorites (`references/sound-map.md`, Favorites).
- Is the new product's "signature moment" the hook?
- Music or no music for this one? Which hook formats have worked for them before?
