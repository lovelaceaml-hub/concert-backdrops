#!/bin/bash
# Join a song's rendered parts into the finished film, add the concert recording, check it and save it.
#
#   bash tools/kit/finish.sh SONG          for example: bash tools/kit/finish.sh 7
#
# Parts come from KIT_PARTS_DIR, else Drive "Status/Render/SNN parts" (when GOOGLE_DRIVE_OAUTH is set), else, only
# for parts saved with KIT_PARTS_TO_GIT=1, from their temporary branches. Each part's checksum and frame count are checked. Then: join in frame order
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
kit_ready || bash "$KIT_DIR/setup.sh" --no-blender >&2
log "Song $KEY: finishing $PARTS parts into \"$NAME\""

# ---- 1. fetch and check every part -------------------------------------------------------------------------------
DIGITS=$([ "$PARTS" -gt 100 ] && echo 3 || echo 2)
DRIVE_NAMES=""
has_drive && DRIVE_NAMES=$("$KIT_PY" "$ROOT/tools/drive_sync.py" list --path "$PARTS_FOLDER" 2>/dev/null || true)
: > "$W/order.txt"
while read -r K A B; do
  NN=$(printf "%0${DIGITS}d" "$K") f=$W/parts/$(printf %06d "$A")-part-$NN.mp4 want=""
  if [ -n "${KIT_PARTS_DIR:-}" ] && [ -f "$KIT_PARTS_DIR/s$KEY-part-$NN.mp4" ]; then
    cp "$KIT_PARTS_DIR/s$KEY-part-$NN.mp4" "$f"
    [ -f "$KIT_PARTS_DIR/s$KEY-part-$NN.sha256" ] && want=$(cut -d' ' -f1 "$KIT_PARTS_DIR/s$KEY-part-$NN.sha256")
  elif [[ "$DRIVE_NAMES" == *"s$KEY-part-$NN.mp4"* ]]; then
    drive get "s$KEY-part-$NN.mp4" --path "$PARTS_FOLDER" --to "$W/dl" >/dev/null
    [[ "$DRIVE_NAMES" == *"s$KEY-part-$NN.sha256"* ]] \
      && drive get "s$KEY-part-$NN.sha256" --path "$PARTS_FOLDER" --to "$W/dl" >/dev/null
    mv "$W/dl/s$KEY-part-$NN.mp4" "$f"
    [ -f "$W/dl/s$KEY-part-$NN.sha256" ] && want=$(cut -d' ' -f1 "$W/dl/s$KEY-part-$NN.sha256")
  else
    retry 3 600 git fetch -q --depth 1 origin "$BRANCH_PREFIX$NN" \
      || { log "part $NN is missing: not in Drive $PARTS_FOLDER (and no branch $BRANCH_PREFIX$NN)"; exit 1; }
    rm -rf "$W/b" && mkdir -p "$W/b" && git archive FETCH_HEAD | tar -x -C "$W/b"
    cat $(ls "$W"/b/part.mp4.* | sort) > "$f"
    want=$(cut -d' ' -f1 "$W/b/sha256.txt")
  fi
  got=$(sha256sum "$f" | cut -d' ' -f1)
  [ -z "$want" ] || [ "$got" = "$want" ] || { log "part $NN: checksum does not match"; exit 1; }
  n=$(frames_in "$f")
  if [ "$n" -gt $((B - A)) ]; then      # a machine that rendered past a part later shortened: keep its first frames
    ffmpeg -v error -y -i "$f" -frames:v $((B - A)) -c copy "$f.cut.mp4" && mv "$f.cut.mp4" "$f"; n=$(frames_in "$f")
  fi
  [ "$n" = $((B - A)) ] || { log "part $NN has $n frames, expected $((B - A))"; exit 1; }
  echo "part $NN frames $A to $B: $n frames, checksum ${want:+ok}${want:-not given}" | tee -a "$REPORT"
  echo "$A $f" >> "$W/order.txt"
done < <(python3 "$KIT_DIR/kit.py" parts "$KEY")
sort -n "$W/order.txt" | awk '{print "file '\''" $2 "'\''"}' > "$W/film.txt"
ffmpeg -v error -y -f concat -safe 0 -i "$W/film.txt" -c copy "$W/film.mp4"
JOINS=$(python3 "$KIT_DIR/kit.py" joins "$KEY")
log "joined $PARTS parts"

# ---- 2. checks, music, final file --------------------------------------------------------------------------------
fail=0
echo "--- the joined picture (joins at $JOINS)" | tee -a "$REPORT"
"$KIT_PY" "$KIT_DIR/kit.py" frames "$W/film.mp4" "$FPS" "$JOINS" "$HOLD" | tail -6 | tee -a "$REPORT" || true
grep -q "SEAMS PASS FROZEN PASS FLASH PASS" "$REPORT" || fail=1
AUDIO=$(song_audio "$ID" "s$KEY")
ffmpeg -v error -y -ss "$S" -i "$AUDIO" -af "$AF" -t "$D" -ac 2 -ar 48000 "$W/clip.wav"
FINAL=$W/final/$NAME.mp4
ffmpeg -v error -y -i "$W/film.mp4" -i "$W/clip.wav" -map 0:v -map 1:a -t "$D" -c:v copy -c:a aac -b:a 256k \
  -movflags +faststart "$FINAL"
echo "--- the finished film" | tee -a "$REPORT"
"$KIT_PY" "$KIT_DIR/kit.py" final "$FINAL" "$D" "$FPS" "$W_OUT" "$H_OUT" | tee -a "$REPORT" || fail=1
"$KIT_PY" "$KIT_DIR/kit.py" audio "$FINAL" "$D" "$W/clip.wav" | tee -a "$REPORT" || fail=1
sha256sum "$FINAL" | sed "s|$W/final/||" | tee -a "$REPORT"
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
