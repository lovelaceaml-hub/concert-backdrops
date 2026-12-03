"""Write the Song 6 review receipt after a verified native render and Drive upload."""
import argparse
import re
from pathlib import Path

from PIL import Image


def main():
    args = argparse.ArgumentParser(description=__doc__)
    args.add_argument("--delivery", type=Path, required=True)
    args.add_argument("--samples", type=int, required=True)
    config = args.parse_args()
    delivery = config.delivery
    drive = (delivery / "link.txt").read_text().strip()
    if not re.fullmatch(r"https://drive.google.com/file/d/[\w-]+/view", drive):
        raise ValueError("Missing verified Drive delivery receipt")
    report = (delivery / "report.txt").read_text()
    seconds = float(re.search(r"([\d.]+) local render seconds", report)[1])
    songs = Path("project-docs/concert-bible/songs")
    frames = songs / "s06/sample-v2"
    frames.mkdir(parents=True, exist_ok=True)
    times = (0, 5, 10, 15, 20, 25, 29)
    for t in times:
        with Image.open(delivery / f"{t:02d}s.png") as source:
            source.convert("RGB").save(frames / f"{t:02d}s.jpg", quality=88, optimize=True)
    title = "### 30-second sample v2"
    scene = (
        "Three easing camera moves follow the sequence from ripe ear to seedbed to flowering field. "
        "The cut starts at 38.18 s of the concert recording. Concession, its exact phrase in grain ears, "
        "and its meaning appear separately. The wide reveal lands at 53.72 s, with a moving sunbreak, "
        "pollen gathering into a heart around a globe of light, and kind words rising over the wildflowers."
    )
    spec = (
        f"Blender Cycles rendered 1,800 distinct 1920 × 1080 frames at 60 fps with denoising "
        f"and a {config.samples}-sample cap. Rendering on the Codex cloud CPU took {seconds / 60:.1f} minutes. "
        "The verified concert recording was added locally during encoding."
    )
    links = " · ".join(f"[{t} s](s06/sample-v2/{t:02d}s.jpg)" for t in times)
    doc = songs / "s06.md"
    contents = doc.read_text()
    start = contents.find(title)
    end = contents.index("## 8.")
    if start < 0:
        start = end
    section = f"{title}\n\n[Watch the v2 sample]({drive})\n\n{scene}\n\n{spec}\n\n{links}\n\n"
    doc.write_text(contents[:start].rstrip() + "\n\n" + section + contents[end:])
    pr_links = " · ".join(
        f"[{t} s](https://github.com/lovelaceaml-hub/concert-backdrops/blob/codex/s06-song-3-look/"
        f"project-docs/concert-bible/songs/s06/sample-v2/{t:02d}s.jpg)" for t in times
    )
    (delivery / "pr.md").write_text(
        f"## Song 6 design stills and sample v2\n\n[Watch the 30-second sample in the concert Videos folder]({drive})\n\n"
        f"{scene}\n\n{spec}\n\n{pr_links}\n\n"
        "Source is in `engine/blender/s06_sample.py` and `engine/blender/s06_sample_finish.py`.\n"
    )


if __name__ == "__main__":
    main()
