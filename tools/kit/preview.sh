#!/bin/bash
# The fast look-and-check loop before any full render. Run from the song's branch.
#
#   bash tools/kit/preview.sh SONG          for example: bash tools/kit/preview.sh 6
#
# Makes, at low samples and half size:
#   - nine stills at the plan's key moments (its "big_moments" and the film check cue file; evenly spaced if fewer)
#   - a 10-second clip around each climax (the loudest stretches of the plan's loudness curve), 15 pictures a second
#     for Blender films, every frame for ModernGL films
#   - a labelled contact sheet of the stills
# and runs the automatic checks:
#   - no people or hands in Songs 1 to 9 (the film's source; a person detector on the stills asks for a look)
#   - no long dashes in on-screen text (the film's source, its titles, words and cards)
#   - the film check (concert bible, section 9; Blender films): drama (camera at least 3x and light at least 2x from
#     the quietest music to the loudest), all lettering fx.Line, reading time, cuts, stops, key moments and colours
#   - no frozen frames or single-frame flashes in the clips
# What a film should be: project-docs/concert-bible/CONCERT-BIBLE.md. Everything goes to work/kit/sNN/preview, with PREVIEW.md. With a Drive sign-in the sheet, clips and report are also
# saved to Drive "Status/Preview/SNN". It never renders a full song.
#
# Settings: KIT_SAMPLES (2), KIT_SCALE (0.5), KIT_CLIP_SECONDS (10), KIT_CLIP_STEP (4: every 4th frame, Blender),
# KIT_CLIMAXES (2), KIT_PREVIEW_RANGE="A B" (one test stretch at every frame instead of the climax clips),
# KIT_STILLS=0 (no stills), KIT_FILMCHECK=0 (skip the 5-minute film check here; render_part.sh still runs it), KIT_UPLOAD=0 (keep it here).
#
# Ends with PREVIEW DONE (exit 0), or PREVIEW FAIL (exit 2, after writing the sheet and report) when the source scan,
# a clip's frozen-frame or flash check, or the film check fails, or that check cannot finish: then no
# part of the film may be rendered.
set -euo pipefail
source "$(dirname "$0")/lib.sh"
eval "$(python3 "$KIT_DIR/kit.py" vars "${1:?usage: preview.sh SONG}")"
W_OUT=$W H_OUT=$H
P=$ROOT/work/kit/s$KEY/preview
# a fresh start every time: nothing from an earlier preview (other moments, another test stretch) is checked or saved
rm -rf "$P/stills" "$P/clips" "$P/tmp" "$P/film_check" "$P/film_check.log" "$P/sheet.jpg" "$P/PREVIEW.md"
mkdir -p "$P/stills" "$P/clips" "$P/tmp"
LOG=$P/progress.txt
: > "$LOG"
log() { kit_log "$LOG" "$@"; }
trap kit_stop_jobs EXIT      # however the preview ends, no Blender or renderer is left running behind it
CPUS=$(kit_cpus)
SAMPLES=${KIT_SAMPLES:-2} SCALE=${KIT_SCALE:-0.5} CLIP_S=${KIT_CLIP_SECONDS:-10} STEP=${KIT_CLIP_STEP:-4}
PW=$(python3 -c "print(int($W_OUT * $SCALE) // 2 * 2)") PH=$(python3 -c "print(int($H_OUT * $SCALE) // 2 * 2)")
T0=$(date +%s)
need_kit
eval "$(python3 "$KIT_DIR/kit.py" moments "$KEY")"
log "Song $KEY preview ($ENGINE): stills at $STILLS s; climaxes at $CLIMAX s$([ "$ENGINE" = blender ] && echo "; ${PW}x${PH}, $SAMPLES samples")"

STILL_FRAMES=$(python3 -c "print(' '.join(str(min(round(float(t) * $FPS), $TOTAL - 1)) for t in '$STILLS'.split(',')))")
[ "${KIT_STILLS:-1}" = 0 ] && STILL_FRAMES=""
CLIPS=()          # "name first end step"
if [ -n "${KIT_PREVIEW_RANGE:-}" ]; then
  read -r a b <<< "$KIT_PREVIEW_RANGE"; CLIPS+=("test-$a-$b $a $b 1")
else
  st=$STEP; [ "$ENGINE" = p3d ] && st=1
  for c in ${CLIMAX//,/ }; do
    a=$(python3 -c "print(max(0, round(($c - $CLIP_S / 2) * $FPS)))"); b=$(python3 -c "print(min($TOTAL, $a + round($CLIP_S * $FPS)))")
    CLIPS+=("climax-$(printf %06.1f "$c")s $a $b $st")
  done
fi
SECS_RENDER=0 FRAMES_RENDER=0 SECS_FINISH=0
GATE=()           # reasons the preview fails (it then exits 2, after writing its sheet and report)
timed() { local t; t=$(date +%s); "$@"; echo $(( $(date +%s) - t )); }

# ------------------------------------------------------------------ Blender: render a list of frames, then finish
if [ "$ENGINE" = blender ]; then
  [ -f "$FILM" ] || { log "$FILM is not in this checkout: check out the song's branch ($BRANCH)"; exit 1; }
  OCIO=$(kit_ocio)
  if [ "$COMPOSITE" = 1 ]; then
    # made from the recording, per recording and settings
    [ -n "$FEATURES" ] || FEATURES=$(song_features) || { log "the music features could not be made"; exit 1; }
    export SONG=$BK OUT_FPS=$FPS FEATURES
  fi
  # bl_frames DIR FRAME...: Blender pictures named by frame number. A run of frames renders as a range; scattered
  # frames go through --times and are renamed. Two Blender processes share the machine.
  bl_one() {
    local dir=$1; shift
    local first=$1 last=${!#} n=$#
    if [ $((last - first + 1)) = "$n" ]; then
      # shellcheck disable=SC2086
      "$BLENDER" -b --python-exit-code 1 -P "$FILM" -- --start "$first" --end $((last + 1)) --outdir "$dir" $FLAGS \
        --samples "$SAMPLES" --scale "$SCALE" > "$dir.$first.log" 2>&1 || { tail -15 "$dir.$first.log"; return 1; }
    else
      local times; times=$(python3 -c "import sys; print(','.join(repr(int(f) / $FPS) for f in sys.argv[1:]))" "$@")
      # shellcheck disable=SC2086
      "$BLENDER" -b --python-exit-code 1 -P "$FILM" -- --times "$times" --outdir "$dir" $FLAGS \
        --samples "$SAMPLES" --scale "$SCALE" > "$dir.$first.log" 2>&1 || { tail -15 "$dir.$first.log"; return 1; }
      python3 - "$dir" "$FPS" "$@" <<'PY'
import sys
from pathlib import Path
d, fps = Path(sys.argv[1]), int(sys.argv[2])
for f in map(int, sys.argv[3:]):
    for ext in ("exr", "png"):
        src = d / f"t{float(repr(f / fps)):07.2f}.{ext}"
        if src.exists():
            src.rename(d / f"{f:06d}.{ext}")
PY
    fi
  }
  bl_frames() {
    local dir=$1; shift
    mkdir -p "$dir"
    local all=("$@") half=$(( ($# + 1) / 2 ))
    if [ $# -ge 8 ] && [ "${KIT_WORKERS:-2}" -ge 2 ]; then
      bl_one "$dir" "${all[@]:0:$half}" & local p1=$!
      bl_one "$dir" "${all[@]:$half}" & local p2=$!
      kit_wait_all "$p1" "$p2"      # one that fails stops its partner
    else
      bl_one "$dir" "$@"
    fi
  }
  finish_frames() {    # DIR OUT FRAME...: titles and ending over the plates (or copy the plain pictures)
    local dir=$1 out=$2; shift 2
    mkdir -p "$out"
    if [ "$COMPOSITE" = 1 ]; then
      "$KIT_PY" engine/blender/composite_film.py --exr "$dir" --ocio "$OCIO" --out "$out" --frames "$@" \
        --size "$PW" "$PH" > "$dir.finish.log" 2>&1 || { tail -15 "$dir.finish.log"; return 1; }
    else
      local f; for f in "$@"; do cp "$dir/$(printf %06d "$f").png" "$out/"; done
    fi
  }
  render_set() {   # NAME FRAME...: render, finish, count the time
    local name=$1 t; shift
    t=$(date +%s); bl_frames "$P/tmp/$name" "$@"
    SECS_RENDER=$(( SECS_RENDER + $(date +%s) - t )); FRAMES_RENDER=$(( FRAMES_RENDER + $# ))
    t=$(date +%s); finish_frames "$P/tmp/$name" "$P/tmp/$name-done" "$@"
    SECS_FINISH=$(( SECS_FINISH + $(date +%s) - t ))
  }
  if [ -n "$STILL_FRAMES" ]; then
    # shellcheck disable=SC2086
    render_set stills $STILL_FRAMES
    for f in $STILL_FRAMES; do
      cp "$P/tmp/stills-done/$(printf %06d "$f").png" "$P/stills/$(python3 -c "print(f'{$f / $FPS:07.2f}s')").png"
    done
    log "stills done: $(( SECS_RENDER / (FRAMES_RENDER > 0 ? FRAMES_RENDER : 1) )) s a Blender frame so far"
  fi
  for c in "${CLIPS[@]}"; do
    read -r name a b st <<< "$c"
    # shellcheck disable=SC2046
    render_set "$name" $(seq "$a" "$st" $((b - 1)))
    ls "$P/tmp/$name-done/"*.png | sort | sed "s|^|file '|; s|$|'|" > "$P/tmp/$name.txt"
    ffmpeg -v error -y -r $((FPS / st)) -f concat -safe 0 -i "$P/tmp/$name.txt" -r $((FPS / st)) \
      -c:v libx264 -preset fast -crf 18 -pix_fmt yuv420p "$P/clips/$name.mp4"
    log "clip $name done ($(frames_in "$P/clips/$name.mp4") pictures)"
  done
else
# ------------------------------------------------------------------ ModernGL (p3d): ranges straight to video
  script=$(echo "$RENDER" | grep -oE '[^ ]+\.py' | head -1)
  [ -f "$script" ] || { log "$script is not in this checkout: check out the song's branch ($BRANCH)"; exit 1; }
  export LP_NUM_THREADS=${LP_NUM_THREADS:-1} OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
  audio=""
  if [[ "$RENDER" == *"{audio}"* ]]; then
    audio=$(song_audio "$ID" "s$KEY") || { log "the recording is not here: nothing is rendered"; exit 1; }
  fi
  p3d_range() {   # FIRST END OUT
    local cmd=${RENDER//\{py\}/$(printf %q "$KIT_PY")}
    cmd=${cmd//\{audio\}/$(printf %q "$audio")}; cmd=${cmd//\{start\}/$1}; cmd=${cmd//\{end\}/$2}
    cmd=${cmd//\{out\}/$(printf %q "$3")}
    eval "$cmd" > "$3.log" 2>&1 || { tail -15 "$3.log"; return 1; }
  }
  t=$(date +%s); pids=()
  for f in $STILL_FRAMES; do
    ( p3d_range "$f" $((f + 1)) "$P/tmp/still-$f.mp4" \
      && ffmpeg -v error -y -i "$P/tmp/still-$f.mp4" -frames:v 1 \
        "$P/stills/$(python3 -c "print(f'{$f / $FPS:07.2f}s')").png" ) & pids+=($!)
    if [ ${#pids[@]} -ge "$CPUS" ]; then
      kit_wait_all "${pids[0]}" || { kit_stop "${pids[@]}"; log "a still failed to render: the others were stopped"; exit 1; }
      pids=("${pids[@]:1}")
    fi
  done
  [ ${#pids[@]} = 0 ] || kit_wait_all "${pids[@]}" || { log "a still failed to render: the others were stopped"; exit 1; }
  for c in "${CLIPS[@]}"; do
    read -r name a b st <<< "$c"
    # split the clip across the processors, then join without re-encoding
    n=$(( CPUS < 8 ? CPUS : 8 )); pids=(); : > "$P/tmp/$name.txt"
    for ((k = 0; k < n; k++)); do
      s=$(( a + (b - a) * k / n )) e=$(( a + (b - a) * (k + 1) / n ))
      (( e > s )) || continue
      p3d_range "$s" "$e" "$P/tmp/$name-$k.mp4" & pids+=($!)
      echo "file '$P/tmp/$name-$k.mp4'" >> "$P/tmp/$name.txt"
    done
    kit_wait_all "${pids[@]}" || { log "clip $name failed to render: its other pieces were stopped"; exit 1; }
    ffmpeg -v error -y -f concat -safe 0 -i "$P/tmp/$name.txt" -c copy "$P/clips/$name.mp4"
    FRAMES_RENDER=$(( FRAMES_RENDER + b - a ))
    log "clip $name done ($(frames_in "$P/clips/$name.mp4") frames)"
  done
  SECS_RENDER=$(( $(date +%s) - t ))
  FRAMES_RENDER=$(( FRAMES_RENDER + $(echo $STILL_FRAMES | wc -w) ))
fi

# ------------------------------------------------------------------ the sheet and the checks
shopt -s nullglob
stills=("$P"/stills/*.png)
"$KIT_PY" "$KIT_DIR/kit.py" sheet "$P/sheet.jpg" "Song $KEY preview: nine key moments (seconds)$([ "$ENGINE" = blender ] && echo ", ${PW}x${PH}, $SAMPLES samples")" \
  "${stills[@]}" >/dev/null || true
R=$P/PREVIEW.md
{
  echo "# Song $KEY preview"
  echo
  echo "$(date -u +%F' '%H:%M) UTC, branch $(git rev-parse --abbrev-ref HEAD) at $(git rev-parse --short HEAD), engine $ENGINE, $CPUS processors."
  echo "Stills at $STILLS s. Clips: $(for c in "${CLIPS[@]}"; do read -r n a b st <<< "$c"; printf '%s (frames %s to %s, every %s) ' "$n" "$a" "$b" "$st"; done)"
  echo
  echo "## Speed"
  echo
  if [ "$FRAMES_RENDER" -gt 0 ]; then
    echo "- $FRAMES_RENDER pictures in $SECS_RENDER s of rendering: $(python3 -c "print(f'{$SECS_RENDER / $FRAMES_RENDER:.2f}')") s a picture (wall clock, $([ "$ENGINE" = blender ] && echo "${PW}x${PH}, $SAMPLES samples, two Blender processes" || echo "the film's own size, one process per processor"))"
    [ "$SECS_FINISH" -gt 0 ] && echo "- titles and ending (compositor): $(python3 -c "print(f'{$SECS_FINISH / $FRAMES_RENDER:.2f}')") s a picture"
  fi
  echo
  echo "## Checks"
  echo
  echo '```'
  "$KIT_PY" "$KIT_DIR/kit.py" scan "$KEY" || echo "$KEY" > "$P/tmp/scan-failed"
  "$KIT_PY" "$KIT_DIR/kit.py" people "$P/stills" || true
  for cl in "${CLIPS[@]}"; do
    read -r name a b st <<< "$cl"
    c=$P/clips/$name.mp4
    [ -f "$c" ] || continue
    echo "--- $(basename "$c")"
    r=$(ffprobe -v error -select_streams v:0 -show_entries stream=r_frame_rate -of csv=p=0 "$c" | cut -d/ -f1)
    # the still end hold, in this clip's own time (a clip shows film frames a, a+st, ... at FPS/st a second)
    hold=""; [ -n "$HOLD" ] && hold=$(python3 -c "print(f'{max(0.0, $HOLD - $a / $FPS):.3f}')")
    fr=0; "$KIT_PY" "$KIT_DIR/kit.py" frames "$c" "${r:-$FPS}" "" "$hold" > "$P/tmp/frames.txt" 2>&1 || fr=$?
    tail -2 "$P/tmp/frames.txt"
    [ "$fr" = 0 ] || basename "$c" >> "$P/tmp/clips-failed"
  done
  echo '```'
} > "$R" 2>&1
if [ "$ENGINE" = blender ] && [ "${KIT_FILMCHECK:-1}" != 0 ]; then
  log "film check (tools/film_check, concert bible section 9, about 5 minutes)"
  fc=0; film_check "$KEY" "$FILM" "$P/film_check" || fc=$?
  if [ "$fc" = 0 ] || [ "$fc" = 2 ]; then
    # exit 2 is a finished check that found faults: keep its report, and fail the preview below
    { echo; echo "## Film check (tools/film_check $([ "$fc" = 0 ] && echo PASS || echo FAIL), full report in film_check/CHECK.md)"; echo
      sed -n '1,40p' "$P/film_check/CHECK.md" 2>/dev/null; } >> "$R"
    [ "$fc" = 0 ] || GATE+=("the film check failed (film_check/CHECK.md): drama, lettering or words")
  else
    { echo; echo "## Film check"; echo; echo "tools/film_check did not finish:"; echo '```'
      tail -8 "$P/film_check.log" 2>/dev/null || echo "tools/film_check is not in this checkout"; echo '```'; } >> "$R"
    GATE+=("the film check did not finish (film_check.log)")
  fi
elif [ "$ENGINE" != blender ]; then
  { echo; echo "## Words"; echo; echo "The automatic word check reads Blender films only. Judge the lettering on the sheet: every word whole, in frame and still for 4 seconds."; } >> "$R"
fi
[ -f "$P/tmp/scan-failed" ] && GATE+=("the source scan failed (people modules or long dashes, see Checks)")
[ -f "$P/tmp/clips-failed" ] && GATE+=("frozen frames or a flash in $(paste -sd, "$P/tmp/clips-failed") (see Checks)")
if [ ${#GATE[@]} -gt 0 ]; then
  { echo; echo "## PREVIEW FAIL: do not start a render"; echo; printf -- '- %s\n' "${GATE[@]}"; } >> "$R"
fi
echo >> "$R"; echo "Total time $(( $(date +%s) - T0 )) s." >> "$R"
rm -rf "$P/tmp"

if has_drive && [ "${KIT_UPLOAD:-1}" != 0 ]; then
  for f in "$P/sheet.jpg" "$P/PREVIEW.md" "$P"/clips/*.mp4; do
    [ -f "$f" ] || continue   # no sheet when KIT_STILLS=0, no clips when none were made
    cp "$f" "$P/Song $KEY preview $(basename "$f")"
    drive put "$P/Song $KEY preview $(basename "$f")" --path "Status/Preview/S$KEY" >/dev/null && rm "$P/Song $KEY preview $(basename "$f")"
  done
  log "saved to Drive Status/Preview/S$KEY"
fi
grep -E "SCAN|PEOPLE|SEAMS|s a picture" "$R" | sed 's/^/  /'
if [ ${#GATE[@]} -gt 0 ]; then
  log "PREVIEW FAIL: $(IFS=';'; echo "${GATE[*]}"). Fix the film before any render. Sheet and report: $P"
  exit 2
fi
log "PREVIEW DONE: $P/sheet.jpg and $P/PREVIEW.md ($(( $(date +%s) - T0 )) s)"
