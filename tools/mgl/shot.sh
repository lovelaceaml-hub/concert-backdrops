#!/usr/bin/env bash
# One command for a shot:  bash tools/mgl/shot.sh hall   (or: cranes, stars)
# Renders work/moderngl/<shot>-1080p60.mp4 exactly as the preset in tools/mgl/presets says.
# Extra words are passed on, for example:  bash tools/mgl/shot.sh hall --size 640x360 --fps 30 --subframes 1
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"; root="$(cd "$here/../.." && pwd)"
shot="${1:?which shot: hall, cranes or stars}"; shift || true
py="${MGL_PYTHON:-$root/.tools/mgl-venv/bin/python}"
if [ ! -x "$py" ]; then
  python3.12 -m venv "$root/.tools/mgl-venv"
  "$py" -m pip install -q -r "$here/requirements.txt"
fi
export LIBGL_ALWAYS_SOFTWARE=1 LP_NUM_THREADS="${LP_NUM_THREADS:-$(nproc)}" OPENBLAS_NUM_THREADS=1
export XDG_CACHE_HOME="${XDG_CACHE_HOME:-$root/work/moderngl/cache}"
mkdir -p "$root/work/moderngl"
out="${MGL_OUT:-$root/work/moderngl/$shot-1080p60.mp4}"
exec "$py" "$here/$shot.py" "$@" "$out"        # from where it was called, so --preset and other paths mean what the caller wrote
