#!/bin/bash
# Render one part of a song's film, on any machine, with either engine. Run from the song's branch.
#
#   bash tools/kit/render_part.sh SONG PART        for example: bash tools/kit/render_part.sh 6 12
#   bash tools/kit/render_part.sh SONG list        the parts and their frames
#
# Reads the song's request JSON (tools/kit/songs.json says where it is). Blender films render in chunks of 40 frames
# with two workers (Cycles, then engine/blender/composite_film.py for the titles and ending); ModernGL (p3d) films
# render in chunks of 300 frames with one worker per processor. Resumable: run it again and it carries on from the
# finished chunks (unless the film or its settings changed: then the part starts again). Progress:
# work/kit/sNN/part-NNN/progress.txt.
#
# When it is done the part goes to Drive "Status/Render/SNN parts", which needs GOOGLE_DRIVE_UPLOAD_OAUTH and DRIVE_UPLOAD_FOLDER_ID on this machine.
# Video never goes into Git by default (the repository is public): without the Drive sign-in the part is kept here,
# in work/kit/sNN/part-NN, and the script ends with PART NN NOT SAVED (exit 3). The older route of pushing parts to
# temporary branches (BRANCH_PREFIX + part number) runs only when KIT_PARTS_TO_GIT=1 is set on purpose, and that
# publishes the part's pictures on the public repository until the branch is deleted.
#
# Settings: KIT_CHUNK (frames per chunk), KIT_WORKERS, KIT_RANGE="A B" (a test stretch instead of the part),
# KIT_BLENDER_EXTRA (more Blender options, for example "--samples 2 --scale 0.5"), KIT_NOPUSH=1 (keep it here).
#
# What a film should be: project-docs/concert-bible/CONCERT-BIBLE.md. A Blender film must pass the film check
# (bible section 9, tools/film_check/filmcheck.py check) before any part renders: one that fails ends with FILM CHECK
# FAIL (exit 4) and nothing renders.
set -euo pipefail
source "$(dirname "$0")/lib.sh"
SONGARG=${1:?usage: render_part.sh SONG PART}
if [ "${2:-}" = list ]; then python3 "$KIT_DIR/kit.py" parts "$SONGARG"; exit 0; fi
eval "$(python3 "$KIT_DIR/kit.py" vars "$SONGARG" "${2:?usage: render_part.sh SONG PART}")"
W_OUT=$W H_OUT=$H          # the finished picture size; W is the work folder from here on
[ -n "${KIT_RANGE:-}" ] && read -r A B <<< "$KIT_RANGE"
NN=$(printf "%0$([ "$PARTS" -gt 100 ] && echo 3 || echo 2)d" "$PART")
W=$ROOT/work/kit/s$KEY/part-$NN${KIT_RANGE:+-test-$A-$B}
mkdir -p "$W"
LOG=$W/progress.txt
log() { kit_log "$LOG" "$@"; }
trap kit_stop_jobs EXIT      # however this run ends, no worker's Blender or renderer is left drawing frames
log "Song $KEY part $NN of $PARTS: frames $A to $B ($((B - A)) frames), engine $ENGINE, on $(kit_cpus) processors"

if [ "$ENGINE" = blender ]; then
  [ -f "$FILM" ] || { log "$FILM is not in this checkout: check out the song's branch ($BRANCH)"; exit 1; }
else
  script=$(echo "$RENDER" | grep -oE '[^ ]+\.py' | head -1)
  [ -f "$script" ] || { log "$script is not in this checkout: check out the song's branch ($BRANCH)"; exit 1; }
fi
need_kit
log "kit ready"

# ------------------------------------------------------------------ the film check before any full render
# Concert bible, section 9: a film renders only after it passes tools/film_check (drama: from the quietest 8 seconds
# of the music to the loudest the camera moves at least 3 times as much and the light is at least 2 times as strong;
# all lettering fx.Line). A film that fails is refused here (exit 4). Test stretches (KIT_RANGE) are not full renders
# and skip it. The check reads Blender films only.
if [ "$ENGINE" = blender ] && [ -z "${KIT_RANGE:-}" ]; then
  FC_OUT=$ROOT/work/kit/s$KEY/film_check
  log "film check (concert bible, section 9): about 5 minutes, once per film on this machine"
  fc=0; film_check "$KEY" "$FILM" "$FC_OUT" cached || fc=$?
  if [ "$fc" = 2 ]; then
    grep -E "Drama|Lettering library|RESULT" "$FC_OUT/CHECK.md" | head -4 | sed 's/^/  /' | tee -a "$LOG" >&2 || true
    log "FILM CHECK FAIL: Song $KEY is not rendered. Fix the film (report: $FC_OUT/CHECK.md) and run the preview again."
    exit 4
  elif [ "$fc" != 0 ]; then
    tail -5 "$FC_OUT.log" 2>/dev/null | sed 's/^/  /' | tee -a "$LOG" >&2 || true
    log "FILM CHECK DID NOT FINISH: Song $KEY is not rendered (log: $FC_OUT.log)."
    exit 4
  fi
  log "film check PASS"
elif [ "$ENGINE" != blender ]; then
  log "note: the film check reads Blender films only; this $ENGINE film renders without it"
fi

# ------------------------------------------------------------------ the recording, when the frames are drawn from it
# Fetched before anything renders, so a recording that cannot be had stops the part here, not as a later ffmpeg
# error: a ModernGL renderer that takes {audio}, or a composite Blender film whose music features are made here.
AUDIO_SRC=""
if { [ "$ENGINE" != blender ] && [[ "$RENDER" == *"{audio}"* ]]; } \
    || { [ "$ENGINE" = blender ] && [ "$COMPOSITE" = 1 ] && [ -z "$FEATURES" ]; }; then
  AUDIO_SRC=$(song_audio "$ID" "s$KEY") || { log "the recording is not here: nothing is rendered"; exit 1; }
fi

# ------------------------------------------------------------------ a fresh start when the film has changed
# The pictures already made for this part are reused only if everything that draws them is unchanged: every file
# (code, data, pictures) under engine/ and the film's own folder (or the ModernGL renderer's folder), assets/, the
# fonts, the request, the plan, the committed music features, the recording's own bytes when the frames are drawn
# from it (from Drive or KIT_AUDIO alike), the Blender release, and the settings below (kit.py fingerprint).
# Otherwise the part starts again, so a corrected film is never delivered with old frames. The same fingerprint is
# written into the finished part, and finish.sh joins only parts that carry the same one. Frames left by a kit that
# did not record every input (before 2026-12-09) are not trusted: the part starts again.
SRC_DIR=$(dirname "$([ "$ENGINE" = blender ] && echo "$FILM" || echo "$script")")
FEAT_SRC=${FEATURES:-}; [[ "$FEAT_SRC" == "$ROOT/work/"* ]] && FEAT_SRC=""   # made here from the music: not an input
BL_VER=""; [ "$ENGINE" = blender ] && BL_VER=$("$BLENDER" --version 2>/dev/null | head -1 || true)
inputs_fp() {
  python3 "$KIT_DIR/kit.py" fingerprint \
    "$ENGINE|$FLAGS|$RENDER|${W_OUT}x$H_OUT|$FPS|$BK|$ID|$S|$D|$AF|${KIT_BLENDER_EXTRA:-}|$FW0|$FW1|$BL_VER" \
    engine "$SRC_DIR" assets fonts "$REQ" "$PLAN" "$FEAT_SRC" "$KIT_DIR/songs.json" ${AUDIO_SRC:+--content "$AUDIO_SRC"}
}
FP=$(inputs_fp) || { log "the film's inputs could not be read: nothing is rendered"; exit 1; }
made=$(find "$W/frames" "$W/exr" "$W/chunks" -type f 2>/dev/null | head -1 || true)
if { [ -f "$W/inputs.sha256" ] && [ "$(cat "$W/inputs.sha256")" != "$FP" ]; } \
    || { [ ! -f "$W/inputs.sha256" ] && [ -n "$made" ]; }; then
  log "the film, its data, the recording or its settings changed since this part was last rendered (or the frames"
  log "were made before the kit recorded every input): starting the part again"
  rm -rf "$W/frames" "$W/exr" "$W/chunks" "$W/part.mp4" "$W/chunks.txt" "$W/s$KEY-part-$NN.mp4" "$W/s$KEY-part-$NN.sha256"
fi
echo "$FP" > "$W/inputs.sha256"
TAG="concert-kit-inputs=$FP"     # written into part.mp4 (its comment), for finish.sh

T0=$(date +%s)
spf() { local n=$1 t=$(( $(date +%s) - $2 )); [ "$n" -gt 0 ] && python3 -c "print(f'{$t / $n:.1f}')" || echo "-"; }

# ------------------------------------------------------------------ Blender Cycles films (frames, then compositor)
blender_part() {
  local CHUNK=${KIT_CHUNK:-40} WORKERS=${KIT_WORKERS:-2}
  mkdir -p "$W/exr" "$W/frames"
  if [ "$COMPOSITE" = 1 ]; then
    OCIO=$(kit_ocio); [ -f "$OCIO" ] || { log "no Blender colour config"; exit 1; }
    # the music's features for the titles and ending: made from the recording, per recording and settings
    [ -n "$FEATURES" ] || FEATURES=$(song_features) || { log "the music features could not be made"; exit 1; }
    export SONG=$BK OUT_FPS=$FPS FEATURES
  fi
  done_in() { find "$W/frames" -name '*.png' | awk -F/ -v s="$1" -v e="$2" '{f=$NF+0; if (f>=s && f<e) c++} END {print c+0}'; }
  chunk() {
    local s=$1 e=$2 t; t=$(date +%s)
    [ "$(done_in "$s" "$e")" = $((e - s)) ] && return 0
    # the 3D picture is rendered only inside the film window; outside it the compositor draws the bookends alone
    local fa=$(( s > FW0 ? s : FW0 )) fb=$(( e < FW1 ? e : FW1 )) out=$W/exr/$s
    [ "$COMPOSITE" = 1 ] || out=$W/frames
    if (( fb > fa )); then
      local have; have=$(ls "$out"/*.exr 2>/dev/null | wc -l)
      if [ "$COMPOSITE" = 0 ] || [ "$have" != $((fb - fa)) ]; then
        [ "$COMPOSITE" = 1 ] && rm -rf "$out"; mkdir -p "$out"
        # shellcheck disable=SC2086
        "$BLENDER" -b --python-exit-code 1 -P "$FILM" -- --start "$fa" --end "$fb" --outdir "$out" $FLAGS \
          ${KIT_BLENDER_EXTRA:-} > "$W/exr/$s.log" 2>&1 || { tail -20 "$W/exr/$s.log"; return 1; }
      fi
    fi
    if [ "$COMPOSITE" = 1 ]; then
      mkdir -p "$out"
      "$KIT_PY" engine/blender/composite_film.py --exr "$out" --ocio "$OCIO" --out "$W/frames" --range "$s" "$e" \
        --size "$W_OUT" "$H_OUT" > "$W/exr/$s.finish.log" 2>&1 || { tail -20 "$W/exr/$s.finish.log"; return 1; }
    fi
    [ "$(done_in "$s" "$e")" = $((e - s)) ] || { log "chunk $s: missing finished frames"; return 1; }
    rm -rf "$W/exr/$s" "$W/exr/$s.log" "$W/exr/$s.finish.log"
    log "frames $s to $e done in $(( $(date +%s) - t )) s, $(spf $((e - s)) "$t") s a frame ($(done_in "$A" "$B") of $((B - A)))"
  }
  worker() {
    local j=$1 i=0 s e
    for ((s = A; s < B; s += CHUNK)); do
      if (( i % WORKERS == j )); then
        e=$(( s + CHUNK < B ? s + CHUNK : B ))
        chunk "$s" "$e" || chunk "$s" "$e" || { log "chunk $s failed twice"; return 1; }
      fi
      i=$((i + 1))
    done
  }
  local pids=() j
  for ((j = 0; j < WORKERS; j++)); do worker "$j" & pids+=($!); done
  kit_wait_all "${pids[@]}" || { log "a worker failed: the other workers were stopped"; exit 1; }
  [ "$(done_in "$A" "$B")" = $((B - A)) ] || { log "missing frames"; exit 1; }
  ffmpeg -v error -y -framerate "$FPS" -start_number "$A" -i "$W/frames/%06d.png" -frames:v $((B - A)) \
    -vf "scale=$W_OUT:$H_OUT:flags=lanczos" -c:v libx264 -preset medium -crf 14 -pix_fmt yuv420p \
    -metadata "comment=$TAG" "$W/part.mp4"
}

# ------------------------------------------------------------------ ModernGL (p3d) films (each chunk is a video)
p3d_part() {
  local cpus; cpus=$(kit_cpus)
  local CHUNK=${KIT_CHUNK:-300} WORKERS=${KIT_WORKERS:-$(( cpus < 8 ? cpus : 8 ))}
  export LP_NUM_THREADS=${LP_NUM_THREADS:-1} OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
  mkdir -p "$W/chunks"
  local audio=$AUDIO_SRC     # fetched and fingerprinted above when the renderer takes {audio}
  chunk() {
    local s=$1 e=$2 t out cmd; t=$(date +%s); out=$W/chunks/$(printf %06d "$s").mp4
    [ -s "$out" ] && [ "$(frames_in "$out")" = $((e - s)) ] && return 0
    cmd=${RENDER//\{py\}/$(printf %q "$KIT_PY")}
    cmd=${cmd//\{audio\}/$(printf %q "$audio")}
    cmd=${cmd//\{start\}/$s}; cmd=${cmd//\{end\}/$e}
    cmd=${cmd//\{out\}/$(printf %q "$out.tmp.mp4")}
    eval "$cmd" > "$out.log" 2>&1 || { tail -20 "$out.log"; return 1; }
    [ "$(frames_in "$out.tmp.mp4")" = $((e - s)) ] || { log "chunk $s: wrong frame count"; return 1; }
    mv "$out.tmp.mp4" "$out"; rm -f "$out.log"
    log "frames $s to $e done in $(( $(date +%s) - t )) s, $(spf $((e - s)) "$t") s a frame per worker"
  }
  worker() {
    local j=$1 i=0 s e
    for ((s = A; s < B; s += CHUNK)); do
      if (( i % WORKERS == j )); then
        e=$(( s + CHUNK < B ? s + CHUNK : B ))
        chunk "$s" "$e" || chunk "$s" "$e" || { log "chunk $s failed twice"; return 1; }
      fi
      i=$((i + 1))
    done
  }
  local pids=() j s
  for ((j = 0; j < WORKERS; j++)); do worker "$j" & pids+=($!); done
  kit_wait_all "${pids[@]}" || { log "a worker failed: the other workers were stopped"; exit 1; }
  # join only this run's chunks (a chunk left from an earlier run with another KIT_CHUNK is not part of this one)
  : > "$W/chunks.txt"
  for ((s = A; s < B; s += CHUNK)); do echo "file '$W/chunks/$(printf %06d "$s").mp4'" >> "$W/chunks.txt"; done
  ffmpeg -v error -y -f concat -safe 0 -i "$W/chunks.txt" -c copy -metadata "comment=$TAG" "$W/part.mp4"
}

if [ "$ENGINE" = blender ]; then blender_part; else p3d_part; fi

n=$(frames_in "$W/part.mp4")
[ "$n" = $((B - A)) ] || { log "the part has $n frames, expected $((B - A))"; exit 1; }
# the inputs must still be the ones the frames were made from (a checkout or a download that changed during the run
# would leave a part made from two versions): such a part is not delivered, and the next run starts it again
if [ "$(inputs_fp 2>/dev/null || echo unreadable)" != "$FP" ]; then
  echo "changed during the render" > "$W/inputs.sha256"
  log "the film's inputs changed while this part rendered: it is not delivered. Run it again to render it afresh."
  exit 1
fi
[ "$(part_inputs "$W/part.mp4")" = "$FP" ] || { log "the part does not carry its inputs fingerprint"; exit 1; }
log "PART CHECK PASS: $n frames, $(du -h "$W/part.mp4" | cut -f1), $(spf "$n" "$T0") s a finished frame overall"

# ------------------------------------------------------------------ delivery
[ -n "${KIT_NOPUSH:-}" ] || [ -n "${KIT_RANGE:-}" ] && { log "kept here (test): $W/part.mp4"; exit 0; }
NAME_PART=s$KEY-part-$NN.mp4
cp "$W/part.mp4" "$W/$NAME_PART"
echo "$(kit_sha256 "$W/$NAME_PART")  $NAME_PART" > "$W/s$KEY-part-$NN.sha256"
if has_drive; then
  drive put "$W/$NAME_PART" --path "$PARTS_FOLDER" >/dev/null
  drive put "$W/s$KEY-part-$NN.sha256" --path "$PARTS_FOLDER" >/dev/null
  log "PART $NN DONE: saved to Drive $PARTS_FOLDER"
  exit 0
fi
if [ "${KIT_PARTS_TO_GIT:-0}" != 1 ]; then
  log "PART $NN NOT SAVED: rendered and checked, kept at $W/$NAME_PART (with its .sha256). No Drive sign-in on this"
  log "machine (GOOGLE_DRIVE_UPLOAD_OAUTH), and video does not go into Git. Set the sign-in and run this command again: it"
  log "renders nothing again and only saves the part."
  exit 3
fi
# KIT_PARTS_TO_GIT=1, chosen on purpose: the part goes, in pieces under GitHub's file limit, to its own temporary
# branch. The repository is public, so these pictures are published until the branch is deleted.
BR=$BRANCH_PREFIX$NN
rm -rf "$W/push" && mkdir -p "$W/push"
split -b 45m -d -a 3 "$W/part.mp4" "$W/push/part.mp4."
echo "$(kit_sha256 "$W/part.mp4")  part.mp4" > "$W/push/sha256.txt"
echo "$A $B" > "$W/push/frames.txt"
export GIT_INDEX_FILE=$W/index
rm -f "$GIT_INDEX_FILE"
for f in "$W/push"/*; do
  git update-index --add --cacheinfo "100644,$(git hash-object -w "$f"),$(basename "$f")"
done
TREE=$(git write-tree)
unset GIT_INDEX_FILE
COMMIT=$(git -c user.name=lovelaceaml-hub -c user.email=281993171+lovelaceaml-hub@users.noreply.github.com \
  commit-tree "$TREE" -m "Song $KEY film, part $NN (frames $A to $B): working file for the finish job")
retry 4 600 git push -f origin "$COMMIT:refs/heads/$BR" || { log "push failed"; exit 1; }
log "PART $NN DONE: pushed to $BR"
