#!/usr/bin/env bash
# Run the native Cycles sample on the current Codex cloud machine.
set -euo pipefail
if [ "$#" -lt 2 ] || [ "$#" -gt 3 ]; then
    echo "Usage: $0 CONCERT_RECORDING OUTPUT_DIRECTORY [CYCLES_SAMPLES]" >&2
    exit 2
fi
repo=$(cd "$(dirname "$0")/../.." && pwd)
recording=$(realpath "$1")
output=$(realpath -m "$2")
samples=${3:-1}
cd "$repo"
blender=$(python3 scripts/install-blender.py --check)
mkdir -p "$output"
printf '2fea173b63d4086703927a0e6048b5026d0440d151c99c90f3129c37fea6266a  %s\n' "$recording" | sha256sum -c -
profile="$output/render-profile"
settings="$(git rev-parse HEAD:engine/blender/s07_sample.py) 1920x1080 60fps ${samples}spp"
if [ -f "$profile" ] && [ "$(cat "$profile")" != "$settings" ]; then
    echo "The output directory uses different render settings. Use a fresh directory." >&2
    exit 1
fi
printf '%s\n' "$settings" > "$profile"

for shard in $(seq 0 59); do
    first=$((shard * 30))
    printf -v name 'part-%02d' "$shard"
    directory="$output/parts/s07-part-$shard"
    mkdir -p "$directory/raw" "$directory/toned"
    if [ -s "$directory/$name.mp4" ] && [ -s "$directory/$name.seconds" ]; then
        continue
    fi
    start_time=$SECONDS
    "$blender" -b -t "${S07_THREADS:-4}" --python-exit-code 1 \
        --python engine/blender/s07_sample.py -- --start "$first" --end "$((first+30))" \
        --samples "$samples" --output "$directory/raw" > "$directory/render.log" 2>&1
    python3 engine/blender/post.py --dir "$directory/raw" "$directory/toned"
    ffmpeg -hide_banner -loglevel error -y -framerate 60 -start_number "$first" \
        -i "$directory/toned/%04d.png" -frames:v 30 -c:v libx264 -preset fast -crf 17 \
        -pix_fmt yuv420p -g 30 -video_track_timescale 60000 "$directory/$name.tmp.mp4"
    mv "$directory/$name.tmp.mp4" "$directory/$name.mp4"
    printf '%s\n' "$((SECONDS-start_time))" > "$directory/$name.seconds"
    rm -r "$directory/raw" "$directory/toned"
    printf 'Finished %d/60 segments (%d/1800 frames)\n' "$((shard+1))" "$((first+30))"
done
"$repo/tools/s07_sample/assemble.sh" "$output/parts" "$recording" "$output"
