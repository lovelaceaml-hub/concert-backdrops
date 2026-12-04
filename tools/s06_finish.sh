#!/usr/bin/env bash
# Song 6 finish, Route A (S06-RENDER-HANDOFF.md, section 2.6): the same steps as .github/workflows/s06-film.yml
# "Fetch every slice" and "Join, add the music, check, save", except that the parts come from Drive,
# "Status/Render/S06 v2 parts" ($S06_PARTS) (saved there by tools/s06_claude_part.sh when GOOGLE_DRIVE_OAUTH is set).
# The parts are deleted from Drive only after the film's checksum is confirmed in Drive.
#
#   GOOGLE_DRIVE_OAUTH=... tools/s06_finish.sh            (KEEP_PARTS=1 keeps the parts in Drive)
set -euo pipefail
cd "$(git rev-parse --show-toplevel)"
export S06_REQ=${S06_REQ:-style_tests/blender/s06_film.json}
export S06_PARTS=${S06_PARTS:-Status/Render/S06 v2 parts}
PY=${PY:-python3}
[ -x .venv-s06/bin/python ] && PY=$PWD/.venv-s06/bin/python
[ -n "${GOOGLE_DRIVE_OAUTH:-}" ] || { echo "GOOGLE_DRIVE_OAUTH is not set: use Route B (the GitHub job)"; exit 1; }
$PY -c "import googleapiclient" 2>/dev/null || $PY -m pip -q install google-api-python-client==2.187.0 google-auth==2.43.0
WORK=work/s06-finish
rm -rf "$WORK" && mkdir -p "$WORK/parts" "$WORK/film" "$WORK/final" work/src
ROOT=$PWD; export PY; cd "$WORK"

# 1. fetch every part and check it (sha256 and frame count), in frame order
REQ=$ROOT/$S06_REQ $PY - <<'PY'
import json, os, pathlib, subprocess, sys
root = subprocess.check_output(["git", "rev-parse", "--show-toplevel"], text=True).strip()
v = json.load(open(os.environ["REQ"]))
py = os.environ.get("PY", "python3")
lines = []
for k, (a, b) in sorted(enumerate(v["slices"]), key=lambda e: e[1][0]):
    for name in (f"s06-part-{k:02d}.mp4", f"s06-part-{k:02d}.sha256"):
        for attempt in range(4):
            if subprocess.run([sys.executable, f"{root}/tools/drive_sync.py", "get", name,
                               "--path", os.environ["S06_PARTS"], "--to", "parts"]).returncode == 0:
                break
        else:
            sys.exit(f"part {k:02d} is not in Drive: {name}")
    out = f"film/slice{k:02d}.mp4"
    os.replace(f"parts/s06-part-{k:02d}.mp4", out)
    want = open(f"parts/s06-part-{k:02d}.sha256").read().split()[0]
    got = subprocess.check_output(["sha256sum", out], text=True).split()[0]
    count = lambda f: int(subprocess.check_output(["ffprobe", "-v", "error", "-count_frames", "-select_streams", "v:0",
                          "-show_entries", "stream=nb_read_frames", "-of", "csv=p=0", f], text=True).strip())
    n = count(out)
    print(f"slice {k:02d} frames {a} to {b}: {n} frames, sha256 {'ok' if got == want else 'MISMATCH'}")
    assert got == want and n >= b - a, "slice " + str(k)
    if n > b - a:
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", out, "-frames:v", str(b - a), "-c", "copy",
                        out + ".cut.mp4"], check=True)
        os.replace(out + ".cut.mp4", out)
        n = count(out)
        print(f"  trimmed to {n} frames")
        assert n == b - a, "slice " + str(k)
    lines.append(f"file '{os.getcwd()}/{out}'\n")
open("film.txt", "w").write("".join(lines))
open("joins.txt", "w").write(",".join(str(a) for a, b in sorted(v["slices"])[1:]))
PY

# 2. join, add the music, check, save
eval "$(cd "$ROOT" && REQ="$(cat "$S06_REQ")" $PY tools/style_test_vars.py)"
JOINS=$(cat joins.txt)
[ -s "$ROOT/work/src/recording" ] || $PY "$ROOT/tools/drive_sync.py" get-id "$ID" --as "$ROOT/work/src/recording"
ffmpeg -v error -y -f concat -safe 0 -i film.txt -c copy film.mp4
ffmpeg -v error -y -ss "$S" -i "$ROOT/work/src/recording" -af "$AF" -t "$D" -ac 2 -ar 48000 clip.wav
echo "--- the joined picture (slice joins at $JOINS)" | tee report.txt
$PY "$ROOT/tools/style_test_frames.py" film.mp4 "$FPS" --joins "$JOINS" | tail -6 | tee -a report.txt
ffmpeg -v error -y -i film.mp4 -i clip.wav -map 0:v -map 1:a -t "$D" -c:v copy \
  -c:a aac -b:a 256k -movflags +faststart "final/$NAME.mp4"
{
  ffprobe -v error -show_entries stream=codec_type,width,height,r_frame_rate,nb_frames,duration -show_entries format=duration -of compact "final/$NAME.mp4"
  ffmpeg -hide_banner -i "final/$NAME.mp4" -map 0:a -af volumedetect -f null - 2>&1 | grep -E "mean_volume|max_volume"
  sha256sum "final/$NAME.mp4"
} | tee -a report.txt
$PY - "$D" "$FPS" "final/$NAME.mp4" "$W" "$H" <<'PY' | tee -a report.txt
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
ffmpeg -v error -y -i "final/$NAME.mp4" -vf "fps=$($PY -c "print(48/$D)"),scale=480:-2,tile=6x8" -frames:v 1 \
  -q:v 4 "final/$NAME contact sheet.jpg"
$PY "$ROOT/tools/drive_sync.py" put "final/$NAME contact sheet.jpg" --path "$FOLDER"
# the film goes in the top of the Concert Backdrops - Songs folder (Anthony, 2026-12-03)
$PY "$ROOT/tools/drive_sync.py" put "final/$NAME.mp4" | tee -a report.txt
cp report.txt "final/$NAME check.txt" && $PY "$ROOT/tools/drive_sync.py" put "final/$NAME check.txt" --path "$FOLDER"

# 3. confirm the film in Drive (its md5, which Drive keeps, against this copy), then remove the parts
FILM="final/$NAME.mp4" $PY - "$ROOT/tools" <<'PY'
import hashlib, os, sys
sys.path.insert(0, sys.argv[1])
import drive_sync as ds
drive = ds.service()
film = os.environ["FILM"]
name = os.path.basename(film)
q = f"'{ds.FOLDER_ID}' in parents and name = '{name}' and trashed = false"
hits = drive.files().list(q=q, fields="files(id, md5Checksum, size)").execute()["files"]
md5 = hashlib.md5()
with open(film, "rb") as fh:
    for block in iter(lambda: fh.read(1 << 24), b""):
        md5.update(block)
ok = any(h.get("md5Checksum") == md5.hexdigest() for h in hits)
print("FILM IN DRIVE", "CONFIRMED" if ok else "NOT CONFIRMED", name)
if not ok:
    sys.exit("the parts are kept: the film in Drive does not match this copy")
if os.environ.get("KEEP_PARTS") == "1":
    sys.exit(0)
parts = ds.folder(drive, os.environ["S06_PARTS"])
for f in ds.children(drive, parts):
    if f["name"].startswith("s06-part-"):
        drive.files().delete(fileId=f["id"]).execute()
        print("removed from Drive:", f["name"])
PY
