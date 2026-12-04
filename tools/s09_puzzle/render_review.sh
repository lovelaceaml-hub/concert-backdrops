#!/usr/bin/env bash
set -euo pipefail

mode=review
if [[ ${1:-} == --study || ${1:-} == --finale ]]; then
    mode="${1#--}"
    shift
fi

if [[ $# != 2 ]]; then
    echo "Usage: $0 [--study|--finale] PATH_TO_CONCERT_AUDIO OUTPUT_DIRECTORY" >&2
    exit 2
fi

audio=$(realpath "$1")
output=$(realpath -m "$2")
script=$(realpath "$(dirname "$0")/render.py")
mkdir -p "$output"

count=$(python -c '
import runpy, sys
print(runpy.run_path(sys.argv[1])["FRAME_COUNT"])
' "$script")

export LIBGL_ALWAYS_SOFTWARE=1
export OPENBLAS_NUM_THREADS=1
export LP_NUM_THREADS="${LP_NUM_THREADS:-1}"
ranges=(0 900 1800 2670 "$count")
name="09 Let's Save the World - Puzzle Earth - 1080p60 review"
duration=59.45
audio_start=231.26
audio_filter='atrim=duration=44.452,afade=t=in:d=0.20,apad'
if [[ "$mode" == study ]]; then
    script="$(dirname "$script")/study.py"
    read -r duration count < <(python -c '
import runpy, sys
from pathlib import Path
sys.path.insert(0, str(Path(sys.argv[1]).parent))
study = runpy.run_path(sys.argv[1])
print(study["DURATION"], study["DURATION"] * study["FPS"])
' "$script")
    ranges=(0 "$((count/4))" "$((count/2))" "$((count*3/4))" "$count")
    name="09 Let's Save the World - From Concession to Dawn - 1080p60"
    audio_filter="afade=t=in:d=0.20,afade=t=out:st=$((duration-1)).50:d=0.50"
elif [[ "$mode" == finale ]]; then
    script="$(dirname "$script")/finale.py"
    read -r duration count audio_start audio_length < <(python -c '
import runpy, sys
from pathlib import Path
sys.path.insert(0, str(Path(sys.argv[1]).parent))
finale = runpy.run_path(sys.argv[1])
print(finale["DURATION"], finale["FRAME_COUNT"], finale["SOURCE_START"], finale["AUDIO_LENGTH"])
' "$script")
    ranges=(0 360 720 1320 "$count")
    name="09 Let's Save the World - Grand Finale - 1080p60"
    audio_filter="atrim=duration=$audio_length,afade=t=in:d=0.18,apad"
fi
pids=()
for ((i=0; i<${#ranges[@]}-1; i++)); do
    python "$script" --audio "$audio" --range "${ranges[i]}" "${ranges[i+1]}" \
        --output "$output/part-$i.mp4" >"$output/part-$i.log" 2>&1 &
    pids+=("$!")
done

failed=0
for pid in "${pids[@]}"; do
    if ! wait "$pid"; then
        failed=1
    fi
done
if (( failed )); then
    echo "A render part failed. See the part logs in $output." >&2
    exit 1
fi

printf "file 'part-%s.mp4'\n" 0 1 2 3 >"$output/concat.txt"
ffmpeg -v error -y -f concat -safe 0 -i "$output/concat.txt" -ss "$audio_start" -i "$audio" \
    -map 0:v:0 -map 1:a:0 -af "$audio_filter" \
    -c:v copy -c:a aac -b:a 256k -t "$duration" -map_metadata -1 -movflags +faststart \
    "$output/$name.partial.mp4"
mv "$output/$name.partial.mp4" "$output/$name.mp4"
printf '%s\n' "$output/$name.mp4"
