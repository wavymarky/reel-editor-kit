# MOTION.md — how graphics should move

Read this before you pick, tweak or build any effect. Left alone, an AI editor tends to produce motion that feels "AI": everything moves the same way at the same speed, enters linearly, and fades instead of transforming. These principles fix that.

The timing tokens live in `brand-kit/tokens.css` (defaults: `--dur-fast` 120ms, `--dur-base` 200ms, `--dur-slow` 320ms, `--dur-reveal` 480ms; easings `--ease-standard` / `--ease-out` / `--ease-in` / `--ease-settle`). In `effects.js` they're `DUR.fast/base/slow/reveal` and `EASE.standard/out/in/settle`. This file is about *how* to use them.

Further reading: School of Motion, "The 5 Stages of a Motion Design Project" (youtube.com/watch?v=1nChUaFL3rc) and "The Fundamentals of Motion Design, Ep. 1" (youtube.com/watch?v=Qli_H8pC2Xs).

## Design first, then motion

A good frame looks good *before* it moves. Smooth animation on a weak frame is just "smoothly weak." Check each beat's frame (the snapshot) as a still first.

- **Contrast by brightness, not just color.** Eyes read brightness differences before hue. Two colors at the same brightness blur together (neon green on neon blue). Text must differ in value from what's behind it. Contrast can also be size, weight or motion.
- **Hierarchy.** Decide what the eye sees 1st, 2nd, 3rd. If everything shouts (the news-channel screen), nothing reads. One focal point per frame.
- **Negative space is a choice.** Don't fill empty space with icons to look busy. One element with room around it reads premium (Apple, ~60% empty). A crowded frame reads like a discount poster.
- **Repetition → pattern → rhythm.** Same font, radius, color and spacing all reel. Rhythm = the same thing with a little variation (same shape, different size or gap). Don't change the beat every few seconds.
- **Related, not identical, not random.** Like a team jersey: same system, each one with its own name and number. Everything identical = robotic. Everything different = scattered.
- **Unity / harmony.** One palette and one style across every scene, so the reel looks like one piece. A deliberate clash is OK only if it's consistent all reel.
- **Balance vs tension.** Everything has visual weight (big, bright, bold = heavy). Symmetry feels calm and trustworthy. Off-balance tension feels energetic (hooks, promos). Pick on purpose.
- **Composition tools:** rule of thirds (subject on one third, text on the other, not both centered by default); leading lines (a line, arrow or gaze that leads the eye; animate the line to make it a move); frame within a frame (card, window or mask that isolates the thing, used sparingly or it becomes a gimmick); a grid with consistent margins so text and graphics land in the same places across every beat.
- **Every element has a reason to be there.** If you can't say why, cut it.

## The 5 stages (how a piece gets made)

1. **Brief:** what it must do.
2. **Concept:** the one idea behind the visuals (e.g. "show, teach, reinforce"). Mind-map words until one clicks.
3. **Design:** key frames as stills, brand palette, enough brightness contrast, the final frame decided first.
4. **Animation:** timing and spacing by hand until it feels right. Tools (particles, expressions) come after the idea.
5. **Audio:** as important as the visuals. Sound synced to the action.

In this pipeline: brief + concept + design = the storyboard and picker (the person decides), animation = build, audio = the SFX pass. Don't skip to animation.

## The three that matter most

1. **Contrast.** One hero move at a time. The thing that matters moves big; everything else moves small or holds still. Mix big and small, fast and slow. If every element does the same move at the same speed, it reads as AI.
2. **Speed.** Think in velocity, not just start/end. Good motion spikes fast and then takes a long, soft settle (a sharp rise, then a long tail to zero). That's `EASE.out`. Never `linear`/`"none"` on anything that enters or exits. Linear is only for slow camera pushes, drifts and loops.
3. **Transform.** Don't fade one thing out and a new thing in. Change it: the box grows into the next card, the word slides into its new spot, the chip becomes the label. Carry one element across the beat so the eye has something to follow.

## Rules that follow from them

- **In fast, out faster.** Enter with `out` (fast start, soft land). Exit with `in`, and shorter than the entrance (`base` out vs `slow`/`reveal` in).
- **Overshoot only for pops.** `settle` / `back.out` is for stickers, chips, bursts and icons. Never on titles, captions or cards that should feel calm.
- **Stagger, don't sync.** Words or items in a group start 60–120ms apart (`stagger` 0.06–0.12). Same start time for all = robotic.
- **Motivated motion.** Every move lands on something said (word time from the transcript) or a visible action. No move "just because". Nothing idles or wiggles while someone talks unless it's the point.
- **Hold to read.** Text stays still long enough to read twice (~0.3s per word, 1s minimum) before it exits.
- **One direction per reel.** Things come in from the same side/axis all reel unless a beat means "opposite".
- **Blur on fast moves.** Fast position or scale moves get a touch of blur on the way in (the `blur` reveal), so they don't strobe.
- **Small distances.** Rise 30–60px, scale from 0.85–0.94, not from 0. Scale-from-0 only for a pop.

## Sound matches motion

- **Real recorded sounds beat synthesized ones.** Synthesized sounds (ffmpeg tones, AI-generated SFX) are what make a video "sound AI". Keep a folder of real recorded one-shots in `assets/sfx/` (see `effects/README.md`) and reach for generated sounds last.
- Map the move to the sound, one per visual event, peak on the frame (`"hit"`): enter/slide = whoosh (airy), pop/sticker = pop (glassy), card or title landing = soft impact, button/feature = a mouse click.
- If a sound-library connector is available, search it for the exact sound instead of settling for a near match.

## UI on screen

- **Real UI, not fake UI.** Never draw a mock app or browser window in HTML. Use a real screen recording or screenshot of the real thing (your screen, the brand's real site/app). Fake UI reads as AI.
- If a screen-recording tool is connected (e.g. OBS over MCP), record the real screen through it.

## Who decides what

Claude does the execution. The person keeps the creative direction: the idea, the hook, which beat gets the hero move. That's why the storyboard stop exists.

## Self-check (before the snap pass)

For each beat's still: is there one clear focal point, enough brightness contrast, room around it, and does it sit on the same grid/margins as the other beats? Then for each effect in reel.json, ask: what's the one hero move here? Does it ease out on the way in and exit faster? Is it on a word? Is anything else moving at the same time that shouldn't be? Any linear entrance, overshoot on a calm title, synthesized sound, or fake UI? Fix it before snapping.
