from pathlib import Path
import sys

sys.path.append(str(Path(__file__).resolve().parents[1]))
from concert_runtime import native_library, require_success

from render import Film, cues, work
import time, subprocess as sp

wanted = set(sys.argv[1:])
cuts = [q for q in cues if q[2] in wanted and not (work / (q[2] + ".mp4")).exists()]
if not cuts:
    sys.exit()
film = Film(1920, 1080, any(k.startswith("c") for a, b, k in cuts))
if any(k.startswith("c") for a, b, k in cuts):
    from PIL import Image

    sheet = Image.new("RGB", (900, 169))
    for i, q in enumerate(cuts):
        a, b, k = q
        im = Image.frombytes("RGB", (1920, 1080), film.frame((a + b) // 2, q)).transpose(
            Image.Transpose.FLIP_TOP_BOTTOM
        )
        sheet.paste(im.resize((300, 169)), (i * 300, 0))
        im.thumbnail((800, 450))
        im.save(work / (k + "-wide.jpg"), quality=92)
    sheet.save(work / "original-cast-wide.jpg", quality=92)
enc = native_library()


for a, b, k in cuts:
    dest = work / (k + ".mp4")
    tmp = work / (k + "-native.mp4")
    if tmp.exists():
        tmp.unlink()
    require_success(enc.startFilm(bytes(tmp), 1920, 1080), "startFilm")
    tic = time.monotonic()
    for n in range(a, b):
        film.frame(n, (a, b, k), False)
        require_success(enc.submitFilmFrame(film.out.glo), "submitFilmFrame")
        if (n - a + 1) % 120 == 0:
            print(k, n - a + 1, "frames", round(time.monotonic() - tic, 1), "seconds", flush=True)
    require_success(enc.endFilm(), "endFilm")
    count = int(
        sp.check_output(
            [
                "ffprobe",
                "-v",
                "error",
                "-select_streams",
                "v:0",
                "-show_entries",
                "stream=nb_frames",
                "-of",
                "csv=p=0",
                str(tmp),
            ]
        )
    )
    assert count == b - a, (count, b - a)
    tmp.rename(dest)
    print(k, "ready", flush=True)
