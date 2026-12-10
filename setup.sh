#!/usr/bin/env bash
# One-command setup for the reel editor kit (macOS; Linux works with your own package manager).
# Safe to run again: every step skips what's already installed.
#   ./setup.sh           install everything
#   ./setup.sh --check   only report what's installed and what's missing
set -u
cd "$(dirname "$0")"
ROOT="$(pwd)"
CHECK_ONLY=0; [ "${1:-}" = "--check" ] && CHECK_ONLY=1
MODEL_URL="https://huggingface.co/ggerganov/whisper.cpp/resolve/main/ggml-large-v3-turbo.bin"
MODEL="$ROOT/models/ggml-large-v3-turbo.bin"
WHISPER="$ROOT/tools/whisper.cpp/build/bin/whisper-cli"
FAILED=(); MISSING=0

say()  { printf '\n\033[1m%s\033[0m\n' "$*"; }
ok()   { printf '  \033[32m✓\033[0m %s\n' "$*"; }
miss() { printf '  \033[33m•\033[0m %s\n' "$*"; case "$*" in optional:*) ;; *) MISSING=1;; esac; }
bad()  { printf '  \033[31m✗\033[0m %s\n' "$*"; FAILED+=("$1"); }
have() { command -v "$1" >/dev/null 2>&1; }

# ---------------------------------------------------------------- 1. system tools
say "1. System tools (ffmpeg, node, cmake, yt-dlp, python3)"
BREW_PKGS=()
for t in ffmpeg node cmake yt-dlp python3; do
  if have "$t"; then ok "$t"; else miss "$t missing"; BREW_PKGS+=("$t"); fi
done
if [ ${#BREW_PKGS[@]} -gt 0 ] && [ $CHECK_ONLY = 0 ]; then
  if have brew; then
    pkgs=(); for p in "${BREW_PKGS[@]}"; do [ "$p" = python3 ] && pkgs+=(python) || pkgs+=("$p"); done
    echo "  installing with Homebrew: ${pkgs[*]}"
    brew install "${pkgs[@]}" || bad "brew install ${pkgs[*]}"
  else
    bad "Homebrew not found. Install it from https://brew.sh (or install ${BREW_PKGS[*]} with your package manager), then run ./setup.sh again"
  fi
fi
if [ "$(uname)" = Darwin ] && ! xcode-select -p >/dev/null 2>&1; then
  bad "Xcode command line tools missing (needed to build the transcriber): run  xcode-select --install"
fi

# ---------------------------------------------------------------- 2. python packages
say "2. Python packages (numpy, pillow)"
if python3 -c 'import numpy, PIL' 2>/dev/null; then ok "numpy, pillow"
elif [ $CHECK_ONLY = 1 ]; then miss "numpy/pillow missing"
else
  python3 -m pip install --user --quiet numpy pillow 2>/dev/null \
    || python3 -m pip install --user --quiet --break-system-packages numpy pillow \
    || bad "pip install numpy pillow"
  python3 -c 'import numpy, PIL' 2>/dev/null && ok "numpy, pillow"
fi

# ---------------------------------------------------------------- 3. HyperFrames
say "3. HyperFrames (animation engine, pinned in package.json)"
if [ -x node_modules/.bin/hyperframes ]; then ok "hyperframes $(node -p "require('./node_modules/hyperframes/package.json').version" 2>/dev/null)"
elif [ $CHECK_ONLY = 1 ]; then miss "not installed (npm install)"
else npm install --no-fund --no-audit && ok "hyperframes installed" || bad "npm install"
fi

# ---------------------------------------------------------------- 4. HyperFrames skills
say "4. HyperFrames skills for Claude (HeyGen's current set, one download)"
if [ -e .claude/skills/hyperframes ] || [ -e .agents/skills/hyperframes ]; then ok "installed"
elif [ $CHECK_ONLY = 1 ]; then miss "not installed"
else
  npx --yes skills add heygen-com/hyperframes -s '*' -a claude-code -y </dev/null >/dev/null 2>&1 \
    || bad "HyperFrames skills (try: npx skills add heygen-com/hyperframes)"
  { [ -e .claude/skills/hyperframes ] || [ -e .agents/skills/hyperframes ]; } && ok "installed: $(ls .claude/skills | wc -l | tr -d ' ') skills in .claude/skills"
fi

# ---------------------------------------------------------------- 5. transcriber
say "5. Transcriber (whisper.cpp + model)"
if [ -x "$WHISPER" ]; then ok "whisper.cpp built"
elif [ $CHECK_ONLY = 1 ]; then miss "whisper.cpp not built"
else
  [ -d tools/whisper.cpp ] || git clone --depth 1 https://github.com/ggml-org/whisper.cpp tools/whisper.cpp
  cmake -S tools/whisper.cpp -B tools/whisper.cpp/build -DCMAKE_BUILD_TYPE=Release >/dev/null \
    && cmake --build tools/whisper.cpp/build -j --config Release --target whisper-cli >/dev/null \
    && ok "whisper.cpp built" || bad "whisper.cpp build"
fi
if [ -s "$MODEL" ]; then ok "model ($(du -hL "$MODEL" | cut -f1))"
elif [ $CHECK_ONLY = 1 ]; then miss "model not downloaded (~1.6 GB)"
else
  echo "  downloading the model (~1.6 GB)..."
  curl -L --fail --progress-bar -o "$MODEL.part" "$MODEL_URL" && mv "$MODEL.part" "$MODEL" && ok "model downloaded" || bad "model download"
fi

# ---------------------------------------------------------------- 6. final check
say "6. Check"
python3 scripts/reel.py --help >/dev/null 2>&1 && ok "scripts/reel.py runs" || bad "scripts/reel.py --help"
have yt-dlp && ok "yt-dlp $(yt-dlp --version 2>/dev/null) (watch skill: video links)"
[ "$(uname)" = Darwin ] && have avconvert && ok "avconvert (iPhone HDR conversion, built into macOS)"
have osxphotos && ok "osxphotos (optional: pull clips from Apple Photos)" || miss "optional: pip3 install osxphotos (pull clips from Apple Photos)"

if [ ${#FAILED[@]} -gt 0 ]; then
  say "Not finished. Fix these, then run ./setup.sh again:"; for f in "${FAILED[@]}"; do echo "  - $f"; done; exit 1
fi
if [ $CHECK_ONLY = 1 ] && [ $MISSING = 1 ]; then say "Some pieces are missing: run ./setup.sh to install them."; exit 1; fi
say "All set."
grep -q 'status: template' brand-kit/DESIGN.md 2>/dev/null && echo "Next: open Claude Code in this folder and say \"set up my brand\"."
exit 0
