# Reel editor

A Claude Code project that turns raw vertical phone takes into finished 9:16 videos: transcribe, cut dead air, caption, add code animations and sound, render. Run everything from this folder.

**First time here?** If `brand-kit/DESIGN.md` still says `status: template`, run the `brand-setup` skill before editing anything. It asks about your look and fills in your files.

## Where things are
- **Workflow:** the `reel-edit` skill (`.claude/skills/reel-edit/SKILL.md`). Use it whenever the user asks for an edit or gives notes on a video.
- **Pipeline CLI:** `python3 scripts/reel.py ingest|analyze|tighten|cut|verify|words|build|snap|render|check|clips <take>`
- **Inputs:** `raw/` (takes), `broll/`, `music/` (tracks plus a `.json` sidecar with bpm and drops), `assets/` (icons, product photos, `sfx/`)
- **Working files:** `work/<take>/`. **Deliverables:** `output/`
- **Graphics:** `effects/` (catalog in `effects/README.md`, motion rules in `effects/MOTION.md`, style menu in `effects/menu/`)

## The user's own files (read before any edit)
- `EDITING-RULES.md`: their editing preferences on top of neutral defaults. Save every new durable preference there, dated, newest first.
- `brand-kit/DESIGN.md` and `brand-kit/tokens.css`: their colors, fonts and motion. The effects read these tokens.
- `config/project.json`: spelling fixes for the transcriber, always-banned words, default grade and caption style, finals folder.
- `briefs/<brand>.md`: one brief per client for UGC work (template: `briefs/_TEMPLATE.md`).
- `reference/video-log/<brand>.md`: every finished video per brand (script, hooks, structure, results). Check it before scripting; add an entry after every finished edit (`python3 scripts/video_log.py <take>`).

## Two modes
- **brand** (default): the user's own videos, in their brand kit.
- **ugc**: client work in a native creator look (`effects/ugc/`), never the brand kit. It follows `briefs/<brand>.md` and delivers the main cut plus two alternate hooks.

## The editor learns from every video
Writing lessons go in `.claude/skills/script-writing/LESSONS.md`, editing lessons in `EDITING-RULES.md`. Read both before any script or edit. Update them after every round of notes, at sign-off, and when results come in.

## Ground rules
- Always stop after the storyboard and wait for the user's approval before building graphics.
- Show a preview before any final render.
- Toolchain: whisper.cpp in `tools/whisper.cpp` (model in `models/`), HyperFrames pinned in `package.json`, plus ffmpeg and node. Don't upgrade dependencies mid-project; a bump can break rendering. Install or check everything with `./setup.sh` (`--check` to only look). See `SETUP.md`.

## Format skills
- `asmr-demo-edit`: fast hard-cut product demo that keeps and boosts the real handling sounds
- `product-sfx`: which sound goes on which visible action, with options to swap
- `clone-split-reel`: two versions of the creator at one table, from one locked shot
- `product-cgi`: 3D product turntables and "product vs old thing" comparisons in Three.js
- `watch`: watch a video from a link or file (yt-dlp download, frames, transcript), e.g. to study another creator's format
- `script-writing`: hooks, scripts and voiceover for any video
