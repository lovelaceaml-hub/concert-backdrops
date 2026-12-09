from pathlib import Path
import sys

sys.path.append(str(Path(__file__).resolve().parents[1]))
from concert_runtime import native_library

import json
from itertools import zip_longest
from concurrent.futures import ThreadPoolExecutor

here = Path(__file__).resolve().parent
sys.path.insert(0, str(here.parent / "FirstLightHonors"))
from catalog import official, page, asset, fetch, w
import subprocess as sp

if __name__ == "__main__":
    stage = Path("/private/tmp/s10-awardflight")
    stage.mkdir(exist_ok=True)
    peru = Path("/private/tmp/s10-starlight")
    peru.mkdir(exist_ok=True)
    files = {
        "award_korea1_v230106.jpg": stage / "award_korea1_v230106.jpg",
        "award_korea1_v230106@2x.jpg": stage / "korea-hi.jpg",
        "award_us_group.png": stage / "award_us_group.png",
        "award_peru1@2x.png": peru / "peru.png",
    }
    for name, target in files.items():
        fetch("https://watv.org/wp-content/themes/watv/images/" + name, target)
    fetch(
        "https://ukzion.watv.org/wp-content/themes/watv/images/queen-award1@2x.jpg",
        stage / "queen.jpg",
    )
    audio = Path("/private/tmp/song10-concert-review/score.m4a")
    audio.parent.mkdir(exist_ok=True)
    sp.run(
        [
            "ffmpeg",
            "-y",
            "-v",
            "error",
            "-i",
            str(here.parents[1] / "outputs/First-Light-Concert-Edit.mp4"),
            "-vn",
            "-c:a",
            "copy",
            str(audio),
        ],
        check=True,
    )
    native_library()
    with ThreadPoolExecutor(8) as pool:
        heroes = list(
            pool.map(official, [2246, 19, 63, 745, 758, 2177, 2184, 2268, 1612, 2573, 2655])
        )
        pages = list(
            pool.map(
                page,
                [(2, i) for i in [2, 5, 8, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21]]
                + [(1, 41), (3, 35), (3, 45), (1, 18)]
                + [(1, i) for i in range(3, 24, 2)]
                + [(3, i) for i in range(2, 17, 3)],
            )
        )
        poolrows = {r["key"]: r for row in zip_longest(*pages) for r in row if r}
        raw = list(pool.map(asset, heroes + list(poolrows.values())))
    records = list({r["hash"]: r for r in raw if r}.values())
    assert len(records) > 230
    (w / "catalog.json").write_text(json.dumps(records))
    print(len(records), "references")
