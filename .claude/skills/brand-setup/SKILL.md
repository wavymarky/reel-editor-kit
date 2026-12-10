---
name: brand-setup
description: First-run setup that makes the reel editor yours. Interviews the user about their brand look (colors, fonts, caption style, grade, motion), the words the transcriber gets wrong, their clients and their editing habits, then writes brand-kit/DESIGN.md, brand-kit/tokens.css, config/project.json and the top of EDITING-RULES.md, and renders a test frame to check the look. Use when the user says "set up my brand", "make this mine", "change my colors/fonts/look", or when brand-kit/DESIGN.md still says `status: template`. Run it again any time the look changes.
---

# Brand setup

The kit ships with no look. This skill builds one with the user, writes it into the files the pipeline reads, and shows them a frame before anything gets edited.

## What it writes
| File | What goes in |
|---|---|
| `brand-kit/DESIGN.md` | Brand name, one-paragraph personality, palette with roles, type scale, motion feel, do and don't. Set `status: ready`. |
| `brand-kit/tokens.css` | The CSS variables the effects read: `--accent`, `--accent-2`, `--ink`, `--paper`, `--slate`, `--font-display`, `--font-serif`, `--font-body`, `--dur-fast`, `--dur-base`, `--dur-slow`, `--dur-reveal`. Keep every variable name; change only the values. |
| `config/project.json` | `spelling_fixes`, `always_banned`, `default_caption_style`, `default_grade`, `lowercase_first_letter`, `finals_dir`. See `config/README.md` for every key. |
| `EDITING-RULES.md` | Their answers as dated entries at the top of "Your preferences". Don't touch the defaults below that section. |
| `briefs/<brand>.md` | Only if they do client work and want a brief now (copy `briefs/_TEMPLATE.md`). |

## Steps

### 1. Ask in small batches
Ask a few questions at a time, offer choices, and accept "you pick" as an answer. Show the options instead of describing them wherever you can (step 3).
1. **Who and what:** What's the brand or channel called? What do you make (talking-head tips, product reviews, UGC for clients, vlogs)? Which platforms?
2. **Feel:** Three words for how it should feel (for example: warm, calm, premium; loud, fast, funny). Two or three creators or brands whose look you like.
3. **Color:** Any brand colors already (hex codes or a logo to pull them from)? If not, propose two or three palettes that fit their three words, each with an accent, a second accent, a dark, a light and a neutral.
4. **Type:** Titles bold and clean, editorial serif, or loud and condensed? Use fonts in `effects/fonts/`, or ones they own a licence for (add the file to `effects/fonts/` with its licence).
5. **Captions:** Open `effects/menu/index.html` (run `python3 scripts/style_menu.py` first if it has no stills) and let them pick a caption style: one word at a time, 3 words with the spoken word highlighted, sleek sentence case, or none. Ask about lowercase vs sentence case and where captions sit.
6. **Color grade:** Leave the footage natural, or give it a look (warm, cool, moody, high contrast)? Do they shoot iPhone HDR or Apple Log? If so, note it so footage gets converted first (see the color section of `EDITING-RULES.md`).
7. **Sound:** Music by default or only when asked? Sound effects: none, subtle, or heavy (ASMR-style)? Where is their licensed sound library?
8. **Words:** Names, brands or products the transcriber is likely to misspell (their name, product names, slang). Words that must never appear on screen.
9. **Delivery:** Where should finals be copied (an iCloud or Dropbox folder, or just `output/`)? 1080p or 4K?
10. **Client work:** Do they make UGC for brands? If so, offer to start a brief for the first client.

### 2. Write the files
Fill in every file in the table above. In `EDITING-RULES.md`, add one dated line per preference, newest first. Example: `- 2026-01-15 — captions one word at a time, centered at 70% height`.

### 3. Show it
Render one still with their tokens so they see the look before any real edit:
- Copy `effects/demo/reel.json` to `work/_brand-test/` with a short title and caption, and use any clip in `raw/` (or a solid background if `raw/` is empty).
- Run `python3 scripts/reel.py snap _brand-test --at 1.0` and show them the image.
- Adjust and re-snap until they're happy. Then delete `work/_brand-test/`.

### 4. Hand over
Tell them, in a few lines:
- Drop a take in `raw/` and say "take a pass at editing this".
- Every note they give is saved as a rule, so the editor improves with each video.
- They can run this skill again any time to change the look.
