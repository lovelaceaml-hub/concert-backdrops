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
BLENDER_VERSION=$(python3 -c 'import json,sys; print(json.load(open(sys.argv[1]))["blender"]["version"])' "$ROOT/infra/toolchain.lock.json" 2>/dev/null || echo 5.2.5)
BLENDER_DIRNAME=blender-$BLENDER_VERSION-linux-x64
# on a Mac the installed app, as tools/film_check and tools/fx_demo find it (setup.sh still checks its version)
if [ -z "${BLENDER:-}" ] && [ "$(uname -s)" = Darwin ] && [ -x /Applications/Blender.app/Contents/MacOS/Blender ]; then
  BLENDER=/Applications/Blender.app/Contents/MacOS/Blender
fi
BLENDER=${BLENDER:-$KIT_CACHE/$BLENDER_DIRNAME/blender}
KIT_VENV=${KIT_VENV:-$KIT_CACHE/venv}
KIT_PY=${KIT_PY:-$KIT_VENV/bin/python}
export LIBGL_ALWAYS_SOFTWARE=1 PYTHONHASHSEED=0 PYTHONPATH=$ROOT/engine${PYTHONPATH:+:$PYTHONPATH}

# the Blender colour config that composite_film.py needs (same Blender release that wrote the EXRs); in a Mac app
# it is under Contents/Resources, beside the Contents/MacOS folder that holds the executable
kit_ocio() {
  local d; d=$(dirname "$BLENDER")
  find "$d" "$d/../Resources" -path "*colormanagement/config.ocio" 2>/dev/null | head -1 || true
}

# processors on this machine (nproc is Linux only; a Mac has sysctl)
kit_cpus() { nproc 2>/dev/null || sysctl -n hw.ncpu 2>/dev/null || getconf _NPROCESSORS_ONLN 2>/dev/null || echo 1; }

# kit_sha256 FILE: the file's SHA-256 alone (sha256sum on Linux, shasum on older Macs)
kit_sha256() {
  if command -v sha256sum >/dev/null; then sha256sum "$1"; else shasum -a 256 "$1"; fi | cut -d' ' -f1
}

# kit_blender_urls URL ARCHIVE VERSION: where the pinned Blender archive can be fetched, in order: the address in
# infra/toolchain.lock.json, then the official site and two of its listed mirrors, each built from the release
# folder and archive name (so it is right whichever site the lock names), each address once
kit_blender_urls() {
  local url=$1 archive=$2 ver=$3 u seen=" " rel
  rel=Blender${ver%.*}/$archive
  for u in "$url" "https://download.blender.org/release/$rel" "https://mirrors.ocf.berkeley.edu/blender/release/$rel" \
      "https://ftp.nluug.nl/pub/graphics/blender/release/$rel"; do
    case $seen in *" $u "*) continue ;; esac
    seen="$seen$u "; echo "$u"
  done
}

# Workers that run side by side (render_part.sh chunks, preview.sh Blender pairs and ModernGL ranges).
# kit_tree PID...: those processes and every process under them (a worker's Blender or renderer)
kit_tree() {
  local table; table=$(ps -A -o pid= -o ppid= 2>/dev/null || true)
  awk -v roots="$*" '{ kids[$2] = kids[$2] " " $1 }
    END { n = split(roots, q, " ")
          for (i = 1; i <= n; i++) { print q[i]; m = split(kids[q[i]], k, " "); for (j = 1; j <= m; j++) q[++n] = k[j] } }' \
    <<< "$table"
}
# kit_stop PID...: stop them and everything under them, so no Blender keeps drawing frames for a run that has ended
kit_stop() { [ $# -gt 0 ] || return 0; kill $(kit_tree "$@") 2>/dev/null || true; }
# kit_stop_jobs: stop this script's background workers (render_part.sh and preview.sh run it when they exit)
kit_stop_jobs() { local j; j=$(jobs -p 2>/dev/null || true); [ -z "$j" ] || kit_stop $j; }
# kit_wait_all PID...: wait for every worker. The first that fails stops the others at once (they would otherwise
# keep rendering, unwatched, after the run has failed) and its exit status is returned; 0 when all succeed.
kit_wait_all() {
  local left=("$@") next p q rc
  while [ ${#left[@]} -gt 0 ]; do
    next=()
    for p in "${left[@]}"; do
      if kill -0 "$p" 2>/dev/null; then next+=("$p"); continue; fi
      rc=0; wait "$p" || rc=$?
      if [ "$rc" != 0 ]; then
        kit_stop "${left[@]}"
        for q in "${left[@]}"; do wait "$q" 2>/dev/null || true; done
        return "$rc"
      fi
    done
    left=(${next[@]+"${next[@]}"})
    if [ ${#left[@]} -gt 0 ]; then sleep 1; fi
  done
  return 0
}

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

has_drive() { [ -n "${GOOGLE_DRIVE_SA_KEY:-}" ] || [ -n "${GOOGLE_DRIVE_UPLOAD_OAUTH:-}" ]; }

drive() {   # drive put|get-id|list ... with retries; never prints the token
  retry 4 900 "$KIT_PY" "$ROOT/tools/drive_sync.py" "$@"
}

frames_in() {   # frames_in FILE: decoded frame count of a video
  ffprobe -v error -count_frames -select_streams v:0 -show_entries stream=nb_read_frames -of csv=p=0 "$1" 2>/dev/null \
    || echo 0
}

part_inputs() {   # part_inputs FILE: the inputs fingerprint render_part.sh wrote into a part (empty when it has none)
  { ffprobe -v error -show_entries format_tags=comment -of default=nw=1:nk=1 "$1" 2>/dev/null || true; } \
    | sed -n 's/^concert-kit-inputs=\([0-9a-f]\{64\}\)$/\1/p' | head -1
}

kit_ready() {   # quick test that setup.sh has finished on this machine
  [ -x "$KIT_PY" ] && command -v ffmpeg >/dev/null && [ -f "$ROOT/fonts/jost-latin-500-normal.ttf" ] || return 1
  if [ "${1:-render}" = finish ] && [ -f "$KIT_CACHE/FINISH_READY" ]; then return 0; fi
  [ -x "$BLENDER" ] && [ -f "$KIT_CACHE/READY" ]
}

need_kit() { kit_ready || bash "$KIT_DIR/setup.sh" >&2; }

# The film check (concert bible, section 9: tools/film_check/filmcheck.py check) for a Blender film.
#   film_check KEY FILM OUT [cached]     returns 0 PASS, 2 FAIL (report in OUT/CHECK.md), 1 when it could not finish
# A pass is remembered in work/kit/sKEY/film-check-passed under a fingerprint of everything that makes the film and
# checks it (every file, data and pictures too, under engine/, the film's folder, assets/ and fonts/, the request, the
# plan, and tools/film_check with its cue files; kit.py fingerprint); with "cached" an unchanged film that passed is
# not checked again on this machine. Any change to those means the film is checked again before it renders.
film_check() {
  local key=$1 film=$2 out=$3 cached=${4:-} fp fc=0 stamp=$ROOT/work/kit/s$1/film-check-passed
  if [ ! -f "$ROOT/tools/film_check/filmcheck.py" ]; then
    echo "tools/film_check is not here: lay the kit over the branch (git archive origin/main tools/kit tools/film_check | tar -x)" >&2
    return 1
  fi
  fp=$(python3 "$KIT_DIR/kit.py" fingerprint "film-check|$film|$BLENDER_VERSION" engine "$(dirname "$film")" assets \
    fonts tools/film_check "${REQ:-}" "${PLAN:-}") || return 1
  if [ "$cached" = cached ] && [ -f "$stamp" ] && [ "$(cat "$stamp")" = "$fp" ]; then return 0; fi
  rm -f "$stamp"; mkdir -p "$out" "$(dirname "$stamp")"
  BLENDER=$BLENDER "$KIT_PY" "$ROOT/tools/film_check/filmcheck.py" check --film "$film" --out "$out" --force \
    > "$out.log" 2>&1 || fc=$?
  if [ "$fc" = 0 ]; then echo "$fp" > "$stamp"; return 0; fi
  [ "$fc" = 2 ] && [ -f "$out/CHECK.md" ] && return 2      # a finished check that found faults
  return 1
}

# Musical features depend on the audio actually used and the analysis code.
song_features() (
  local dir="$ROOT/work/$BK" audio tag f tmp audio_sha analyzer_sha
  audio=$(song_audio "$ID" "s$KEY") || return 1
  audio_sha=$(kit_sha256 "$audio") || return 1
  analyzer_sha=$(kit_sha256 "$ROOT/engine/analyze.py") || return 1
  tag=$(python3 -c 'import hashlib, sys; print(hashlib.sha256(chr(0).join(sys.argv[1:]).encode()).hexdigest())' "$audio_sha" "$analyzer_sha" "$S" "$D" "$AF") || return 1
  f="$dir/features-$tag.npz"
  if [ ! -s "$f" ]; then
    mkdir -p "$dir" || return 1
    tmp=$(mktemp -d "$dir/.features.XXXXXX") || return 1
    trap 'rm -rf "$tmp"' EXIT
    ffmpeg -v error -y -ss "$S" -i "$audio" -af "$AF" -t "$D" -ac 1 -ar 22050 "$tmp/audio.wav" || return 1
    "$KIT_PY" "$ROOT/engine/analyze.py" "$tmp/audio.wav" "$tmp/features.npz" >&2 || return 1
    [ -s "$tmp/features.npz" ] && mv "$tmp/features.npz" "$f" || return 1
  fi
  echo "$f"
)

# The song's recording, from Drive (when the sign-in is here) or a file given in KIT_AUDIO. Prints its path, and only
# when that file is really there: a failed download returns 1 and prints nothing (callers run this inside $(...),
# where set -e does not stop anything, so the status is the only signal). The download is kept under the Drive file
# ID, so a request that names a new recording fetches it afresh; drive_sync.py writes it to a .part file first, so a
# cut-off download is never kept as the recording.
song_audio() {
  local id=$1 out=$ROOT/work/src/$2.${1//[^A-Za-z0-9_-]/}.audio
  if [ -n "${KIT_AUDIO:-}" ]; then
    [ -s "$KIT_AUDIO" ] || { echo "KIT_AUDIO=$KIT_AUDIO is not a file with sound in it" >&2; return 1; }
    echo "$KIT_AUDIO"; return 0
  fi
  if [ -s "$out" ]; then echo "$out"; return 0; fi
  [ -n "$id" ] || { echo "Song $2 has no recording (audio_id) in its settings: set KIT_AUDIO=/path/to/recording" >&2; return 1; }
  has_drive || { echo "The recording is needed: set KIT_AUDIO=/path/to/recording or GOOGLE_DRIVE_SA_KEY" >&2; return 1; }
  mkdir -p "$(dirname "$out")"
  drive get-id "$id" --as "$out" >&2 || { echo "The recording $id could not be downloaded from Drive" >&2; return 1; }
  [ -s "$out" ] || { rm -f "$out"; echo "The recording $id came from Drive empty" >&2; return 1; }
  echo "$out"
}
