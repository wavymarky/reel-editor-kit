---
name: script-writing
description: How to script every video: client UGC ads, the user's own brand videos and organic posts, and any hook. Covers the loss-first frame, the story shape, line rules, hooks, the format to hand back, and the lessons file that grows after every video. Use when the user says "write a script", "script this", "draft the VO", "give me hooks", "rewrite this line", or a reel edit needs a script before the shoot.
---

# Script writing

Drafts are rough and simple: the creator rewrites them in their own voice, so give a full script (not just direction) and don't over-polish.

## Step 0: know who it's for (load only what applies)
- **Always, first** → `LESSONS.md` in this folder, all of it: what the user rewrote and what won on past videos, across every brand. Its rules beat the defaults below.
- **What we've already made** → `reference/video-log/<brand>.md` (every past script, hook and framework for that brand) and `reference/video-log/FRAMEWORKS.md` if it exists. Don't repeat a script or hook already shipped unless the user asks for a re-cut; pick an angle or framework the brand hasn't had yet.
- **Client UGC ad** → `briefs/<brand>.md` (claims, must-say, never-say). The brief wins over this file. Pull the brand's emotional angle from its live ads first (e.g. the Meta Ad Library).
- **The user's own brand / organic** → `brand-kit/DESIGN.md` (voice section, if any) and `EDITING-RULES.md`. If the brand's voice isn't written down, ask the user for three words that describe it and save them in `EDITING-RULES.md`.
- **Hooks** → `reference/hook-bank.md` (if it exists) for formats already saved, before inventing new ones.
- **Spelling and words** → `config/project.json`: `spelling_fixes` (product names spelled right), `always_banned` (never in a script).

If the product, the claim, or the result isn't written down somewhere, ask. Never invent a result.

## Rule 1: sell what they're losing right now
Built on loss aversion: losing something hurts about twice as much as gaining the same thing feels good.

Most scripts sell what you'll gain. The ones that win sell what you're losing **right now**. Same product, same offer. Flip the frame:

1. **Find what they're losing right now.** Time, money, hair, skin, sleep, privacy, freshness, confidence.
2. **Make it ongoing.** "every month you wait…", "every night you…", "every time your roommate…".
3. **Show the product as the thing that stops the loss.**

Then **fear opens the ad, the product closes it.** Open on the loss, end on proof and the fix. Never leave them scared; leave them relieved there's a way out.

| Gain line (what most write) | Loss line (what sells) |
|---|---|
| get thicker hair in 90 days | every month you wait, you're losing hair you might never get back |
| fix your posture in 30 days | the slouch you ignore at 25 is the back pain you'll live with at 40 |
| fall asleep faster tonight | every 5-hour night is a day you show up as half of yourself |

### How loud the loss gets
Set it per brand and save it in the brief (clients) or `EDITING-RULES.md` (the user's own brand):
- **Brands whose voice rules out fear-selling: light and funny.** The loss is small and real (time, smell, privacy, a crushed product), and the joke lands on the old fix (the shoebox, the ziploc), never on the buyer.
  - "keep it organized" → *every night you dig through the drawer for your charger is 5 minutes gone*
  - "lock it up" → *every time your roommate opens that drawer, they learn a little more about you*
- **UGC clients: as strong as the brief and the claims allow.** No health scare the brand can't back. If the brief says positive tone only, use the loss as a single line, not the opener.
- **The creator's own story: honest stakes.** What they lost by waiting (time, money, a deal), told as their own story.

## Rule 2: story, not a spec sheet
Every talking or VO script follows this shape:

1. **Moment, not topic.** Open inside one real moment ("my mom walked in and asked what that smell was"), not a category ("smell is a problem"). The hook shot and the first line are the same moment.
2. **The loss.** What it's costing them right now, as a feeling and a picture. This is where Rule 1 goes.
3. **What didn't work, and why.** The old fix (ziploc, shoebox, sock drawer) plus one line on why it fails.
4. **How it works, in plain words.** One feature → one job, said like to a friend. Max 3. Skip what the footage can't show.
5. **Let the picture talk.** Short or no lines where the demo carries it. Leave 1–2s of good footage to breathe.
6. **Honest result plus proof.** Only what's true, with a real time frame. No result yet? Say what they've noticed so far.
7. **Relief and callback.** Pay off the opening moment so it loops. Soft CTA or none.

## Line rules
- Write for the ear: full sentences, contractions, the creator's words. No lists of fragments.
- Fifth-grade words. No jargon, no AI slop ("game-changing", "unlock", em-dash fluff).
- ~2.3 words per second. A 30s script is ~70 words; a 15s hook ad is ~35. Cut adjectives first.
- One idea per line, and every line moves the story. A line that only lists a feature gets tied to the loss or cut.
- Specific beats vague: "the sock drawer", "tuesday", "5 minutes" beat "storage", "lately", "time".
- Brand name at most twice. Never lead with price.
- No `always_banned` words, no product names spelled differently from `spelling_fixes`, no "paid partnership" lines in the script (disclosure is handled at posting or per the brief).
- Hooks sound native, like a text from a friend. Case follows `lowercase_first_letter` in `config/project.json`. Algospeak (if the brand's brief has a list) is swapped in at build time, so write plain words.

## Hooks
Write **3 hooks of different types** for every script: **A** a loss hook (Rule 1), **B** the "stay away" hook (below; spoken hooks only, see its rules), **C** one more type to rotate: story/moment, contrarian, labeling ("if you…"), curiosity gap, authority ("after testing 50 of these…").

### The "stay away" script (reverse psychology)
Call out the buyer, tell them **not** to buy, then say why. It works as a whole short script, not just line one.

1. **If you're [specific avatar], stay the hell away from [product].** Call them out, then tell them not to buy. The avatar is narrow and real ("a busy mom who's always tired"), not "anyone who…".
2. **Not because of [feature + dream outcome]. Not because of [feature + dream outcome].** Twice. Every feature gets tied to an outcome they want ("one scoop and your energy's back by 10am").
3. **It's because [real reason].** The twist that pays it off: a sale, a BOGO, or a logical reason tied to a dream outcome ("once you take it, you might throw out all your other supplements").

Example: *if you're a busy mom who's always tired, stay the hell away from this supplement. not because it's one scoop and you get your energy back by 10am. not because it's got 20+ vitamins and your skin starts glowing. it's because once you take it, you might throw out all your other supplements.*

Another: *if you've got a nosy roommate, stay away from this lockbox. not because it's got a combo lock so nobody gets in. not because the tray keeps everything in one spot. it's because once you have it, you'll throw out every shoebox you own.*

Rules for it:
- **Spoken only, never as on-screen hook text.** It works as a voiceover or talking hook that can carry the whole "not because… it's because" run. As a text hook over video it usually reads wrong. For text-over-video hooks, slot B is a different type (e.g. "if [their situation], keep watching...").
- Features in the "not because" lines must be real and written down (brief, product page). Never invent one.
- "Real reason" = a live offer only if the brand is running one right now; otherwise the logical twist.
- "Hell": fine for organic and most UGC. For paid ads or a brief that asks for clean language, use "stay away from".

## What to hand back
```
**For:** <brand / channel> · <length> · <~word count>
**The loss:** <one line: what they're losing right now>

Hooks
A (loss): …   [spoken line] / [on-screen text line]
B (stay away): …
C (<type>): …

Script
| # | Line | On screen (face / b-roll / demo) | ~s |
|---|------|----------------------------------|----|

**Why it works:** <one line>
```
Give each hook as both a spoken line and a short on-screen text line when the video will show text; the text hook is its own short line, not the spoken sentence typed out. Keep the "On screen" column short. The editor (the `reel-edit` storyboard) plans the shots in detail later.

## Before handing it over
- [ ] `LESSONS.md` read; none of its rules broken.
- [ ] The loss is in the first 3 seconds (or one clear line, if the brand says go light).
- [ ] It's ongoing ("every…"), not a one-off.
- [ ] It ends on the fix, proof, and relief, not on the scare.
- [ ] Every result is true and written down somewhere.
- [ ] Read aloud: it sounds like the creator talking, not an ad.
- [ ] Every line earns its place. No length target unless the brief or campaign sets one (value over length).

## After the video ships: feed LESSONS.md
When the user rewrites a line, cuts a claim, approves a hook, or shares results, add it to `LESSONS.md` (Rules that held up / Log / Results), in their words, with brand · take · date. That file is what makes the next script better; the `reel-edit` skill's step 5 says when.
