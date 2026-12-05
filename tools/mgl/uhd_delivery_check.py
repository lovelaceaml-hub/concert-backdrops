"""Read back the private UHD delivery files and inspect their actual audio and closing holds."""
import json
from array import array
from math import log10
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import drive_sync


def probe(path):
    result = subprocess.check_output(["ffprobe", "-v", "error", "-show_streams", "-show_format",
                                      "-of", "json", str(path)])
    return json.loads(result)["streams"]


def sound_level(path, start, seconds, require_samples):
    data = subprocess.check_output([
        "ffmpeg", "-v", "error", "-nostdin", "-ss", str(start), "-i", str(path),
        "-t", str(seconds), "-map", "0:a:0", "-vn", "-ar", "48000", "-ac", "2",
        "-c:a", "pcm_s16le", "-f", "s16le", "-"
    ])
    if not data:
        assert not require_samples, f"The soundtrack interval {start}-{start+seconds} has no PCM samples"
        return None
    samples = array("h", data)
    if sys.byteorder != "little":
        samples.byteswap()
    amplitude = max(abs(min(samples)), max(samples))
    return round(20 * log10(max(amplitude, 1) / 32768), 3)


def verify(song, frame_count, silent_id, music_id):
    api = drive_sync.service()
    length = frame_count / 60
    films = [("Silent", silent_id), ("With music", music_id)]
    root = Path(sys.argv[2])
    report = {}
    for label, file_id in films:
        path = root / f"song-{song}.mp4"
        drive_sync.get_id(api, file_id, path)
        streams = probe(path)
        pictures = [s for s in streams if s["codec_type"] == "video"]
        audio = [s for s in streams if s["codec_type"] == "audio"]
        assert len(pictures) == 1
        v = pictures[0]
        assert (v["width"], v["height"], v["r_frame_rate"], int(v["nb_frames"])) == (
            3840, 2160, "60/1", frame_count)
        assert len(audio) == int(label == "With music")
        if audio:
            print(f"Song {song} scored audio starts at {audio[0]['start_time']} s "
                  f"and spans {audio[0]['duration']} s", flush=True)
            peak = sound_level(path, 0, length - 15, True)
            assert peak is not None and peak > -40, "The concert recording is absent or too quiet"
            hold = sound_level(path, length - 14.90, 14.88, False)
            assert hold is None or hold <= -60, f"Audible music in the closing hold at {hold} dBFS"
            report["closing hold peak (dBFS)"] = hold
            picture = root / f"Song {song} verified closing frame.jpg"
            subprocess.run(["ffmpeg", "-v", "error", "-ss", str(length - 5), "-i", str(path),
                            "-frames:v", "1", "-vf", "scale=1500:-2", "-q:v", "4", str(picture)], check=True)
            frame_id = drive_sync.put(api, picture, f"Song {song} - ModernGL working files/UHD delivery verification")
            report["private closing frame"] = f"https://drive.google.com/file/d/{frame_id}/view"
        else:
            report["silent master audio streams"] = len(audio)
        path.unlink()
    print(json.dumps({"song": song, "frames_per_file": frame_count, **report}), flush=True)


if __name__ == "__main__":
    config = json.loads(Path(sys.argv[1]).read_text())
    for it in config:
        verify(*it)
