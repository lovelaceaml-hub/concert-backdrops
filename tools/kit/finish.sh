#!/bin/bash
# Join a song's rendered parts into the finished film, add the concert recording, check it and save it.
#
#   bash tools/kit/finish.sh SONG          for example: bash tools/kit/finish.sh 7
#
# Parts come from KIT_PARTS_DIR, else Drive "Status/Render/SNN parts" (when GOOGLE_DRIVE_OAUTH is set), else, only
# for parts saved with KIT_PARTS_TO_GIT=1, from their temporary branches. Each part's checksum (required) and frame
# count are checked, and every part must carry the same inputs fingerprint (render_part.sh writes it into the part:
# the film, its data, fonts, recording, Blender release and settings it was made from), so a film is never joined
# from parts of two versions. Parts made before the kit recorded it (2026-12-09) carry none: a set of only such parts
# is joined with a note in the report, a set that mixes them with recorded parts is refused. Then: join in frame order
# without re-encoding, the seam, frozen-frame and flash checks at every join, the recording (padded to the film's
# length), the length check (size, 60 fps, frame count, one audio stream, duration) and the audio check (not silent,
# not clipped, as long as the film), and a 6 x 8 contact sheet.
#
# Saves the film to the top of the Drive folder "Concert Backdrops - Songs" and its check report and contact sheet
# to the song's folder. A film that fails a check is not saved (its report and sheet are). Without a Drive sign-in
# everything stays in work/kit/sNN/final. What a film should be: project-docs/concert-bible/CONCERT-BIBLE.md; its
# parts have already passed the film check in render_part.sh (bible section 9).
set -euo pipefail
source "$(dirname "$0")/lib.sh"
eval "$(python3 "$KIT_DIR/kit.py" vars "${1:?usage: finish.sh SONG}")"
W_OUT=$W H_OUT=$H
W=$ROOT/work/kit/s$KEY/finish
rm -rf "$W/parts" && mkdir -p "$W/parts" "$W/final"
REPORT=$W/report.txt
: > "$REPORT"
log() { kit_log "$W/progress.txt" "$@"; }
kit_ready finish || bash "$KIT_DIR/setup.sh" --no-blender >&2
log "Song $KEY: finishing $PARTS parts into \"$NAME\""

# ---- 1. fetch and check every part -------------------------------------------------------------------------------
DIGITS=$([ "$PARTS" -gt 100 ] && echo 3 || echo 2)
DRIVE_NAMES=""
has_drive && DRIVE_NAMES=$("$KIT_PY" "$ROOT/tools/drive_sync.py" list --path "$PARTS_FOLDER" 2>/dev/null || true)
: > "$W/order.txt"
: > "$W/inputs.txt"
while read -r K A B; do
  NN=$(printf "%0${DIGITS}d" "$K") f=$W/parts/$(printf %06d "$A")-part-$NN.mp4 want=""
  if [ -n "${KIT_PARTS_DIR:-}" ] && [ -f "$KIT_PARTS_DIR/s$KEY-part-$NN.mp4" ]; then
    cp "$KIT_PARTS_DIR/s$KEY-part-$NN.mp4" "$f"
    [ -f "$KIT_PARTS_DIR/s$KEY-part-$NN.sha256" ] && want=$(cut -d' ' -f1 "$KIT_PARTS_DIR/s$KEY-part-$NN.sha256")
  elif [[ "$DRIVE_NAMES" == *"s$KEY-part-$NN.mp4"* ]]; then
    rm -f "$W/dl/s$KEY-part-$NN.sha256"
    drive get "s$KEY-part-$NN.mp4" --path "$PARTS_FOLDER" --to "$W/dl" >/dev/null
    [[ "$DRIVE_NAMES" == *"s$KEY-part-$NN.sha256"* ]] \
      && drive get "s$KEY-part-$NN.sha256" --path "$PARTS_FOLDER" --to "$W/dl" >/dev/null
    mv "$W/dl/s$KEY-part-$NN.mp4" "$f"
    [ -f "$W/dl/s$KEY-part-$NN.sha256" ] && want=$(cut -d' ' -f1 "$W/dl/s$KEY-part-$NN.sha256")
  else
    retry 3 600 git fetch -q --depth 1 origin "$BRANCH_PREFIX$NN" \
      || { log "part $NN is missing: not in Drive $PARTS_FOLDER (and no branch $BRANCH_PREFIX$NN)"; exit 1; }
    rm -rf "$W/b" && mkdir -p "$W/b" && git archive FETCH_HEAD | tar -x -C "$W/b"
    cat "$W"/b/part.mp4.* > "$f"
    want=$(cut -d' ' -f1 "$W/b/sha256.txt")
  fi
  [ -n "$want" ] || { log "part $NN has no checksum (s$KEY-part-$NN.sha256): it may not have been saved whole."
                      log "Run render_part.sh $KEY $K again on the machine that rendered it: it saves the part again."; exit 1; }
  got=$(kit_sha256 "$f")
  [ "$got" = "$want" ] || { log "part $NN: checksum does not match"; exit 1; }
  inputs=$(part_inputs "$f")
  echo "$NN ${inputs:--}" >> "$W/inputs.txt"
  n=$(frames_in "$f")
  if [ "$n" -gt $((B - A)) ]; then      # a machine that rendered past a part later shortened: keep its first frames
    ffmpeg -v error -y -i "$f" -frames:v $((B - A)) -c copy "$f.cut.mp4" && mv "$f.cut.mp4" "$f"; n=$(frames_in "$f")
  fi
  [ "$n" = $((B - A)) ] || { log "part $NN has $n frames, expected $((B - A))"; exit 1; }
  shown=${inputs:0:12}; shown=${shown:-not recorded}
  echo "part $NN frames $A to $B: $n frames, checksum ok, inputs $shown" | tee -a "$REPORT"
  echo "$A parts/${f##*/}" >> "$W/order.txt"
done < <(python3 "$KIT_DIR/kit.py" parts "$KEY")
# every part from the same inputs (the same version of the film), or none recorded at all
untagged=$(awk '$2 == "-" {print $1}' "$W/inputs.txt" | paste -sd, - || true)
versions=$(awk '$2 != "-" {print $2}' "$W/inputs.txt" | sort -u | wc -l | tr -d ' ')
if [ -n "$untagged" ] && [ "$versions" != 0 ]; then
  log "parts $untagged carry no inputs fingerprint while the others do: they were made by an older kit, possibly from"
  log "another version of the film. Render those parts again (render_part.sh $KEY PART), then finish."
  exit 1
elif [ "$versions" -gt 1 ]; then
  log "the parts were made from $versions different versions of the film (inputs fingerprint per part:"
  awk '{print "  part " $1 ": " substr($2, 1, 12)}' "$W/inputs.txt" | tee -a "$W/progress.txt" >&2
  log "Render again the parts that differ from the current film (render_part.sh $KEY PART), then finish."
  exit 1
elif [ "$versions" = 0 ]; then
  echo "inputs: no part records the inputs it was made from (rendered before 2026-12-09), so that every part comes" \
    "from the same version of the film is not proven" | tee -a "$REPORT"
else
  echo "inputs: every part made from the same inputs ($(awk 'NR == 1 {print substr($2, 1, 12)}' "$W/inputs.txt"))" \
    | tee -a "$REPORT"
fi
sort -n "$W/order.txt" | awk '{print "file '\''" $2 "'\''"}' > "$W/film.txt"
ffmpeg -v error -y -f concat -safe 0 -i "$W/film.txt" -c copy "$W/film.mp4"
JOINS=$(python3 "$KIT_DIR/kit.py" joins "$KEY")
log "joined $PARTS parts"

# ---- 2. checks, music, final file --------------------------------------------------------------------------------
fail=0
echo "--- the joined picture (joins at $JOINS)" | tee -a "$REPORT"
"$KIT_PY" "$KIT_DIR/kit.py" frames "$W/film.mp4" "$FPS" "$JOINS" "$HOLD" | tail -6 | tee -a "$REPORT" || true
grep -q "SEAMS PASS FROZEN PASS FLASH PASS" "$REPORT" || fail=1
AUDIO=$(song_audio "$ID" "s$KEY") || { log "the recording is not here: the film was not finished"; exit 1; }
ffmpeg -v error -y -ss "$S" -i "$AUDIO" -af "$AF" -t "$D" -ac 2 -ar 48000 "$W/clip.wav"
FINAL=$W/final/$NAME.mp4
ffmpeg -v error -y -i "$W/film.mp4" -i "$W/clip.wav" -map 0:v -map 1:a -t "$D" -c:v copy -c:a aac -b:a 256k \
  -movflags +faststart "$FINAL"
echo "--- the finished film" | tee -a "$REPORT"
"$KIT_PY" "$KIT_DIR/kit.py" final "$FINAL" "$D" "$FPS" "$W_OUT" "$H_OUT" | tee -a "$REPORT" || fail=1
"$KIT_PY" "$KIT_DIR/kit.py" audio "$FINAL" "$D" "$W/clip.wav" | tee -a "$REPORT" || fail=1
echo "$(kit_sha256 "$FINAL")  $NAME.mp4" | tee -a "$REPORT"
ffmpeg -v error -y -i "$FINAL" -vf "fps=$(python3 -c "print(48/$D)"),scale=480:-2,tile=6x8" -frames:v 1 -q:v 4 \
  "$W/final/$NAME contact sheet.jpg"
cp "$REPORT" "$W/final/$NAME check.txt"

# ---- 3. save ------------------------------------------------------------------------------------------------------
if ! has_drive; then
  log "NOT SAVED (no Drive sign-in on this machine). Film, check and contact sheet: $W/final"
  exit $fail
fi
drive put "$W/final/$NAME check.txt" --path "$FOLDER" >/dev/null
drive put "$W/final/$NAME contact sheet.jpg" --path "$FOLDER" >/dev/null
if [ "$fail" = 1 ]; then
  log "A CHECK FAILED: the film was not saved. Report and contact sheet saved to $FOLDER"
  exit 1
fi
drive put "$FINAL" >/dev/null          # the top of "Concert Backdrops - Songs" (Anthony, 2026-12-03)
log "FILM SAVED: \"$NAME.mp4\" in the top Drive folder; check and contact sheet in $FOLDER"
