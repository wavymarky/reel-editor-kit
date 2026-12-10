# Brief: <Brand>

Copy this to `briefs/<brand>.md` (lowercase, e.g. `briefs/acme-skincare.md`) and fill it in.
`python3 scripts/reel.py check <take>` reads the sections marked (checked): keep their headings exactly and put one item per `- ` line.

## Product
- What it is, the variant/shade/flavor shown, the price if it's public.

## Key benefits
- The 2–4 benefits the brand wants on screen as pop-ups, in their wording.

## Required claims (checked)
- Exact phrases that must be said or shown, e.g. "dermatologist tested". Write "None" if there aren't any.

## Banned words (checked)
- Words or claims that must never appear, spoken or on screen, e.g. "cure", "guaranteed", competitor names. Words in `always_banned` in config/project.json are added automatically.

## Algospeak
- Optional. `word -> replacement` per line (e.g. `kill -> k1ll`); build swaps these in captions and on-screen text. Leave out if the brand wants normal spelling.

## Offer
- Price, discount, code, and dates, e.g. "$29 (was $39) with code SAVE20, until Nov 30". Write "None" if there's no offer.

## CTA
- The exact closing line, e.g. "Tap the link to shop".

## Length (checked)
- e.g. "30-45s" or "max 60s".

## Aspect ratios
- e.g. 9:16 (main), 4:5. The first one is the primary; alternate hooks and the clean versions are made in it.

## Deliverables
- Default: three videos, the main cut plus 2 alternate hooks. No no-captions or no-text versions unless the brief asks. Note anything different.

## Music
- None (default), or what the brand wants (licensed track supplied / platform audio added by the brand).

## Disclosure
- How the paid relationship is disclosed, e.g. "creator turns on the platform's Paid partnership label" or "#ad on screen for the first 3s".

## Accent color
- Optional hex for the price in the offer callout, e.g. #E4572E. Leave blank for black.

## Notes
- Tone, do/don't, words the brand prefers, anything else.
