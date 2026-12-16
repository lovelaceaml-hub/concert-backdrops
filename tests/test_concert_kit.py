"""Regression tests for the concert kit (tools/kit): the people scan, input fingerprints and resume, failed recording
downloads, decode failures, the Blender mirrors, side-by-side workers and the finish provenance check.

The shell tests copy the kit into a scratch checkout and run it with stand-ins (a fake ModernGL renderer made from
ffmpeg's test pattern, a ready-marked kit cache), so nothing here renders a song, reads a secret or uses the network.
"""
from __future__ import annotations

import hashlib
import importlib.util
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import textwrap
import time
import unittest
from unittest.mock import patch

REPOSITORY = Path(__file__).resolve().parents[1]
KIT_DIR = REPOSITORY / "tools/kit"
HAS_FFMPEG = bool(shutil.which("ffmpeg") and shutil.which("ffprobe"))


def load_kit():
    spec = importlib.util.spec_from_file_location("concert_kit_tool", KIT_DIR / "kit.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


kit = load_kit()


def write(path: Path, text: str) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(textwrap.dedent(text))
    return path


class FontPinTests(unittest.TestCase):
    def test_portable_kit_matches_npm_lock(self):
        import runpy
        pins = runpy.run_path(str(KIT_DIR / "font_sources.py"))
        lock = json.loads((REPOSITORY / "package-lock.json").read_text())["packages"]
        self.assertEqual(set(pins["PACKAGES"]), {name.split("/")[-1] for name in lock if name.startswith("node_modules/@fontsource/")})
        for family, integrity in pins["PACKAGES"].items():
            package = lock[f"node_modules/@fontsource/{family}"]
            self.assertEqual((package["version"], package["integrity"]), (pins["VERSION"], integrity))


class ScratchRoot(unittest.TestCase):
    """A scratch checkout that kit.py reads instead of the repository."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name).resolve()
        (self.root / "tools/kit").mkdir(parents=True)
        self.songs = {}
        patch.object(kit, "ROOT", self.root).start()
        patch.object(kit, "KIT", self.root / "tools/kit").start()
        self.addCleanup(patch.stopall)

    def song(self, key: str, **settings):
        self.songs[key] = settings
        (self.root / "tools/kit/songs.json").write_text(json.dumps(self.songs))


# --------------------------------------------------------------------------------------------------- people scan
class PeopleScanTests(ScratchRoot):
    def setUp(self):
        super().setUp()
        write(self.root / "engine/p3d/__init__.py", "from .api import lin\n")
        write(self.root / "engine/p3d/api.py", "def lin(a, b, t):\n    return a + (b - a) * t\n")
        write(self.root / "engine/p3d/words.py", "TEXT = 'light'\n")
        write(self.root / "engine/p3d/body.py", "class Body: ...\n")
        write(self.root / "engine/p3d/pairs.py", "from . import actor as act\nfrom .body import Body\n")
        write(self.root / "engine/p3d/motion.py", "from .gestures import HAND_POSES\n")
        write(self.root / "engine/p3d/gestures.py", "HAND_POSES = {}\n")

    def scan(self, source: str, num: str = "05") -> tuple[int, str]:
        write(self.root / f"engine/songs/s{num}x.py", source)
        self.song(num, engine="p3d", seconds=10, render=f"{{py}} engine/songs/s{num}x.py --range {{start}} {{end}}")
        import contextlib
        import io
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            rc = kit.cmd_scan(num)
        return rc, out.getvalue()

    def assertPeople(self, source: str, module: str):
        rc, out = self.scan(source)
        self.assertEqual(rc, 1, out)
        self.assertIn(f"loads a people module ({module})", out)

    def test_from_package_import_names_the_people_module(self):
        # the way engine/songs/master_peace.py and master_astra.py load them, which the old pattern missed
        self.assertPeople("from p3d import pairs\n", "pairs")
        self.assertPeople("def scene():\n    from p3d import lin, acting as A\n    return A\n", "acting")
        self.assertPeople("from p3d import (\n    lin,\n    crowd,\n)\n", "crowd")
        self.assertPeople("import p3d.crowd as C\n", "crowd")
        self.assertPeople("from p3d.body import Body\n", "body")

    def test_a_module_that_loads_people_is_followed(self):
        # p3d.motion is not a people module itself, but it loads the hand poses
        rc, out = self.scan("from p3d import motion\n")
        self.assertEqual(rc, 1, out)
        self.assertIn("engine/p3d/motion.py:1 loads a people module (gestures)", out)

    def test_a_file_python_cannot_parse_is_still_scanned(self):
        self.assertPeople("from p3d import lin, pairs\nthis is not python (\n", "pairs")

    def test_clean_film_passes_and_docstrings_are_not_imports(self):
        rc, out = self.scan('"""Usage:\n    from p3d import acting   (not here)\n"""\nfrom p3d import lin, words\n')
        self.assertEqual(rc, 0, out)
        self.assertIn("engine/p3d/words.py", out)        # followed into the package
        self.assertIn("SCAN PASS", out)

    def test_songs_ten_and_eleven_may_have_people(self):
        rc, out = self.scan("from p3d import pairs\n", num="10")
        self.assertEqual(rc, 0, out)

    def test_the_real_master_scripts_are_read_as_loading_pairs_and_acting(self):
        for name in ("master_peace.py", "master_astra.py"):
            path = REPOSITORY / "engine/songs" / name
            if not path.is_file():
                continue
            found = {d for _, d, _ in kit.imports_in(path.read_text())}
            self.assertIn("p3d.pairs", found, name)


# ------------------------------------------------------------------------------------------------- fingerprints
class FingerprintTests(ScratchRoot):
    def setUp(self):
        super().setUp()
        write(self.root / "engine/song.py", "X = 1\n")
        (self.root / "assets/earth").mkdir(parents=True)
        (self.root / "assets/earth/land.png").write_bytes(b"land v1")

    def fp(self, *paths, content=()):
        return kit.fingerprint("text", list(paths) or ["engine", "assets"], list(content))

    def test_data_and_pictures_count_not_only_python(self):
        before = self.fp()
        (self.root / "assets/earth/land.png").write_bytes(b"land v2")
        self.assertNotEqual(before, self.fp())

    def test_caches_made_by_running_do_not_restart_a_part(self):
        before = self.fp()
        (self.root / "engine/__pycache__").mkdir()
        (self.root / "engine/__pycache__/song.cpython-313.pyc").write_bytes(b"cache")
        (self.root / "engine/render.log").write_text("log")
        (self.root / "engine/.DS_Store").write_bytes(b"x")
        self.assertEqual(before, self.fp())

    def test_same_inputs_give_the_same_hash_in_another_checkout(self):
        before = self.fp()
        with tempfile.TemporaryDirectory() as other:
            other = Path(other).resolve()
            shutil.copytree(self.root / "engine", other / "engine")
            shutil.copytree(self.root / "assets", other / "assets")
            with patch.object(kit, "ROOT", other):
                self.assertEqual(before, self.fp())

    def test_a_missing_path_counts_and_its_arrival_changes_the_hash(self):
        before = self.fp("engine", "project-docs/plan.json")
        write(self.root / "project-docs/plan.json", "{}")
        self.assertNotEqual(before, self.fp("engine", "project-docs/plan.json"))

    def test_recording_counts_by_its_bytes_wherever_it_is(self):
        a = self.root / "work/src/s09.audio"
        b = Path(self.tmp.name) / "elsewhere/recording.wav"
        for p in (a, b):
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_bytes(b"the same recording")
        self.assertEqual(self.fp(content=[str(a)]), self.fp(content=[str(b)]))
        b.write_bytes(b"another recording")
        self.assertNotEqual(self.fp(content=[str(a)]), self.fp(content=[str(b)]))
        with self.assertRaises(FileNotFoundError):
            self.fp(content=[str(self.root / "work/src/missing.audio")])

    def test_the_version_tag_invalidates_older_python_only_stamps(self):
        self.assertTrue(kit.FINGERPRINT_VERSION.endswith("-2"))


# ------------------------------------------------------------------------------------------------------- slices
class SliceTests(ScratchRoot):
    def test_slices_must_cover_the_film_exactly_once(self):
        v = {"key": "09", "total": 3567, "seconds": 59.452, "fps": 60, "request": "r.json",
             "slices": [[0, 900], [900, 1800], [1800, 2670], [2670, 3567]]}
        self.assertEqual(kit.parts(v)[-1], (2670, 3567))
        for bad in ([[0, 900], [901, 3567]], [[0, 900], [800, 3567]], [[0, 900], [900, 3000]], [[5, 3567]]):
            with self.subTest(bad=bad), self.assertRaises(SystemExit):
                kit.parts(dict(v, slices=bad))

    def test_the_real_song_list_still_passes(self):
        reg = json.loads((REPOSITORY / "tools/kit/songs.json").read_text())
        for key, s in reg.items():
            if isinstance(s, dict) and s.get("slices"):
                total = round(float(s["seconds"]) * int(s["fps"]))
                kit.parts({"key": key, "total": total, "seconds": s["seconds"], "fps": s["fps"], "request": "r",
                           "slices": s["slices"]})


# ------------------------------------------------------------------------------------------------------ decoding
@unittest.skipUnless(HAS_FFMPEG, "ffmpeg is not installed")
class DecodeTests(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp)

    def ffmpeg(self, *args):
        subprocess.run(["ffmpeg", "-v", "error", "-y", *args], check=True)

    def test_a_cut_off_picture_fails_the_frame_checks(self):
        good = self.tmp / "good.mp4"
        self.ffmpeg("-f", "lavfi", "-i", "testsrc2=size=320x180:rate=60", "-frames:v", "240", "-c:v", "libx264",
                    "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(good))
        import contextlib
        import io
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            self.assertEqual(kit.cmd_frames(str(good), "60"), 0, out.getvalue())
        cut = self.tmp / "cut.mp4"
        data = good.read_bytes()
        cut.write_bytes(data[: len(data) * 2 // 3])
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            self.assertEqual(kit.cmd_frames(str(cut), "60"), 1)
        self.assertIn("FRAMES FAIL", out.getvalue())
        self.assertNotIn("SEAMS PASS FROZEN PASS FLASH PASS", out.getvalue())

    def test_a_recording_that_will_not_decode_is_not_counted_as_unclipped(self):
        tone = self.tmp / "tone.wav"
        self.ffmpeg("-f", "lavfi", "-i", "sine=frequency=440:duration=1", "-af", "volume=0.3", str(tone))
        self.assertEqual(kit.clipped_runs(str(tone)), 0)
        junk = self.tmp / "junk.wav"
        junk.write_bytes(b"RIFF" + os.urandom(4000))
        with self.assertRaises(kit.DecodeError):
            kit.clipped_runs(str(junk))
        with self.assertRaises(kit.DecodeError):
            list(kit.gray_frames(str(self.tmp / "missing.mp4")))


# --------------------------------------------------------------------------------------------- the shell scripts
class ShellKit(unittest.TestCase):
    """A scratch checkout holding a copy of the kit (its ROOT is the scratch folder) and a ready-marked kit cache."""

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp()).resolve()
        self.addCleanup(shutil.rmtree, self.tmp, True)
        self.root = self.tmp / "checkout"
        shutil.copytree(KIT_DIR, self.root / "tools/kit", ignore=shutil.ignore_patterns("__pycache__"))
        (self.root / "infra").mkdir(parents=True)
        shutil.copy(REPOSITORY / "infra/toolchain.lock.json", self.root / "infra")
        write(self.root / "fonts/jost-latin-500-normal.ttf", "font")
        cache = self.tmp / "cache"
        cache.mkdir()
        (cache / "READY").write_text("test")
        blender = self.tmp / "blender"
        blender.write_text("#!/bin/sh\necho 'Blender 0.0.0'\n")
        blender.chmod(0o755)
        self.env = {k: v for k, v in os.environ.items() if not k.startswith(("GOOGLE_DRIVE", "KIT_", "BLENDER"))}
        self.env.update(KIT_CACHE=str(cache), KIT_PY=sys.executable, BLENDER=str(blender))

    def bash(self, script: str, check: bool = False, **env) -> subprocess.CompletedProcess:
        e = dict(self.env, **{k: str(v) for k, v in env.items()})
        r = subprocess.run(["bash", "-c", f'source "{self.root}/tools/kit/lib.sh"\n{script}'], env=e,
                           capture_output=True, text=True, timeout=300)
        if check:
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        return r

    def run_kit(self, name: str, *args, **env) -> subprocess.CompletedProcess:
        e = dict(self.env, **{k: str(v) for k, v in env.items()})
        return subprocess.run(["bash", str(self.root / "tools/kit" / name), *map(str, args)], env=e,
                              capture_output=True, text=True, timeout=600)


class ShellSyntaxTests(unittest.TestCase):
    def test_every_script_parses_in_the_system_bash_and_this_one(self):
        shells = [s for s in ("/bin/bash", shutil.which("bash")) if s and Path(s).exists()]
        for sh in dict.fromkeys(shells):
            for f in sorted(KIT_DIR.glob("*.sh")):
                with self.subTest(shell=sh, script=f.name):
                    r = subprocess.run([sh, "-n", str(f)], capture_output=True, text=True)
                    self.assertEqual(r.returncode, 0, r.stderr)

    def test_no_linux_only_commands_are_called_directly(self):
        for f in sorted(KIT_DIR.glob("*.sh")):
            text = f.read_text()
            with self.subTest(script=f.name):
                self.assertNotRegex(text, r"\$\(nproc\)")
                lines = [ln for ln in text.splitlines() if "sha256sum" in ln and "command -v sha256sum" not in ln]
                self.assertEqual([ln for ln in lines if not ln.lstrip().startswith(("#", "if command"))], [])


class LibTests(ShellKit):
    def test_a_failed_download_prints_no_path_and_fails(self):
        failing = self.tmp / "failing-python"
        failing.write_text("#!/bin/sh\nexit 1\n")
        failing.chmod(0o755)
        r = self.bash('retry() { shift 2; "$@"; }\nout=$(song_audio 1abcID s09) && echo "GOT[$out]" || echo "FAILED[$out]"',
                      GOOGLE_DRIVE_SA_KEY="{}", KIT_PY=failing)
        self.assertIn("FAILED[]", r.stdout, r.stderr)
        self.assertIn("could not be downloaded", r.stderr)
        self.assertFalse((self.root / "work/src/s09.1abcID.audio").exists())

    def test_kit_audio_must_be_a_real_file(self):
        r = self.bash('out=$(song_audio "" s09) && echo "GOT[$out]" || echo "FAILED[$out]"',
                      KIT_AUDIO=self.tmp / "missing.wav")
        self.assertIn("FAILED[]", r.stdout)
        tone = self.tmp / "tone.wav"
        tone.write_bytes(b"RIFF....")
        r = self.bash('song_audio "" s09', check=True, KIT_AUDIO=tone)
        self.assertEqual(r.stdout.strip(), str(tone))

    def test_no_recording_id_and_no_file_is_a_clear_failure(self):
        r = self.bash('out=$(song_audio "" s09) || echo "FAILED[$out]"', GOOGLE_DRIVE_SA_KEY="{}")
        self.assertIn("FAILED[]", r.stdout)
        self.assertIn("no recording (audio_id)", r.stderr)

    def test_processors_and_checksums_without_linux_tools(self):
        r = self.bash("kit_cpus", check=True)
        self.assertGreaterEqual(int(r.stdout.strip()), 1)
        f = self.tmp / "f.bin"
        f.write_bytes(b"concert")
        r = self.bash(f'kit_sha256 "{f}"', check=True)
        self.assertEqual(r.stdout.strip(), hashlib.sha256(b"concert").hexdigest())

    def test_blender_mirrors_are_built_from_the_release_not_the_lock_address(self):
        lock = json.loads((REPOSITORY / "infra/toolchain.lock.json").read_text())["blender"]
        r = self.bash(f'kit_blender_urls "{lock["url"]}" "{lock["archive"]}" "{lock["version"]}"', check=True)
        urls = r.stdout.split()
        major_minor = lock["version"].rsplit(".", 1)[0]
        self.assertEqual(urls[0], lock["url"])
        self.assertIn(f"https://download.blender.org/release/Blender{major_minor}/{lock['archive']}", urls)
        self.assertEqual(len(urls), len(set(urls)))
        for u in urls:
            self.assertEqual(u.count("https://"), 1, u)
            self.assertTrue(u.endswith(f"/Blender{major_minor}/{lock['archive']}"), u)
        official = f"https://download.blender.org/release/Blender{major_minor}/{lock['archive']}"
        r = self.bash(f'kit_blender_urls "{official}" "{lock["archive"]}" "{lock["version"]}"', check=True)
        self.assertEqual(r.stdout.split().count(official), 1)
        self.assertEqual(len(r.stdout.split()), 3)

    def test_one_failed_worker_stops_its_partner_and_the_partners_child(self):
        marker = f"{time.time_ns() % 10_000_000}.5"     # a sleep length no other process uses
        self.addCleanup(subprocess.run, ["pkill", "-f", f"sleep {marker}"], capture_output=True)
        script = f"""
            ( sleep {marker}; echo never ) & a=$!
            ( sleep 0.3; exit 3 ) & b=$!
            t=$(date +%s); rc=0; kit_wait_all "$a" "$b" || rc=$?
            echo "rc=$rc secs=$(( $(date +%s) - t ))"
        """
        r = self.bash(script)
        self.assertIn("rc=3", r.stdout, r.stderr)
        self.assertLess(int(r.stdout.split("secs=")[1].split()[0]), 10)
        time.sleep(0.3)
        left = subprocess.run(["pgrep", "-f", f"sleep {marker}"], capture_output=True, text=True).stdout.strip()
        self.assertEqual(left, "", "the partner's child process was left running")

    def test_all_workers_succeeding_returns_zero(self):
        r = self.bash('( sleep 0.2 ) & a=$!; ( true ) & b=$!; kit_wait_all "$a" "$b"; echo "rc=$?"')
        self.assertIn("rc=0", r.stdout, r.stderr)


FAKE_RENDERER = '''
"""A stand-in ModernGL renderer for the kit tests: ffmpeg's test pattern, frames FIRST to END-1."""
import argparse, os, subprocess, sys, time
ap = argparse.ArgumentParser()
ap.add_argument("--range", nargs=2, type=int)
ap.add_argument("--output")
ap.add_argument("--audio", default="")
a = ap.parse_args()
s, e = a.range
log = os.environ.get("FAKE_LOG")
if log:
    with open(log, "a") as f:
        f.write(f"{s} {e} {a.audio}\\n")
if os.environ.get("FAKE_FAIL_AT") == str(s):
    sys.exit("fake renderer: told to fail")
time.sleep(float(os.environ.get("FAKE_SLEEP", "0")))
subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "testsrc2=size=160x90:rate=60",
                "-vf", f"trim=start_frame={s}:end_frame={e},setpts=PTS-STARTPTS", "-frames:v", str(e - s),
                "-c:v", "libx264", "-preset", "ultrafast", "-pix_fmt", "yuv420p", "-f", "mp4", a.output], check=True)
'''


@unittest.skipUnless(HAS_FFMPEG, "ffmpeg is not installed")
class RenderPartTests(ShellKit):
    """render_part.sh with a ModernGL stand-in (Song 98): resume, restart on changed inputs, the stamped part."""

    def setUp(self):
        super().setUp()
        write(self.root / "tools/fake/render.py", FAKE_RENDERER)
        write(self.root / "tools/fake/palette.json", '{"sky": "gold"}')
        self.request(audio=False)
        self.log = self.tmp / "calls.txt"
        self.env.update(FAKE_LOG=str(self.log), KIT_CHUNK="60", KIT_WORKERS="2", KIT_NOPUSH="1")

    def request(self, audio: bool):
        render = "{py} tools/fake/render.py --range {start} {end} --output {out}" + (" --audio {audio}" if audio else "")
        write(self.root / "style_tests/blender/s98_film.json", json.dumps(
            {"song": "test", "seconds": 4, "fps": 60, "fade": False, "name": "98 kit test",
             "kit": {"engine": "p3d", "render": render, "film_parts": 2}}))

    def part_dir(self) -> Path:
        return self.root / "work/kit/s98/part-00"

    def calls(self) -> int:
        return len(self.log.read_text().splitlines()) if self.log.exists() else 0

    def render(self, **env):
        r = self.run_kit("render_part.sh", 98, 0, **env)
        return r

    def tag(self, f: Path) -> str:
        return self.bash(f'part_inputs "{f}"', check=True).stdout.strip()

    def test_resume_restart_and_the_stamped_part(self):
        r = self.render()
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        first = self.calls()
        self.assertEqual(first, 2)                                  # frames 0 to 120 in chunks of 60
        stamp = (self.part_dir() / "inputs.sha256").read_text().strip()
        self.assertRegex(stamp, r"^[0-9a-f]{64}$")
        self.assertEqual(self.tag(self.part_dir() / "part.mp4"), stamp)

        r = self.render()                                           # unchanged: nothing is rendered again
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertEqual(self.calls(), first)
        self.assertEqual((self.part_dir() / "inputs.sha256").read_text().strip(), stamp)

        (self.root / "tools/fake/palette.json").write_text('{"sky": "rose"}')   # data, not Python
        r = self.render()
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn("starting the part again", r.stderr)
        self.assertEqual(self.calls(), first + 2)
        self.assertNotEqual((self.part_dir() / "inputs.sha256").read_text().strip(), stamp)

    def test_frames_left_without_a_recorded_fingerprint_are_not_trusted(self):
        self.assertEqual(self.render().returncode, 0)
        (self.part_dir() / "inputs.sha256").write_text("0" * 64 + "\n")     # the older Python-only stamp
        r = self.render()
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn("starting the part again", r.stderr)
        self.assertEqual(self.calls(), 4)
        (self.part_dir() / "inputs.sha256").unlink()                          # frames with no stamp at all
        r = self.render()
        self.assertIn("starting the part again", r.stderr)
        self.assertEqual(self.calls(), 6)

    def test_the_recording_is_fetched_first_and_counted_by_its_bytes(self):
        self.request(audio=True)
        r = self.render(KIT_AUDIO=self.tmp / "missing.wav")
        self.assertEqual(r.returncode, 1)
        self.assertIn("the recording is not here: nothing is rendered", r.stderr)
        self.assertEqual(self.calls(), 0)
        tone = self.tmp / "tone.wav"
        tone.write_bytes(b"recording one")
        self.assertEqual(self.render(KIT_AUDIO=tone).returncode, 0)
        self.assertEqual(self.calls(), 2)
        self.assertIn(str(tone), self.log.read_text())
        moved = self.tmp / "same-recording-elsewhere.wav"
        moved.write_bytes(b"recording one")
        self.assertEqual(self.render(KIT_AUDIO=moved).returncode, 0)
        self.assertEqual(self.calls(), 2)                                     # same bytes: resumed
        tone.write_bytes(b"recording two")
        r = self.render(KIT_AUDIO=tone)
        self.assertIn("starting the part again", r.stderr)
        self.assertEqual(self.calls(), 4)

    def test_a_failed_worker_stops_the_others(self):
        # worker 0 fails its first chunk at once; worker 1 has chunks 20, 60 and 100 of 5 s each. The old runner
        # exited on worker 0 and left worker 1's renderer drawing frames for a run that had already failed.
        self.env.update(KIT_CHUNK="20", KIT_WORKERS="2", FAKE_FAIL_AT="0", FAKE_SLEEP="5")
        pattern = str(self.root / "tools/fake/render.py")
        self.addCleanup(subprocess.run, ["pkill", "-f", pattern], capture_output=True)
        t = time.time()
        r = self.render()
        # a worker left running keeps the captured output open, so the run only "ends" when it has drawn its 15 s
        self.assertLess(time.time() - t, 12, "the other worker kept rendering after the run failed")
        time.sleep(0.5)
        left = subprocess.run(["pgrep", "-f", pattern], capture_output=True, text=True)
        self.assertEqual(left.stdout.strip(), "", "a renderer was left running")
        self.assertEqual(r.returncode, 1)
        self.assertIn("the other workers were stopped", r.stderr)


@unittest.skipUnless(HAS_FFMPEG, "ffmpeg is not installed")
class FinishProvenanceTests(ShellKit):
    """finish.sh joins only parts made from the same inputs, and only parts with a checksum."""

    def setUp(self):
        super().setUp()
        try:
            import numpy  # noqa: F401  (kit.py frames and audio)
        except ImportError:
            self.skipTest("numpy is needed for the finish checks")
        write(self.root / "style_tests/blender/s99_film.json", json.dumps(
            {"song": "test", "seconds": 2, "fps": 60, "fade": False, "name": "99 kit finish test",
             "slices": [[60, 120], [0, 60]]}))
        self.parts = self.tmp / "parts"
        self.parts.mkdir()
        tone = self.tmp / "tone.wav"
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "sine=frequency=440:duration=2",
                        "-af", "volume=0.3", str(tone)], check=True)
        self.env.update(KIT_PARTS_DIR=str(self.parts), KIT_AUDIO=str(tone))

    def make_part(self, k: int, a: int, b: int, inputs: str | None, checksum: bool = True):
        f = self.parts / f"s99-part-{k:02d}.mp4"
        meta = ["-metadata", f"comment=concert-kit-inputs={inputs}"] if inputs else []
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "testsrc2=size=1920x1080:rate=60",
                        "-vf", f"trim=start_frame={a}:end_frame={b},setpts=PTS-STARTPTS", "-frames:v", str(b - a),
                        "-c:v", "libx264", "-preset", "ultrafast", "-crf", "14", "-pix_fmt", "yuv420p", *meta, str(f)],
                       check=True)
        if checksum:
            (self.parts / f"s99-part-{k:02d}.sha256").write_text(
                f"{hashlib.sha256(f.read_bytes()).hexdigest()}  {f.name}\n")

    def finish(self):
        return self.run_kit("finish.sh", 99)

    def report(self) -> str:
        p = self.root / "work/kit/s99/finish/report.txt"
        return p.read_text() if p.exists() else ""

    def test_parts_from_two_versions_are_refused(self):
        self.make_part(0, 60, 120, "a" * 64)
        self.make_part(1, 0, 60, "b" * 64)
        r = self.finish()
        self.assertEqual(r.returncode, 1)
        self.assertIn("2 different versions of the film", r.stderr)
        self.assertFalse((self.root / "work/kit/s99/finish/film.mp4").exists())

    def test_a_recorded_part_mixed_with_an_unrecorded_one_is_refused(self):
        self.make_part(0, 60, 120, "a" * 64)
        self.make_part(1, 0, 60, None)
        r = self.finish()
        self.assertEqual(r.returncode, 1)
        self.assertIn("carry no inputs fingerprint while the others do", r.stderr)

    def test_a_part_without_its_checksum_is_refused(self):
        self.make_part(0, 60, 120, "a" * 64)
        self.make_part(1, 0, 60, "a" * 64, checksum=False)
        r = self.finish()
        self.assertEqual(r.returncode, 1)
        self.assertIn("has no checksum", r.stderr)

    def test_parts_from_one_version_finish_and_say_so(self):
        self.make_part(0, 60, 120, "c" * 64)
        self.make_part(1, 0, 60, "c" * 64)
        r = self.finish()
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr + self.report())
        self.assertIn("every part made from the same inputs (cccccccccccc)", self.report())
        self.assertIn("SEAMS PASS FROZEN PASS FLASH PASS", self.report())
        self.assertNotIn("checksum not given", self.report())

    def test_parts_from_before_the_fingerprint_still_finish_with_a_note(self):
        self.make_part(0, 60, 120, None)
        self.make_part(1, 0, 60, None)
        r = self.finish()
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr + self.report())
        self.assertIn("is not proven", self.report())


if __name__ == "__main__":
    unittest.main()
