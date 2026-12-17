"""song-draft must report child-process failures as plain CLI errors, not tracebacks."""
from __future__ import annotations

import contextlib
import io
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from pipeline import cli, song_draft
from pipeline.project import PipelineError

SONG = {"id": "s05", "title": "Test Song", "audio": {"source": {"local_path": "work/song-sources/s05.wav"}}}


class SongDraftFailureTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name).resolve()
        self.audio = self.root / "work/song-sources/s05.wav"
        self.audio.parent.mkdir(parents=True)
        self.audio.write_bytes(b"RIFF")
        self.manifest = self.root / "work/song-drafts/s05/project.json"

    @contextlib.contextmanager
    def stubbed(self, run):
        with contextlib.ExitStack() as stack:
            stack.enter_context(patch.object(song_draft, "find_song", return_value=SONG))
            stack.enter_context(patch.object(song_draft, "engine_module", return_value="s05_scene"))
            stack.enter_context(patch.object(song_draft, "scene_seconds", return_value=None))
            stack.enter_context(patch.object(song_draft, "write_project", return_value=self.manifest))
            stack.enter_context(patch.object(song_draft, "audio_seconds", return_value=60.0))
            stack.enter_context(patch("pipeline.song_draft.subprocess.run", side_effect=run))
            yield

    def run_draft(self, run, **kwargs):
        with self.stubbed(run):
            return song_draft.song_draft(self.root, "5", **kwargs)

    def test_failed_preview_raises_pipeline_error(self):
        def failing(command, **kwargs):
            self.assertNotIn("check", kwargs)
            return subprocess.CompletedProcess(command, 2)

        with self.assertRaisesRegex(PipelineError, "draft preview for s05 failed \\(exit 2\\)"):
            self.run_draft(failing)

    def test_successful_preview_reports_output(self):
        report = self.run_draft(lambda command, **kwargs: subprocess.CompletedProcess(command, 0))
        self.assertTrue(report["rendered"])
        self.assertEqual(report["output"], "work/pipeline/song-draft-s05/review/")

    def test_cli_returns_2_with_a_plain_message(self):
        err = io.StringIO()
        with self.stubbed(lambda command, **kwargs: subprocess.CompletedProcess(command, 2)), \
                contextlib.redirect_stderr(err), contextlib.redirect_stdout(io.StringIO()):
            code = cli.main(["--root", str(self.root), "song-draft", "5"])
        self.assertEqual(code, 2)
        self.assertIn("video: The draft preview for s05 failed", err.getvalue())

    def test_unreadable_recording_length_raises_pipeline_error(self):
        def ffprobe(command, **kwargs):
            return subprocess.CompletedProcess(command, 1, stdout="", stderr="Invalid data found")

        with patch("pipeline.song_draft.subprocess.run", side_effect=ffprobe):
            with self.assertRaisesRegex(PipelineError, "Cannot read the length.*Invalid data found"):
                song_draft.audio_seconds(self.audio)
        with patch("pipeline.song_draft.subprocess.run",
                   side_effect=lambda command, **kwargs: subprocess.CompletedProcess(command, 0, stdout="N/A\n", stderr="")):
            with self.assertRaisesRegex(PipelineError, "Cannot read the length"):
                song_draft.audio_seconds(self.audio)

    def test_failed_drive_fetch_raises_pipeline_error(self):
        song = {"id": "s05", "audio": {"source": {"local_path": "work/song-sources/missing.wav", "file_id": "abc"}}}

        def run(command, **kwargs):
            if command[1:2] == ["-c"]:
                return subprocess.CompletedProcess(command, 0)
            return subprocess.CompletedProcess(command, 1)

        with patch.dict("os.environ", {"GOOGLE_DRIVE_SA_KEY": "x", "DRIVE_PYTHON": "python3"}), \
                patch("pipeline.song_draft.subprocess.run", side_effect=run):
            with self.assertRaisesRegex(PipelineError, "Fetching work/song-sources/missing.wav from Drive failed"):
                song_draft.recording(self.root, song)


if __name__ == "__main__":
    unittest.main()
