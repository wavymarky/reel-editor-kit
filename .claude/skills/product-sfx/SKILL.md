---
name: product-sfx
description: Sound design for product demos and ad videos: which satisfying sound goes on which visible action. Looks at the footage, finds the moments where a sound should land, labels what's happening (zipper, pen click, item set down, fabric, big reveal), proposes a main sound plus two alternates for each from the user's own licensed library, and mixes preview versions the user can listen to and swap. Use when the user says "add sound effects", "sound design", "make it satisfying", "SFX for this product", "ASMR it", when editing a product demo or ad, or when they give notes on sounds ("swap the sound at 4s", "more satisfying").
---

# Product SFX

Run from the project root. Python scripts need numpy and Pillow (see `SETUP.md`).

## Read first
- `EDITING-RULES.md`: the user's sound rules win. Neutral defaults until they say otherwise: real recorded sounds only (ask before using synthesized or AI-generated ones), one sound per visible action, never double a sound the camera already has.
- `.claude/skills/asmr-demo-edit/references/sound-map.md`: the category folders, which category goes on which action, volumes and timing, and how to check what a sound file really is.
- `.claude/skills/asmr-demo-edit/references/recipe.md` when the camera already has good handling sounds (the boost approach).
- `assets/sfx/README.md` (the user's library: file, category, length, hit time), if it exists.

## The library (bring your own)
No sounds ship with the kit. Put licensed sounds in `assets/sfx/<category>/`: `thud/`, `click/`, `snap/`, `finger-snap/`, `rustle/`, `transition/`, `zipper/`, `velcro/`, `lid/`, `whip/`, `bristle/`, `pop/`, `sparkle/`, `sub/`. Sources: a sound library the user subscribes to, their own close-mic recordings of the real product (often the best), and as a starter set the one-shots that ship with the HyperFrames `media-use` skill (`.claude/skills/media-use/audio/assets/sfx/`: click, pop, whoosh, impact-bass, chime, sparkle and a few more). Don't lift sounds out of other creators' videos for anything published: their audio is a finished mix of music, foley and edit, and it isn't yours. If the library is empty or thin, say which categories are missing before planning.

## What makes product sound design feel satisfying
Measured on top-performing top-down product reels:
- **Density:** about 3.5 sounds per second in nearly every reel (range 1.8–6.9). Median length about 24s.
- **Three layers:** (1) close-mic'd foley, the bulk, one sound per visible action; (2) sometimes a quiet tonal or music bed that dips when a mechanism is the star; (3) a few low hits (sub drop, impact) on transitions and the biggest reveal, 1–3 per video for most products.
- **Types and what's on screen when they play:**

| Type | What is on screen |
|---|---|
| **thud** | A small hard object lands in the palm or on the surface, is first set down, or is picked up |
| **click** | A tool or mechanism worked in the fingers: opening, flicking, a lighter, a pen click, a card slid, a case closing |
| **snap** | A bag, pouch or pocket opened or closed: zipper pull, velcro, buckle, a flap, an item slid into a pocket |
| **rustle** | Fabric handled: a bag flattened, unfolded, tilted, pushed open. Longer, so match the length of the move |
| **sub** (low hit) | The first reveal, the cut into the macro close-up, the biggest moment |
| **transition** | Not on the product: a soft whoosh or cloth sound (0.4–0.6s) on the cut into a new section, a full-frame sweep or a push-in |

- **Satisfying mechanisms get their own beat.** Some sounds have no link to the product's job: a mechanism clicks, a wallet ratchets, a pen snaps back, just because it feels good. If the product has a mechanism, magnet, clasp or zipper that's satisfying to watch, make it the loudest thing and keep music away from it. One click per visible movement: a ratchet that moves 5 times gets 5 clicks about 0.12s apart, never a looped texture. The sound is no longer than the action, and nothing keeps playing after the hand stops.
- Mechanism-led products perform about as well as anything else in this genre: the sound is the product.

## Workflow
1. **Find the moments.** `python3 scripts/sfx_events.py <video>` writes `work/<take>/sfx/events.json` and `events.jpg` (numbered contact sheet). Moments come from three signals: something stops moving (contact), a hard cut, a sound already in the camera audio. It over-reports on purpose.
2. **Look at every numbered frame** (and step the footage at 15–30 fps where it's unclear). Label each: what's happening and its type from the table. Drop moments where nothing audible would really happen. No sound without a visible action.
3. **Write `work/<take>/sfx/sfx-plan.json`** (format in the header of `scripts/sfx_mix.py`). Each event gets a main pick plus two alternates (same type, different sound; paths from the project root always resolve, e.g. `assets/sfx/click/click-02.wav`), a volume, and a one-line "what's happening". The sub hit goes on the biggest reveal only. For cuts made from raw footage, list events by raw time and let `.claude/skills/asmr-demo-edit/references/make_plan.py` map them into the cut.
4. **Show the plan as a table** (time, what's on screen, main pick, alt 1, alt 2) and stop. Don't render until the user has seen it, and say which events were a judgement call.
5. **Render options.** `python3 scripts/sfx_mix.py <plan> --variant 0` (all main picks), `--variant 1` (all first alts), `--variant 2`. Event keys: `len` trims a long sound to fit a fast cut; `"align": "hit"` lands the loudest moment on `t`; `"start": true` plays from the file's first sample (zippers, cloth). The mix is loudness-normalized toward -14 LUFS. The user listens and says "use variant 1 but event 4 from variant 2" or "swap 6 to click-05"; re-render with `--only 4=2`. Start with `camera_gain: 0` when the camera audio has room noise or a TV, and 1 when the real sound is good.
6. **When they approve,** copy the chosen sounds into the take's reel.json `sfx` list (`"hit": t`; schema in `effects/README.md`) and log what they picked and why in `EDITING-RULES.md` (dated). Reuse the same plan on their other takes of the same product (`python3 scripts/sfx_carry.py <approved-take> <other-takes…>` for cuts of the same raw footage). Move sounds they love into favorites (`sound-map.md`, Favorites).

## When the camera already has good ASMR
Keep the camera sound as the base (`camera_gain` about 1.5) and use library sounds only as boosts (0.25–0.55), placed on the camera's own sound onsets so they line up. Match each boost to what the sound really is (zipper, jar lid, dial, velcro, strap, finger snap), and give no boost to moments the user wants natural. Use `"start": true` to line up a sound's start (zippers, cloth) instead of its loudest moment. Satisfying actions stay at real speed. The full approach is the `asmr-demo-edit` skill.

## Transition and movement sounds
In reels that feel premium, a soft whoosh or cloth rustle (0.4–0.6s) lands on the cut into a new section, on a full-frame sweep, or on a push-in. Add about 6 per 30s at volume ~0.28, with the sound's peak on the cut (`"align": "hit"`) or its start 0.05s before it (`"start": true`). Zipper and strap shots should run long enough to hold the whole pull; start the zipper sound on the first pull of the slider.

## Placement rules
- Land the sound on the frame of the action: onset on the camera's onset when there is real sound, peak on the frame when there isn't. Step through at 30 fps to check; if it feels late or early, move `t` one frame at a time.
- If the camera recorded the real sound well, don't add another on top unless it's a deliberate boost; otherwise either keep the camera sound or mute that segment and use the library one (never both at full level; they flam).
- Levels: handling sounds about 0.4–0.6, sub hit about 0.35–0.45, under music about 0.35. Check the mix on phone speakers.
- Vary: don't use the same file twice in a row. Mix main picks across the same type.
- Gaps matter. A busy 3 sounds per second works for a flat-lay where hands move constantly. For a slow macro shot, 1 per second or less.
- You can't hear the audio. Types and timing come from waveforms and what's on screen; the user's ears are the check. When they correct a label, fix it in `assets/sfx/README.md`.

## Ask, don't assume
- Which sounds are licensed for published videos, and which are reference only?
- Which sounds does the user actually like after listening? Star them as favorites.
- Music under it, or sound design only?
