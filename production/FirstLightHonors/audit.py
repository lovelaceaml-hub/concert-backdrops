"""Count catalog pieces with sustained, unobstructed screen time in the moving galleries."""

from score import bykey
import moderngl as gl
import json
import numpy as np
from film import Honors, cuts, floors, here, offset, setu, work


class Inspection(Honors):
    def __init__(self):
        super().__init__(480, 270)
        self.calls = []

    def record(self, key, m, phase=2, gain=1, stars=True):
        if phase > 0.96:
            self.calls.append((key, m))

    def measure(self):
        from relief import build

        c = self.c
        program = c.program(
            vertex_shader=(here / "relief.vert").read_text(),
            fragment_shader="#version 330\nin vec2 uv;in float metal;uniform sampler2D skin;uniform float code;out vec4 color;void main(){if(metal<.5 && texture(skin,uv).a<.42)discard;color=vec4(code,0,0,1);}",
        )
        meshes = {}
        for key in floors[:offset]:
            g, *_ = build(key)
            meshes[key] = c.vertex_array(
                program, [(c.buffer(g.tobytes()), "3f 2f f", "pos", "tc", "edge")]
            )
        test = c.framebuffer([c.texture((480, 270), 4)], c.depth_renderbuffer((480, 270)))
        longest = {k: 0 for k in floors[:offset]}
        peak = {k: 0 for k in longest}
        for i, (a, b, key, ids) in enumerate(cuts):
            if key != "gallery":
                continue
            current = {k: 0 for k in ids}
            for n in range(a, b, 12):
                self.calls = []
                self.frame(n, i)
                test.use()
                test.depth_mask = True
                test.clear(0, 0, 0, 1, depth=1)
                c.disable(gl.BLEND)
                c.enable(gl.DEPTH_TEST)
                for k, m in self.calls:
                    self.archive[k][0].use(0)
                    setu(program, vp=self.vp, model=m, code=(1 + floors.index(k)) / 255.0, skin=0)
                    meshes[k].render()
                pixels = np.frombuffer(test.read(components=1, alignment=1), "u1")
                counts = np.bincount(pixels, minlength=256)
                for k in ids:
                    count = int(counts[1 + floors.index(k)])
                    current[k] = current[k] + 12 if count >= 150 else 0
                    longest[k] = max(longest[k], current[k])
                    peak[k] = max(peak[k], count)
        report = {
            k: {
                "seconds": round(longest[k] / 60, 2),
                "peak_pixels_at_480x270": peak[k],
                "record": bykey[k]["url"],
            }
            for k in longest
        }
        dest = work / "exposure.json"
        dest.write_text(json.dumps(report, indent=1))
        print(
            "Sustained gallery objects",
            sum(v >= 36 for v in longest.values()),
            "of",
            len(longest),
            "with at least 600 full-resolution pixels x4 and 0.6s.",
            flush=True,
        )


if __name__ == "__main__":
    Inspection().measure()
