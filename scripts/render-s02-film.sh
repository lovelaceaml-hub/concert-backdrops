#!/usr/bin/env bash
# Native 1080p60 on the selected Codex Cloud machine.
set -euo pipefail
[[ $# == 2 ]] || { printf 'Usage: %s work_directory original_song_2_recording.m4a\n' "$0" >&2; exit 2; }
work=$(realpath -m "$1")
audio=$(realpath "$2")
blender=$(python3 scripts/install-blender.py --check)
cd "$(git rev-parse --show-toplevel)"
mkdir -p "$work"/{parts,frames,logs,review,cache,config}
exec 9>"$work/.render.lock"
flock -n 9
export XDG_CACHE_HOME="$work/cache"
export BLENDER_USER_CONFIG="$work/config"
native_frames=13638
chunk=120
samples=${S02_CYCLES_SAMPLES:-2}
threads=${S02_RENDER_THREADS:-4}
if ! [[ $(sha256sum "$audio" | cut -d' ' -f1) == 45ba01babded6297abef3ea531154c7e3c6a75a690af370461457a5e82cb19f9 ]]; then
  printf 'The audio differs from the catalogued concert recording.\n' >&2
  exit 1
fi
python3 scripts/prepare-s02-mark.py "$work/mark.npy"
export LC_ALL=C
video_frames() {
  ffprobe -v error -select_streams v:0 -show_entries stream=nb_frames -of csv=p=0 "$1"
}
for (( start=0; start<native_frames; start+=chunk )); do
  end=$((start+chunk))
  (( end <= native_frames )) || end=$native_frames
  serial=$(printf '%05d' "$start")
  video="$work/parts/$serial"
  if [[ -s "$video.mp4" ]] && [[ $(video_frames "$video.mp4") == "$((end-start))" ]]; then
    continue
  fi
  for attempt in 1 2 3; do
    first=$start
    while (( first < end )) && [[ -s "$work/frames/$(printf '%05d' "$first").jpg" ]]; do
      first=$((first+1))
    done
    if (( first == end )); then break; fi
    printf 'Frame range [%s, %s), attempt %s\n' "$first" "$end" "$attempt"
    if "$blender" -b -t "$threads" --python-exit-code 1 -P engine/blender/s02_film.py -- \
        --start "$first" --end "$end" --out "$work/frames" --mark "$work/mark.npy" \
        --samples "$samples" >> "$work/logs/$serial.log" 2>&1; then
      break
    fi
    if (( attempt == 3 )); then
      printf 'The native render for %s exhausted three automatic attempts.\n' "$serial" >&2
      exit 1
    fi
  done
  ffmpeg -v error -y -framerate 60 -start_number "$start" -i "$work/frames/%05d.jpg" \
    -frames:v "$((end-start))" -an -c:v libx264 -threads 3 -preset fast -crf 17 \
    -vf 'scale=in_range=jpeg:out_range=tv,format=yuv420p' -color_range tv -colorspace bt709 \
    -color_primaries bt709 -color_trc bt709 -g 120 "$video.tmp.mp4"
  test "$(video_frames "$video.tmp.mp4")" -eq "$((end-start))"
  mv "$video.tmp.mp4" "$video.mp4"
  for (( i=start; i<end; i++ )); do rm "$work/frames/$(printf '%05d' "$i").jpg"; done
done
python3 scripts/assemble-s02-film.py "$work" "$audio"
