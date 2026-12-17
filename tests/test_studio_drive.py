"""The studio finds the concert's Drive folder where it lives on the Mac (tools/studio/studio.py)."""
from __future__ import annotations

import importlib.util
import json
from pathlib import Path
import subprocess

import pytest

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("studio_under_test", ROOT / "tools/studio/studio.py")
studio = importlib.util.module_from_spec(spec)
spec.loader.exec_module(studio)


@pytest.fixture
def my_drive(tmp_path, monkeypatch):
    monkeypatch.setattr(studio, "DRIVE", tmp_path)
    return tmp_path / "GoogleDrive-someone@example.com" / "My Drive"


def test_finds_the_songs_folder_inside_church_media_production(my_drive):
    folder = my_drive / "Church" / "Media Production" / "Concert Backdrops - Songs"
    folder.mkdir(parents=True)
    assert studio.songs_folders() == [folder]


def test_no_drive_folder_gives_no_recording(my_drive, tmp_path):
    assert studio.songs_folders() == []
    assert studio.recording("04", tmp_path, 100.0) is None


def test_recording_named_in_the_render_request_is_found(my_drive, tmp_path, monkeypatch):
    folder = my_drive / "Church" / "Media Production" / "Concert Backdrops - Songs"
    folder.mkdir(parents=True)
    wanted = folder / "04 A Song.mp3"
    wanted.write_bytes(b"")
    request = tmp_path / "style_tests" / "blender" / "s04_film.json"
    request.parent.mkdir(parents=True)
    request.write_text(json.dumps({"audio_id": "drive-id"}))
    monkeypatch.setattr(studio.subprocess, "run",
                        lambda cmd, **kw: subprocess.CompletedProcess(cmd, 0, stdout="drive-id\n", stderr=""))
    found = studio.recording("04", tmp_path, 100.0)
    assert found is not None and found[0] == wanted
