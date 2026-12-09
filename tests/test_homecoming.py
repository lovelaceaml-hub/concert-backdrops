import importlib.util
import json
import os
import shutil
import struct
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "production" / "FirstLightHome" / "deliver_branch_flight.py"
RECORD = ROOT / "outputs" / "First-Light-Spiral-Homecoming-Delivery.json"

spec = importlib.util.spec_from_file_location("homecoming_delivery", SCRIPT)
hc = importlib.util.module_from_spec(spec)
spec.loader.exec_module(hc)
import picture_hash as ph


def nal(kind, body=b"x"):
    data = bytes([kind]) + body
    return struct.pack(">I", len(data)) + data


class TimelineTests(unittest.TestCase):
    def test_timeline_covers_227_seconds_once(self):
        hc.validate_timeline()
        self.assertEqual(hc.timeline[-1][1], 227 * 60)

    def test_gaps_overlaps_and_short_timelines_fail(self):
        for entries in (
            [(0, 10, None, 0), (11, 13620, None, 0)],
            [(0, 10, None, 0), (9, 13620, None, 0)],
            [(0, 13619, None, 0)],
            [(0, 13620, None, -1)],
        ):
            with self.subTest(entries=entries), self.assertRaises(ph.ConformError):
                hc.validate_timeline(entries)


class PictureHashTests(unittest.TestCase):
    def test_only_slices_are_hashed(self):
        plain = nal(5, b"idr")
        with_params = nal(7, b"sps") + nal(8, b"pps") + plain
        self.assertEqual(ph.slice_hash(plain), ph.slice_hash(with_params))
        self.assertNotEqual(ph.slice_hash(nal(5, b"a")), ph.slice_hash(nal(5, b"b")))

    def test_bad_packets_fail(self):
        for raw in (nal(7), nal(5)[:-1], b"\0\0\0"):
            with self.subTest(raw=raw), self.assertRaises(ph.ConformError):
                ph.slice_hash(raw)

    def probe_file(self, packets, time_base="1/15360"):
        with tempfile.NamedTemporaryFile(delete=False) as f:
            for _, body in packets:
                f.write(body)
        self.addCleanup(os.unlink, f.name)
        pos = 0
        listing = []
        for meta, body in packets:
            listing.append({"pos": str(pos), "size": str(len(body)), **meta})
            pos += len(body)
        reply = json.dumps({"streams": [{"time_base": time_base}], "packets": listing})
        with mock.patch.object(hc.sp, "check_output", return_value=reply.encode()):
            return hc.pictures(Path(f.name))

    def test_presentation_order_skips_discarded(self):
        a, b, c = nal(5, b"a"), nal(1, b"b"), nal(1, b"c")
        result = self.probe_file(
            [
                ({"pts": -256, "flags": "K_D"}, nal(5, b"hidden")),
                ({"pts": 256, "flags": "__"}, c),
                ({"pts": 0, "flags": "K_"}, a),
                ({"pts": 512, "flags": "__"}, b),
            ]
        )
        self.assertEqual(result, [ph.slice_hash(x) for x in (a, c, b)])

    def test_other_time_bases(self):
        result = self.probe_file(
            [({"pts": 0, "flags": "K_"}, nal(5)), ({"pts": 1000, "flags": "__"}, nal(1))],
            "1/60000",
        )
        self.assertEqual(len(result), 2)

    def test_missing_frame_fails(self):
        with self.assertRaises(ph.ConformError):
            self.probe_file(
                [({"pts": 0, "flags": "K_"}, nal(5)), ({"pts": 512, "flags": "__"}, nal(1))]
            )

    def test_checks_survive_optimized_mode(self):
        code = (
            "import importlib.util as u, sys;"
            f"s = u.spec_from_file_location('m', {str(SCRIPT)!r}); m = u.module_from_spec(s);"
            "s.loader.exec_module(m); from picture_hash import slice_hash; slice_hash(b'\\0\\0\\0\\2\\x07x')"
        )
        run = subprocess.run([sys.executable, "-O", "-c", code], capture_output=True, text=True)
        self.assertNotEqual(run.returncode, 0)
        self.assertIn("ConformError", run.stderr)


class ConformTests(unittest.TestCase):
    def test_master_commands_unchanged(self):
        calls = []
        scratch = Path("/scratch")
        with (
            mock.patch.object(hc, "ff", lambda *a: calls.append(list(map(str, a)))),
            mock.patch.object(hc, "frames", return_value=0),
        ):
            for entry in hc.timeline:
                hc.segment(entry, scratch)
        tail = ["-video_track_timescale", "15360"]
        by_start = {int(c[-1].split("cut-")[1][:-4]): c for c in calls}
        self.assertEqual(
            by_start[11420],
            [
                "-ignore_editlist",
                "1",
                "-ss",
                f"{11910 / 60:.9f}",
                "-i",
                str(hc.original),
                "-map",
                "0:v:0",
                "-frames:v",
                "1070",
                "-c:v",
                "copy",
                *tail,
                "/scratch/cut-11420.mp4",
            ],
        )
        self.assertEqual(
            by_start[1740],
            [
                "-ss",
                f"{1740 / 60:.9f}",
                "-i",
                str(hc.revised),
                "-map",
                "0:v:0",
                "-frames:v",
                "7350",
                "-c:v",
                "copy",
                *tail,
                "/scratch/cut-1740.mp4",
            ],
        )
        self.assertEqual(
            by_start[12565][11:-3],
            [
                "libx264",
                "-preset",
                "veryfast",
                "-crf",
                "10",
                "-bf",
                "0",
                "-threads",
                "3",
                "-profile:v",
                "high",
                "-pix_fmt",
                "yuv420p",
                "-color_primaries",
                "bt709",
                "-color_trc",
                "bt709",
                "-colorspace",
                "bt709",
            ],
        )

    def test_concat_paths_are_quoted(self):
        self.assertEqual(
            hc.concat_line(Path("/w/it's.mp4"), 60),
            "file '/w/it'\\''s.mp4'\nduration 1.000000000\n",
        )

    def test_frames_checked_against_parts_and_sources(self):
        n = hc.FRAMES
        master = [f"m{i}" for i in range(n)]
        parts = [f"part{a}" for a, *_ in hc.timeline]
        table = {"master": master, hc.original: list(master), hc.revised: list(master)}
        for (a, b, *_), p in zip(hc.timeline, parts):
            table[p] = master[a:b]
        with mock.patch.object(hc, "pictures", lambda p, **kwargs: table[p]):
            hc.verify_pictures("master", parts)
            table[hc.original] = master[:11420] + ["x"] + master[11421:]
            with self.assertRaises(ph.ConformError):
                hc.verify_pictures("master", parts)
            table[hc.original] = list(master)
            table[parts[10]] = ["x"] + master[12566:12623]
            with self.assertRaises(ph.ConformError):
                hc.verify_pictures("master", parts)


class ReleaseTests(unittest.TestCase):
    def setUp(self):
        self.dir = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.dir)
        self.built = self.dir / "built.mp4"
        self.built.write_bytes(b"new master")
        self.built.chmod(0o644)
        self.dest = self.dir / "out" / "master.mp4"
        self.dest.parent.mkdir()

    def test_matching_published_file_is_kept(self):
        self.dest.write_bytes(b"approved")
        before = self.dest.stat().st_mtime_ns
        kept = hc.install(
            [(self.built, hc.sha256(self.built), self.dest.name, hc.sha256(self.dest))],
            self.dest.parent,
        )
        self.assertFalse(kept)
        self.assertEqual(self.dest.read_bytes(), b"approved")
        self.assertEqual(self.dest.stat().st_mtime_ns, before)

    def test_replacement_is_atomic_and_clean(self):
        self.dest.write_bytes(b"damaged")
        self.assertTrue(
            hc.install(
                [(self.built, hc.sha256(self.built), self.dest.name, "0" * 64)], self.dest.parent
            )
        )
        self.assertEqual(self.dest.read_bytes(), b"new master")
        self.assertEqual(self.dest.stat().st_mode & 0o777, 0o644)
        self.assertEqual(list(self.dest.parent.iterdir()), [self.dest])

    def test_failed_release_leaves_published_file(self):
        self.dest.write_bytes(b"approved")
        with mock.patch.object(hc, "publish", side_effect=OSError), self.assertRaises(OSError):
            hc.install(
                [(self.built, hc.sha256(self.built), self.dest.name, "0" * 64)], self.dest.parent
            )
        self.assertEqual(self.dest.read_bytes(), b"approved")
        self.assertEqual(list(self.dest.parent.iterdir()), [self.dest])
        with self.assertRaises(ph.ConformError):
            hc.install([(self.built, "0" * 64, self.dest.name, "0" * 64)], self.dest.parent)
        self.assertEqual(self.dest.read_bytes(), b"approved")

    def test_sources_are_never_targets(self):
        with self.assertRaises(ph.ConformError):
            hc.install(
                [(self.built, hc.sha256(self.built), hc.original.name, "0" * 64)],
                hc.original.parent,
            )

    def test_scratch_is_unique_per_run(self):
        with mock.patch.object(hc, "work", self.dir):
            a, b = hc.scratch_dir(), hc.scratch_dir()
        self.assertNotEqual(a, b)
        self.assertEqual((a.parent, b.parent), (self.dir, self.dir))

    def test_wrong_master_sha_publishes_nothing(self):
        master = self.dir / "m.mp4"
        master.write_bytes(b"drifted")
        with (
            mock.patch.object(hc, "work", self.dir),
            mock.patch.object(hc, "assemble_master", return_value=(master, b"")),
            mock.patch.object(hc, "install") as install,
            mock.patch.object(hc, "viewing_copy") as copy,
            self.assertRaises(ph.ConformError),
        ):
            hc.main()
        install.assert_not_called()
        copy.assert_not_called()

    def test_new_camera_edit_uses_its_own_directory(self):
        with self.assertRaises(ph.ConformError):
            hc.main(hc.output)
        master, phone = self.dir / "master.mp4", self.dir / "phone.mp4"
        master.write_bytes(b"new camera")
        phone.write_bytes(b"new phone")
        with (
            mock.patch.object(hc, "work", self.dir),
            mock.patch.object(hc, "assemble_master", return_value=(master, b"")),
            mock.patch.object(hc, "viewing_copy", return_value=phone),
        ):
            hc.main(self.dir / "edit")
        self.assertEqual((self.dir / "edit" / master.name).read_bytes(), b"new camera")

    def test_approved_hashes_match_delivery_record(self):
        files = {f["role"]: f["sha256"] for f in json.loads(RECORD.read_text())["files"]}
        self.assertEqual(files["master"], hc.APPROVED_MASTER_SHA256)
        self.assertEqual(files["viewing copy"], hc.PUBLISHED_COPY_SHA256)


if __name__ == "__main__":
    unittest.main()
