# Shared helpers for the concert kit scripts. Sourced, not run.
#
# Paths (override any of them in the environment):
#   KIT_CACHE   downloads, Blender, the Python environment and fonts, shared by every checkout on the machine
#   KIT_PY      the kit's Python (inside KIT_CACHE/venv)
#   BLENDER     the pinned Blender executable
# shellcheck shell=bash

set -euo pipefail

KIT_DIR=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
ROOT=$(cd "$KIT_DIR/../.." && pwd)
cd "$ROOT"

KIT_CACHE=${KIT_CACHE:-$HOME/.cache/concert-kit}
BLENDER_VERSION=$(python3 -c "import json; print(json.load(open('$ROOT/infra/toolchain.lock.json'))['blender']['version'])" 2>/dev/null || echo 5.2.4)
BLENDER_DIRNAME=blender-$BLENDER_VERSION-linux-x64
BLENDER=${BLENDER:-$KIT_CACHE/$BLENDER_DIRNAME/blender}
KIT_VENV=${KIT_VENV:-$KIT_CACHE/venv}
KIT_PY=${KIT_PY:-$KIT_VENV/bin/python}
export LIBGL_ALWAYS_SOFTWARE=1 PYTHONHASHSEED=0 PYTHONPATH=$ROOT/engine${PYTHONPATH:+:$PYTHONPATH}

# the Blender colour config that composite_film.py needs (same Blender release that wrote the EXRs)
kit_ocio() { find "$(dirname "$BLENDER")" -path "*colormanagement/config.ocio" 2>/dev/null | head -1; }

kit_log() {   # kit_log FILE message...
  local f=$1; shift
  echo "[$(date -u +%H:%M:%S)] $*" | tee -a "$f" >&2
}

# retry N SECONDS command...: run with a time limit, try again after 10, 20, 30 ... seconds
retry() {
  local n=$1 limit=$2 i; shift 2
  for ((i = 1; i <= n; i++)); do
    if command -v timeout >/dev/null; then timeout "$limit" "$@" && return 0; else "$@" && return 0; fi
    echo "  try $i of $n failed: $1 ${2:-}" >&2
    ((i < n)) && sleep $((i * 10))
  done
  return 1
}

has_drive() { [ -n "${GOOGLE_DRIVE_OAUTH:-}" ]; }

drive() {   # drive put|get-id|list ... with retries; never prints the token
  retry 4 900 "$KIT_PY" "$ROOT/tools/drive_sync.py" "$@"
}

frames_in() {   # frames_in FILE: decoded frame count of a video
  ffprobe -v error -count_frames -select_streams v:0 -show_entries stream=nb_read_frames -of csv=p=0 "$1" 2>/dev/null \
    || echo 0
}

kit_ready() {   # quick test that setup.sh has finished on this machine
  [ -x "$BLENDER" ] && [ -x "$KIT_PY" ] && command -v ffmpeg >/dev/null && [ -f "$KIT_CACHE/READY" ] \
    && [ -f "$ROOT/fonts/jost-latin-500-normal.ttf" ]
}

need_kit() { kit_ready || bash "$KIT_DIR/setup.sh" >&2; }

# The song's recording, from Drive (when the sign-in is here) or a file given in KIT_AUDIO. Prints its path.
# The download is kept under the Drive file ID, so a request that names a new recording fetches it afresh.
song_audio() {
  local id=$1 out=$ROOT/work/src/$2.${1//[^A-Za-z0-9_-]/}.audio
  if [ -n "${KIT_AUDIO:-}" ]; then echo "$KIT_AUDIO"; return; fi
  if [ -s "$out" ]; then echo "$out"; return; fi
  has_drive || { echo "The recording is needed: set KIT_AUDIO=/path/to/recording or GOOGLE_DRIVE_OAUTH" >&2; return 1; }
  mkdir -p "$(dirname "$out")"
  drive get-id "$id" --as "$out" >&2
  echo "$out"
}
