# ASMR-style demo: the recipe and the calibration

The reasoning behind the `asmr-demo-edit` skill, worked out over several products and many rounds of notes. Read it before the first cut of a new product.

## What the format is
Top-down, hands only, one handheld take of a product being unboxed, opened or set up. Cut hard into a ~25–30s video. No talking, no captions, no music by default. The real camera audio (zips, lid slides, caps, jar lids, dials) stays as the base and a small set of real sounds is layered on top as BOOSTS. A text hook on the first ~3s only.

The format comes from top-down "everyday carry" product reels, which measure at about 3.5 sounds per second, a median length of about 24s, one close-mic'd sound per visible action, loud on mechanisms, and a low hit on the biggest reveal. Their look: warm, top-down on a plain surface, the product alone in the middle at 0s, hands entering from the bottom, a macro detail at about 3s, then a flat-lay. Those reels usually *replace* the camera sound with foley. This recipe keeps the creator's own sound and boosts it, which works when they record their ASMR on purpose. If the camera audio is noisy, fall back to replacing it (`camera_gain` 0).

## Recipe
1. **Story order, payoff-only windows.** Minutes of raw become ~25s. Each shot is just the moment that pays off, about 0.5–1.3s of raw. Start each shot at (or 0.15s before) the action, end about 0.3s after. Never show the approach or the fumbling.
2. **Fast = more cuts, not just more speed.** Cut rate matters most. Typical speeds 1.1–2.1x. "Speed it up a little" = every shot about 10% faster.
3. **ASMR moments stay at real speed (1x or close):** the cap pop, the lid or tray swipe, lock dial clicks. They get little or no boost.
4. **Punch-ins are hard cuts, not animated zooms.** About 1 in 3 shots is a 1.25–1.6x crop of the 4K source on a satisfying moment. Pattern: wide shot, then punch-in on the same moment, audio continuous across the cut. The zoom origin keeps the key part in frame (the ring, the lock, the logo). Any shot over ~0.8s gets split into wide + punch-in.
5. **Show the signature moments, trimmed hard:** the opening (also used as the hook and kept again later, at the same speed), each feature (lock, dividers, compartments, the item going in), the close, the hero.
6. **Cut what the user calls dead:** anything shown twice (except the deliberate hook copy), tools never actually used, failed attempts.

## Calibration (the pace that got signed off)
| | First signed-off version | Later version, called "the perfect edit" |
|---|---|---|
| cuts/s | 1.68 | 2.25 |
| average shot | 0.60s | 0.44s |
| time-weighted speed | 1.57x | 1.82x |
| punch-ins | 14 in 44 shots | 15 in 70 shots |
| sound boosts per second | 1.15 | 1.41 |

Start the next product at the right-hand column: about 2.0–2.3 cuts/s, ~1.8x, ~1.4 boosts/s, every 5s window with 6+ boosts, non-ASMR shots 1.8–2.2x (set-downs and quick taps 2.6–4x), ASMR moments 1x–1.15x, nothing over 0.8s without a punch-in. A +10% version (2.42 cuts/s) was built and rejected: don't go above that band unasked.

## The hook transition (finger-snap or any hand-triggered reveal)
- Start on the first movement, never a still product.
- Speed up the setup (about 2.4x), skip idle time, show the triggering action (snap, tap, pinch) at about real speed.
- Cut ON the frame where the action finishes, before the hand lifts or leaves. Never show the exit.
- The trigger sound lands on or 1–2 frames before the cut; the effect sound (pop, whoosh) lands on the cut.
- The landing shot is hands-free, the cleanest centered frame anywhere in the take, the same size and place as what was hidden. Don't show the in-between (the box opening, the bag lifting out).
- If the user sends a clip or screenshot of the moment they mean, find it in the raw by frame matching and use that exact moment; don't guess from the loudest audio spike.
- Build the hook first and show it alone; it takes the most rounds.

## Sound principles
- Camera audio = base. Boosts 0.25–0.55; strap or clip seating hits up to 0.85.
- **Match the sound to what it really is:** zipper = zipper, lid = lid, dial = dial click, velcro = velcro, finger snap = finger snap, strap = cloth or whip, clip-on = a real click or snap. Never a generic whoosh on a product action.
- **Align by onset, not by peak:** line up the sound's first transient with the camera's first transient. Early boosts were the most common complaint. After any speed change, rebuild the plan from the cut's audio.
- **Every boost needs a visible cause in the frames**, not just a camera spike. No sound while a hand only grips or carries; sound when the object seats.
- "Satisfying" extras only on obvious beats (a chime when something shiny shows, a pop when something pops out, a swish on a flip). About 30 boosts in 26s, never more than one sound per visible action, never two effect sounds within ~0.5s unless they stack on purpose, one ring-type sound per 4 seconds.
- Fill quiet gaps so the middle doesn't feel slower than the ends.
- Variants: boost-0 = main picks, boost-1 = alternates, camera-only = no boosts, so the user can compare.

## Repeated and multi-step actions
- Repeated actions: one short shot each with its own sound and a cut between (two jars = two shots). A carry-and-place needs about 0.4s of run-up.
- Multi-step actions: one short cut per stage at about 0.25s, jump-cut over the struggle. Fumbling gets cut, not sped up: fast cuts of fumbling still read as resistance.
- Same-subject cuts keep the subject at the same screen point. A stepped zoom-out (2.2, 1.9, 1.6) reads as an impact on a drop.
- Show each object's origin (where it lives in the product) before it's used. List the objects and their first appearance.
- Judge one long stretch of the same action as dead after about 4s.

## Endings
End on motion, on the last action, earlier rather than later: the product alone, hands out, real footage, a soft landing sound. A frozen hold on the hero frame is a per-video choice, not the default; ask before adding one.

## Music-led version (optional)
When the user wants music under it:
- Cut on the beat: every shot 1 or 2 half-beats long (change the window length at the same speed), no overlaps; the drop lands on a reveal shot. Remove time in 4-beat groups. Loop the track once if needed so its end hit lands near the last shot.
- Keep camera audio only where it's satisfying (a rattle, a pop, a twist, brushing); everything else is music. Few boosts, at low level.
- A short muted skit clip as a hook option: silent clip + text, hard cut on a music beat to the product video. Build order: silent clip + overlays, concat with the cleaned cut, shift every sound by the clip length, mix, then the music pass (track at about 0.2, delayed so a beat hits the cut, fade out at the end, loudnorm -14).

## One body, many hooks
The same approved body can carry several text hooks and openings (and several product colors). Test hooks on one body rather than re-cutting.

## How the user talks about changes
- "almost there" = move 2–3 frames.
- "a little faster" = about +10–15%; deliver it beside the current version and let them choose.
- "way too fast" = go back to the last version they didn't object to, not halfway.
- "this part feels different / slow" = measure that section (cuts/s, speed per shot, held shots, boosts/s) and fix the dip, not the whole video.
