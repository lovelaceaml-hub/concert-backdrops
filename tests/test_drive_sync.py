"""drive_sync uses two narrow credentials: a read-only service account and a drive.file sign-in."""
from __future__ import annotations

import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import drive_sync as ds  # noqa: E402

FOLDER = ds.FOLDER_MIME


class FakeDrive:
    """Just enough of the Drive v3 files() API: a tree of {id: (name, mime, parent)}."""

    def __init__(self, items):
        self.items = dict(items)
        self.created = []

    def files(self):
        return self

    def list(self, q, fields=None, pageToken=None, pageSize=None):
        parent = q.split("'")[1]
        files = [dict(id=i, name=n, mimeType=m) for i, (n, m, p) in self.items.items() if p == parent]
        return _Exec({"files": files})

    def create(self, body, fields=None, media_body=None):
        new_id = f"new{len(self.created)}"
        self.items[new_id] = (body["name"], body.get("mimeType", "video/mp4"), body["parents"][0])
        self.created.append((body["name"], body["parents"][0]))
        return _Exec({"id": new_id})


class _Exec:
    def __init__(self, value):
        self.value = value

    def execute(self):
        return self.value


SONGS = FakeDrive({"rec": ("Recordings", FOLDER, ds.FOLDER_ID), "a": ("01.mp3", "audio/mpeg", "rec")})
UPLOADS = FakeDrive({"parts": ("parts", FOLDER, "UP"), "p0": ("part0.mp4", "video/mp4", "parts")})


class Credentials(unittest.TestCase):
    def test_upload_sign_in_must_be_drive_file_only(self):
        broad = json.dumps({"refresh_token": "r", "client_id": "c", "client_secret": "s",
                            "scopes": ["https://www.googleapis.com/auth/drive"]})
        with patch.dict(os.environ, {"GOOGLE_DRIVE_UPLOAD_OAUTH": broad}), self.assertRaises(SystemExit) as e:
            ds.writer()
        self.assertIn("drive.file", str(e.exception))

    def test_scopes_are_narrow(self):
        self.assertEqual(ds.READ_SCOPES, ["https://www.googleapis.com/auth/drive.readonly"])
        self.assertEqual(ds.UPLOAD_SCOPES, ["https://www.googleapis.com/auth/drive.file"])

    def test_old_full_drive_secret_is_ignored(self):
        env = {k: v for k, v in os.environ.items() if not k.startswith(("GOOGLE_DRIVE", "DRIVE_UPLOAD"))}
        env["GOOGLE_DRIVE_OAUTH"] = "{}"
        with patch.dict(os.environ, env, clear=True):
            self.assertIsNone(ds.reader())
            self.assertIsNone(ds.writer())
            with self.assertRaises(SystemExit):
                ds.service()

    def test_put_without_upload_folder_stops(self):
        with patch.dict(os.environ, {"DRIVE_UPLOAD_FOLDER_ID": ""}), self.assertRaises(SystemExit):
            ds.upload_root()


class Routing(unittest.TestCase):
    def setUp(self):
        self.env = patch.dict(os.environ, {"DRIVE_UPLOAD_FOLDER_ID": "UP"})
        self.env.start()
        self.addCleanup(self.env.stop)

    def test_locate_reads_songs_folder_first(self):
        with patch.object(ds, "reader", return_value=SONGS), patch.object(ds, "writer", return_value=UPLOADS):
            drive, parent = ds.locate("Recordings", "01.mp3")
        self.assertIs(drive, SONGS)
        self.assertEqual(parent, "rec")

    def test_locate_falls_back_to_upload_folder_for_saved_parts(self):
        with patch.object(ds, "reader", return_value=SONGS), patch.object(ds, "writer", return_value=UPLOADS):
            drive, parent = ds.locate("parts", "part0.mp4")
        self.assertIs(drive, UPLOADS)
        self.assertEqual(parent, "parts")

    def test_locate_without_any_credential_stops(self):
        with patch.object(ds, "reader", return_value=None), patch.object(ds, "writer", return_value=None), \
                self.assertRaises(SystemExit):
            ds.locate("Recordings")

    def test_put_saves_only_under_the_upload_folder(self):
        drive = FakeDrive({})
        with tempfile.TemporaryDirectory() as tmp, patch.dict(sys.modules, {"googleapiclient": type(sys)("googleapiclient"),
                                         "googleapiclient.http": type(sys)("googleapiclient.http")}):
            sys.modules["googleapiclient.http"].MediaFileUpload = lambda *a, **k: None
            f = Path(tmp) / "master.mp4"
            f.write_bytes(b"x")
            ds.put(drive, f, "Videos/Renders")
        self.assertEqual(drive.created[0], ("Videos", "UP"))
        self.assertEqual(drive.created[-1][0], "master.mp4")
        self.assertNotIn(ds.FOLDER_ID, [p for _, p in drive.created])


if __name__ == "__main__":
    unittest.main()
