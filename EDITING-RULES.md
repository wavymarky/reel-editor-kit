# Editing rules

Read this before any edit, storyboard or notes pass. It has two parts:

- **Your preferences** — your own taste, added by the brand-setup skill and grown after every round of notes. These beat the defaults.
- **Defaults** — lessons that hold for most creators: they prevent bugs and quality problems, or are plain good craft. Each rule has a one-line why. Change one only when your preference says otherwise (and write that preference down above).

User-specific values do not live in this file: spelling fixes, banned words, the finals folder, default grade and caption style are in `config/project.json`; colors and fonts are in `brand-kit/tokens.css`. Read those instead of hardcoding.

Pipeline commands below are `python3 scripts/reel.py <command> <take>` (`ingest`, `analyze`, `tighten`, `vo`, `realign`, `cut`, `verify`, `words`, `build`, `snap`, `check`, `render`). Graphics are in `effects/` (read `effects/MOTION.md` first).

---

## Your preferences

When you correct an edit or state a durable preference, add one line here, newest first. Never delete an entry without asking.

Format: `- YYYY-MM-DD — rule`

- YYYY-MM-DD — (no preferences yet; the brand-setup skill adds the first ones)

Examples of what a preference looks like (not rules, just shapes):
- `- 2026-01-15 — always one word per caption`
- `- 2026-01-15 — no background box behind any on-screen text unless I ask`
- `- 2026-01-15 — no music unless I ask for it on that video`

---

## Defaults

### Cutting and pacing

- **Continuous speech, no dead space.** Whenever someone is talking (on camera or VO), pauses between and inside lines are cut to a breath (~0.12s). Run `tighten` once line choices are made (it finds pauses from the audio, not transcript gaps), then `vo` if any, `realign`, `cut`, `verify`. Why: dead air is where viewers scroll.
  - Good tighten settings for talk-throughs: `--gap 0.12 --pad 0.04`. Set `"tight": false` on a segment only for a deliberate acted beat.
  - Never pad a short cut with pauses to fill length. If it runs short, ask.
- **Every shot has a voice over it.** Check twice: on the script/storyboard (every shot has a line), and on the finished cut (list every stretch with no voice). Silent B-roll in a voiced video is a bug: write a line for it, speed it, shorten it, or cut it. If none fit, flag it with a timestamp. Why: the flow of talk is what holds attention.
- **Fast = more cuts and less dead air, not more zoom.** Alternating punch-ins on every jump cut (e.g. 21 zoom changes in 68s) gives viewers a headache. Keep jump cuts at the same framing; use one or two slow push-ins (`punch` with `push` over the whole segment, ~1.15–1.25) where they earn it. "Fast cuts" in a storyboard means a tight edit.
  - Choose your own: some creators like hard punch-ins alternating wide → face 1.2 → product 1.3–1.45 every 2–5s on talk-throughs. If you do, land them on joins to hide jump cuts, and write it in your preferences.
- **Opener zoom-out:** start slightly zoomed (~1.12) and ease out from the very first frame, slowing as it lands (~1.4s, `punch` with `out`). Why: a held zoom that snaps out late reads as abrupt.
- **Talking-head speed:** most talk-throughs end up 1.15–1.3x; offer a speed in the storyboard questions. After any speed change remap `dropWords`/`addWords` (cut time), re-read captions, re-matte cutouts from a constant-frame-rate copy, and re-time effects from `words`.
- **Don't trim lines to hit a length** unless a brief sets one. Value over length; still cut anything that doesn't earn its place.
- **Tighten a long product pitch to its selling points:** per product, keep the line that names it, the two or three lines that show something (each with a shot), and a recap. Drop backstory, side features and repeated claims.
- **A sag in the middle loses viewers.** Any stretch of one action over ~4s after a pace note is too long: drop repeat shots first, then speed.
- **Measure cadence before guessing** when a section "feels different": cut rate, shot length, speed and sounds per second by section. Usual causes: a speed dip between neighbours, a shot held over ~0.8s with no cut, fewer sounds. Keep neighbouring speeds close, split long shots into wide + punch-in, fill quiet gaps with a sound.
- **"A little faster" with no footage removed:** speed every shot ×1.1 except the protected moments (hook, satisfying sounds, clicks, the hero hold, shots already ≥2.6x). Offer it next to the current version; the current one may already be right. Don't go past +15%.
- **When told a cut is "almost there," move it 2–3 frames (~0.08s),** not more.

#### Clean joins (check before anyone sees a cut)

- **Never clip a word's ending (or start).** Soft sounds (s, t, k, f, sh) are far quieter than the vowel, so a loudness-placed cut lands before them. `tighten` carries edges through the high-frequency tail and `verify` flags `clipped "<word>"`. Hand-set edges: run `tighten` after setting them; never cut from a loudness threshold alone.
- **Cut a word at the end of its last sound, not the transcript's end time.** Read the loudness envelope at 20ms and cut just before the next word's burst. If a join leaves the next speaker no beat, give them a little of their own room tone rather than lengthening the previous word.
- **Restarts: keep one whole clean try.** Keep a complete try from the start of the phrase and join it where the speaker finishes. Never splice a leftover word from a restart onto another take; alone it reads as a different word.
- **Listen for stutters inside a line.** The transcript often merges back-to-back tries into one clean-looking line. Check the envelope for repeated bursts and keep the last clean try.
- **Captions never hide a flub.** `dropWords` only fixes captions; the word is still heard. Cut it from the audio in the edl.
- **A `verify` "extra" means the restart is still in the audio.** Never "fix" it by adding words to the captions; find each try (silencedetect) and keep the last whole one.
- **Trim every take's tail:** end a segment ~0.15s after the last word's sound dies (from the waveform). Drop tiny segments (<0.3s) holding a ghost word ("thank you", "yeah") from before or after a take.
- **Never let two shots overlap the same raw seconds** unless it's on purpose (a wide + punch-in pair). After any window lengthening, cap each shot's out at the next shot's in. Why: it replays footage and reads as a glitch or a duplicate action.
- **After every re-cut, list the shots by raw time** and look for repeats and out-of-order windows. When editing a shot list by label, match on `in` time too (two shots can share a label).
- **Before sending any cut:** `verify` shows no `dead air`, `repeat`, `extra`, `clipped` or at-a-join `missing` flags. Then transcribe a 3s clip across each join that touches a retake and read it back, and read the last 10s back as one sentence.
- **Start a segment at the quiet dip from the waveform,** not the transcript time: transcripts time small words ("but", "let's") early. Re-add the first word's caption by hand if it drops.

### Captions and on-screen text

- **Captions come from word timings, swapped on the words.** Never show a whole sentence at once. Default chunk: short natural phrases or one word (your choice; set the style in `config/project.json`).
- **One text style and size across the whole video.** Hook, mid-video lines and CTA share the same font, size, weight, shadow and `y`. Never a bigger or different-looking offer block. Before rendering, put the hook, a mid line and the CTA frames side by side and check they match. Why: mismatched sizes read as amateur.
- **Proofread the whole caption track against the audio before any preview.** Transcripts miss brand and product names (add fixes to `config/project.json` so `apply_fixes` handles them every time), merge or split compound words, drop a clip's last word, invent "Thank you." at clip starts, and add "?" to statements. Re-read every caption after `realign` or a speed change. Per-take fixes that depend on cut times go in a script re-run after every cut.
- **Sped-up audio garbles word timing.** Take caption words from a 1x per-segment transcription mapped onto the sped cut.
- **No periods at the end of on-screen text.** Dictated scripts arrive with trailing periods; `build` strips them (an ellipsis stays).
- **Balance line breaks:** never a one-word last line; break at the phrase. A text line over ~730px at 68px doesn't fit the safe width: reword or break it.
- **Never three wrapped lines in a hook.** One line, or two deliberately balanced lines, plus the emoji line if any.
- **Emoji in a hook:** on its own centered line under the text (`emojiLine`, default), at about the text size (e.g. 58px next to 60px text). Scale emoji by their longer side; forcing them square warps them. Check any new emoji at full size in a frame. Don't add an emoji to a line the creator wrote without one.
- **Keep text off the product and faces.** Captions go below a product on a table (`y` ≈ 79–82%), below a green-screen banner, or in the free column beside a corner cutout (`x`/`xw` on captions and native text effects).
- **CTA text: one phrase per line,** each revealed as it's said.
- **A list: one item at a time in the same spot** (each pop replaces the last), not a stacked checklist. Why: stacked spacing always looks off.
- **Remaking someone else's ad:** erase their burned-in captions (mask + inpaint) and set every line, theirs and yours, in one style at the spot the original sat. Mixing burned-in and new text never matches.
- **Bleep cussing so it's heard:** mute the word's window and lay a 1 kHz tone at about voice level (ffmpeg's sine starts at 1/8 amplitude, so `volume≈1.5`; 0.25 reads as a plain mute). Captions show "f***". Re-run after every re-cut; at a new speed divide the window by the speed.
- **Check B-roll for baked-in text** before using it: sample the exact window at 2fps and read it. If text is on it, use another window, look for the raw, or crop/blur-pad.
- Choose your own: caption style (one word vs short phrases vs 3 words), case (e.g. lowercase first letter), highlight colors, outline vs soft shadow, and any spelling convention. Put them in `config/project.json` and your preferences.

### Titles, hooks and graphics

- **Hook text gets ~3 seconds per card.** A hook too long for one card becomes two cards in the same spot (setup, then twist), each ~3s.
- **Story hooks: one card up front,** and the next beat appears later on the clip where it's told. Keep the product category out of the hook text when the hook sells suspense.
- **Each hook variation starts on a different shot,** not just different text. Open each on a shot that matches its first line. Why: different first frames read as a different ad to the platform and the viewer.
- **A cold open must make sense for the hook.** Use a real starting moment of the same video rather than a teaser flash of a later reveal.
- **Hold the hook text until its point has been spoken;** captions run underneath from 0s, never hidden.
- **Motion principles on every graphic** (`effects/MOTION.md`): one hero move per moment, fast in with a long soft settle (no linear entrances), transform elements instead of fade-out/fade-in. Run its self-check before the snap pass.
  - Text and graphics land on the word they show, never before it.
  - A two-part offer builds: setup line on its word, the big line on its word, with the video's one big impact on the second.
  - Bursts: ~8 items max, at the edges, clear of face and product, pops at varied volume.
  - A key line with no text can get a tighter punch-in plus a light sound instead.
- **Real UI only.** Never a mocked-up app or browser window drawn in HTML; it reads as AI. Use real screen recordings or screenshots.
- **Real footage over website screenshots for product proof** when you have a shot of the item; check a site card shows the right variant.
- **Show the product's own color on the line that names it,** and the colors on the line that says "comes in colors."
- **Product overlays: use the whole product cutout,** even if a product photo has a model in it; cropping the head off can crop the product.
- **Cutout tiles and stickers:** cut the product out cleanly with a thin white outline and soft shadow; not white squares.
- **End-card product pops:** big and allowed to overlap beats tidy-but-tiny; keep the face and the caption row clear. Pop order follows the layout.
- **Every image file you link by name needs a unique name** (`build` copies media by basename; three `hero.png` collapse into one). Snap the moment and look.
- **A `zoom` on a card B-roll is not clipped by the card.** Crop the file first, or keep `zoom` for full-frame B-roll. A card keeps the same size from clip to clip: to hide burned-in text, blur-pad (clean part centered over a blurred, darkened copy) instead of cropping.
- **Check positions and weight on a full-size frame of the real render.** Classic bugs: overlaying 1080x1920 PNGs on a 4K plate before scaling (half size in a corner; scale first), and PIL's `set_variation_by_name("Bold")` silently falling back to Regular on `.ttc` fonts (use `ImageFont.truetype(path, size, index=N)`).
- **Never add a "Paid partnership" tag** or similar label the platform should add itself.
- Choose your own: title font pairing, accent color, highlight swipe, text box vs no box, outline vs soft shadow, sticker-style colored boxes, and whether hooks have an emoji. Set fonts and colors in `brand-kit/tokens.css`.

#### Green screen and cutouts

- **One look for the whole video:** every background gets the same treatment, the cutout in the same corner at the same size. Backgrounds play whole (fit to frame, pad leftover space with the image's own edge color), no crops or blurred fills unless you choose otherwise.
- **Screenshot backgrounds: big and centered,** text over the image's dead header band, never over the items or price. Show what's above a total, not the total alone.
- **A static background goes edge to edge** on a backdrop sampled from its own color; check what the head covers and move any covered offer line.
- **Cleaning a matte:** keep body-connected pieces only, drop anything not consistently the person over ~1s, fill see-through gaps row by row, soft edge, light frame blend; RGB from the current cut, rebuild only alpha. Re-matte any beat whose cut time moved more than a frame.
- **On a busy, warm room on macOS,** Apple's own person segmentation (`scripts/person_matte.swift`) is far cleaner than u2net. Compile with the SDK that matches the compiler. Then: 3-frame median, color rules measured on the take (never guess thresholds; a loose rule can eat a hand), extra care on fast hand moves.
- **Matte a constant-30fps copy.** An edl `speed` makes the cut variable frame rate and background removal assumes even frames, so lips drift up to ~0.6s. Crop with `-vf "fps=30,crop=…" -fps_mode cfr -r 30` before matting; check the result is 30/1 and the cut's length.
- **Leave the cutout off where the person holds the product up** (matting drops held objects).
- **VO talk-throughs:** show the talking head only where the speaker looks into the lens; cover script-reading glances with footage or graphics, and keep a change every 1–3s.

#### Fixing AI footage

- **Repaint in place, never overlay.** When generated video gets a detail wrong, track it and repaint those pixels in the AI's own style. A different-looking design laid on top is obvious.

### Sound, music and SFX

- **Real recorded SFX only.** Synthesized tones and AI-generated effects make a video sound AI. Match sound to move: whoosh on slides, pop on pops, soft impact on landings, a click on UI features.
- **One sound per visible action,** landing on the frame (`"hit": t`), no longer than the action, zero background. Step through the shot at 15–30fps first. A sound needs a visible cause: no cloth/slide/rustle on hands merely arriving somewhere, no zipper sound on a hand that's only gripping.
- **Talking-head and motion-graphic reels:** ~4–8 sounds per 30s, one per visual event, sitting under the voice. No handling sounds over talking.
- **Don't double a sound.** At high speeds the camera's own pop can land 2–3 frames off a placed SFX and the two flam. Either mute that segment's camera (`gain: 0`) and place the SFX, or (for ASMR, below) boost on the camera's onset.
- **Align a boost by the sound file's loud point, not its first sample.** Many files have a quiet lead-in (e.g. a pop 125ms after the file starts). Measure the envelope; align the loud body to the camera peak (`align: hit`), or onset to onset.
- **Repetition kills meaning:** each sound family (thud, whip, rustle, pop) at most ~3 times per video; one of a kind per ~4s; no boost within ~0.5s of another unless they're meant to stack. After the first loud one of a kind, use nothing or one soft different sound. Don't reuse the end sound's family elsewhere.
- **A soft playful pop works for a put-down,** not before a reveal. Twinkles, rustles and glints that seem "satisfying" can read as noise on a clean video.
- **Real speed on satisfying actions:** zips, lids, locks, clicks, a cap popping, a jar rattle play at 1x with their real sound, even when the rest is sped up. Check what `tighten` dropped: it can trim a satisfying handling sound as silence.
- **Don't layer effects on a moment where the camera already sounds right.** Old or generic effects over a good real recording get rejected.
- **When asked to reuse earlier sounds,** reuse the exact earlier picks (keep a sound map), not new ones. When a sound is wrong, ask which one (timestamp) instead of guessing.
- **Snap transitions:** the snap sound lands on the frame the fingers close (found frame by frame), 0–2 frames before the cut; duck the camera and music around it. If the person can't snap, layer two real snap recordings and dip the music a beat.

#### Music

- **Music level: judge music against the voice/ASMR/effects stem, not the whole mix,** and raise the effects first. Quiet stretches are where music buries the detail.
- **Under a voice:** keep music well under speech. Under a full ASMR mix with no ducking, a good start is music ~1.5 dB under the ASMR RMS.
- **Measure a borrowed track in 0.25s windows first;** a hot intro needs a gain ride. A downloaded track's tail can hold a platform end-card sound: trim to the last clean beat and check the final second.
- **Never let a song's quiet breakdown land in the video;** it reads as the music stopping. Loop whole-beat chunks of a drop instead.
- **Beat-matched cuts:** make every shot a whole number of half-beats by changing the window length at the same speed (cumulative rounding keeps the pace); land the drop on a reveal; remove time in whole 4-beat groups and shorten the music loop by the same beats so bars stay aligned. Block edges in whole frames computed from the beats keep cuts on the kicks over 25s+. Trim audio to the frame count (the concat filter pads).
- **Slowing a song:** `atempo` keeps pitch; `asetrate=48000*k,aresample=48000` gives the lower-pitch "slowed" sound.
- **Commercial tracks are for organic posts only;** paid ads need a licensed sound.
- Choose your own: whether videos get music by default, and which tracks. Record it in your preferences.

#### Voice fixes

- **Audio must play in both ears.** Some phone clips record voice on the left channel only (right ≈ -91 dB). `cut` copies left to both when the right is dead; a cut made before that fix still plays in one ear, so re-cut. Check every delivered file: both channels the same level (`pan=mono|c0=c1,volumedetect`). Duplicating a channel adds ~3 LU: re-normalize.
- **Mic wind / plosive pops: de-pop the bursts, don't blanket high-pass** (a global high-pass thins a low voice). Find bursts where the <150 Hz band is above ~-25 dB and within 3 dB of the full band; high-pass 230 Hz on each short window (-0.05/+0.12s), 80 Hz everywhere; duck stubborn ones ~9 dB. Re-run after any re-cut. Still audible: ask for a re-record further from the mic.
- **Fixing a bad word: ask for a re-record first;** it beats any AI voice clone. Splice it as a `voice` segment, speed the picture slightly to fit; short lines only (lips won't match).
- **Coughs:** find them with a voiced/harmonic-burst detector (a stack of harmonics every ~100 Hz on a spectrogram), mute them in the RAW audio before the cut (20ms ramps), and cover with a sound if needed. Quiet coughs still count: gain and loudnorm lift them.
- **Steady hiss (a fan, a cooker):** run a spectrogram first and name the bands. Denoise only the stretch with hiss; EQ only elsewhere; blend with ~0.3s ramps. Never run a noise reducer over the whole cut: on near-silence it adds ~17 dB of residual static. Measure the quietest 10% of frames before and after, at the start, the hook and the end.
- **Camera rumble/tone cleanup:** find a take's hum and tone with an FFT of a quiet stretch, then high-pass (~220 Hz for handling ASMR), notch the tone, light denoise, gentle gate. Check a spectrogram before and after. When re-encoding, always map audio too (`-map 0:v -map 0:a`) and check a mid-video level: mapping video only silently drops all sound.

### Color and footage

- **No filter on raw footage.** Phone footage goes in as shot (plain HDR→SDR conversion). Never copy another app's export look: its HDR conversion lifts shadows into haze. If a new shot must sit next to an old export, rebuild from the raws.
- **Colors must match the source.** Compare plate vs source vs render with `signalstats` on an unobstructed region; within ~1%. HDR phone clips look flatter after conversion than in HDR playback: that's the conversion, not an overlay.
- **Grades live in the edl.** `cut --grade X` saves `"grade": X`, so a re-cut keeps the approved look. Brightness-check any re-render against the approved one. Default grade: `config/project.json`.
- **Long HDR clips: convert in chunks** (`scripts/hdr_chunks.py`). Converters can die on 4-min 4K HLG clips (and on a nearly full disk). Convert ~60s chunks cut at keyframes, rejoin with the concat demuxer using `inpoint 0` + exact `outpoint` per file (without outpoints each chunk adds 0.1–0.2s and picture drifts from sound). Verify alignment with a frame correlation at 5 points: within one frame.
- **Joined phone clips drift.** Concatenating clips adds ~0.05s of audio per join. Build the scene audio clip by clip, each padded/trimmed to its video length, before picking any word times.
- **Apple Log / pro-camera originals:** make the graded copy at native resolution (LUT + transpose, no scale), CRF ≤14. Never overwrite originals.
- **Hazy shot:** measure first (sharpness, black level p1). A lifted-black veil can be fixed per scene with a gentle curve + light contrast + unsharp on a copy of that scene only; a lens smudge can't. Never crush blacks on dark-on-dark product shots. Ask before doing it (it's a filter).
- **Camera settings:** shoot at the edit frame rate (30 fps; 24 stutters in this pipeline), flicker-free at your local mains frequency, highest bitrate, manual white balance, 1x lens. Test a 5s clip through the pipeline before any shoot with new settings.

### Quality and export

- **Never ship below source quality.** Soft or pixelated video, especially when zoomed, is the most common complaint.
- **1080x1920 by default,** even from 4K footage; zooms crop the 4K source before the downscale, so they stay sharp. 4K end to end only when asked (edl `"res": "4k"`).
- **Post the master, never a chat copy.** A 30 MB chat cap forces ~2 Mbps on long videos: that's the pixelation. Don't re-export through other editors; every re-encode loses detail.
- **Never build on a file sent back without checking its source.** Under ~10 Mbps or a re-export of a chat copy: say so and work from the master.
- **Adding audio to a finished video: remux,** `-c:v copy`, mix only the audio (`amix … normalize=0`).
- **Post copies from a 4K master:** `scale=1080:1920:flags=lanczos`, libx264 `-crf 16 -maxrate 18M -bufsize 36M`, audio copied. Never lower for anything posted.
- **Loudness:** talking-head deliverables -16 LUFS (`loudnorm=I=-16:TP=-1.5`); music/ASMR and short-form masters -14 LUFS. True peak at or under -1 dBFS **after** the encode (AAC adds up to ~+1 dB: limit or set TP -2 if it overshoots). Measure the rendered file, not the cut: the SFX mix and render can drop ~3 LU.
- **Making a whole video louder:** change gain and limiter in one pass; ~+1 to +1.5 dB is the practical ceiling before the limiter squashes transients. Louder overall is not the same as effects standing out.
- **Caption drift on cuts with many joins (60+):** the cut can run longer than the sum of its segments (~6.6ms per join), so captions drift early toward the end. Re-transcribe the cut in ~9s windows, match words, and shift captions by joins × drift (residual under ~0.1s).
- **Shot-start drift:** real shot boundaries can sit later than the cut map (frame rounding + concat padding, ~0.006 × time). Run `scripts/cut_drift.py` after every cut and map sound times through measured starts. If its fit has an intercept above ~0.03, run `scripts/cut_starts_pic.py` (measures starts from the picture).
- **After a speed change or re-cut, check the frame count** and look at the frames: a failed filter can silently leave the old version in.

### Workflow

- **Storyboard first, then stop for approval.** Every storyboard comes with the picker page (`scripts/storyboard_picker.py`): options per scene plus notes. Footage options show as short looping muted clips (~3s), not stills. Never build graphics without the picks.
- **Previews go in the chat;** open a player or file manager only for final renders.
- **Give an ETA** on anything over a minute (matting, cut, preview or final render) and update it if it slips.
- **Check a look with a single `snap` frame before a full render;** screenshots get approved faster than renders.
- **Versions:** each round is a new version (`v2`, `v3`…), the previous kept until the new one is approved. When a version is chosen, later notes go to that one only. When two options are offered, build both and let the creator pick.
- **Reviewing from screenshots:** when notes come as screenshots, find the raw time from the frame (or the player clock in it) and use that exact moment; don't reinterpret. Match a screenshot to the shot, not to your own label for it.
- **Before adding a requested moment, look at its frames.** If it's messy, say so and offer to skip.
- **Finals folder holds finals only** (path in `config/project.json`). Several finals for one job go in one folder with clear names (`<job>_<variant>_9x16.mp4`); move older rounds to `output/_old/<take>/`; delete chat copies after sending.
- **Deliverables:** by default one final per video. For paid client work, the main cut plus two alt hooks (B, C), each with hook text. No no-captions or no-text versions unless a brief asks.
- **Alt hooks come from different footage,** not only a different text line.
- **Don't reuse a posted hook on the same footage;** check the hook bank and video log first, and log every shipped hook.
- **A pipeline fix doesn't fix old cuts.** Re-run `cut` after any fix that lives in `cut`, then re-measure the rendered file.
- **After every video, learn:** add durable notes to "Your preferences" (taste) or here (craft), and writing lessons to `.claude/skills/script-writing/LESSONS.md`. Log the video with `scripts/video_log.py <take>`.
- **Video links:** when one is sent with no instruction, offer in one line to watch it.

---

## Format notes

### ASMR product demo (fast hard-cut, camera sound kept)

A long handheld top-down take of a product being unboxed or set up, cut to ~25s with the creator's own camera sound as the base, boosted with small real sounds per action, text hook over the first ~3s. Use the `asmr-demo-edit` and `product-sfx` skills; `scripts/sfx_events.py` finds moments, `scripts/sfx_mix.py` renders options.

- **Pace targets that worked:** ~2.0–2.3 cuts/s, average shot ~0.44s, time-weighted speed ~1.8x, ~1.4 sounds/s, every 5s window with 6+ boosts. Setup actions 1.8–2.2x (never under 1.5x); satisfying moments 1x. No shot over ~0.8s without a punch-in.
- **Payoff-only shots:** each clip starts on the action and ends as it lands — no reach, grab, hold or rest. If a shot drags, it's the reach inside it, not the speed. Find in/outs from the audio (high-pass >1500 Hz for clicks, low-pass <400 Hz for thuds), then frame-check at 10–15fps.
- **Show every action from first movement to finished state** (a lid slide, a zip). After cutting a multi-step move, check there's no gap in the raw between one shot's end and the next's start.
- **Hide the struggle:** show the start, jump cut to the finished state. Fast cuts alone don't hide a fumble. A multi-step action the viewer needs to understand gets one short shot per distinct stage (~0.25s each), not one blurred shot.
- **Show where every object comes from** before it appears; list each object and its first frame.
- **Something shown to the camera gets ~1s near real speed,** not a 0.3s flash.
- **Two similar actions (two jars down):** each gets its own short shot with its own tap, a cut between. "Crisp" = the cut sits on the sound: start ~0.2–0.3s before, end ~0.2s after. A carry-and-place still needs ~0.4s of visible run-up.
- **Clicks back to back:** start ~0.15–0.3s before each click, end ~0.3s after, so clicks land ~0.5s apart.
- **Shots that only show a move** (a flip, a pull-away) can run 3–5x; over ~3x on one continuous move it becomes a blur unless it's meant to whip.
- **Cut on a drop:** cut on the sound, no tail; a stepped zoom kick (a few frames each at decreasing zoom) reads as an impact.
- **Keep the subject in the same screen spot across a cut;** aim punch-ins so the object lands where it was: origin = (Lx − tx·w)/(1 − w), same for y, with w = 1/zoom, (Lx, Ly) the object in the source, (tx, ty) the target point.
- **Transition cuts happen ON the action:** cut on the frame a tap/snap/swipe finishes, before the hand leaves; the next shot starts settled in the same spot and size. The landing shot after a transition is the cleanest hands-free frame anywhere in the take.
- **Sound:** the camera ASMR stays; added sounds only boost it, matched to what they emulate (zipper = real zipper, lid = lid). Boosts at ~0.25–0.55, placed on the camera's own onsets (detect them). A boost with no camera sound under it needs a visible reason. Put the closing sound on the frame the lid lands; a seating sound when the part seats, not while it travels; smaller parts get quieter sounds.
- **Gate non-satisfying handling noise** (e.g. agate threshold 0.02, range 0.15 after high-pass and denoise).
- **With music:** either full ASMR with the song steady underneath (~1.5 dB under), or music-led with camera sound only on the three or so most satisfying moments (music ducked ~5 dB under them).
- **End on motion, on the product alone in frame** (check the last frames for hands). No frozen hold unless asked; if one is asked for, `tpad=stop_mode=clone` + `apad` on the clean cut before the mix and hook.
- **When a late shot reuses hook footage, drop the hook's sounds from it** (check events in the last 3s). A duplicated shot needs its boosts on both copies.

### Clone split-screen (two selves, one locked phone)

Use the `clone-split-reel` skill (`scripts/clone_split.py`, `clone_comp.py`, `clone_captions.py`). Shoot geometry (seam, band, props, label positions) lives in the reel's `clone.json`, not the code.

- **Composite:** the right side is an AI cutout sitting solidly on top, never a see-through blend (a white shirt over a white wall ghosts with a difference matte). A prop that crosses the middle belongs to one take. If something looks "distorted," check the composite before blaming the footage.
- **Fix join drift first:** build the take audio clip by clip, each padded/trimmed to its video length, before picking word times.
- **Before the long render,** assemble the audio only and transcribe it beat by beat: clipped words show up in a minute.
- **Listening shots never show the speaker reading the script or mouthing silently;** list script-glance windows in the take's `avoid` and punch in on the talker where there's no clean listening footage. When the speaker looks down mid-line, cut to the other side reacting.
- **Mostly side by side (~2/3 of the video),** zooms as accents on demo moments. Reaction shots held ≥1s, only from takes where the table matches.
- **Pace:** every pause to ~0.08s, whole video ~1.1–1.2x, talk continuous.
- **Labels:** big over each half, soft shadow (not a hard outline); keep the talker's label on punch-ins. Logo + price stacked labels work well.
- **Captions:** one word, a different color per side, each under its own half, centered on zooms.
- **Masters at -14 LUFS** (`clone_captions.py` does it).

### Product CGI (3D product animation)

Use the `product-cgi` skill (Three.js in HyperFrames, starter template inside).

- **Build from current photos of the real product,** every angle, not old samples or a tech pack alone. Compare renders side by side with the photos before showing anyone; accuracy (proportions, corners, hardware, logo position, internal layout) is what gets noticed.
- **Iterate with stills first;** render video only when the look is approved.
- **Look:** real material response (polished metal with visible screws, matte finishes), low ambient light so recesses shade naturally.
- **Story beats:** each feature gets its own visible moment (unlock, open, fill, close) and a short spec line; rejected copy tends to be vague ("UNLOCKED"); concrete feature lines win.
- **Sound:** one sound per visible action. Small items landing = soft rounded "ploops" (sine with a quick pitch dip, soft attack, slightly rising pitch per item, low volume); noise-burst taps sound like gunshots. The signature action (a magnetic snap, a latch) is the loudest moment. A sharp, distinctive slice on a statement hook beats generic impacts and whooshes.
- **Delivery at 1080p,** loudness as above.
