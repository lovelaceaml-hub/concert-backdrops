#!/usr/bin/env bash
set -euo pipefail
if [ "$#" -ne 3 ]; then
    echo "Usage: $0 ARTIFACTS_DIRECTORY CONCERT_RECORDING OUTPUT_DIRECTORY" >&2
    exit 2
fi
parts=$1
recording=$2
scratch=$3
mkdir -p "$scratch"
video="$scratch/Song-07-30-second-sample-v${S07_VERSION:-3}.mp4"
files=("$parts"/s07-part-*/part-*.mp4)
test "${#files[@]}" -eq 60
for shard in $(seq 0 59); do
    printf -v part 'part-%02d.mp4' "$shard"
    file="$parts/s07-part-$shard/$part"
    test -s "$file"
    printf "file \x27%s\x27\n" "$(realpath "$file")"
done > "$scratch/concat.txt"
ffmpeg -hide_banner -loglevel error -y -f concat -safe 0 -i "$scratch/concat.txt" \
    -ss 188.96 -i "$recording" -map 0:v -map 1:a -t 30 -c:v copy \
    -af 'afade=t=in:d=0.45,afade=t=out:st=29.1:d=0.9' -c:a aac -b:a 192k \
    -movflags +faststart "$video"
test "$(ffprobe -v error -select_streams v:0 -show_entries stream=width,height,r_frame_rate,nb_frames -of csv=p=0 "$video")" = '1920,1080,60/1,1800'
ffmpeg -v error -xerror -i "$video" -f null -
for second in 0 5 10 15 20 25 29; do
    printf -v stem '%02ds' "$second"
    ffmpeg -v error -y -ss "$second" -i "$video" -frames:v 1 -q:v 3 "$scratch/$stem.jpg"
done
awk '{s+=$1; if ($1>m)m=$1} END{print "Aggregate render+bloom seconds:",s,"Longest shard:",m}' "$parts"/s07-part-*/part-*.seconds
