---
name: product-cgi
description: 3D CGI product animations for any brand. The product is built in Three.js inside HyperFrames from real photos of it (not AI-generated), with a turntable spin, opening and filling moments, spec text, versus-the-old-thing comparison rounds, and satisfying one-per-action sound design. Covers getting reference photos, turning photos into textures, modelling the shape, the accuracy check against the photos, motion and pacing, text, SFX and music, and the final 1080p delivery. Use when the user says "CGI", "3D product", "motion graphic of the product", "turntable", "animate the product", "product vs <old thing>", or wants an ad-style render of a physical product.
---

# Product CGI

Two formats this skill has been used for, both for a slim leather pouch case:
- **Hero turntable:** hook text, the case spins in, tips toward camera, opens, the contents drop in one by one, magnets snap it shut, then edge-on (to show it's slim), back (logo) and hero front.
- **Versus:** "<product> vs <old thing>". Two cards, four rounds (e.g. SLIM/ROUND, QUIET/LOUD, SECURE/LOOSE, DISCREET/VISIBLE); the winner fills up and snaps shut, then a checklist and a short hold.

To start a new product, copy `template/` from this skill to `work/<p>-cgi/` (step 3). Run from the project root. Python scripts need numpy and Pillow (see `SETUP.md`).

Read before building:
- `EDITING-RULES.md`: the user's CGI and SFX rules, if any.
- `brand-kit/DESIGN.md` for the user's own products (colors, fonts), or the brand brief `briefs/<brand>.md` for client work (banned words, claims, brand colors).
- `references/geometry.md`: how to model each kind of product.
- `references/textures.md`: photos to textures.
- `references/motion-sound.md`: timing, pacing, SFX, and the final ffmpeg build.

## Rules (learned the hard way)
1. **Accuracy first.** It has to read as *this* product, not a generic one. Every view the camera shows (front, back, edge, inside, open) must match a real photo. Reviewers catch:
   - wrong proportions;
   - doubled or missing edges;
   - stitching that is thicker on one side;
   - a logo in the wrong place or the wrong shape;
   - missing inside details (bands, magnets, film, dividers);
   - a lid that looks see-through.
2. **Built from real photos**, not AI images. Front from the product photo, back from a straight-on photo, material grain from a close-up. Ask for the shots you're missing (step 1) before building anything.
3. **Compare side by side before showing anyone.** Render the same angle as each reference photo and put them in one image (`ref/*-compare.jpg`). Fix what differs, then show the user.
4. **Real physics.**
   - Things fall out of the *mouth* of a container, never through a wall.
   - A falling lid starts from where it really sat at that moment (decompose its world matrix).
   - Items drop in one by one with gravity and a small settle.
   - A magnetic snap pulls shut quickly at the end (cubic), with a tiny rebound and a scale pulse.
5. **A competitor look-alike is fine as a parody, never the real trademark.** Made-up name, the same category cues (colors, layout, flavor and strength in a similar type style), never the real logo file. Keep the label printed and opaque (no glassy sheen on it) and make the underside of any lid solid.
6. **Show the benefit physically, not as a flat graphic.** "Doesn't bulge" became a 3D fabric drape where the old thing pushes up a mound and the product barely shows. A flat outline graphic of a pocket got rejected.
7. **Open on content.** No title-only intro. The product (or the comparison) is on screen from frame 1 and the title pops in above it with a slice sound.
8. **Pacing.**
   - Give people time to look left and right on each round (~1.5x slower than first instinct), but no lag before the first round.
   - Ending: the action first (fill it, snap it), then one spin, then hold. "Point made." Bring the text in *during* the action, not after.
   - Final speed tweaks are done in ffmpeg (`setpts`/`atempo`), not by re-authoring (e.g. 1.1x, then 1.05x, then a 3s held end).
9. **Text.** Neutral default (in the template): a condensed bold sans, uppercase (Antonio 700, bundled under the OFL). Hook in white, about 168px. Specs about 80px, a soft tint of the background color, with a soft shadow. Short claims: "DITCH THE <OLD THING>.", "HOLDS A FULL <UNIT>", "MAGNETIC SNAP CLOSURE", "SLIM DESIGN. NO MORE BULGE." In checklists, bullets read like "POCKET-FLAT PROFILE — NO VISIBLE BULGE", "PREMIUM LEATHER". For the user's own brand, swap in `--font-display` from `brand-kit/tokens.css` if they want their fonts; ask once and save the answer in `EDITING-RULES.md`.
10. **Background.** A clean studio gradient in the brand's color, deep at the top and lighter behind the product, with a soft radial glow behind it. No floor, no props.

## Workflow

### 1. Gather references (ask, don't assume)
Ask the user for, or pull from the brand's site (save to `work/<p>/ref/site/` with `urls.txt`):
- straight-on front and back, flat on a table, shot from above;
- each edge or side;
- the inside or open state if it opens;
- a close-up of the material (grain, weave, finish);
- any logo, stitching or label up close;
- real proportions (a ruler, or a known object next to it).

Write the details you see as a short list in `work/<p>/NOTES.md`: corners square or round, seams, stitch color and spacing, logo position, what's inside. That list is your accuracy checklist.

### 2. Storyboard and stop
Pick a format:
- **hero turntable**: hook, spin in, the feature moments in order, edge, back, hero;
- **versus**: cards, rounds, winner, ending;
- **feature loop**.

Order the specs in the order the product can *show* them (fill, then snap, then slim). Write the beats with timings and the text for each (the `reel-edit` storyboard picker works here too if there are real alternatives). **Stop for the user's approval before building.**

### 3. Scaffold
```bash
cp -R .claude/skills/product-cgi/template work/<p>-cgi
python3 work/<p>-cgi/make_textures.py      # prints the tools: grid, warp, flatten, bump, tile
cd work/<p>-cgi && npx --yes hyperframes@0.8.159 lint && npx --yes hyperframes@0.8.159 snapshot --at 0.5,3.5,5.1,7,9
```
(Use the HyperFrames version pinned in the project's `package.json`.) `index.html` already has the scene and a working timeline: renderer, studio lights, environment, time-driven `renderAt(t)`, hook and specs text, a product built from the `CONFIG` block, items dropping in, the snap. To fit a new product:
1. Set `SHAPE`, the sizes and the texture paths in the config block.
   - `"tin"`: the lid hinges open and items drop in.
   - `"slab"`: a solid box that only turns; it takes no items.
   - `"bottle"`: a lathe profile with a label band.

   A missing texture just leaves the fallback color, so it renders before any photos are in. The 3 nested-structure lint warnings are expected and harmless.
2. Swap or extend the geometry using `references/geometry.md` (e.g. the parametric walls for a case that opens).
3. Retime the beats (`BEATS` in the 3D script and the GSAP times must match), and write the text.
4. Set the background gradient to the brand's color.

### 4. Accuracy loop
Snapshot each angle that matches a reference photo, stitch them side by side with the photo (Pillow), and check them against the NOTES.md list. Repeat until it matches, and only then show the user. Check:
- the open state;
- the inside;
- every edge at grazing angles;
- that nothing intersects (items inside walls, lids through bodies).

### 5. Render
```bash
npx hyperframes render . -q high -o renders/<p>-vN.mp4
```
Save the silent render to `output/<p>-silent-vN.mp4`. Then:
1. Build the SFX: `python3 work/<p>-cgi/sfx.py` (template) writes `sfx-mix.wav` from the user's library in `assets/sfx/`.
2. Mux it with the ffmpeg recipe in `references/motion-sound.md`. That gives a music version (only if music is wanted) and an SFX-only version, with optional speed and end hold.

**Use a new file name for every version** (`-vN`). Players like QuickTime freeze on a file that gets overwritten while it's open; close old documents first (macOS: `osascript -e 'tell application "QuickTime Player" to close every document'`).

### 6. Deliver
Open the final for the user (macOS: `open -a "QuickTime Player" <file>; open -R <file>`). Tell them:
- the length;
- the speed;
- the file names (music and SFX-only versions).

Save any new preference to `EDITING-RULES.md`, with the date. Then do "After every video: learn" (step 5 of `reel-edit`): log the video in `reference/video-log/<brand>.md` (no VO: shot order and on-screen text; framework "Product CGI"; the user's notes per round), text lessons to `script-writing/LESSONS.md`, results when posted.

## Pitfalls that cost time
- HyperFrames lint: animate only transforms and opacity in GSAP (no `top`, `left` or `fontSize`). A second `.html` file in the folder counts as a second root composition, so name partial files `.txt`.
- Two ffmpeg outputs from one filter graph need `split`/`asplit`.
- Make all randomness seeded (the `rng(seed)` helper). No `Math.random()` and no `Date.now()`.
- Rebuild geometry only when its driving value changes (`lastOpen` guard). Call `computeVertexNormals()` after every reshape.
- Additive clear plastic (`AdditiveBlending`, `depthWrite: false`, `renderOrder: 2`) reads as shiny film. A transmissive physical material came out muddy.
- Sharp noise taps for small items sounded like gunshots. Use soft synthesized "ploops" instead (`ploop()` in `template/sfx.py`).
