#!/bin/bash
# Render one slice of the Song 6 film on a Claude cloud machine and deliver it for the finish step.
#
#   tools/s06_claude_part.sh K          K = slice number in style_tests/blender/s06_film.json
#
# Route A (GOOGLE_DRIVE_OAUTH set in the session): the silent part goes straight to Drive, "Status/Render/S06 parts",
# for tools/s06_finish.sh. Route B (otherwise, Song 7's route): the part is pushed in 45 MB pieces to its own temporary
# branch for the GitHub job .github/workflows/s06-film.yml, stage "finish" (S06-RENDER-HANDOFF.md, section 0).
#
# Resumable: run it again after an interruption and it carries on from the frames already finished. Progress lines go
# to work/s06-sliceNN/progress.txt.
set -euo pipefail
cd "$(git rev-parse --show-toplevel)"
ROOT=$PWD
START_TS=$(date +%s)
# time budget per run (seconds): a Claude background task is stopped at 2 hours, so the run stops starting new
# chunks in time and exits with PAUSED (code 75); run the same command again and it carries on
BUDGET=${S06_BUDGET:-6300}
K=$((10#$1))   # accepts 7 or 07 (a leading zero is not octal here)
NN=$(printf %02d "$K")
REQ=${S06_REQ:-style_tests/blender/s06_film.json}
# the new version (December 4 bible) keeps its parts apart from the stopped first render's
PARTS=${S06_PARTS:-Status/Render/S06 v2 parts}
read -r A B BR < <(python3 -c "import json; v=json.load(open('$REQ')); a,b=v['slices'][$K]; print(a, b, v['branch_prefix'] + '%02d' % $K)")
W=$ROOT/work/s06-slice$NN
mkdir -p "$W/exr" "$W/frames"
log() { echo "[$(date -u +%H:%M:%S)] $*" | tee -a "$W/progress.txt"; }
log "slice $NN: frames $A to $B ($((B - A)) frames), branch $BR"

# 1. tools: Blender, the Python packages, the fonts
[ -x .tools/blender-5.2.4-linux-x64/blender ] || python3 scripts/install-blender.py
if [ ! -x .venv-s06/bin/python ]; then
  uv venv -q --python 3.13 .venv-s06 || uv venv -q .venv-s06
  for attempt in 1 2 3; do
    uv pip install -q --python .venv-s06/bin/python numpy scipy librosa moderngl pillow fonttools brotli soundfile \
      "OpenEXR>=3.3" opencolorio && break
    [ $attempt = 3 ] && exit 1; sleep 20
  done
fi
if [ ! -f fonts/jost-latin-500-normal.ttf ]; then
  rm -rf /tmp/s06fs && mkdir -p /tmp/s06fs
  (cd /tmp/s06fs && npm pack -q @fontsource/cormorant-garamond @fontsource/jost @fontsource/outfit >/dev/null \
    && for f in *.tgz; do d="${f%.tgz}"; mkdir -p "$d"; tar xzf "$f" -C "$d"; done)
  .venv-s06/bin/python tools/setup_fonts.py /tmp/s06fs fonts
fi
OCIO=$(find .tools/blender-5.2.4-linux-x64 -path "*colormanagement/config.ocio" | head -1)
[ -f "$OCIO" ] || { echo "no Blender colour config"; exit 1; }
FEAT=$ROOT/engine/songs/s06_film_data/features.npz
[ -f "$FEAT" ] || { echo "missing $FEAT"; exit 1; }
export LIBGL_ALWAYS_SOFTWARE=1 SONG=s06_grain_bk OUT_FPS=60 FEATURES=$FEAT PYTHONPATH=$ROOT/engine
log "tools ready"

# 2. render and finish in chunks: Blender film (depth, glow, motion blur, glitter), then the concert titles and ending
#    composited by depth; two workers share the machine
CHUNK=${S06_CHUNK:-10}
done_in() { find "$W/frames" -name '*.png' | awk -F/ -v s="$1" -v e="$2" '{f=$NF+0; if (f>=s && f<e) c++} END {print c+0}'; }
chunk() {
  local s=$1 e=$2
  [ "$(done_in "$s" "$e")" = $((e - s)) ] && return 0
  rm -rf "$W/exr/$s" && mkdir -p "$W/exr/$s"
  .tools/blender-5.2.4-linux-x64/blender -b --python-exit-code 1 -P engine/blender/s06_film.py -- \
    --start "$s" --end "$e" --outdir "$W/exr/$s" --depth --glow --motion-blur --instances \
    > "$W/exr/$s.log" 2>&1 || { tail -20 "$W/exr/$s.log"; return 1; }
  [ "$(ls "$W/exr/$s"/*.exr | wc -l)" = $((e - s)) ] || { echo "chunk $s: missing Blender frames"; return 1; }
  .venv-s06/bin/python engine/blender/composite_film.py --exr "$W/exr/$s" --ocio "$OCIO" --out "$W/frames" \
    --range "$s" "$e" > "$W/exr/$s.finish.log" 2>&1 || { tail -20 "$W/exr/$s.finish.log"; return 1; }
  [ "$(done_in "$s" "$e")" = $((e - s)) ] || { echo "chunk $s: missing finished frames"; return 1; }
  rm -rf "$W/exr/$s" "$W/exr/$s.log" "$W/exr/$s.finish.log"
  log "frames $s to $e done ($(done_in "$A" "$B") of $((B - A)))"
}
worker() {
  local j=$1 i=0 s
  for ((s = A; s < B; s += CHUNK)); do
    if (( i % 2 == j )); then
      local e=$(( s + CHUNK < B ? s + CHUNK : B ))
      if [ "$(done_in "$s" "$e")" != $((e - s)) ] && (( $(date +%s) + (e - s) * 150 > START_TS + BUDGET )); then
        log "worker $j: time budget reached before chunk $s"; return 0
      fi
      chunk "$s" "$e" || chunk "$s" "$e" || { log "chunk $s failed twice"; return 1; }
    fi
    i=$((i + 1))
  done
}
worker 0 & P0=$!
worker 1 & P1=$!
wait $P0 && wait $P1
if [ "$(done_in "$A" "$B")" != $((B - A)) ]; then
  if (( $(date +%s) + 600 > START_TS + BUDGET )); then
    log "PAUSED: $(done_in "$A" "$B") of $((B - A)) frames done; run the same command again to carry on"; exit 75
  fi
  log "missing frames"; exit 1
fi

# 3. encode and check the frame count
ffmpeg -v error -y -framerate 60 -start_number "$A" -i "$W/frames/%06d.png" -frames:v $((B - A)) \
  -c:v libx264 -preset medium -crf 14 -pix_fmt yuv420p "$W/part.mp4"
n=$(ffprobe -v error -count_frames -select_streams v:0 -show_entries stream=nb_read_frames -of csv=p=0 "$W/part.mp4")
[ "$n" = $((B - A)) ] || { log "encoded $n frames, expected $((B - A))"; exit 1; }
log "encoded: $n frames, $(du -h "$W/part.mp4" | cut -f1)"

# 4. deliver the part
[ -n "${S06_NOPUSH:-}" ] && { log "not delivered (test)"; exit 0; }
if [ -n "${GOOGLE_DRIVE_OAUTH:-}" ]; then          # Route A: straight to Drive
  .venv-s06/bin/python -m pip -q install google-api-python-client==2.187.0 google-auth==2.43.0 2>/dev/null \
    || uv pip install -q --python .venv-s06/bin/python google-api-python-client==2.187.0 google-auth==2.43.0
  cp "$W/part.mp4" "$W/s06-part-$NN.mp4"; (cd "$W" && sha256sum "s06-part-$NN.mp4" > "s06-part-$NN.sha256")
  for f in "s06-part-$NN.mp4" "s06-part-$NN.sha256"; do
    for attempt in 1 2 3 4; do
      .venv-s06/bin/python tools/drive_sync.py put "$W/$f" --path "$PARTS" && break
      [ $attempt = 4 ] && { log "Drive save failed"; exit 1; }; sleep $((attempt * 20))
    done
  done
  log "SLICE $NN DONE: saved to Drive $PARTS"
else                                              # Route B: Song 7's temporary branch (unchanged code)
  rm -rf "$W/push" && mkdir -p "$W/push"
  split -b 45m -d -a 3 "$W/part.mp4" "$W/push/part.mp4."
  (cd "$W" && sha256sum part.mp4) > "$W/push/sha256.txt"
  export GIT_INDEX_FILE=$W/index
  rm -f "$GIT_INDEX_FILE"
  for f in "$W/push"/*; do
    git update-index --add --cacheinfo "100644,$(git hash-object -w "$f"),$(basename "$f")"
  done
  TREE=$(git write-tree)
  unset GIT_INDEX_FILE
  COMMIT=$(git -c user.name=lovelaceaml-hub -c user.email=281993171+lovelaceaml-hub@users.noreply.github.com \
    commit-tree "$TREE" -m "Song 6 film, slice $NN (frames $A to $B): working file for the finish job")
  for attempt in 1 2 3 4; do
    git push -f origin "$COMMIT:refs/heads/$BR" && break
    [ $attempt = 4 ] && { log "push failed"; exit 1; }
    sleep $((attempt * 15))
  done
  log "SLICE $NN DONE: pushed to $BR"
fi
