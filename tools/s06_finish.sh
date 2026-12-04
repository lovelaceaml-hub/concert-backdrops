#!/bin/bash
# Finish the Song 6 film from the parts the render machines saved to Drive (Route A; tools/s06_claude_part.sh with
# GOOGLE_DRIVE_OAUTH set): fetch every part from "Status/Render/S06 parts", check each against its sha256 and its frame
# count, join them in frame order, add the recording, run the picture checks (seams, frozen frames, flashes) and the
# PASS/FAIL check, and save the film to the top of the Drive folder with its check report and contact sheet in the
# song's folder. The same steps as .github/workflows/s06-film.yml (Route B, stage "finish").
#
#   GOOGLE_DRIVE_OAUTH=... tools/s06_finish.sh
#
# The parts stay in Drive: remove "Status/Render/S06 parts" by hand once the film is confirmed in the folder.
set -euo pipefail
cd "$(git rev-parse --show-toplevel)"
[ -n "${GOOGLE_DRIVE_OAUTH:-}" ] || { echo "GOOGLE_DRIVE_OAUTH is not set"; exit 1; }
export REQ
REQ=$(cat "${S06_REQ:-style_tests/blender/s06_film.json}")
PY=${PY:-python3}
$PY -c "import googleapiclient, google.auth" 2>/dev/null \
  || $PY -m pip -q install google-api-python-client==2.187.0 google-auth==2.43.0
command -v ffmpeg >/dev/null || { echo "ffmpeg is needed"; exit 1; }
F=work/s06-finish
rm -rf "$F" && mkdir -p "$F/parts" "$F/final"

# 1. every part from Drive, checked
$PY tools/drive_sync.py list --path "Status/Render/S06 parts" | tee "$F/parts.txt"
$PY - "$F" <<'PY'
import json, os, pathlib, subprocess, sys
F = pathlib.Path(sys.argv[1])
v = json.loads(os.environ["REQ"])
lines = []
for k, (a, b) in sorted(enumerate(v["slices"]), key=lambda e: e[1][0]):
    for name in (f"s06-part-{k:02d}.mp4", f"s06-part-{k:02d}.sha256"):
        subprocess.run([sys.executable, "tools/drive_sync.py", "get", name, "--path", "Status/Render/S06 parts",
                        "--to", str(F / "parts")], check=True, stdout=subprocess.DEVNULL)
    out = F / "parts" / f"s06-part-{k:02d}.mp4"
    want = (F / "parts" / f"s06-part-{k:02d}.sha256").read_text().split()[0]
    got = subprocess.check_output(["sha256sum", str(out)], text=True).split()[0]
    n = int(subprocess.check_output(["ffprobe", "-v", "error", "-count_frames", "-select_streams", "v:0",
            "-show_entries", "stream=nb_read_frames", "-of", "csv=p=0", str(out)], text=True).strip())
    print(f"slice {k:02d} frames {a} to {b}: {n} frames, sha256 {'ok' if got == want else 'MISMATCH'}")
    assert got == want and n == b - a, "slice " + str(k)
    lines.append(f"file '{out.resolve()}'\n")
(F / "film.txt").write_text("".join(lines))
(F / "joins.txt").write_text(",".join(str(a) for a, b in sorted(v["slices"])[1:]))
PY

# 2. join, add the music, check, save
eval "$($PY tools/style_test_vars.py)"
JOINS=$(cat "$F/joins.txt")
$PY tools/drive_sync.py get-id "$ID" --as work/src/recording
ffmpeg -v error -y -f concat -safe 0 -i "$F/film.txt" -c copy "$F/film.mp4"
ffmpeg -v error -y -ss "$S" -i work/src/recording -af "$AF" -t "$D" -ac 2 -ar 48000 "$F/clip.wav"
echo "--- the joined picture (slice joins at $JOINS)" | tee "$F/report.txt"
$PY tools/style_test_frames.py "$F/film.mp4" "$FPS" --joins "$JOINS" | tail -6 | tee -a "$F/report.txt"
ffmpeg -v error -y -i "$F/film.mp4" -i "$F/clip.wav" -map 0:v -map 1:a -t "$D" -c:v copy \
  -c:a aac -b:a 256k -movflags +faststart "$F/final/$NAME.mp4"
{
  ffprobe -v error -show_entries stream=codec_type,width,height,r_frame_rate,nb_frames,duration \
    -show_entries format=duration -of compact "$F/final/$NAME.mp4"
  ffmpeg -hide_banner -i "$F/final/$NAME.mp4" -map 0:a -af volumedetect -f null - 2>&1 | grep -E "mean_volume|max_volume"
  sha256sum "$F/final/$NAME.mp4"
} | tee -a "$F/report.txt"
$PY - "$D" "$FPS" "$F/final/$NAME.mp4" "$W" "$H" <<'PY' | tee -a "$F/report.txt"
import json, subprocess, sys
d, fps, f, W, H = float(sys.argv[1]), int(sys.argv[2]), sys.argv[3], int(sys.argv[4]), int(sys.argv[5])
j = json.loads(subprocess.check_output(["ffprobe", "-v", "error", "-count_frames", "-show_entries",
               "stream=codec_type,width,height,r_frame_rate,nb_read_frames:format=duration", "-of", "json", f]))
v = [s for s in j["streams"] if s["codec_type"] == "video"][0]
a = [s for s in j["streams"] if s["codec_type"] == "audio"]
ok = (v["width"], v["height"]) == (W, H) and v["r_frame_rate"] == f"{fps}/1" \
    and int(v["nb_read_frames"]) == round(d * fps) and len(a) == 1 and abs(float(j["format"]["duration"]) - d) < 0.1
print("CHECK", "PASS" if ok else "FAIL", v, len(a), j["format"]["duration"])
sys.exit(0 if ok else 1)
PY
ffmpeg -v error -y -i "$F/final/$NAME.mp4" -vf "fps=$($PY -c "print(48/$D)"),scale=480:-2,tile=6x8" -frames:v 1 \
  -q:v 4 "$F/final/$NAME contact sheet.jpg"
$PY tools/drive_sync.py put "$F/final/$NAME contact sheet.jpg" --path "$FOLDER"
# the film goes in the top of the Concert Backdrops - Songs folder (Anthony, 2026-12-03)
$PY tools/drive_sync.py put "$F/final/$NAME.mp4" | tee -a "$F/report.txt"
cp "$F/report.txt" "$F/final/$NAME check.txt" && $PY tools/drive_sync.py put "$F/final/$NAME check.txt" --path "$FOLDER"
# confirm the film is in the folder at its full size
SIZE=$(stat -c %s "$F/final/$NAME.mp4")
$PY tools/drive_sync.py list | grep -F "$NAME.mp4  $SIZE" && echo "FILM CONFIRMED IN DRIVE ($SIZE bytes)"
