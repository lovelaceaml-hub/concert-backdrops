"""Render, finalize, and process-wait calls must run and be checked even under `python -O`.

`python -O` deletes assert statements together with any call inside them, so
`assert enc.endFilm() == 0` would neither finish the film nor notice a failure.
"""

import ast
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
PRODUCTION = ROOT / "production"
sys.path[:0] = [str(PRODUCTION), str(PRODUCTION / "FirstLight")]

import concert_runtime  # noqa: E402
import reel_paths  # noqa: E402

# Calls whose work or exit status must never live inside an assert.
SIDE_EFFECTS = {
    "startFilm",
    "submitFilmFrame",
    "endFilm",
    "playShot",
    "wait",
    "communicate",
    "run",
    "call",
    "check_call",
    "Popen",
    "render",
    "render_reels",
    "finish",
    "finalize",
    "replace",
    "rename",
    "unlink",
    "write",
}


def sources():
    return sorted(PRODUCTION.rglob("*.py"))


def call_name(node):
    func = node.func
    return func.attr if isinstance(func, ast.Attribute) else getattr(func, "id", None)


class AssertContractTests(unittest.TestCase):
    def test_no_side_effecting_call_inside_an_assert(self):
        found = []
        for path in sources():
            for node in ast.walk(ast.parse(path.read_text(), str(path))):
                if not isinstance(node, ast.Assert):
                    continue
                for call in ast.walk(node.test):
                    if isinstance(call, ast.Call) and call_name(call) in SIDE_EFFECTS:
                        found.append(f"{path.relative_to(ROOT)}:{node.lineno} {call_name(call)}()")
        self.assertEqual(found, [], "Move these calls out of assert and use require_success")

    def test_every_guard_user_imports_the_shared_guard(self):
        missing = []
        for path in sources():
            tree = ast.parse(path.read_text(), str(path))
            uses = {
                call_name(n)
                for n in ast.walk(tree)
                if isinstance(n, ast.Call) and call_name(n) in {"require_success", "RenderError"}
            }
            imported = {
                a.asname or a.name
                for n in ast.walk(tree)
                if isinstance(n, ast.ImportFrom) and n.module == "concert_runtime"
                for a in n.names
            }
            if path.name != "concert_runtime.py" and uses - imported:
                missing.append(f"{path.relative_to(ROOT)}: {sorted(uses - imported)}")
        self.assertEqual(missing, [])

    def test_guard_is_used_across_the_editions(self):
        editions = {
            path.relative_to(PRODUCTION).parts[0]
            for path in sources()
            if "require_success(" in path.read_text()
        }
        # Every edition that renders through the native writer or a decode pipe.
        self.assertGreaterEqual(len(editions), 15, sorted(editions))


class RequireSuccessTests(unittest.TestCase):
    def test_zero_passes_through(self):
        self.assertEqual(concert_runtime.require_success(0, "endFilm"), 0)

    def test_failed_statuses_raise_with_the_action(self):
        for status in (1, -3, -8, None):
            with self.subTest(status=status):
                with self.assertRaisesRegex(concert_runtime.RenderError, "endFilm failed"):
                    concert_runtime.require_success(status, "endFilm")

    def test_render_error_is_a_runtime_error(self):
        self.assertTrue(issubclass(concert_runtime.RenderError, RuntimeError))

    def test_optimized_python_still_calls_and_checks(self):
        script = f"""
import sys
sys.path.insert(0, {str(PRODUCTION)!r})
from concert_runtime import RenderError, require_success
assert False, "asserts must be stripped in this interpreter"

class Encoder:
    calls = []
    def startFilm(self, path, w, h):
        self.calls.append("start"); return 0
    def submitFilmFrame(self, texture):
        self.calls.append("frame"); return 0
    def endFilm(self):
        self.calls.append("end"); return -3

enc = Encoder()
require_success(enc.startFilm(b"x", 2, 2), "startFilm")
require_success(enc.submitFilmFrame(1), "submitFilmFrame")
try:
    require_success(enc.endFilm(), "endFilm")
except RenderError as error:
    print(",".join(enc.calls), error)
else:
    raise SystemExit("endFilm failure was not detected")
"""
        result = subprocess.run(
            [sys.executable, "-O", "-B", "-c", script], capture_output=True, text=True
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout.strip(), "start,frame,end endFilm failed with status -3")

    def test_optimized_python_detects_failed_process_wait(self):
        script = f"""
import subprocess, sys
sys.path.insert(0, {str(PRODUCTION)!r})
from concert_runtime import RenderError, require_success
proc = subprocess.Popen([sys.executable, "-c", "raise SystemExit(7)"])
try:
    require_success(proc.wait(), "Frame reader")
except RenderError as error:
    print(proc.returncode, error)
"""
        result = subprocess.run(
            [sys.executable, "-O", "-B", "-c", script], capture_output=True, text=True
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout.strip(), "7 Frame reader failed with status 7")


class ReelPathTests(unittest.TestCase):
    def test_explicit_work_dir_wins_over_default(self):
        with mock.patch.dict(os.environ, {"FIRST_LIGHT_REELS": "/tmp/explicit-reels"}):
            self.assertEqual(
                reel_paths.work_dir(reel_paths.ZION_OPENING_WORK), Path("/tmp/explicit-reels")
            )

    def test_default_used_when_unset_or_empty(self):
        for env in ({}, {"FIRST_LIGHT_REELS": ""}):
            with self.subTest(env=env), mock.patch.dict(os.environ, env, clear=True):
                self.assertEqual(
                    reel_paths.work_dir(reel_paths.FIRST_LIGHT_WORK), reel_paths.FIRST_LIGHT_WORK
                )

    def test_choir_reels_live_in_the_choir_folder(self):
        work = Path("/w")
        self.assertEqual(reel_paths.reel_path(work, 2), Path("/w/p02.mp4"))
        self.assertEqual(reel_paths.reel_path(work, 2, choir=True), Path("/w/choir/p02.mp4"))
        self.assertEqual(reel_paths.reel_frames(22), 13620 - 22 * 600)

    def test_render_and_finish_resolve_the_same_folder(self):
        """Each edition's render.py and finish.py pass the same default to work_dir()."""
        for edition in ("FirstLight", "ZionOpening"):
            defaults = {}
            for script in ("render.py", "finish.py"):
                tree = ast.parse((PRODUCTION / edition / script).read_text())
                calls = [
                    ast.unparse(n.args[0])
                    for n in ast.walk(tree)
                    if isinstance(n, ast.Call) and call_name(n) == "work_dir"
                ]
                self.assertEqual(len(calls), 1, f"{edition}/{script}")
                defaults[script] = calls[0]
                self.assertNotIn("/private/tmp", (PRODUCTION / edition / script).read_text())
            with self.subTest(edition=edition):
                self.assertEqual(defaults["render.py"], defaults["finish.py"])

    def test_choir_render_writes_where_finish_reads(self):
        """render_reels must send --choir-reels output to reel_path(..., choir=...)."""
        tree = ast.parse((PRODUCTION / "FirstLight" / "first_light_scene.py").read_text())
        render = next(
            n for n in ast.walk(tree) if isinstance(n, ast.FunctionDef) and n.name == "render_reels"
        )
        dests = [
            n.value
            for n in ast.walk(render)
            if isinstance(n, ast.Assign) and ast.unparse(n.targets[0]) == "dest"
        ]
        self.assertEqual(len(dests), 1)
        self.assertEqual(ast.unparse(dests[0]), "reel_path(work, idx, choir=args.choir_reels)")
        source = ast.unparse(render)
        self.assertIn("idx not in CHOIR_REELS", source)
        self.assertIn("tmp = dest.parent /", source)


class ReelSourceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import reel_delivery

        cls.reel_sources = staticmethod(reel_delivery.reel_sources)

    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.work = Path(folder.name)

    def test_first_light_takes_choir_reels_from_choir_folder(self):
        parts = self.reel_sources(self.work, reel_paths.CHOIR_REELS)
        self.assertEqual(len(parts), reel_paths.REELS)
        for i, part in enumerate(parts):
            folder = self.work / "choir" if i in reel_paths.CHOIR_REELS else self.work
            self.assertEqual(part, folder / f"p{i:02}.mp4")

    def test_no_choir_reels_reads_only_the_main_folder(self):
        parts = self.reel_sources(self.work)
        self.assertEqual(parts, [self.work / f"p{i:02}.mp4" for i in range(reel_paths.REELS)])

    def test_unused_choir_takes_are_not_silently_dropped(self):
        (self.work / "choir").mkdir()
        (self.work / "choir" / "p03.mp4").write_bytes(b"")
        with self.assertRaisesRegex(RuntimeError, r"p03\.mp4"):
            self.reel_sources(self.work)
        self.assertEqual(self.reel_sources(self.work, (3,))[3], self.work / "choir" / "p03.mp4")

    def test_temporary_renders_in_choir_folder_are_ignored(self):
        (self.work / "choir").mkdir()
        (self.work / "choir" / "rendering-3.mp4").write_bytes(b"")
        self.reel_sources(self.work)

    def test_choir_reels_outside_the_film_fail(self):
        with self.assertRaises(ValueError):
            self.reel_sources(self.work, (23,))


if __name__ == "__main__":
    unittest.main()
