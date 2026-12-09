"""Prepare the animation tracks once, then submit each full-resolution reel at background priority."""

from pathlib import Path
import sys

sys.path.append(str(Path(__file__).resolve().parents[1]))
from concert_runtime import native_library

import moderngl as gl
import os, struct, subprocess as sp

# Other editions load this file only for Recorder and wire while their own film.py is
# cached as "film". Constellations' film is imported in main() so loading never depends on it.

header = struct.Struct("=4i").pack
floats = [None] + [struct.Struct("=" + str(n) + "f").pack for n in range(1, 5)]
packint = struct.Struct("=i").pack


class Recorder:
    def __init__(self):
        self.buf = bytearray()
        self.memo = {}

    def emit(self, op, a=0, b=0, d=0, data=b""):
        self.buf.extend(header(op, a, b, d) + data)

    def enable(self, mask):
        self.caps(mask, 1)

    def disable(self, mask):
        self.caps(mask, 0)

    def caps(self, mask, on):
        for bit, real in [(gl.DEPTH_TEST, 2929), (gl.BLEND, 3042), (gl.PROGRAM_POINT_SIZE, 34370)]:
            if mask & bit:
                self.emit(6, real, on)

    @property
    def blend_func(self):
        return None

    @blend_func.setter
    def blend_func(self, v):
        self.emit(7, *v)


class Item:
    def __init__(self, obj, rec):
        self.obj = obj
        self.glo = obj.glo
        self.rec = rec


class Target(Item):
    def use(self):
        self.rec.emit(1, self.glo, *self.obj.size)

    def clear(self, *args, **kwargs):
        self.rec.emit(5)

    @property
    def depth_mask(self):
        return True

    @depth_mask.setter
    def depth_mask(self, v):
        self.rec.emit(4, int(v))


class Tex(Item):
    def use(self, unit):
        self.rec.emit(2, self.glo, unit)

    def build_mipmaps(self):
        self.rec.emit(3, self.glo)


class Draw(Item):
    def render(self, mode=gl.TRIANGLES):
        self.rec.emit(8, self.glo, mode, self.obj.program.glo, packint(self.obj.vertices))


class U:
    def __init__(self, p, name):
        self.p = p
        self.id = p.obj[name].location
        self.integer = p.obj[name].gl_type in (35678, 5124)

    @property
    def value(self):
        return None

    @value.setter
    def value(self, v):
        if self.integer:
            self.p.rec.emit(10, self.p.glo, self.id, int(v))
            return
        v = v if isinstance(v, tuple) else (v,)
        self.p.rec.emit(10 + len(v), self.p.glo, self.id, 0, floats[len(v)](*v))

    def write(self, v):
        self.p.rec.emit(15, self.p.glo, self.id, 0, memoryview(v).tobytes())


class Program(Item):
    def __init__(self, obj, rec):
        super().__init__(obj, rec)
        self.uniform = {n: U(self, n) for n in obj if isinstance(obj[n], gl.Uniform)}

    def __contains__(self, n):
        return n in self.uniform

    def __getitem__(self, n):
        return self.uniform[n]

    def __setitem__(self, n, v):
        self.uniform[n].value = v


def wire(f, r):
    keep = f.c

    def wrap(obj):
        for cls, proxy in [
            (gl.Framebuffer, Target),
            (gl.Texture, Tex),
            (gl.VertexArray, Draw),
            (gl.Program, Program),
        ]:
            if isinstance(obj, cls):
                return proxy(obj, r)
        if isinstance(obj, tuple):
            return tuple(map(wrap, obj))
        if isinstance(obj, list):
            return list(map(wrap, obj))
        if isinstance(obj, dict):
            return {k: wrap(v) for k, v in obj.items()}
        return obj

    for name in [
        "skybuf",
        "sky",
        "earth",
        "skyq",
        "scene",
        "skytex",
        "blit",
        "bq2",
        "stars",
        "groups",
        "arc",
        "hero",
        "dust",
        "field",
        "rel",
        "hdr",
        "out",
        "grade2",
        "gradeq",
        *getattr(f, "extra_resources", ()),
    ]:
        setattr(f, name, wrap(getattr(f, name)))
    f.c = r
    f.cards.C = r
    f.cards.g = wrap(f.cards.g)
    f.cards.p = wrap(f.cards.p)
    f.cards.q = wrap(f.cards.q)
    return keep


def main(film_type=None, output=None):
    import film

    film_type = film.Constellations if film_type is None else film_type
    output = film.out if output is None else output
    shots = film.shots
    test = "--test" in sys.argv
    w, h = (960, 540) if test else (1920, 1080)
    f = film_type(w, h)
    r = Recorder()
    # Keep the live context for the whole recording and playback session.
    _context = wire(f, r)
    todo = []
    first = getattr(f, "review_shots", (5, 6, 28))
    order = list(first) + [i for i in range(len(shots)) if i not in first]
    for i in [5] if test else order:
        p = output / ("native-test.mp4" if test else f"shot-{i:02}.mp4")
        if p.exists() and not test:
            continue
        script = output / f"replay-{i:02}.bin"
        sh = shots[i]
        r.buf.clear()
        for n in range(sh["first_frame"], sh["end_frame"], 2 if test else 1):
            f.frame(n, i)
            r.emit(9)
        script.write_bytes(r.buf)
        todo.append((script, p, i))
    # The resource setup and uniform track preparation above do not render pictures.
    # The heavy GPU and encoder pass below runs with both requested low-priority controls.
    if not test:
        sp.run(["taskpolicy", "-b", "-p", str(os.getpid())], check=True)
        os.nice(19)
    lib = native_library()

    print("Prepared", len(todo), "GPU camera tracks.", flush=True)
    for script, p, i in todo:
        if p.exists() and not test:
            continue
        temp = p.with_suffix(".native.partial.mp4")
        temp.unlink(missing_ok=True)
        result = lib.playShot(bytes(script), bytes(temp), w, h, f.out.glo)
        assert result == 0, result
        temp.replace(p)
        print(i, p.name, flush=True)


if __name__ == "__main__":
    main()
