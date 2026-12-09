"""Operational checks for the Almighty Royal, Procession and Finish sources.

Royal modules are imported in a fresh interpreter, since several editions share module
names ("deliver", "release"). Nothing here renders, encodes or reads media: ffmpeg and
ffprobe are replaced with stand-ins that write small files.
"""

import ast
import json
import shutil
import subprocess
import sys
import textwrap
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PROD = ROOT / "production"
ROYAL = PROD / "AlmightyRoyal"

PRELUDE = textwrap.dedent(
    """
    import json, os, sys, tempfile
    from pathlib import Path
    ROYAL = Path(__ROYAL__)
    sys.path.insert(0, str(ROYAL))
    """
).replace("__ROYAL__", repr(str(ROYAL)))


def run(body, *flags):
    """Run a snippet in isolated mode and return the JSON object it prints last."""
    proc = subprocess.run(
        [sys.executable, "-B", "-I", *flags, "-c", PRELUDE + textwrap.dedent(body)],
        capture_output=True,
        text=True,
        cwd=ROOT,
        timeout=120,
    )
    if proc.returncode:
        raise AssertionError(f"snippet failed:\n{proc.stderr}")
    return json.loads(proc.stdout.strip().splitlines()[-1])


def asserts_in(path, functions=None):
    """Line numbers of assert statements, optionally only inside the named functions."""
    tree = ast.parse(path.read_text())
    scopes = [tree]
    if functions:
        scopes = [
            node
            for node in ast.walk(tree)
            if isinstance(node, ast.FunctionDef) and node.name in functions
        ]
        missing = set(functions) - {node.name for node in scopes}
        if missing:
            raise AssertionError(f"{path.name} has no function {sorted(missing)}")
    return [n.lineno for scope in scopes for n in ast.walk(scope) if isinstance(n, ast.Assert)]


class DeliveryChecksSurviveOptimize(unittest.TestCase):
    def test_delivery_code_has_no_assert_statements(self):
        whole = [
            ROYAL / "deliver.py",
            ROYAL / "royal_release.py",
            ROYAL / "release_tools.py",
            ROYAL / "assemble_layers.py",
            ROYAL / "tides" / "release.py",
            ROYAL / "stride" / "release.py",
            PROD / "AlmightyFinish" / "verify.py",
        ]
        for path in whole:
            with self.subTest(path=path.name):
                self.assertEqual(asserts_in(path), [])
        gathering = ROYAL / "profile" / "gathering.py"
        self.assertEqual(asserts_in(gathering, {"conform", "_join"}), [])

    def test_failed_check_still_raises_under_python_optimize(self):
        result = run(
            """
            import release_tools
            try:
                release_tools.require(False, "checked")
            except release_tools.DeliveryError as error:
                print(json.dumps({"raised": str(error), "optimized": sys.flags.optimize}))
            """,
            "-O",
        )
        self.assertEqual(result, {"raised": "checked", "optimized": 1})

    def test_malformed_sample_fails_under_python_optimize(self):
        result = run(
            """
            import deliver, release_tools
            sample = Path(tempfile.mkdtemp()) / "bad.h264"
            sample.write_bytes(b"\\x00\\x00\\x00\\x09\\x65abc")  # claims 9 bytes, has 4
            try:
                deliver.hashes(sample, [{"pos": 0, "size": 8}])
                print(json.dumps({"raised": False}))
            except release_tools.DeliveryError:
                print(json.dumps({"raised": True}))
            """,
            "-O",
        )
        self.assertTrue(result["raised"])


class StagedPublishing(unittest.TestCase):
    def test_master_is_untouched_when_the_playback_copy_fails(self):
        result = run(
            """
            import deliver
            folder = Path(tempfile.mkdtemp())
            deliver.folder = folder
            deliver.master = folder / "master.mp4"
            deliver.playback = folder / "view.mp4"
            deliver.master.write_bytes(b"old master")
            deliver.playback.write_bytes(b"old view")

            def build_master(temp):
                temp.write_bytes(b"new master")
                return [], []

            def build_playback(source, temp):
                raise RuntimeError("transcode failed")

            deliver.build_master, deliver.build_playback = build_master, build_playback
            try:
                deliver.deliver()
            except RuntimeError:
                pass
            print(json.dumps({
                "master": deliver.master.read_text(),
                "view": deliver.playback.read_text(),
                "left": sorted(p.name for p in folder.iterdir()),
            }))
            """
        )
        self.assertEqual(result["master"], "old master")
        self.assertEqual(result["view"], "old view")
        self.assertEqual(result["left"], ["master.mp4", "view.mp4"])

    def test_master_and_playback_publish_together(self):
        result = run(
            """
            import deliver
            folder = Path(tempfile.mkdtemp())
            deliver.folder = folder
            deliver.master = folder / "master.mp4"
            deliver.playback = folder / "view.mp4"
            deliver.master.write_bytes(b"old master")
            deliver.audio = lambda path: b"aac"

            def build_master(temp):
                temp.write_bytes(b"new master")
                return [], []

            def build_playback(source, temp):
                temp.write_bytes(b"view of " + source.read_bytes())

            deliver.build_master, deliver.build_playback = build_master, build_playback
            deliver.deliver()
            print(json.dumps({
                "master": deliver.master.read_text(),
                "view": deliver.playback.read_text(),
                "left": sorted(p.name for p in folder.iterdir()),
            }))
            """
        )
        self.assertEqual(result["master"], "new master")
        self.assertEqual(result["view"], "view of new master")
        self.assertEqual(result["left"], ["master.mp4", "view.mp4"])

    def test_publish_rolls_back_when_a_later_rename_fails(self):
        result = run(
            """
            import release_tools
            folder = Path(tempfile.mkdtemp())
            first, second = folder / "a.mp4", folder / "b.mp4"
            first.write_bytes(b"old a")
            staged_a = release_tools.staging_path(first)
            staged_a.write_bytes(b"new a")
            staged_b = release_tools.staging_path(second)
            staged_b.write_bytes(b"new b")
            real = os.replace
            def replace(src, dst):
                if Path(dst) == second:
                    raise OSError("disk full")
                return real(src, dst)
            release_tools.os.replace = replace
            try:
                release_tools.publish([(staged_a, first), (staged_b, second)])
            except OSError:
                pass
            release_tools.os.replace = real
            print(json.dumps({
                "a": first.read_text(),
                "b_exists": second.exists(),
                "holding": [p.name for p in folder.iterdir() if p.name.startswith(".publish-")],
            }))
            """
        )
        self.assertEqual(result, {"a": "old a", "b_exists": False, "holding": []})

    def test_staged_output_is_removed_on_failure(self):
        result = run(
            """
            import release_tools
            folder = Path(tempfile.mkdtemp())
            dest = folder / "excerpt.mp4"
            dest.write_bytes(b"previous")
            try:
                with release_tools.staged(dest) as temp:
                    temp.write_bytes(b"trunc")
                    raise RuntimeError("ffmpeg stopped")
            except RuntimeError:
                pass
            with release_tools.staged(folder / "new.mp4") as temp:
                temp.write_bytes(b"complete")
            print(json.dumps({
                "dest": dest.read_text(),
                "new": (folder / "new.mp4").read_text(),
                "files": sorted(p.name for p in folder.iterdir()),
            }))
            """
        )
        self.assertEqual(result["dest"], "previous")
        self.assertEqual(result["new"], "complete")
        self.assertEqual(result["files"], ["excerpt.mp4", "new.mp4"])

    def test_tides_preview_is_cut_from_the_staged_film_not_published_alone(self):
        source = (ROYAL / "tides" / "release.py").read_text()
        conform = source[source.index("def conform(") : source.index("def _join(")]
        self.assertNotIn("tmp.replace(dest)", conform)
        self.assertIn("publish(outputs)", conform)
        self.assertLess(conform.index("preview,"), conform.index("publish(outputs)"))


class ImportsHaveNoSideEffects(unittest.TestCase):
    def test_importing_stride_release_runs_nothing(self):
        result = run(
            """
            import subprocess
            calls = []
            def refuse(*args, **kwargs):
                calls.append(args[0][0] if args and args[0] else "?")
                raise RuntimeError("no subprocess at import")
            subprocess.check_output = subprocess.run = subprocess.Popen = refuse
            sys.argv = ["test"]  # the old module read sys.argv[1] at import
            import importlib.util
            spec = importlib.util.spec_from_file_location("stride_release", ROYAL / "stride" / "release.py")
            module = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(module)
            print(json.dumps({"calls": calls, "entry": callable(module.release)}))
            """
        )
        self.assertEqual(result, {"calls": [], "entry": True})

    def test_importing_assemble_layers_and_verify_runs_nothing(self):
        result = run(
            """
            import subprocess
            calls = []
            def refuse(*args, **kwargs):
                calls.append(1)
                raise RuntimeError("no subprocess at import")
            subprocess.check_output = subprocess.run = subprocess.Popen = refuse
            sys.argv = ["test"]
            import importlib.util
            loaded = {}
            for name, path in [
                ("assemble_layers", ROYAL / "assemble_layers.py"),
                ("finish_verify", ROYAL.parent / "AlmightyFinish" / "verify.py"),
            ]:
                spec = importlib.util.spec_from_file_location(name, path)
                module = importlib.util.module_from_spec(spec)
                spec.loader.exec_module(module)
                loaded[name] = callable(module.main)
            print(json.dumps({"calls": calls, "loaded": loaded}))
            """
        )
        self.assertEqual(
            result, {"calls": [], "loaded": {"assemble_layers": True, "finish_verify": True}}
        )

    def test_tides_release_resolves_even_when_stride_release_is_cached(self):
        result = run(
            """
            sys.argv = ["test"]
            sys.path.insert(0, str(ROYAL / "stride"))
            import release  # stride/release.py claims the shared name first
            import release_tools
            tides = release_tools.tides_release()
            other = release_tools.tides_release()
            print(json.dumps({
                "cached": Path(release.__file__).parent.name,
                "loaded": Path(tides.__file__).parent.name,
                "conform": callable(getattr(tides, "conform", None)),
                "private": tides is not other,
            }))
            """
        )
        self.assertEqual(
            result, {"cached": "stride", "loaded": "tides", "conform": True, "private": True}
        )

    def test_callers_do_not_import_release_by_name(self):
        for path in [
            ROYAL / "cavalcade" / "film.py",
            ROYAL / "tides" / "confluence.py",
            ROYAL / "profile" / "march.py",
        ]:
            with self.subTest(path=path.name):
                names = [
                    alias.name
                    for node in ast.walk(ast.parse(path.read_text()))
                    if isinstance(node, ast.Import)
                    for alias in node.names
                ]
                self.assertNotIn("release", names)
                self.assertIn("tides_release()", path.read_text())


class RoyalAssetPaths(unittest.TestCase):
    def test_passes_are_read_where_they_are_rendered(self):
        for script, name in [
            ("registered.py", '"native-"'),
            ("royal_take.py", '"coronation.mp4"'),
            ("occlusion.py", '"matte.mp4"'),
        ]:
            with self.subTest(script=script):
                text = (ROYAL / script).read_text()
                line = next(row for row in text.splitlines() if name in row)
                self.assertIn('work / "grand"', line)
        result = run(
            """
            import assemble_layers, release_tools
            work = Path(tempfile.mkdtemp())
            flat = [p.parent.name for p, a, b in assemble_layers.pass_sources(release_tools.render_folder(work))]
            (work / "grand").mkdir()
            (work / "grand" / "coronation.mp4").write_bytes(b"")
            sources = assemble_layers.pass_sources(release_tools.render_folder(work))
            print(json.dumps({
                "flat": sorted(set(flat)) == [work.name],
                "folders": sorted({p.parent.name for p, a, b in sources}),
                "last": sources[-1][0].name,
                "frames": sum(b - a for p, a, b in sources),
            }))
            """
        )
        self.assertEqual(
            result, {"flat": True, "folders": ["grand"], "last": "coronation.mp4", "frames": 1927}
        )

    def test_each_pass_length_is_checked_before_joining(self):
        result = run(
            """
            import assemble_layers, release_tools
            work = Path(tempfile.mkdtemp())
            sources = assemble_layers.pass_sources(work)
            for path, a, b in sources:
                path.write_bytes(b"")
            lengths = {path: b - a for path, a, b in sources}
            assemble_layers.check_lengths(sources, lengths.get)
            # One pass a frame short and the next a frame long keeps the total but shifts inserts.
            lengths[sources[1][0]] -= 1
            lengths[sources[2][0]] += 1
            try:
                assemble_layers.check_lengths(sources, lengths.get)
                print(json.dumps({"raised": None}))
            except release_tools.DeliveryError as error:
                print(json.dumps({"raised": str(error)}))
            """
        )
        self.assertIn("native-bearers.mp4 has 260 frames, expected 261", result["raised"])

    def test_conform_reads_assets_from_one_folder(self):
        text = (ROYAL / "conform.m").read_text()
        self.assertIn('getenv("S11_ASSETS")', text)
        self.assertIn('@"grand/matte.mp4"', text)
        for art in ("earth.rgba", "mark.rgba", "cardtype.rgba"):
            self.assertIn(f'artwork(device, dir, @"{art}"', text)

    def test_readme_records_layout_and_commands(self):
        text = (ROYAL / "README.md").read_text()
        for needle in ("S11_ASSETS", "S11_MARCH_ONLY", "S11_CODA_ONLY", "xcrun clang"):
            self.assertIn(needle, text)
        self.assertIn("WORK/grand", text)


class NativeFinishers(unittest.TestCase):
    FILES = [
        ROYAL / "conform.m",
        PROD / "AlmightyProcession" / "conform.m",
        PROD / "AlmightyFinish" / "finish.m",
    ]

    def test_matte_is_read_before_the_playback_skip(self):
        text = (ROYAL / "conform.m").read_text()
        read = text.index("silhouette = [maskOutput copyNextSampleBuffer]")
        skip = text.index("if (playback && (frame % 2))")
        self.assertLess(read, skip)
        skip_block = text[skip : text.index("continue;", skip)]
        self.assertIn("CFRelease(silhouette)", skip_block)
        self.assertIn("Unexpected extra matte frames", text)

    def test_failures_cancel_and_remove_partial_output(self):
        for path in self.FILES:
            with self.subTest(path=path.parent.name):
                text = path.read_text()
                self.assertIn("[openWriter cancelWriting]", text)
                self.assertIn("removeItemAtURL:openWriter.outputURL", text)
                self.assertIn("openWriter = writer;", text)
                main = text[text.index("int main(") :]
                self.assertNotIn("return 1;", main)

    @unittest.skipUnless(shutil.which("xcrun"), "Xcode command line tools not installed")
    def test_native_finishers_compile(self):
        for path in self.FILES:
            with self.subTest(path=path.parent.name):
                proc = subprocess.run(
                    ["xcrun", "clang", "-fobjc-arc", "-fsyntax-only", "-Wall"]
                    + ["-Wno-deprecated-declarations", str(path)],
                    capture_output=True,
                    text=True,
                    timeout=120,
                )
                self.assertEqual(proc.returncode, 0, proc.stderr)


class ProcessionSources(unittest.TestCase):
    def test_flags_cycle_over_the_texture_layers(self):
        text = (PROD / "AlmightyProcession" / "scene.py").read_text()
        self.assertNotIn("len(proc.FLAGS)", text)
        self.assertIn("self.flag_layers = len(layers)", text)
        self.assertIn("count=float(self.flag_layers)", text)

    def test_inserts_and_map_are_staged_then_renamed(self):
        text = (PROD / "AlmightyProcession" / "scene.py").read_text()
        main = text[text.index("def main(") :]
        self.assertIn("enc.startFilm(bytes(staged)", main)
        self.assertIn("lookup.tofile(staged_map)", main)
        picture = main.index("staged.replace(dest)")
        self.assertLess(picture, main.index("staged_map.replace(dest_map)"))

    def test_cast_cache_is_written_atomically(self):
        text = (PROD / "AlmightyProcession" / "source.py").read_text()
        calls = [
            node
            for node in ast.walk(ast.parse(text))
            if isinstance(node, ast.Call) and getattr(node.func, "attr", "") == "savez"
        ]
        self.assertEqual([ast.unparse(c.args[0]) for c in calls], ["out"])
        self.assertIn("staged.replace(path)", text)


if __name__ == "__main__":
    unittest.main()
