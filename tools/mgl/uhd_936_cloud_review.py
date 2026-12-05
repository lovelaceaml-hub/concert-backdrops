"""Private cloud-only moving checks and one original orbit from the existing Song 9 kit."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import drive_sync as drive

ROOT = Path(__file__).resolve().parents[2]
WORK = "UHD Cloud Review"
BASELINES = {
    "09": ("1nd6zNwG6DLgTg0da2ihC7uwKS5W8mbqp", 191.5, 17460),
    "03": ("1Mfrej0zM2VG0Flr6jnY_ubFQOu5hKBDj", 50.5, 22200),
    "06": ("1X1ISvfUakcCHfyQBclU74UAhm8eGM3Cw", 43.0, 9000),
}

def run(*cmd):
    subprocess.run([str(x) for x in cmd], cwd=ROOT, check=True)

def probe(path):
    encoded = subprocess.check_output(
        ["ffprobe", "-v", "error", "-show_entries",
         "stream=codec_type,width,height,r_frame_rate,nb_frames:format=duration",
         "-of", "json", str(path)]
    )
    result = json.loads(encoded)
    return next(s for s in result["streams"] if s["codec_type"] == "video"), result

def upload(path):
    run(sys.executable, "tools/drive_sync.py", "put", path, "--path", WORK)

with tempfile.TemporaryDirectory(prefix="concert-cloud-") as temp:
    tmp = Path(temp)
    for song, (file_id, at, count) in BASELINES.items():
        source = tmp / f"song-{song}-master.mp4"
        result = subprocess.check_output([sys.executable, "tools/drive_sync.py", "get-id",
                                          file_id, "--as", str(source)], cwd=ROOT, text=True)
        if not source.exists():
            source = Path(result.strip().splitlines()[-1])
        video, streams = probe(source)
        assert video["r_frame_rate"] == "60/1" and int(video["nb_frames"]) == count
        assert any(s["codec_type"] == "audio" for s in streams["streams"])
        clip = tmp / f"Song {song} - current with-music performance - cloud review.mp4"
        run("ffmpeg", "-nostdin", "-loglevel", "error", "-ss", at, "-i", source, "-t", 8,
            "-map", "0:v:0", "-map", "0:a:0", "-vf", "scale=960:540:flags=lanczos",
            "-c:v", "libx264", "-preset", "fast", "-crf", 17, "-c:a", "aac",
            "-movflags", "+faststart", clip)
        print(f"Baseline Song {song}: {video}", flush=True)
        upload(clip)
        source.unlink()

    for name in ("currents", "shore"):
        source = ROOT / f"tools/mgl/{name}.py"
        preset = ROOT / f"tools/mgl/presets/{name}.json"
        if source.is_file() and preset.is_file():
            reference = tmp / f"{name} - 8 second route reference.mp4"
            config = json.loads(preset.read_text())
            length = min(480, round(config["output"]["seconds"] * 60))
            run(sys.executable, source, reference, "--size", "960x540", "--fps", "60",
                "--frames", f"0:{length}")
            upload(reference)
            break
    else:
        print("currents.py and shore.py with matching presets were unavailable on this ref. Using the existing Song 9 ModernGL kit.", flush=True)

    config = json.loads((ROOT / "tools/mgl/presets/s09.json").read_text())
    # An original low approach to the sunlit shell, opening from a near edge to an unobstructed wide.
    keys = config["camera"]
    first, last = 217.0, 225.0
    start = next(row for row in keys if row["t"] >= first)
    end = next(row for row in keys if row["t"] >= last)
    def key(t, pos, look, fov, focus, roll):
        return dict(start, t=t, pos=pos, look=look, fov=fov, focus=focus, roll=roll)
    custom = [
        key(217.0, [6.9, -.35, -5.9], [0., .10, 0.], 41., 6.7, -3.0),
        key(219.2, [4.7, .22, -8.0], [0., .0, 0.], 40., 7.2, -1.9),
        key(222.0, [2.45, 1.04, -10.1], [0., -.10, 0.], 43., 8.4, .0),
        key(225.0, [.40, 2.24, -12.95], [0., -.03, 0.], 44., 10.2, 1.5),
    ]
    config["camera"] = [row for row in keys if row["t"] < first] + custom + [
        row for row in keys if row["t"] > last]
    path = tmp / "orbit.json"
    path.write_text(json.dumps(config))
    film = tmp / "Song 9 - Sunline Across the Shell - original silent shot.mp4"
    run(sys.executable, ROOT / "tools/mgl/s09.py", film, "--preset", path,
        "--size", "1920x1080", "--fps", "60", "--frames", "13020:13500")
    video, streams = probe(film)
    assert len(streams["streams"]) == 1 and int(video["nb_frames"]) == 480
    run(sys.executable, ROOT / "tools/mgl/flashscan.py", film)
    upload(film)
