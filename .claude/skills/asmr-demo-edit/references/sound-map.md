# Sound map: which sound goes on which action

No sounds ship with the kit. Build a licensed library under `assets/sfx/<category>/` using the folder names below, so plans stay readable and alternates are easy to find. Good sources: a sound library you subscribe to, your own recordings (often the best: record the real product close to the mic), and as a starting set the one-shots that ship with the HyperFrames `media-use` skill (installed by setup in `.claude/skills/media-use/audio/assets/sfx/`: `click`, `click-soft`, `pop`, `whoosh`, `whoosh-short`, `whoosh-cinematic`, `impact-bass-1/2`, `chime`, `sparkle`, `ping`, `riser`, `key-press`). Copy those into the matching folders (`click/`, `pop/`, `transition/`, `sub/`, `sparkle/`). Don't lift sounds out of other creators' videos for anything you publish.

In a sfx plan, `pick` and `alts` can be a file path from the project root (`assets/sfx/click/dial-01.wav`), which always resolves, or a bare name if `scripts/sfx_mix.py` searches that folder. Keep a short `assets/sfx/README.md` listing each file, its category, length and where the hit is.

## Categories (folders) and what they go on
Volumes are boosts layered on good camera audio (`camera_gain` about 1.5). With the camera muted, raise them about 0.1–0.2.

| Visible action | Category folder | Volume | Timing and notes |
|---|---|---|---|
| Small hard object set down, picked up, lands in the palm; panel or tray set down | `thud/` | 0.3–0.5 | On the frame it lands. One thud per holder or part seating. |
| A mechanism worked in the fingers: lock dial, pen, latch, clasp, button, case closing | `click/` | 0.4–0.6 | One click per visible movement, never a looped texture. A ratchet that moves 5 times gets 5 clicks about 0.12s apart. Dial clicks about 0.45s apart. |
| Lock or latch closes | `click/` (latch-type) | 0.45 | Boost the first lock click too. |
| Something slides into its slot, a panel lands back, a pouch flap or clip seats | `snap/` | 0.4–0.5 | On the frame it seats, not where it first touches. |
| Strap clip or buckle clicks on (each side) | `snap/` or `click/` | 0.85 | One hit per side, placed where the clip is seated. These can be the loudest boosts. |
| Finger snap | `finger-snap/` | 0.5–0.9 | 1–2 frames before the cut it triggers (see the hook in `recipe.md`). |
| Fabric handled: a bag flattened, unfolded, a strap whipped out; a hand sweeping across | `rustle/` | 0.3–0.35 | Longer (0.5–1s): match the length of the move. Use `"start": true` to line up the sound's start. |
| Cut into a new section, a full-frame sweep, a push-in | `transition/` (soft whoosh or cloth) | 0.25–0.3 | Few: about 6 per 30s. Peak on the cut (`"align": "hit"`) or start 0.05s before it. |
| Zipper | `zipper/` | 0.5 | `"start": true`, start on the first pull of the slider; `len` to the shot. Hold the shot long enough for the whole pull. |
| Velcro peel | `velcro/` | 0.4–0.45 | Real velcro, one per peel. |
| Jar or bottle lid twisted, set, or a lid slid off | `lid/` | 0.35 | A slide boost on a hook copy only, max 0.5s, under the real camera slide. |
| Cover or tray flipped, a 360 spin | `transition/` (swish) | 0.35–0.4 | `len` 0.5–0.8. |
| Strap pulled out or lifted | `whip/` (short tonal whip) | 0.3–0.35 | One per pull. Not a thud or a rustle on straps with buckles (it reads as a jingle). |
| Brush sweep, finger run through bristles or a comb | `bristle/` | 0.35 | Trim with `len` to the exact sweep. A finger run is a fast tick-tick scrape, not pops. Only if the brush is actually used. |
| Small cap, sticker or insert pops out; packing pokes | `pop/` | 0.38–0.45 | Short (`len` ~0.16 for pokes). One pop per poke. |
| Something shiny shown (stickers fanned out, a logo catching light) | `sparkle/` (chime, twinkle) | 0.25–0.4 | Only on an obvious beat. At most one ring-type sound per 4 seconds. |
| Biggest reveal, cut into the macro close-up | `sub/` (sub drop, low impact) | 0.35–0.45 | 1–3 per video. |
| End of the video: the product alone, hands out | `thud/` (soft) or `rustle/` | 0.4–0.5 | A soft landing sound, not a cartoon pop. |

**Leave alone (no boost):** any moment where the camera already recorded a great real sound (a cap popping, a lid swipe, a jar rattle). Note these per product in `EDITING-RULES.md`.

## A name is not a sound: measure it
Library names lie. Files named "snap" are often thuds or cloth moves. Before trusting one in a role, measure it (ffmpeg + numpy): the share of energy under 600 Hz, the share at 1–4 kHz, the attack time and how fast it dies.
- **A real human finger snap:** almost no energy under 600 Hz (about 1%), most of it at 1–4 kHz, attack under about 1 ms, dies in about 10–20 ms. A slow attack (tens of ms) reads as a click, not a snap.
- **Really a thud or tap:** 70% or more of the energy under 600 Hz. Use it as a thud whatever it's called.
- **Soft, slow-attack "snaps":** more of a pouch or cloth move. File them under `rustle/`.
- When the user says "snap", ask whether they mean a finger snap or a pouch/clip snap.
- The same check on the camera audio finds the creator's real snaps: a sharp spike with little bass. A low thud at the same moment is something else (a box flap).

## Recording your own one-shots
- A short screen or voice-memo recording works. On macOS, screen recordings only capture sound with the microphone turned on in the capture options; check the file has an audio track.
- Keep only the first ~0.15s of a snap if the room echoes after it; high-pass 120 Hz, short fades, normalize to about -1 dBFS.
- Save the source file next to the clip and note the hit time in `assets/sfx/README.md`.

## Favorites
When the user likes a sound ("that one, use it again"), copy it to `assets/sfx/<category>/fav-<type>-<n>.wav`, note what it was used on, and use favorites first in that role next time.
