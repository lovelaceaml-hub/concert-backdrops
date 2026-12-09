"""Render the score-cued hero shots with optical focus held on each archival face."""

from pathlib import Path
import sys

sys.path.append(str(Path(__file__).resolve().parents[1]))
from concert_runtime import native_library, require_success

import importlib.util

here = Path(__file__).resolve().parent
sys.path.insert(0, str(here.parent / "FirstLightSpiral"))
from flight import Flight, shots, labels, prev
import award_surfaces
import craft

craft.source = award_surfaces.archival
craft.polished = award_surfaces.plate


class ArchivalFlight(Flight):
    relief_shader = here / "exhibit.frag"

    def __init__(self, w, h):
        super().__init__(w, h)
        self.grade2, self.gradeq = self.fullscreen((here / "exhibit_lens.frag").read_text())
        for tex, _, _ in self.hero.values():
            tex.anisotropy = min(8.0, self.c.max_anisotropy)


spec = importlib.util.spec_from_file_location("native_hero", prev / "native.py")
native = importlib.util.module_from_spec(spec)
spec.loader.exec_module(native)
f = ArchivalFlight(1920, 1080)
w = Path("/private/tmp/s10-glory")
track = native.Recorder()
for i in (1, 7, 19):
    sh = shots[i]
    f.frame((sh["first_frame"] + sh["end_frame"]) // 2, i)
    f.read().resize((960, 540)).save(w / f"archival-{i}.jpg", quality=95)
ctx = native.wire(f, track)
lib = native_library()

for i, sh in enumerate(shots):
    if sh["focus"] not in labels:
        continue
    dest = w / f"clear-{i:02}.mp4"
    if dest.exists():
        continue
    track.buf.clear()
    for frame in range(sh["first_frame"], sh["end_frame"]):
        f.frame(frame, i)
        track.emit(9)
    command = w / f"clear-{i:02}.bin"
    command.write_bytes(track.buf)
    partial = dest.with_suffix(".partial.mp4")
    partial.unlink(missing_ok=True)
    require_success(lib.playShot(bytes(command), bytes(partial), 1920, 1080, f.out.glo), "playShot")
    partial.replace(dest)
    print("Archival face rendered", i, sh["focus"], flush=True)
