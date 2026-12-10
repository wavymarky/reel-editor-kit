# config/project.json

Project settings read by `scripts/reel.py` (and `hook_png.py`) every time they start. A missing file, or a missing key,
falls back to the default shown. Keys starting with `_` are comments. Your look (colours, fonts, motion) is not here:
it's in `brand-kit/tokens.css`.

| key | default | what it does |
|---|---|---|
| `spelling_fixes` | `{}` | Whisper mishearings corrected in every caption, e.g. `{"chat gbt": "ChatGPT", "acme co": "AcmeCo"}`. A key matches up to 3 neighbouring transcript words, ignoring case and punctuation (Whisper often splits one name into two words); a possessive ("acme co's") is handled. A take's own `edl.json` `"fixes"` win. Put your brand and product names here. |
| `always_banned` | `[]` | Words `reel.py check` flags in every take (spoken and on-screen), on top of the brief's `## Banned words`. E.g. a platform you don't name on camera, or `"paid partnership"` if disclosure goes in the platform toggle instead of the video. |
| `keep_case` | `[]` | Names that keep their capitals when `lowercase_first_letter` is on (brand names like `"AcmeCo"`). `keep_caps` is accepted as an alias. |
| `finals_dir` | `null` | Folder `reel.py share` copies the untouched master into (e.g. a folder that syncs to your phone; `~` is expanded, relative paths are from the kit root). `null` skips the copy and just makes the chat copy. |
| `chat_copy_max_mb` | `29` | Size cap for the small copy `share` makes for chat or remote review (e.g. an upload limit). Long clips that can't fit at full quality are marked preview-only. |
| `default_grade` | `null` | Grade for brand-mode cuts: a name in `effects/grades/` (`<name>.txt` filter chain or `<name>.cube` LUT). `null` = no grade. UGC mode never grades by default. `reel.py cut --grade` overrides it. |
| `default_caption_style` | `"sleek-word"` | Caption style for reels that don't name one: `sleek-word`, `sleek`, `word`, `yellow` or `classic` (see `effects/README.md`). |
| `lowercase_first_letter` | `false` | Captions start each word lowercase ("thats", not "Thats"), and titles and other on-screen text start lowercase, for a casual native look. "I", all-caps words, words with inner capitals and `keep_case` names keep their capitals. |
| `strip_trailing_periods` | `true` | Drops a period at the end of every on-screen text line. On-screen text reads like a headline or a sticker, not a sentence, and text pasted from a script or dictation picks up periods. An ellipsis is kept. |
| `whisper_bin` | `"tools/whisper.cpp/build/bin/whisper-cli"` | whisper.cpp binary, relative to the kit root. |
| `whisper_model` | `"models/ggml-large-v3-turbo.bin"` | Whisper model; the pipeline's DTW word timing is set for large-v3-turbo. |
| `sfx_dirs` | `["assets/sfx", ".claude/skills/media-use/audio/assets/sfx", ".agents/skills/media-use/audio/assets/sfx"]` | Folders searched, in order, for `reel.json` `"sfx": [{"name": "pop"}]` sounds (`.mp3`, `.wav`, `.m4a`). |
