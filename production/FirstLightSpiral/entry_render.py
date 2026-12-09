from pathlib import Path
import sys

sys.path.append(str(Path(__file__).resolve().parents[1]))
from concert_runtime import native_library, require_success

from flight import shots, Flight, out, prev
from importlib.util import spec_from_file_location, module_from_spec

spec = spec_from_file_location("spiral_native", prev / "native.py")
native = module_from_spec(spec)
spec.loader.exec_module(native)

f = Flight(1920, 1080)
track = native.Recorder()
context = native.wire(f, track)
lib = native_library()

for i in map(int, sys.argv[1:] or ["0"]):
    track.buf.clear()
    for n in range(shots[i]["first_frame"], shots[i]["end_frame"]):
        f.frame(n, i)
        track.emit(9)
    name = "entry-final" if i == 0 else f"retimed-{i:02}"
    p = out / (name + ".bin")
    p.write_bytes(track.buf)
    temp = out / (name + ".partial.mp4")
    temp.unlink(missing_ok=True)
    require_success(lib.playShot(bytes(p), bytes(temp), 1920, 1080, f.out.glo), "playShot")
    temp.replace(out / (name + ".mp4"))
    print(name, flush=True)
