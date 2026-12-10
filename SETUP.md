# Setup

Built and tested on macOS. Linux should work. On Windows, use WSL.

## Quick setup (one command)
```bash
./setup.sh
```
It installs whatever is missing and skips anything already installed:
- ffmpeg, Node, cmake, yt-dlp and Python, through Homebrew
- numpy and pillow
- HyperFrames and its skills
- the transcriber and its model (about 1.6 GB)

It finishes with a check of each piece. Run `./setup.sh --check` any time to see what's installed without changing anything. You need [Homebrew](https://brew.sh) on a Mac; on Linux, install the system tools with your package manager first.

You can also ask Claude Code in this folder to "run the setup". The steps below are what the script does, if you'd rather go one at a time.

## 1. What you need installed
- **Claude Code**
- **ffmpeg** (with ffprobe): `brew install ffmpeg`
- **Node.js 20+** and npm: `brew install node`
- **Python 3.10+**, with `pip3 install numpy pillow`
- **yt-dlp**, so the `watch` skill can download videos from links: `brew install yt-dlp`
- **cmake** and a C++ compiler, to build whisper.cpp (`brew install cmake`; on a Mac, `xcode-select --install` provides the compiler)

## 2. Install the animation engine (HyperFrames)
```bash
npm install
```
The version is pinned in `package.json`. Don't upgrade it in the middle of a project.

## 3. Install the HyperFrames skills
These teach Claude how to write compositions, animate, mix audio and find media. They come from HeyGen's HyperFrames repo:
```bash
npx skills add heygen-com/hyperframes -s '*' -a claude-code -y
```
They install into `.claude/skills/`, next to the kit's own skills. HeyGen updates this set over time, so you always get their current skills.

## 4. Build the transcriber (whisper.cpp)
```bash
git clone https://github.com/ggml-org/whisper.cpp tools/whisper.cpp
cmake -S tools/whisper.cpp -B tools/whisper.cpp/build -DCMAKE_BUILD_TYPE=Release
cmake --build tools/whisper.cpp/build -j --config Release
```
Then download the model (about 1.6 GB) into `models/`:
```bash
curl -L -o models/ggml-large-v3-turbo.bin https://huggingface.co/ggerganov/whisper.cpp/resolve/main/ggml-large-v3-turbo.bin
```

## 5. Check it works
```bash
python3 scripts/reel.py --help
```
Put a short talking take in `raw/`, then ask Claude: "take a pass at editing raw/<file>".

## 6. Make it yours
Open Claude Code in this folder and say **"set up my brand"**. The `brand-setup` skill asks about your look, captions, clients and habits, then writes:
- `brand-kit/DESIGN.md` and `brand-kit/tokens.css`
- `config/project.json`
- the top of `EDITING-RULES.md`

## Optional: connect Instagram Edits (Mac)
Handy if you like finishing videos by hand. Claude cuts, then hands the pieces to Edits, where you arrange, add native text and music, and post.

**Unofficial:** these steps come from a third-party guide ([TechPP, Nov 2026](https://techpp.com/2026/11/09/how-to-edit-instagram-reels-using-claude-ai-and-edits-on-mac/)). Meta hasn't published documentation for this yet, so the names and steps may change.

You need:
- A Mac with Apple silicon (M1 or newer) on macOS 15.1 or later
- The [Edits desktop app](https://edits.instagram.com/desktop/), signed in

1. In Edits, open **Settings → Automation** and turn on **Enable Automation Server**.
2. Under **Connect an AI Client**, click the copy icon next to **Claude Code**. This copies a command that contains your private access token, so don't share it.
3. Paste it into Terminal. It adds an MCP server called `metapilot-native` that points at `http://127.0.0.1:19501/mcp`.
4. Check it: `claude mcp get metapilot-native` should say **Connected**. If it says it failed, make sure Edits is open and the server is on.
5. In Claude Code, type `/mcp`. `metapilot-native` should have a green tick. Then ask "list my Edits projects" to test it.

Edits has to be open whenever Claude uses it.

**Without the connection** you can still do all of this by hand:
- Every final in `output/` is a normal MP4 you can open in Edits.
- For pieces you can rearrange, ask for clean clips: `python3 scripts/reel.py clips <take>` writes the cut as separate clips with no captions or graphics to `output/<take>-clips/`. Add `--by sentence` for smaller pieces.
- To add your own text, ask for a render with no text (`--no-text`).

## Optional extras
- `pip3 install osxphotos`: lets `scripts/footage.py` pull clips straight from Apple Photos.
- **Sound effects:** none ship with the kit. Put your own licensed sounds in `assets/sfx/<category>/` (see the `product-sfx` skill). The HyperFrames `media-use` skill includes a small starter set of one-shots.
- **Music:** add tracks to `music/` with a `.json` sidecar (`{"bpm": 120, "drops": [16.0]}`). Use only music you have the rights to.
- **iPhone HDR and Apple Log footage:** see the color section of `EDITING-RULES.md` and `scripts/applelog_lut.py`.
