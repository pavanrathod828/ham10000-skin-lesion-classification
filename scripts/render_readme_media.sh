#!/usr/bin/env bash
# Render every README animation from docs/readme/src/.
#
#   scripts/render_readme_media.sh                       # everything, about 8 minutes
#   scripts/render_readme_media.sh hero charts           # only these: hero pipeline explainers charts gradcam poster
#
# Writes docs/readme/*.webp, docs/readme/still/* (shown under prefers-reduced-motion) and docs/readme/social-preview.png,
# then rewrites the generated parts of README.md. Numbers come from results/*.csv and the notebook's outputs.
#
# You need first:
#   - the HAM10000 dataset where kagglehub keeps it (run FinalProject.ipynb once), or HAM10000_DIR=/path/to/it
#   - Node 22.19+, and Cairo and pkg-config for Manim (macOS: brew install cairo pkg-config)
#
# Render-time tools, installed here on first use. The notebook never needs them, so they are in no project requirements:
#   HyperFrames and GSAP, with a static ffmpeg   docs/readme/src/hyperframes/node_modules
#   Manim Community, with NumPy and Pillow       docs/readme/src/manim/.venv
# Both folders are git-ignored. Either can be a link to an existing install.

set -euo pipefail
cd "$(dirname "$0")/.."
ROOT=$PWD
OUT=$ROOT/docs/readme
SRC=$OUT/src
HF=$SRC/hyperframes
VENV=$SRC/manim/.venv
PY=$VENV/bin/python
FPS=30
BUILD=$(mktemp -d)
trap 'rm -rf "$BUILD"' EXIT
mkdir -p "$OUT/still"
export HYPERFRAMES_NO_TELEMETRY=1 DO_NOT_TRACK=1

TARGETS=("$@")
[[ $# -gt 0 ]] || TARGETS=(hero pipeline explainers charts gradcam poster)

setup() {
  [[ -d $HF/node_modules ]] || (cd "$HF" && npm ci)
  if [[ ! -x $VENV/bin/manim ]]; then
    "${MANIM_PYTHON:-python3}" -m venv "$VENV"
    "$VENV/bin/pip" install -q -r "$SRC/manim/requirements.txt"
  fi
  FFMPEG=$HF/node_modules/ffmpeg-static/ffmpeg
  export HYPERFRAMES_FFMPEG_PATH=$FFMPEG
  HYPERFRAMES_FFPROBE_PATH=$HF/node_modules/ffprobe-static/bin/$(node -p 'process.platform + "/" + process.arch')/ffprobe
  export HYPERFRAMES_FFPROBE_PATH

  # The films use the system font, as GitHub does. The file is copied for the render and never committed.
  FONT_FILE=/System/Library/Fonts/SFNS.ttf
  [[ -f $FONT_FILE ]] || { FONT_FILE=$(fc-match -f '%{file}' system-ui); FONT=$(fc-match -f '%{family[0]}' system-ui); export FONT; }

  "$PY" "$SRC/facts.py" "$BUILD/data"
  "$PY" "$SRC/lesions.py" "$BUILD/data"
}

frames() {                                    # frames PROJECT DIR [VARIABLES]: lossless PNGs
  local vars=${3:-}
  rm -rf "${HF:?}/$1/assets"
  mkdir -p "$HF/$1/assets/fonts"
  cp "$BUILD"/data/* "$HF"/kit/* "$HF/node_modules/gsap/dist/gsap.min.js" "$HF/$1/assets/"
  cp "$FONT_FILE" "$HF/$1/assets/fonts/system.ttf"
  "$HF/node_modules/.bin/hyperframes" render "$HF/$1" -o "$2" --format png-sequence --fps "$FPS" \
    --variables "${vars:-"{}"}" --strict >"$BUILD/log" 2>&1 || { cat "$BUILD/log"; exit 1; }
}

encode() {                                    # encode NAME WIDTH RADIUS OPENS_AT STILL_AT STILL_TYPE [QUALITY...]
  local name=$1 width=$2 radius=$3 start=$4 at=$5 type=$6
  shift 6
  "$PY" "$SRC/encode_webp.py" "$BUILD/$name" "$OUT/$name.webp" --fps "$FPS" --width "$width" --radius "$radius" --start "$start" "$@"
  [[ $type == none ]] || "$PY" "$SRC/encode_webp.py" "$BUILD/$name" "$OUT/still/$name.$type" --fps "$FPS" --width "$width" --radius "$radius" --at "$at"
  rm -rf "${BUILD:?}/$name"
}

# Each loop opens on a full frame, because that frame is what shows before the animation has loaded.
# The hero has one still for both themes: GitHub's theme switch rewrites any media query that mentions the color scheme,
# so a source for "dark and reduced motion" would freeze the hero for everyone else.
hero() {
  frames hero "$BUILD/hero-dark" '{"theme":"dark"}'
  encode hero-dark 1200 20 2.2 5 webp --still 88 --moving 80
  frames hero "$BUILD/hero-light" '{"theme":"light"}'
  encode hero-light 1200 20 2.2 5 none --still 88 --moving 80
}

pipeline() {
  frames pipeline "$BUILD/pipeline"
  encode pipeline 1600 20 0 0 webp --still 86 --moving 62
}

charts() {
  local chart theme
  for chart in models change classes; do
    for theme in dark light; do
      frames charts "$BUILD/chart-$chart-$theme" "{\"chart\":\"$chart\",\"theme\":\"$theme\"}"
      encode "chart-$chart-$theme" 1600 20 3.5 4 png --lossless
    done
  done
}

gradcam() {
  frames gradcam "$BUILD/gradcam"
  encode gradcam 1600 20 4.3 4.5 webp --still 88 --moving 75
}

explainers() {
  local scene name at
  while read -r scene name at; do
    (cd "$SRC/manim" && PATH=$(dirname "$FFMPEG"):$PATH FACTS=$BUILD/data/facts.json FPS=$FPS "$VENV/bin/manim" render -t --format mov \
      -v WARNING --progress_bar none --media_dir "$BUILD/manim" scenes.py "$scene" >"$BUILD/log" 2>&1) || { cat "$BUILD/log"; exit 1; }
    mkdir -p "$BUILD/$name"
    "$FFMPEG" -nostdin -v error -i "$(find "$BUILD/manim" -name "$scene.mov")" -pix_fmt rgb24 "$BUILD/$name/%06d.png"
    encode "$name" 1280 18 0 "$at" webp --lossless
  done <<<"SplitByLesion split_by_lesion 6.2
AccuracyTrap accuracy_trap 5
SoftVoting soft_voting 6.3"
}

poster() {                                    # GitHub's social preview: upload it in the repo's settings
  frames poster "$BUILD/poster"
  "$PY" "$SRC/encode_webp.py" "$BUILD/poster" "$OUT/social-preview.png" --fps "$FPS" --width 1280 --at 0
}

setup
for target in "${TARGETS[@]}"; do
  case $target in
    hero | pipeline | explainers | charts | gradcam | poster) echo "$target"; "$target" ;;
    *) echo "unknown target: $target" >&2; exit 2 ;;
  esac
done
"$PY" "$SRC/readme_parts.py"
