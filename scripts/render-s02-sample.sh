#!/usr/bin/env bash
# Run from the repository root on the selected Codex cloud machine.
set -euo pipefail
if [[ $# -ne 2 ]]; then
  printf 'Usage: %s work_directory original_song_2_recording.m4a\n' "$0" >&2
  exit 2
fi
work=$(realpath -m "$1")
audio=$(realpath "$2")
blender=$(python3 scripts/install-blender.py --check)
mkdir -p "$work"
exec 9>"$work/.render.lock"
flock -n 9
export BLENDER_USER_CONFIG="$work/blender-config"
export XDG_CACHE_HOME="$work/cache"
mkdir -p "$BLENDER_USER_CONFIG" "$XDG_CACHE_HOME"
for i in $(seq 0 59); do
  prefix=$(printf '%02d' "$i")
  part="$work/$prefix"
  frames="$work/frames-$prefix"
  video="$part/$prefix.mp4"
  if [[ -s "$video" ]] && [[ $(ffprobe -v error -select_streams v:0 -show_entries stream=nb_frames -of csv=p=0 "$video") == 30 ]]; then
    continue
  fi
  mkdir -p "$part" "$frames"
  start=$((i*30))
  end=$((start+30))
  first_missing=$start
  while (( first_missing < end )) && [[ -s "$frames/$(printf '%04d' "$first_missing").png" ]]; do
    first_missing=$((first_missing+1))
  done
  if (( first_missing < end )); then
    "$blender" -b --python-exit-code 1 -P engine/blender/s02_sample.py \
      -- --start "$first_missing" --end "$end" --out "$frames" 2>&1 | tee -a "$part/$prefix.log"
  fi
  ffmpeg -v error -y -framerate 60 -start_number "$start" -i "$frames/%04d.png" -frames:v 30 \
    -an -c:v libx264 -threads 2 -preset fast -crf 17 -pix_fmt yuv420p -g 30 "$part/$prefix.tmp.mp4"
  test "$(ffprobe -v error -select_streams v:0 -show_entries stream=nb_frames -of csv=p=0 "$part/$prefix.tmp.mp4")" -eq 30
  mv "$part/$prefix.tmp.mp4" "$video"
  find "$frames" -maxdepth 1 -name '*.png' -delete
done
python3 scripts/assemble-s02-sample.py "$work" "$audio" \
  "$work/Song 02 - The Rose - 30-second sample v2.mp4" --frames "$work/review"
