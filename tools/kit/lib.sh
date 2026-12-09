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
BLENDER_VERSION=$(python3 -c "import json; print(json.load(open('$ROOT/infra/toolchain.lock.json'))['blender']['version'])" 2>/dev/null || echo 5.2.5)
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

# The film check (concert bible, section 9: tools/film_check/filmcheck.py check) for a Blender film.
#   film_check KEY FILM OUT [cached]     returns 0 PASS, 2 FAIL (report in OUT/CHECK.md), 1 when it could not finish
# A pass is remembered in work/kit/sKEY/film-check-passed under a fingerprint of the code that makes the film (engine/,
# the film's folder, tools/film_check and its cue files); with "cached" an unchanged film that passed is not checked
# again on this machine. Any change to that code means the film is checked again before it renders.
film_check() {
  local key=$1 film=$2 out=$3 cached=${4:-} fp fc=0 stamp=$ROOT/work/kit/s$1/film-check-passed
  if [ ! -f "$ROOT/tools/film_check/filmcheck.py" ]; then
    echo "tools/film_check is not here: lay the kit over the branch (git archive origin/main tools/kit tools/film_check | tar -x)" >&2
    return 1
  fi
  fp=$(cd "$ROOT" && python3 - "$film" <<'PYFC'
import hashlib, pathlib, sys
files = set(pathlib.Path("engine").rglob("*.py")) | set(pathlib.Path(sys.argv[1]).parent.rglob("*.py"))
files |= {f for f in pathlib.Path("tools/film_check").rglob("*") if f.suffix in (".py", ".json")}
h = hashlib.sha256()
for f in sorted(files):
    h.update(str(f).encode() + b"\0" + f.read_bytes() + b"\0")
print(h.hexdigest())
PYFC
)
  if [ "$cached" = cached ] && [ -f "$stamp" ] && [ "$(cat "$stamp")" = "$fp" ]; then return 0; fi
  rm -f "$stamp"; mkdir -p "$out" "$(dirname "$stamp")"
  BLENDER=$BLENDER "$KIT_PY" "$ROOT/tools/film_check/filmcheck.py" check --film "$film" --out "$out" --force \
    > "$out.log" 2>&1 || fc=$?
  if [ "$fc" = 0 ]; then echo "$fp" > "$stamp"; return 0; fi
  [ "$fc" = 2 ] && [ -f "$out/CHECK.md" ] && return 2      # a finished check that found faults
  return 1
}

# The music's features (engine/analyze.py) that a composite film's titles and ending follow, made from the recording
# exactly as the film uses it. Kept under a fingerprint of the recording (its Drive file ID, or the KIT_AUDIO file's
# path, size and time), the start, the length and the audio filter, so a request that changes any of them makes them
# again. Uses ID, KEY, BK, S, D and AF from kit.py vars. Prints the path.
song_features() {
  local tag dir=$ROOT/work/$BK f audio
  tag=$(python3 - "$ID|$S|$D|$AF" "${KIT_AUDIO:-}" <<'PYFT'
import hashlib, os, sys
key = sys.argv[1]
if sys.argv[2]:
    st = os.stat(sys.argv[2]) if os.path.isfile(sys.argv[2]) else None
    key += f"|{sys.argv[2]}|{st.st_size if st else ''}|{st.st_mtime_ns if st else ''}"
print(hashlib.sha256(key.encode()).hexdigest()[:16])
PYFT
)
  f=$dir/features-$tag.npz
  if [ ! -f "$f" ]; then
    audio=$(song_audio "$ID" "s$KEY") || return 1
    mkdir -p "$dir"
    # each step checked here: a command substitution does not stop on errors, and a missing file must not be printed
    ffmpeg -v error -y -ss "$S" -i "$audio" -af "$AF" -t "$D" -ac 1 -ar 22050 "$dir/audio-$tag.wav" || return 1
    { "$KIT_PY" engine/analyze.py "$dir/audio-$tag.wav" "$f.tmp.npz" | tail -1 >&2; } && [ -s "$f.tmp.npz" ] || return 1
    mv "$f.tmp.npz" "$f" || return 1
  fi
  echo "$f"
}

# The song's recording, from Drive (when the sign-in is here) or a file given in KIT_AUDIO. Prints its path.
# The download is kept under the Drive file ID, so a request that names a new recording fetches it afresh.
song_audio() {
  local id=$1 out=$ROOT/work/src/$2.${1//[^A-Za-z0-9_-]/}.audio
  if [ -n "${KIT_AUDIO:-}" ]; then echo "$KIT_AUDIO"; return; fi
  if [ -s "$out" ]; then echo "$out"; return; fi
  has_drive || { echo "The recording is needed: set KIT_AUDIO=/path/to/recording or GOOGLE_DRIVE_OAUTH" >&2; return 1; }
  mkdir -p "$(dirname "$out")"
  # a failed download must fail here: callers run this in $(...) or after ||, where set -e does not stop it
  drive get-id "$id" --as "$out" >&2 || { echo "The recording could not be downloaded from Drive (file $id)" >&2; return 1; }
  echo "$out"
}
