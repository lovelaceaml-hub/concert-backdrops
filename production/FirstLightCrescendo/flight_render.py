from pathlib import Path
import sys

sys.path.append(str(Path(__file__).resolve().parents[1]))
from concert_runtime import native_library, require_success

import importlib.util
import numpy as np

here = Path(__file__).resolve().parent
prior = here.parent / "FirstLightJerusalem"
spiral = here.parent / "FirstLightSpiral"
sys.path[:0] = [str(spiral), str(prior)]
from flight import Flight, shots, labels, route, prev, setu
import score_light, craft, award_surfaces

craft.source = award_surfaces.archival
craft.polished = award_surfaces.plate
w = Path("/private/tmp/s10-crescendo")
shots[1].update(first_frame=2026, end_frame=2301)
shots[3].update(first_frame=2301, end_frame=2551)


class CrescendoFlight(Flight):
    relief_shader = prior / "exhibit.frag"
    star_shader = here / "award_stars.vert"

    def __init__(self, width, height):
        super().__init__(width, height)
        self.sky, self.skyq = self.fullscreen((here / "travel.frag").read_text())
        self.grade2, self.gradeq = self.fullscreen((prior / "exhibit_lens.frag").read_text())
        self.effects = self.c.program(
            vertex_shader=(here / "travel_effects.vert").read_text(),
            fragment_shader=(here.parent / "FirstLightOverture/effects.frag").read_text(),
        )
        seeds = np.repeat(np.random.default_rng(6187).random((10700, 4), dtype="f4"), 5, axis=0)
        self.effects_draw = self.c.vertex_array(
            self.effects, [(self.c.buffer(seeds.tobytes()), "4f", "seed")]
        )
        for tex, _, _ in self.hero.values():
            tex.anisotropy = min(8.0, self.c.max_anisotropy)

    def motion(self, n, i):
        eye, aim, fov, roll, paint, release, u = super().motion(n, i)
        if i == 0:
            return eye, aim, fov, roll, paint, release, u
        right = route.axes(self.local_eye[2])[1][:, 0]
        up = np.array([0.0, 1.0, 0.0])
        direction = (-1.0) ** (i // 2)
        if shots[i]["focus"] in labels:
            # Glide around the face during the hold. Reserve the deeper bank for the flypast.
            sway = np.sin(2.0 * np.pi * u)
            eye = eye + right * 0.80 * sway + up * 0.26 * np.sin(np.pi * u)
            roll += direction * (2.5 * sway + 19.0 * np.sin(np.pi * release) ** 2)
        else:
            # One spatial helix per passage; the smooth envelope joins the original dolly at both ends.
            angle = direction * (2 * np.pi * route.ease(u) + 0.24)
            envelope = np.sin(np.pi * u) ** 1.35
            offset = right * (3.3 * np.cos(angle)) + up * (2.55 * np.sin(angle))
            eye = eye + offset * envelope
            aim = aim - offset * 0.20 * envelope
            roll += direction * envelope * (25.0 * np.sin(angle) + 12.0)
        return eye, aim, fov, roll, paint, release, u

    def frame(self, n, i, audit=False):
        if not audit:
            cue = score_light.cues(n)
            for shader in (self.sky, self.effects, self.stars):
                setu(shader, **cue)
        return super().frame(n, i, audit)


spec = importlib.util.spec_from_file_location("native_hero", prev / "native.py")
native = importlib.util.module_from_spec(spec)
spec.loader.exec_module(native)
f = CrescendoFlight(1920, 1080)
for i in (1, 6, 20, 27):
    s = shots[i]
    f.frame((s["first_frame"] + s["end_frame"]) // 2, i)
    f.read().resize((800, 450)).save(w / f"flight-{i}.jpg")
r = native.Recorder()
ctx = native.wire(f, r)
lib = native_library()

for i in [1, 3, 5, 6, 7, 9, 10, 11, 12, 13, 14, 15, 16, 17, 19, 20, 21, 23, 24, 25, 27]:
    dest = w / f"flight-{i:02}.mp4"
    if dest.exists():
        continue
    s = shots[i]
    r.buf.clear()
    for n in range(s["first_frame"], s["end_frame"]):
        f.frame(n, i)
        r.emit(9)
    cmd = w / f"track-{i}.bin"
    cmd.write_bytes(r.buf)
    temp = dest.with_suffix(".partial.mp4")
    temp.unlink(missing_ok=True)
    require_success(lib.playShot(bytes(cmd), bytes(temp), 1920, 1080, f.out.glo), "playShot")
    temp.replace(dest)
    print(i, flush=True)
