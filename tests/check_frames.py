"""Compare representative renders on the production Mac with their approved pixel hashes."""

import hashlib
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LANDSCAPES = {
    "FirstLight": {
        9.0: "bc99c2a278f46a990744e4b5f072e8e73037e71866062dea77df4456e6faf53d",
        25.4: "4a5c07ea0f5081030e440aa2044e7db2b1dd349ebaba792a69fd9685fb51cd5d",
        70.0: "dee3e38be6b9344e8e8b6182fcae5e4c7d8f5a5c2c2807a14b5150f9a683bcd1",
        155.5: "4f5735d0eab759a3544bce099f004517198cf392b3babf6a7ef6cbd942533361",
    },
    "ZionOpening": {
        9.0: "bc99c2a278f46a990744e4b5f072e8e73037e71866062dea77df4456e6faf53d",
        25.4: "51a5422c842159ee528ce22d78f37924c702c70660ba91f20402541174572020",
        70.0: "b2568b55af9caebb1f72202a53cccc0c6aab34c9995e4a3ef9ae18de78f22397",
        155.5: "e1384d300b6c43360eaa648ce47f869d118798b2702b4f1b3fd7d73d138473f5",
    },
}
ROYAL = {
    7100: "b71ffcb7b53312ce0ce03797a5688ba51ad0a80a39166ca9adacd0ac862ad58c",
    9100: "d6f9e7f58ab619206cd9d893e57b833a11e0ded3833e58231671a9bd86073b02",
    9765: "eb972427294ce90d7455ab753fb25b11755d51744108845cbccf063bf465d0f1",
}


def check(label, pixels, expected):
    digest = hashlib.sha256(pixels).hexdigest()
    if digest != expected:
        raise ValueError(f"{label}: expected {expected}, got {digest}")


def check_landscape(edition):
    # This fixture was used on both sides of the renderer merge.
    os.environ["CONCERT_SONG10_SCORE"] = str(ROOT / "outputs/Song-10.mp4")
    sys.path.insert(0, str(ROOT / "production" / edition))
    from render import Film

    film = Film(320, 180)
    for seconds, expected in LANDSCAPES[edition].items():
        check(f"{edition} at {seconds}s", film.frame(seconds), expected)


def check_royal():
    sys.path.insert(0, str(ROOT / "production/AlmightyRoyal/flight"))
    import royal_arrival as royal

    film = royal.Arrival()
    for frame, expected in ROYAL.items():
        pipe = royal.m.reader(royal.previous, frame, 1, "rgb24")
        pixels = pipe.stdout.read()
        if pipe.wait() != 0:
            raise ValueError(f"Could not read reference frame {frame}")
        film.base.write(pixels)
        film.frame(frame)
        check(f"Royal Arrival frame {frame}", film.out.read(components=3), expected)


if __name__ == "__main__":
    if len(sys.argv) == 1:
        # Historical editions use the same module names for different renderers.
        for name in (*LANDSCAPES, "RoyalArrival"):
            subprocess.run([sys.executable, "-B", __file__, name], check=True)
        print("All 11 reference frames matched.")
    elif sys.argv[1] == "RoyalArrival":
        check_royal()
    else:
        check_landscape(sys.argv[1])
