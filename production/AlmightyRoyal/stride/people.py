from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from registered import Registered, passes, writer

sys.path.append(str(Path(__file__).resolve().parents[2]))
from concert_runtime import require_success

w = Path("/private/tmp/s11-stride")
r = Registered(vehicles=False)
a, b, _, _ = passes[-1]
enc = writer()
p = w / "people.wip.mp4"
p.unlink(missing_ok=True)
require_success(enc.startFilm(bytes(p), 1920, 1080), "startFilm")
for n in range(a, b):
    r.frame(len(passes) - 1, n)
    require_success(enc.submitFilmFrame(r.out.glo), "submitFilmFrame")
require_success(enc.endFilm(), "endFilm")
p.replace(w / "people.mp4")
