import contextlib
import io
import os
import shutil
import subprocess
import sys
import threading
import unittest
from fractions import Fraction
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import mock

ROYAL = Path(__file__).resolve().parents[1] / "production" / "AlmightyRoyal"
sys.path[:0] = [str(ROYAL / "flight"), str(ROYAL)]
import flight_delivery
from flight_delivery import (
    check_preview_cut,
    finish_edit,
    preview_frames,
    publish,
    validate_windows,
    verify_preview,
)

from release_publish import _folder_lock

REAL_REPLACE = os.replace


def temporary_folder(test):
    holder = TemporaryDirectory()
    test.addCleanup(holder.cleanup)
    return Path(holder.name)


def failing_replace(fail_on):
    """os.replace that raises on the given call numbers (1-based) and works otherwise."""
    calls = []

    def replace(src, dst):
        calls.append((src, dst))
        if len(calls) in fail_on:
            raise OSError(f"injected failure on call {len(calls)}")
        return REAL_REPLACE(src, dst)

    return replace


class EditWindowTests(unittest.TestCase):
    def test_adjacent_or_separate_windows_in_master_units(self):
        for rate in (30, 60):
            with self.subTest(rate=rate):
                validate_windows([(0, 8), (8, 16), (18, 20)], rate, rate // 3)

    def test_odd_end_at_master_rate(self):
        validate_windows([(1, 13)], 60, 13)

    def test_invalid_ranges(self):
        for windows in (
            [(-2, 2)],
            [(2, 2)],
            [(6, 4)],
            [(2, 8), (6, 12)],
            [(0, 22)],
            [(2.0, 4)],
            [(0, True)],
        ):
            with self.subTest(windows=windows), self.assertRaises(ValueError):
                validate_windows(windows, 30, 10)

    def test_fractional_output_frames(self):
        for windows in ([(1, 4)], [(2, 5)]):
            with self.subTest(windows=windows), self.assertRaises(ValueError):
                validate_windows(windows, 30, 10)

    def test_unsupported_rate(self):
        with self.assertRaises(ValueError):
            validate_windows([], 24, 10)


class PreviewOptionTests(unittest.TestCase):
    def test_valid_options(self):
        self.assertEqual(preview_frames(140, 22), (4200, 660))
        self.assertEqual(preview_frames(110, 66), (3300, 1980))
        self.assertEqual(preview_frames(110.5, 1.5), (3315, 45))
        self.assertEqual(preview_frames(0.1, 0.2), (3, 6))
        self.assertEqual(preview_frames(Fraction(3301, 30), 1), (3301, 30))
        self.assertEqual(preview_frames(0, 275), (0, 8250))

    def test_invalid_options(self):
        for start, length in (
            (True, 22),
            ("140", 22),
            (None, 22),
            (float("nan"), 22),
            (140, float("inf")),
            (-1, 22),
            (140, 0),
            (140, -5),
            (260, 22),
            (Fraction(1, 60), 22),
            (140, 0.01),
        ):
            with self.subTest(start=start, length=length), self.assertRaises(ValueError):
                preview_frames(start, length)


def gop_packets(total, interval=60, keys=()):
    return [
        {"flags": "K__" if i % interval == 0 or i in keys else "___", "pts": i * 2000, "id": i}
        for i in range(total)
    ]


class PreviewCutTests(unittest.TestCase):
    def test_cut_on_keyframe(self):
        check_preview_cut(gop_packets(8250), 4200, 660)
        check_preview_cut(gop_packets(8250, keys={4213}), 4213, 30)

    def test_cut_off_keyframe_names_neighbours(self):
        with self.assertRaisesRegex(ValueError, r"140\.000s, 142\.000s"):
            check_preview_cut(gop_packets(8250), 4230, 600)

    def test_cut_past_end(self):
        with self.assertRaises(ValueError):
            check_preview_cut(gop_packets(8250), 8160, 120)

    def exact(self, first=4200, count=60):
        source = gop_packets(8250)
        cut = [dict(p, pts=p["pts"] - first * 2000) for p in source[first : first + count]]
        return [p["id"] for p in source], cut

    def test_exact_preview_passes(self):
        source, cut = self.exact()
        verify_preview(source, 4200, 60, cut, [p["id"] for p in cut])

    def test_preview_mismatches(self):
        source, cut = self.exact()
        hashes = [p["id"] for p in cut]
        cases = {
            "extra frame": (cut + [dict(cut[-1], pts=cut[-1]["pts"] + 2000)], hashes + [0]),
            "short": (cut[:-1], hashes[:-1]),
            "shifted": (cut, [h + 1 for h in hashes]),
            "no keyframe": ([dict(cut[0], flags="___")] + cut[1:], hashes),
            "clock gap": (cut[:-1] + [dict(cut[-1], pts=cut[-1]["pts"] + 1)], hashes),
        }
        for label, (packet_list, frame_hashes) in cases.items():
            with self.subTest(label), self.assertRaises(ValueError):
                verify_preview(source, 4200, 60, packet_list, frame_hashes)


class PublishTests(unittest.TestCase):
    def setUp(self):
        self.folder = temporary_folder(self)
        self.film = self.folder / "film.mp4"
        self.preview = self.folder / "preview.mp4"
        self.film.write_bytes(b"old film")
        self.staging = self.folder / ".stage"
        self.staging.mkdir()

    def staged(self, tag="new"):
        film, preview = self.staging / f"{tag}-film", self.staging / f"{tag}-preview"
        film.write_bytes(f"{tag} film".encode())
        preview.write_bytes(f"{tag} preview".encode())
        return [(film, self.film), (preview, self.preview)]

    def leftovers(self):
        return sorted(p.name for p in self.folder.glob(".release-backup-*"))

    def test_publishes_every_output(self):
        publish(self.staged())
        self.assertEqual(self.film.read_bytes(), b"new film")
        self.assertEqual(self.preview.read_bytes(), b"new preview")
        self.assertEqual(list(self.staging.iterdir()), [])
        self.assertEqual(self.leftovers(), [])

    def test_failed_second_replace_rolls_back_first(self):
        outputs = self.staged()
        with mock.patch.object(os, "replace", failing_replace({2})):
            with self.assertRaisesRegex(OSError, "injected"):
                publish(outputs)
        self.assertEqual(self.film.read_bytes(), b"old film")
        self.assertFalse(self.preview.exists())
        self.assertEqual(self.leftovers(), [])

    def test_failed_first_replace_changes_nothing(self):
        self.preview.write_bytes(b"old preview")
        with mock.patch.object(os, "replace", failing_replace({1})):
            with self.assertRaises(OSError):
                publish(self.staged())
        self.assertEqual(self.film.read_bytes(), b"old film")
        self.assertEqual(self.preview.read_bytes(), b"old preview")
        self.assertEqual(self.leftovers(), [])

    def test_rollback_is_repeatable(self):
        for attempt in range(3):
            with self.subTest(attempt=attempt):
                with mock.patch.object(os, "replace", failing_replace({2})):
                    with self.assertRaises(OSError):
                        publish(self.staged(f"try{attempt}"))
                self.assertEqual(self.film.read_bytes(), b"old film")
                self.assertFalse(self.preview.exists())
        publish(self.staged("final"))
        self.assertEqual(self.film.read_bytes(), b"final film")
        self.assertEqual(self.preview.read_bytes(), b"final preview")

    def test_incomplete_rollback_keeps_originals(self):
        # Call 2 (preview) fails, call 3 (restoring the film) fails too.
        with mock.patch.object(os, "replace", failing_replace({2, 3})):
            with self.assertRaisesRegex(RuntimeError, "originals kept"):
                publish(self.staged())
        [kept] = self.folder.glob(".release-backup-*")
        self.assertEqual((kept / "0-film.mp4").read_bytes(), b"old film")

    def test_rejects_bad_requests_before_touching_files(self):
        film, preview = (s for s, _ in self.staged())
        elsewhere = self.folder / "sub"
        elsewhere.mkdir()
        for outputs in (
            [(film, self.film), (preview, self.film)],
            [(film, self.film), (preview, elsewhere / "preview.mp4")],
            [(film, self.film), (self.staging / "missing", self.preview)],
        ):
            with self.subTest(outputs=outputs), self.assertRaises((ValueError, OSError)):
                publish(outputs)
            self.assertEqual(self.film.read_bytes(), b"old film")
            self.assertFalse(self.preview.exists())
            self.assertEqual(self.leftovers(), [])

    def test_concurrent_publish_waits_for_folder_lock(self):
        errors = []

        def run():
            try:
                publish(self.staged("other"))
            except Exception as error:  # pragma: no cover - surfaced below
                errors.append(error)

        with _folder_lock(self.folder):
            worker = threading.Thread(target=run)
            worker.start()
            worker.join(0.3)
            self.assertTrue(worker.is_alive())
            self.assertEqual(self.film.read_bytes(), b"old film")
        worker.join(5)
        self.assertFalse(worker.is_alive())
        self.assertEqual(errors, [])
        self.assertEqual(self.film.read_bytes(), b"other film")
        self.assertEqual(self.preview.read_bytes(), b"other preview")

    def test_concurrent_publishers_never_mix_outputs(self):
        slow = threading.Event()

        def replace(src, dst):
            REAL_REPLACE(src, dst)
            slow.wait(0.05)

        batches = [self.staged(f"w{n}") for n in range(4)]
        with mock.patch.object(os, "replace", replace):
            workers = [threading.Thread(target=publish, args=(b,)) for b in batches]
            for worker in workers:
                worker.start()
            for worker in workers:
                worker.join(10)
        film = self.film.read_bytes().split()[0]
        self.assertEqual(self.preview.read_bytes().split()[0], film)
        self.assertEqual(self.leftovers(), [])


class FinishEditTests(unittest.TestCase):
    def setUp(self):
        self.folder = temporary_folder(self)
        self.phone = self.folder / "Song 11 - Old - Phone.mp4"
        self.phone.write_bytes(b"prior phone")
        self.master = self.folder / "Almighty God - Old 1080p60.mp4"
        self.master.write_bytes(b"prior master")
        self.film = self.folder / "Song 11 - New - Phone.mp4"
        self.film.write_bytes(b"earlier delivery")
        self.preview = self.folder / "Song 11 - New - Kings Reveal.mp4"
        self.preview_extra = 0

    def fake_stitch(self, source, windows, takes, scratch, rate):
        result = scratch / "complete.mp4"
        result.write_bytes(b"new film")
        return result

    def fake_ff(self, *args):
        if isinstance(args[-1], Path):
            args[-1].write_bytes(b"new preview")

    def fake_packets(self, path):
        if path.name == "complete.mp4":
            return gop_packets(8250)
        first, count = self.cut
        count += self.preview_extra
        return [
            {"flags": "K" if i == 0 else "_", "pts": i * 2000, "id": first + i}
            for i in range(count)
        ]

    def run_edit(self, rate=30, **options):
        self.cut = preview_frames(
            options.get("preview_start", 140), options.get("preview_length", 22)
        )
        with (
            mock.patch.multiple(
                flight_delivery,
                stitch=mock.Mock(side_effect=self.fake_stitch),
                ff=mock.Mock(side_effect=self.fake_ff),
                packets=mock.Mock(side_effect=self.fake_packets),
                hashes=mock.Mock(side_effect=lambda path, pkts: [p["id"] for p in pkts]),
                check_phone=mock.DEFAULT,
            ) as fakes,
            contextlib.redirect_stdout(io.StringIO()) as out,
        ):
            try:
                finish_edit(
                    rate,
                    edition="New",
                    master=self.master,
                    phone=self.phone,
                    windows=[],
                    takes=self.folder,
                    **options,
                )
            finally:
                self.fakes = {**fakes, "ff": flight_delivery.ff}
        return out.getvalue().splitlines()

    def assert_untouched(self):
        self.assertEqual(self.film.read_bytes(), b"earlier delivery")
        self.assertFalse(self.preview.exists())
        self.assertEqual(self.phone.read_bytes(), b"prior phone")
        self.assertEqual(sorted(p.name for p in self.folder.glob(".flight*")), [])

    def test_phone_delivery_publishes_film_and_exact_preview(self):
        printed = self.run_edit()
        self.assertEqual(printed, [str(self.film), str(self.preview)])
        self.assertEqual(self.film.read_bytes(), b"new film")
        self.assertEqual(self.preview.read_bytes(), b"new preview")
        cut = self.fakes["ff"].call_args_list[-1].args
        self.assertEqual(cut[cut.index("-ss") + 1], "140.0000000000")
        self.assertEqual(cut[cut.index("-t") + 1], "22.0000000000")
        self.assertNotIn("-frames:v", cut)  # The final AAC packet must be copied too.

    def test_case_insensitive_preview_alias_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "overwrite"):
            self.run_edit(preview_title="pHoNe")
        self.assert_untouched()

    def test_master_delivery_publishes_only_master(self):
        printed = self.run_edit(60)
        master = self.folder / "Almighty God - New 1080p60.mp4"
        self.assertEqual(printed, [str(master)])
        self.assertEqual(master.read_bytes(), b"new film")
        self.assertFalse(self.preview.exists())

    def test_preview_off_keyframe_publishes_nothing(self):
        with self.assertRaisesRegex(ValueError, "not a keyframe"):
            self.run_edit(preview_start=Fraction(4201, 30))
        self.assert_untouched()

    def test_inexact_preview_publishes_nothing(self):
        self.preview_extra = 1
        with self.assertRaisesRegex(ValueError, "pictures"):
            self.run_edit()
        self.assert_untouched()

    def test_failed_preview_replace_restores_film(self):
        with mock.patch.object(os, "replace", failing_replace({2})):
            with self.assertRaises(OSError):
                self.run_edit()
        self.assert_untouched()

    def test_invalid_options_fail_before_rendering(self):
        for rate, options in (
            (24, {}),
            (30, {"preview_start": 270}),
            (30, {"preview_length": 0}),
            (30, {"preview_start": Fraction(1, 60)}),
            (30, {"preview_title": ""}),
            (30, {"preview_title": "../escape"}),
            (30, {"preview_title": "Phone"}),
        ):
            with self.subTest(rate=rate, options=options):
                with mock.patch.object(flight_delivery, "stitch") as stitch:
                    with self.assertRaises(ValueError):
                        finish_edit(
                            rate,
                            edition="New",
                            master=self.master,
                            phone=self.phone,
                            windows=[],
                            takes=self.folder,
                            **options,
                        )
                stitch.assert_not_called()
                self.assert_untouched()

    def test_edition_must_be_a_plain_name(self):
        for edition in ("", "a/b", None):
            with self.subTest(edition=edition), self.assertRaises(ValueError):
                finish_edit(
                    60,
                    edition=edition,
                    master=self.master,
                    phone=self.phone,
                    windows=[],
                    takes=self.folder,
                )


@unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"), "requires FFmpeg")
class SoundtrackTests(unittest.TestCase):
    def test_shifted_presentation_changes_signature(self):
        root = temporary_folder(self)
        source, shifted = root / "source.m4a", root / "shifted.m4a"
        subprocess.run(
            [
                "ffmpeg",
                "-v",
                "error",
                "-f",
                "lavfi",
                "-i",
                "sine=duration=0.2",
                "-c:a",
                "aac",
                source,
            ],
            check=True,
        )
        subprocess.run(
            ["ffmpeg", "-v", "error", "-itsoffset", "0.5", "-i", source, "-c", "copy", shifted],
            check=True,
        )
        self.assertNotEqual(flight_delivery.audio(source), flight_delivery.audio(shifted))
