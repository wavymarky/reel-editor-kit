# Reel editor kit

Edit short-form vertical videos by talking to Claude. Drop a raw phone take in `raw/` and say "take a pass at editing this". Claude:

1. **Transcribes** the take locally (whisper.cpp, word-level timing)
2. **Cuts** dead air, filler and retakes, then checks the cut for clipped words and leftover pauses
3. **Storyboards** titles, captions, B-roll and graphics, then **stops for your approval**
4. **Builds** the video as code: captions, kinetic titles, stat count-ups, comment cards, scene grades and B-roll cards, animated with HyperFrames and GSAP
5. **Previews**, takes your notes, and renders finals to `output/`
6. **Hands off** (optional): exports the cut as clean separate clips, so you can finish by hand in Instagram Edits or any editor. Edits can also connect to Claude directly (see SETUP.md)
7. **Learns:** every note you give becomes a rule in `EDITING-RULES.md` or `LESSONS.md`, so the next edit starts smarter

It ships with no brand. Your look (colors, fonts, caption style, grade, habits) is set up in a few minutes with the `brand-setup` skill and changes whenever you like.

## Formats included
| Skill | What it makes |
|---|---|
| `reel-edit` | Talking-head reels in your brand, or UGC client videos in a native look (main cut plus 2 alternate hooks) |
| `script-writing` | Hooks, scripts and voiceover |
| `asmr-demo-edit` | Fast hard-cut product demos that keep and boost the real handling sounds |
| `product-sfx` | Matches satisfying sounds to visible actions, with alternates to swap |
| `clone-split-reel` | You vs you at one table, composited from one locked shot |
| `watch` | Watches a video from a link or file (downloads with yt-dlp, pulls frames and the transcript), to study other creators' formats |
| `product-cgi` | 3D product turntables and "product vs the old thing" comparisons, built from your own photos |

## Folder map
```
raw/  broll/  music/  assets/   your inputs (not tracked in git)
work/<take>/                   intermediate files per take
output/                        previews and finals
scripts/reel.py                the pipeline CLI
effects/                       animation library, caption styles, UGC look, style menu
brand-kit/                     your design tokens (set up by brand-setup)
config/project.json            spelling fixes, banned words, defaults
briefs/                        one brief per client
reference/video-log/           every finished video per brand
EDITING-RULES.md               editing defaults plus your preferences
.claude/skills/                the workflows Claude follows
```

Start with **`./setup.sh`**, which installs everything in one go. The details are in **[SETUP.md](SETUP.md)**.
