#!/bin/bash
# Render one slice of the Song 6 film ("The Grain That Bows") on a Claude cloud machine and deliver it for the finish:
# Route A, straight to Drive (Status/Render/S06 parts) when GOOGLE_DRIVE_OAUTH is set, finished by tools/s06_finish.sh;
# Route B, its own temporary branch for .github/workflows/s06-film.yml (stage "finish"), which joins the slices, adds
# the recording, checks and saves to Drive.
#
#   tools/s06_claude_part.sh K          K = slice number in style_tests/blender/s06_film.json
#
# Resumable: run it again after an interruption and it carries on from the frames already finished. Progress lines go
# to work/s06-sliceNN/progress.txt.
set -euo pipefail
cd "$(git rev-parse --show-toplevel)"
ROOT=$PWD
K=$1
NN=$(printf %02d "$K")
REQ=${S06_REQ:-style_tests/blender/s06_film.json}
read -r A B BR < <(python3 -c "import json; v=json.load(open('$REQ')); a,b=v['slices'][$K]; print(a, b, v['branch_prefix'] + '%02d' % $K)")
W=$ROOT/work/s06-slice$NN
mkdir -p "$W/exr" "$W/frames"
log() { echo "[$(date -u +%H:%M:%S)] $*" | tee -a "$W/progress.txt"; }
log "slice $NN: frames $A to $B ($((B - A)) frames), branch $BR"

# 1. tools: Blender, the Python packages, the fonts, and headless OpenGL (EGL, Mesa) for the bookends' compositor
[ -x .tools/blender-5.2.4-linux-x64/blender ] || python3 scripts/install-blender.py
if ! ldconfig -p | grep -q "libEGL.so.1 " || ! ldconfig -p | grep -q "libEGL_mesa.so.0 "; then
  SUDO=$([ "$(id -u)" = 0 ] || echo sudo)
  for attempt in 1 2 3; do
    $SUDO apt-get update -qq >/dev/null 2>&1
    $SUDO env DEBIAN_FRONTEND=noninteractive apt-get install -y -qq libegl1 libegl-mesa0 libgl1-mesa-dri libgl1 \
      >/dev/null 2>&1 && break
    [ $attempt = 3 ] && { echo "could not install the EGL libraries"; exit 1; }; sleep 20
  done
fi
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
CHUNK=${S06_CHUNK:-40}
done_in() { find "$W/frames" -name '*.png' | awk -F/ -v s="$1" -v e="$2" '{f=$NF+0; if (f>=s && f<e) c++} END {print c+0}'; }
chunk() {
  local s=$1 e=$2
  [ "$(done_in "$s" "$e")" = $((e - s)) ] && return 0
  # a chunk whose Blender frames all finished (only its compositing failed) keeps them
  if [ "$(ls "$W/exr/$s"/*.exr 2>/dev/null | wc -l)" != $((e - s)) ]; then
    rm -rf "$W/exr/$s" && mkdir -p "$W/exr/$s"
    .tools/blender-5.2.4-linux-x64/blender -b --python-exit-code 1 -P engine/blender/s06_film.py -- \
      --start "$s" --end "$e" --outdir "$W/exr/$s" --depth --glow --motion-blur --instances \
      > "$W/exr/$s.log" 2>&1 || { tail -20 "$W/exr/$s.log"; return 1; }
  fi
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
      chunk "$s" "$e" || chunk "$s" "$e" || { log "chunk $s failed twice"; return 1; }
    fi
    i=$((i + 1))
  done
}
worker 0 & P0=$!
worker 1 & P1=$!
wait $P0 && wait $P1
[ "$(done_in "$A" "$B")" = $((B - A)) ] || { log "missing frames"; exit 1; }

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
      .venv-s06/bin/python tools/drive_sync.py put "$W/$f" --path "Status/Render/S06 parts" && break
      [ $attempt = 4 ] && { log "Drive save failed"; exit 1; }; sleep $((attempt * 20))
    done
  done
  log "SLICE $NN DONE: saved to Drive Status/Render/S06 parts"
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
