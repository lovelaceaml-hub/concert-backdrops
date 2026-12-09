"""Failures that would otherwise let a missing delivery pass validation."""

import copy
import json
from pathlib import Path
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import check_project as check


class ReleaseManifestTests(unittest.TestCase):
    def test_registered_manifests_exist_and_describe_all_roles(self):
        for name, (song, roles) in check.RELEASES.items():
            with self.subTest(name=name):
                self.assertEqual(len(check.read_manifest(ROOT / "outputs" / name, song, roles)), 3)

    def test_invalid_records_fail(self):
        name, (song, roles) = next(iter(check.RELEASES.items()))
        original = json.loads((ROOT / "outputs" / name).read_text())
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / name
            with self.assertRaises(FileNotFoundError):
                check.read_manifest(path, song, roles)
            for change in (
                lambda rows: rows.clear(),
                lambda rows: rows.pop(),
                lambda rows: rows[1].update(role=rows[0]["role"]),
                lambda rows: rows[0].update(local_filename="../outside.mp4"),
                lambda rows: rows[1].update(local_filename=rows[0]["local_filename"]),
                lambda rows: rows[0].update(sha256="bad"),
                lambda rows: rows[0].pop("video"),
                lambda rows: rows[0]["video"].update(frames=1),
            ):
                record = copy.deepcopy(original)
                change(record["files"])
                path.write_text(json.dumps(record))
                with self.assertRaises((KeyError, ValueError)):
                    check.read_manifest(path, song, roles)

    def test_equal_size_corruption_fails(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "archive.zip"
            path.write_bytes(b"abcd")
            with self.assertRaisesRegex(ValueError, "SHA-256"):
                check.verify_artifact(
                    path.parent, {"local_filename": path.name, "bytes": 4, "sha256": "0" * 64}
                )
