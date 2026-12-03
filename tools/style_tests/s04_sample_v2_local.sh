#!/usr/bin/env bash
# Run from the checkout. Arguments are the catalog recording and a workspace output directory.
set -euo pipefail

audio=$(realpath "${1:?Supply the catalog recording}")
out=$(realpath -m "${2:?Supply a workspace output directory}")
blender=$(python scripts/install-blender.py --check)
mkdir -p "$out/frames"
expected=a1fa529d6f6dd5f477a429f7c8587c017ed94efebabe669fa8e05e1dd32e7220
printf '%s  %s\n' "$expected" "$audio" | sha256sum -c -

"$blender" -b -t "${S04_THREADS:-4}" --python-exit-code 1 -P engine/blender/s04_sample_v2.py -- \
    --samples 1 --resume --out "$out/frames" | tee -a "$out/render.log"
test "$(find "$out/frames" -name 'frame-????.png' | wc -l)" -eq 1800

name="Song 04 - I'm Sorry, Please Forgive Me - 30-second sample v2"
movie="$out/$name.mp4"
partial="$out/$name.partial.mp4"
ffmpeg -v error -y -framerate 60 -i "$out/frames/frame-%04d.png" -ss 164.65 -i "$audio" \
    -map 0:v:0 -map 1:a:0 -t 30 -c:v libx264 -preset medium -crf 17 -pix_fmt yuv420p \
    -c:a aac -b:a 320k -ar 48000 -af 'afade=t=in:d=0.25,afade=t=out:st=29.5:d=0.5' \
    -movflags +faststart "$partial"
ffprobe -v error -show_streams -show_format -of json "$partial" > "$out/media.json"
python - "$out/media.json" <<'PY'
import json
import sys
from pathlib import Path

media = json.loads(Path(sys.argv[1]).read_text())
video = next(s for s in media["streams"] if s["codec_type"] == "video")
audio = next(s for s in media["streams"] if s["codec_type"] == "audio")
assert (video["width"], video["height"], video["nb_frames"], video["r_frame_rate"], video["codec_name"]) == (
    1920, 1080, "1800", "60/1", "h264"
)
assert audio["channels"] == 2 and abs(float(audio["duration"]) - 30) < 0.03
assert abs(float(media["format"]["duration"]) - 30) < 0.01
PY
ffmpeg -v error -xerror -i "$partial" -f null -
mv "$partial" "$movie"
mkdir -p "$out/review"
for sec in 0 5 10 15 20 25 29; do
    ffmpeg -v error -y -ss "$sec" -i "$movie" -frames:v 1 -q:v 3 \
        "$(printf '%s/review/check-%02d.jpg' "$out" "$sec")"
done
printf 'Verified %s\n' "$movie"
