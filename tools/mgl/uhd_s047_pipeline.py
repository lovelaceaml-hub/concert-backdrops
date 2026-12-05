"""Native Song 4 and Song 7 part rendering and private delivery checks."""
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys

ROOT = Path.cwd()
MGL = ROOT / "scene/tools/mgl"
OUT = Path("/tmp/native-thought-cut")
CATALOG = ROOT / "project-docs/production-system/catalogs/songs.json"
sys.path.insert(0, str(MGL))
sys.path.insert(0, str(ROOT / "tools"))
import parts
import drive_sync

SONGS = {
    "s04": ("04 I'm Sorry, Please Forgive Me", 234, 60),
    "s07": ("07 May No One Ever Feel Lonely", 262, 68),
}
SIZE = "3840x2160"
FPS = 60


def run(*command):
    subprocess.run([str(value) for value in command], check=True)


def output(*command):
    return subprocess.check_output([str(value) for value in command], text=True)


def render(song, index):
    _, length, count = SONGS[song]
    first, end = (length * FPS * i // count for i in (index, index + 1))
    plate = OUT / "plate.mp4"
    film = OUT / f"part{index:03d}.mp4"
    run(sys.executable, MGL / "clean_thought_plate.py", plate, "--frames", f"{first}:{end}",
        "--size", SIZE, "--fps", FPS)
    run("node", ROOT / "typesource/tools/mgl/remotion/render.mjs", plate, film, "-", "-", first)
    info = parts.probe(film)
    assert (info["width"], info["height"], info["r_frame_rate"], int(info["nb_read_packets"])) == (
        3840, 2160, "60/1", end - first)
    publish(film, source_folder(song))


def source_folder(song):
    return f"Working/{song.upper()}-Thoughts-UHD-{os.environ['GITHUB_RUN_ID']}"


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def publish(local, folder):
    api = drive_sync.service()
    parent = drive_sync.folder(api, folder, create=True)
    expected = digest(local)
    existing = [row for row in drive_sync.children(api, parent) if row["name"] == local.name]
    if existing:
        row, = existing
        item = row["id"]
    else:
        item = drive_sync.put(api, local, folder)
    stored = api.files().get(fileId=item, fields="id,parents,sha256Checksum,size,permissions(type)").execute()
    assert parent in stored["parents"] and stored["sha256Checksum"] == expected
    assert int(stored["size"]) == local.stat().st_size
    assert all(p["type"] != "anyone" for p in stored["permissions"])
    print(f"PRIVATE_UHD_FILE {item} {expected} {local.name}", flush=True)
    return stored


def probe(path):
    return json.loads(output("ffprobe", "-v", "error", "-count_packets", "-show_streams",
                             "-show_format", "-of", "json", path))


def picture_hash(path):
    return output("ffmpeg", "-nostdin", "-v", "error", "-i", path, "-map", "0:v:0",
                  "-c:v", "copy", "-f", "hash", "-hash", "sha256", "-").strip()


def finish(song):
    title, length, count = SONGS[song]
    root = OUT / "parts"
    request = json.loads((ROOT / "tools/mgl/s047-native-request.json").read_text())
    first_changed = request.get("reuse_before", {}).get(song, 0)
    previous_run = request.get("previous_run")
    def retrieve(index):
        folder = source_folder(song)
        if index < first_changed:
            assert previous_run
            folder = f"Working/{song.upper()}-Thoughts-UHD-{previous_run}"
        return drive_sync.get(drive_sync.service(), f"part{index:03d}.mp4", folder, root)
    with ThreadPoolExecutor(max_workers=4) as pool:
        list(pool.map(retrieve, range(count)))
    edition = request.get("edition", "Living Light UHD60")
    master = OUT / f"{title} - {edition}.mp4"
    music = OUT / f"{title} - {edition} - with music.mp4"
    parts.join(root, master, song, FPS, [3840, 2160])
    catalog = json.loads(CATALOG.read_text())["songs"]
    entry, = [record for record in catalog if record["id"] == song]
    recording = drive_sync.get_id(drive_sync.service(), entry["audio"]["source"]["file_id"], OUT / "recording")
    run("ffmpeg", "-nostdin", "-v", "error", "-i", master, "-i", recording, "-map", "0:v:0", "-map", "1:a:0",
        "-c:v", "copy", "-af", f"atrim=duration={length-15},apad=whole_dur={length}",
        "-t", length, "-c:a", "aac", "-b:a", "256k", "-movflags", "+faststart", music)
    a, b = probe(master), probe(music)
    assert [stream["codec_type"] for stream in a["streams"]] == ["video"]
    assert [stream["codec_type"] for stream in b["streams"]] == ["video", "audio"]
    for version in (a, b):
        stream = version["streams"][0]
        assert (stream["width"], stream["height"], stream["avg_frame_rate"], int(stream["nb_read_packets"])) == (
            3840, 2160, "60/1", length * FPS)
        assert abs(float(version["format"]["duration"]) - length) < .03
    assert picture_hash(master) == picture_hash(music)
    audio = b["streams"][1]
    assert audio["codec_name"] == "aac" and abs(float(audio["duration"]) - length) < .04
    silence = subprocess.run(["ffmpeg","-nostdin","-hide_banner","-ss",str(length-14.9),"-i",str(music),
        "-vn","-af","silencedetect=noise=-65dB:d=14.7","-f","null","-"],check=True,capture_output=True,text=True).stderr
    assert "silence_start:" in silence, silence
    run("ffmpeg", "-nostdin", "-xerror", "-v", "error", "-i", music, "-map", "0", "-f", "null", "-")
    closing = OUT / "closing-hold.jpg"
    run("ffmpeg", "-nostdin", "-v", "error", "-ss", length - 14.8, "-i", master,
        "-vf", "fps=1/4,scale=704:-2,tile=3x1", "-frames:v", 1, "-q:v", 2, closing)
    evidence = OUT / "check.json"
    report = json.loads(evidence.read_text())
    report["picture_hash"] = picture_hash(master)
    report["reused_picture_parts"] = first_changed
    report["re-rendered_picture_parts"] = count - first_changed
    report["audio_stream_seconds"] = float(audio["duration"])
    report["closing_hold_seconds"] = 15
    report["closing_audio_silence_verified"] = True
    report["delivery"] = [publish(master, ""), publish(music, "")]
    evidence.write_text(json.dumps(report, indent=2) + "\n")
    publish(evidence, source_folder(song))
    publish(OUT / "contact.jpg", source_folder(song))
    publish(closing, source_folder(song))


if __name__ == "__main__":
    mode, song, *args = sys.argv[1:]
    OUT.mkdir(parents=True, exist_ok=True)
    if mode == "render":
        render(song, int(args[0]))
    elif mode == "finish":
        finish(song)
    else:
        raise SystemExit(f"Unknown mode {mode!r}")
