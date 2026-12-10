# Native UGC style (the default for client work)

A starting point distilled from top-performing organic product videos: vertical phone footage, hands and real rooms, text that looks typed in the platform's own editor. It's the default whenever a brief doesn't say otherwise. When the user's own best performers show a different pattern, write it in `EDITING-RULES.md` (UGC section); that beats this file. If the user keeps reference videos of their style, list them in `reference/ugc/links.md` and check them on each UGC edit.

## Three formats
| Format | Audio | Text on screen | Typical length |
|---|---|---|---|
| **A. Hook + satisfying demo** | A sound or song as the main audio, no voiceover. Real handling sounds underneath. | **One** hook line for the first ~3s. Nothing else, no captions. | 15–28s |
| **B. Voiceover listicle** | The creator's voiceover ("top 3 … coming in at number two …") | Hook line, then a short label per item ("#2 the travel case") and the odd quip ("no more digging for it!! 🫠"). No running captions. | 45–80s |
| **C. Skit hook + talk-through** | A short two-voice skit up front, then the creator talking | Quote hook ("“don't spend $69 on this”") over the skit, then **one-word captions** the whole way through | 30–50s |

Pick the format from the footage: no talking means A, "top N" or several products means B, talking to camera means C. Say which one in the storyboard.

## Structure
- **Hook shot, 2–3.5s:** a pattern interrupt with a person in it (a face-mask "POV", an odd prop, a reaction face, a mini skit) or a striking first product frame. Hard cut out of it about 2–3.4s in, into the demo.
- **Hook text:** casual, first person or POV, can end with one emoji. Examples: "POV: u keep things clean", "your gf gifts you this 👀", "feels illegal to be this organized 😊", "“don't spend $69 on this”". On screen ~3s (it can run past the cut). Case follows `lowercase_first_letter` in `config/project.json`.
- **Demo:** long continuous handheld shots (4–8s average, sometimes one 25s take), hands only, natural light, a real home. Very few cuts: cut only dead time and fumbles, not for pace. The satisfying beats carry it: a lock, a lid opening, a tray sliding out, items going in and out, a final close.
- **Ending:** return to the state the video opened on (close the lid, lock it) so it loops. No CTA card in organic posts; a client brief may require one (keep it short and in the same native text).
- **No grade:** native phone color.

## Text look (`effects/ugc/`)
- **Native text** (hook, labels, quips, CTA): the platform's own type look (TikTok Sans semibold), white, ~74px on 1080 wide, wrapping to two short lines, thin dark outline or shadow, centered, about 18–25% from the top. Emoji are fine here. No boxes by default; `"box": true` gives the white text-box look if a brief wants it.
- **Captions (format C only):** one word at a time, condensed heavy sans, white with a dark outline, about 72% down. Formats A and B: captions off. A `default_caption_style` the user set for UGC wins.

## Words
- Texting voice ("u", "lol", "!!"). Short: 3–8 words.
- **Algospeak** only where the brand needs it to avoid suppression: the swap list lives in that brand's brief under `## Algospeak`, and `reel.py build` applies it to captions and every on-screen text when the reel's `brief` has that section. Write copy in plain words; the build swaps them.
- Prices as real numbers ("$69").

## Audio
Format A runs on a sound or song as the main audio. Use audio the user or brand has rights to; for a trending platform sound, the safest route is often to add it in the app at posting and deliver with the real handling sounds only (ask the user which they do, and save the answer in `EDITING-RULES.md`). When a track is baked in:
```json
"music": { "src": "music/<track>.mp3", "volume": 1.0, "drop": 0, "dropAt": 0 },
"cameraVolume": 0.3
```
`drop`/`dropAt` line a moment in the sound up with a moment in the cut (e.g. the chorus on the lid opening). `cameraVolume` keeps the handling sounds underneath (0 mutes them). Formats B and C: the voice is the main audio; add a sound only at bed level (`volume` ~0.12) if asked.
