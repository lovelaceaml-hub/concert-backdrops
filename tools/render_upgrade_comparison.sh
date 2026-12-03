#!/usr/bin/env bash
# Render one fixed ten-second comparison on the current machine.
set -euo pipefail

if [[ $# != 5 ]]; then
    echo "Usage: $0 03|04 BLENDER BLENDER_OCIO RECORDING WORK_DIR" >&2
    exit 2
fi

case "$1" in
    03) song=s03_keep_bk; start=19740; samples=6 ;;
    04) song=s04_rain_bk; start=12180; samples=8 ;;
    *) echo "Choose song 03 or 04" >&2; exit 2 ;;
esac

blender=$(realpath "$(command -v "$2")")
ocio=$(realpath "$3")
recording=$(realpath "$4")
work=$5
mkdir -p "$work"/{before,exr,comparison}
work=$(realpath "$work")
root=$(cd "$(dirname "$0")/.." && pwd)
cd "$root"

end=$((start + 600))
threads=${RENDER_THREADS:-4}
script="engine/blender/s${1}_film.py"
python=${RENDER_PYTHON:-python3}
export SONG=$song OUT_FPS=60 OUT_RES=1080p FEATURES="$work/features.npz"

ffmpeg -v error -y -i "$recording" -ac 1 -ar 22050 "$work/features.wav"
"$python" engine/analyze.py "$work/features.wav" "$FEATURES"
common=(--start "$start" --end "$end" --scale 1 --samples "$samples")
"$blender" -b -t "$threads" --python-exit-code 1 -P "$script" -- "${common[@]}" --outdir "$work/before" > "$work/before.log"
"$blender" -b -t "$threads" --python-exit-code 1 -P "$script" -- "${common[@]}" --outdir "$work/exr" \
    --depth --glow --motion-blur --instances > "$work/after.log"
"$python" engine/blender/composite_film.py --exr "$work/exr" --before "$work/before" --out "$work/comparison" \
    --range "$start" "$end" --ocio "$ocio"

ffmpeg -v error -y -framerate 60 -start_number "$start" -i "$work/comparison/%06d.png" \
    -ss "$((start / 60))" -i "$recording" -map 0:v:0 -map 1:a:0 -frames:v 600 -t 10 \
    -c:v libx264 -preset medium -crf 15 -pix_fmt yuv420p -c:a aac -b:a 192k -movflags +faststart \
    "$work/Song $1 - render upgrades comparison.mp4"

ffprobe -v error -count_frames -select_streams v:0 \
    -show_entries stream=width,height,r_frame_rate,nb_read_frames -of default=nw=1 \
    "$work/Song $1 - render upgrades comparison.mp4"
