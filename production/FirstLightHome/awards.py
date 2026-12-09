"""Stage each engraved outline, material change and exit at its own musical cue."""

from pathlib import Path
import sys

sys.path.append(str(Path(__file__).resolve().parents[1]))
from concert_runtime import native_library, require_success

import numpy as np

here = Path(__file__).resolve().parent
prod = here.parent
sys.path[:0] = [str(prod / "FirstLightSpiral"), str(prod / "FirstLightJerusalem")]
from flight import Flight, shots, labels, music, route, setu, craft, old
import importlib.util
import award_surfaces

spec = importlib.util.spec_from_file_location(
    "engraving_recorder", prod / "FirstLightConstellations/native.py"
)
native = importlib.util.module_from_spec(spec)
spec.loader.exec_module(native)
craft.source = award_surfaces.archival
craft.polished = award_surfaces.plate
tmp = Path("/private/tmp/s10-home")
shots[1].update(first_frame=1712, end_frame=2026)
shots[3].update(first_frame=2026, end_frame=2301)
shots[4].update(first_frame=2301, end_frame=2551)
shots[23].update(first_frame=9494, end_frame=9882)
shots[11]["end_frame"] = 5241
shots[17]["end_frame"] = 7398
# The quiet 2:31 river entrance borrows the back end of this passage.
shots[21]["end_frame"] = 9090
# Individual score windows for the arrival of material. Choose the strongest
# onset in the small window, leaving a sustained, front-facing finished award.
material_times = {
    1: 29.24,
    3: 34.61,
    5: 44.05,
    7: 59.72,
    9: 75.9,
    11: 84.33,
    13: 100.08,
    15: 109.55,
    17: 119.66,
    19: 136.8,
    21: 147.73,
    23: 159.5,
    25: 174.4,
    27: 184.25,
}


class ScoredAwards(Flight):
    star_shader = here / "engraving.vert"
    relief_shader = here / "surface.frag"

    def __init__(self, w, h):
        super().__init__(w, h)
        for i, target in material_times.items():
            a, b = shots[i]["first_frame"], shots[i]["end_frame"]
            material = music.cue(target * 60 - 12, target * 60 + 12, 0.5, 12)
            duration = min(71, max(46, b - a - 210))
            material = min(material, b - 160 - duration)
            release = music.cue(b - 31, b - 4, 0.65, 13)
            self.cues[i] = (max(a + 12, material), max(a + 12, material) + duration, release)
        self.dolly = route.Dolly(shots, self.featured, self.cues, labels)
        self.grade2, self.gradeq = self.fullscreen(
            (prod / "FirstLightConstellations/grade.frag").read_text()
        )
        for tex, _, _ in self.hero.values():
            tex.anisotropy = min(8.0, self.c.max_anisotropy)
        self.active = None

    def motion(self, n, i):
        eye, aim, fov, roll, paint, release, u = super().motion(n, i)
        self.active = (n, i)
        return eye, aim, fov, 0.0, paint, release, u

    def sparkle(self, vao, world, brightness, form=1.0, solid=0.0):
        active = getattr(self, "active", None)
        if (
            active
            and vao is self.hero[self.featured[active[1]][0]][2]
            and form < 1.00001
            and np.allclose(world, self.object_pose(active[1], active[0] / 60))
        ):
            n, i = active
            if shots[i]["focus"] in labels:
                a = shots[i]["first_frame"]
                g = self.cues[i][0]
                form = 0.18 + 0.82 * old.smooth((n - a) / max(1, g - a))
                setu(self.stars, engraved=1.0)
                super().sparkle(vao, world, 1.09, form, solid)
                setu(self.stars, engraved=0.0)
                return
        super().sparkle(vao, world, brightness, form, solid)


def main():
    f = ScoredAwards(1920, 1080)
    r = native.Recorder()
    # Retain the original context while the recorder owns f.c.
    _context = native.wire(f, r)
    lib = native_library()

    for i in (
        [4, 23]
        if "--bridges" in sys.argv
        else [1, 3, 4, 5, 7, 9, 10, 11, 12, 13, 14, 15, 16, 17, 19, 20, 21, 23, 24, 25, 27]
    ):
        shot = shots[i]
        dest = tmp / {4: "medal-exit.mp4", 23: "river-award.mp4"}.get(i, f"award-{i:02}.mp4")
        if dest.exists():
            continue
        r.buf.clear()
        for n in range(shot["first_frame"], shot["end_frame"]):
            f.frame(n, i)
            r.emit(9)
        track = tmp / f"awards-{i:02}.bin"
        track.write_bytes(r.buf)
        part = dest.with_suffix(".partial.mp4")
        part.unlink(missing_ok=True)
        require_success(lib.playShot(bytes(track), bytes(part), 1920, 1080, f.out.glo), "playShot")
        part.replace(dest)
        print(i, shot["focus"], f.cues[i], flush=True)


if __name__ == "__main__":
    main()
