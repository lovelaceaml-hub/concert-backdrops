"""Import editions the way their entry points do and check that shared module names resolve.

Each case runs in a fresh interpreter because the failures depend on what an entry point has
already cached in sys.modules ("film", "deliver") and on the order of sys.path entries.
Nothing here renders, encodes or reads media.
"""

import json
import subprocess
import sys
import textwrap
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PROD = ROOT / "production"

PRELUDE = textwrap.dedent(
    """
    import importlib.util, json, sys, types
    from pathlib import Path

    PROD = Path(__PROD__)
    sys.path.append(str(PROD))

    try:
        import moderngl  # noqa: F401
    except ModuleNotFoundError:
        # The recorder only needs enum values and class identities at import time.
        gl = types.ModuleType("moderngl")
        for i, name in enumerate(["DEPTH_TEST", "BLEND", "PROGRAM_POINT_SIZE", "TRIANGLES"]):
            setattr(gl, name, 1 << i)
        for name in ["Framebuffer", "Texture", "VertexArray", "Program", "Uniform"]:
            setattr(gl, name, type(name, (), {}))
        sys.modules["moderngl"] = gl


    def load(name, path):
        spec = importlib.util.spec_from_file_location(name, path)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        return module


    def where(module):
        return str(Path(module.__file__).resolve().relative_to(PROD))
    """
).replace("__PROD__", repr(str(PROD)))


def run(body):
    """Run a snippet in isolated mode and return the JSON object it prints last."""
    proc = subprocess.run(
        [sys.executable, "-B", "-I", "-c", PRELUDE + textwrap.dedent(body)],
        capture_output=True,
        text=True,
        cwd=ROOT,
        timeout=120,
    )
    if proc.returncode:
        raise AssertionError(f"import failed:\n{proc.stderr}")
    return json.loads(proc.stdout.strip().splitlines()[-1])


class ConstellationsRecorderTests(unittest.TestCase):
    def test_loads_while_another_editions_film_is_cached(self):
        # FirstLightHome/world_awards.py caches Honors' film.py, which has no
        # Constellations, out or shots, then loads this recorder by path.
        result = run(
            """
            honors = types.ModuleType("film")
            honors.Honors = type("Honors", (), {})
            sys.modules["film"] = honors
            native = load("honors_recorder", PROD / "FirstLightConstellations/native.py")
            rec = native.Recorder()
            rec.emit(9)
            import inspect
            defaults = [p.default for p in inspect.signature(native.main).parameters.values()]
            print(json.dumps({
                "film_untouched": sys.modules["film"] is honors,
                "api": all(hasattr(native, n) for n in ["Recorder", "wire", "main"]),
                "bytes": len(rec.buf),
                "defaults": defaults,
            }))
            """
        )
        self.assertTrue(result["film_untouched"])
        self.assertTrue(result["api"])
        self.assertEqual(result["bytes"], 16)
        self.assertEqual(result["defaults"], [None, None])

    def test_every_by_path_loader_can_load_it(self):
        # Names used by Home/awards.py, Home/world_awards.py, Crescendo, Jerusalem and Spiral.
        result = run(
            """
            sys.modules["film"] = types.ModuleType("film")
            names = ["engraving_recorder", "honors_recorder", "native_hero", "spiral_native"]
            for name in names:
                load(name, PROD / "FirstLightConstellations/native.py")
            print(json.dumps({"loaded": len(names)}))
            """
        )
        self.assertEqual(result["loaded"], 4)


class DeliverNameTests(unittest.TestCase):
    def test_constellations_finish_uses_awardflight_deliver(self):
        result = run(
            """
            sys.path.insert(0, str(PROD / "FirstLightConstellations"))
            import finish
            print(json.dumps({
                "deliver": where(finish.deliver),
                "audio": callable(getattr(finish.deliver, "audio", None)),
                "cached": "deliver" in sys.modules,
            }))
            """
        )
        self.assertEqual(result["deliver"], "FirstLightAwardFlight/deliver.py")
        self.assertTrue(result["audio"])
        self.assertFalse(result["cached"], "AwardFlight's deliver must not claim the name")

    def test_home_delivery_chain_keeps_both_deliver_modules(self):
        # Home/deliver_procession.py, deliver_radiance.py and deliver_spectrum.py start here:
        # Home's deliver -> Jerusalem's -> Spiral's -> Constellations/finish.py.
        result = run(
            """
            try:
                import PIL  # noqa: F401
            except ModuleNotFoundError:
                print(json.dumps({"skip": "Pillow is not installed"}))
                raise SystemExit
            sys.path.insert(0, str(PROD / "FirstLightHome"))
            import deliver
            import finish
            print(json.dumps({
                "home": where(deliver),
                "cached": where(sys.modules["deliver"]),
                "edit": where(deliver.edit),
                "edit_deliver": where(deliver.edit.deliver),
            }))
            """
        )
        if "skip" in result:
            self.skipTest(result["skip"])
        self.assertEqual(result["home"], "FirstLightHome/deliver.py")
        self.assertEqual(result["cached"], "FirstLightHome/deliver.py")
        self.assertEqual(result["edit"], "FirstLightConstellations/finish.py")
        self.assertEqual(result["edit_deliver"], "FirstLightAwardFlight/deliver.py")

    def test_orbit_finish_sets_its_own_path(self):
        # Before, deliver, picture_hash and splice resolved only because film's imports
        # had put FirstLightAwardFlight on sys.path. A bare film proves finish no longer needs that.
        result = run(
            """
            orbit = PROD / "FirstLightOrbit"
            sys.path.insert(0, str(orbit))
            film = types.ModuleType("film")
            film.timeline, film.orchestra, film.work = [], [], Path("/nonexistent/orbit")
            sys.modules["film"] = film
            import finish
            print(json.dumps({
                "finish": where(finish),
                "modules": [where(sys.modules[n]) for n in ["deliver", "picture_hash", "splice"]],
            }))
            """
        )
        self.assertEqual(result["finish"], "FirstLightOrbit/finish.py")
        self.assertEqual(
            result["modules"],
            [
                "FirstLightAwardFlight/deliver.py",
                "FirstLightAwardFlight/picture_hash.py",
                "FirstLightAwardFlight/splice.py",
            ],
        )


if __name__ == "__main__":
    unittest.main()
