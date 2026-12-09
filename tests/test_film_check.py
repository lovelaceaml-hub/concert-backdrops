"""The film check's gate (tools/film_check/filmcheck.py): synthetic scans, no Blender.

Concert bible, section 9: a film passes when the whole film was stepped through, the drama test passes and all
lettering is fx.Line. Reading time, cuts, stops, key moments, colours and the render-part join are reported only.
"""
from __future__ import annotations

import importlib.util
import json
import math
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("filmcheck_under_test", ROOT / "tools/film_check/filmcheck.py")
fc = importlib.util.module_from_spec(spec)
spec.loader.exec_module(fc)

FPS = 10.0
TOTAL = 60.0


def make_scan(*, dramatic=True, fx=True, start=0.0, end=TOTAL, drop_rows=0, loud_fn=None, words=None):
    """A 60 s film: quiet for the first half, loud for the second. When dramatic, the camera speed and the lamps
    follow the music; otherwise they stay the same throughout."""
    dt = 1.0 / FPS
    loud_fn = loud_fn or (lambda t: 0.1 if t < 30 else 0.9)
    rows, x = [], 0.0
    steps = int(round((end - start) * FPS)) + 1
    for k in range(steps):
        t = round(start + k * dt, 4)
        loud = loud_fn(t)
        level = 0.9 if t >= 30 else 0.1          # what the picture follows, even where loudness is unreadable
        speed = (0.2 + 2.0 * level) if dramatic else 1.0
        x += speed * dt
        row = dict(t=t, cam=[x, 0.0, 1.0], rot=[1.0, 0.0, 0.0, 0.0], lens=35.0, near=None, near_ob=None,
                   words={}, cues={},
                   scene=dict(lamps=(1.0 + 10 * level) if dramatic else 5.0, sun=1.0, sky=1.0, glow=0.0, points=0.0,
                              shown=10))
        if loud is not None:
            row["loud"] = loud
        for name, (a, b) in (words or {}).items():
            if a <= t <= b:
                row["words"][name] = dict(values=[], box=[0.3, 0.3, 0.7, 0.4], front=True, crossed=0, facing=1.0,
                                          by=[], letter=0.05)
        rows.append(row)
    if drop_rows:
        rows = rows[:-drop_rows]
    texts = {"Title": dict(body="How are you?", size=1.0, colours=[], fx=fx, probes=[])}
    for name in words or {}:
        texts[name] = dict(body=f"word {name}", size=1.0, colours=[], fx=True, probes=[])
    meta = dict(film="s99_film.py", fps=FPS, total=TOTAL, film_fps=60, fade_end=TOTAL, start=start, end=end,
                texts=texts, cues=[], seconds=1.0)
    return dict(meta=meta, rows=rows)


def test_a_dramatic_whole_film_with_fx_lettering_passes():
    report = fc.study(make_scan(), None)
    assert report["drama"]["passed"], report["drama"]
    assert report["coverage"]["passed"]
    assert report["gate"] == []
    assert report["passed"] is True


def test_no_drama_fails():
    report = fc.study(make_scan(dramatic=False), None)
    assert not report["passed"]
    assert any(g.startswith("drama:") for g in report["gate"])


def test_lettering_not_made_with_fx_line_fails():
    report = fc.study(make_scan(fx=False), None)
    assert not report["passed"]
    assert any(g.startswith("lettering library:") for g in report["gate"])


def test_a_check_of_part_of_the_film_cannot_pass_it():
    report = fc.study(make_scan(start=10.0, end=TOTAL), None)
    assert not report["coverage"]["passed"]
    assert not report["passed"]
    assert any(g.startswith("coverage:") for g in report["gate"])
    report = fc.study(make_scan(start=0.0, end=40.0), None)
    assert not report["passed"]


def test_a_scan_cut_short_cannot_pass():
    report = fc.study(make_scan(drop_rows=50), None)
    assert not report["passed"]
    assert "steps" in report["coverage"]["reason"]


def test_duplicate_middle_sample_cannot_hide_a_missing_step():
    scan = make_scan()
    scan["rows"][10] = scan["rows"][9]
    assert not fc.study(scan, None)["passed"]


def test_loudness_missing_at_some_steps_fails_cleanly():
    report = fc.study(make_scan(loud_fn=lambda t: None if 20 < t < 21 else (0.1 if t < 30 else 0.9)), None)
    assert not report["drama"]["passed"]
    assert "could not be read" in report["drama"]["reason"]
    assert not report["passed"]


def test_loudness_that_is_not_a_number_fails():
    report = fc.study(make_scan(loud_fn=lambda t: math.nan if t > 50 else (0.1 if t < 30 else 0.9)), None)
    assert not report["drama"]["passed"]
    assert not report["passed"]


def test_no_loudness_at_all_fails():
    report = fc.study(make_scan(loud_fn=lambda t: None), None)
    assert not report["passed"]
    assert "loud" in report["drama"]["reason"]


def test_advisory_findings_are_reported_but_do_not_fail_the_film():
    scan = make_scan(words={"Short": (40.0, 41.0)})
    scan["meta"]["cues"] = [dict(name="the ring", t=45.0, point=[0, 0, 0])]   # never in the scan rows: not found
    repeat = dict(part_seconds=2.0, checks=[dict(t=22.2, objects=10, differ=3, scene_size=4.0,
                                                 worst=[dict(name="Ring", moved=0.2, scale=0.0, shown=[True, True])])])
    report = fc.study(scan, repeat)
    assert report["passed"] is True, report["gate"]
    adv = " | ".join(report["advisory"])
    assert "reading time" in adv
    assert "key moments" in adv
    assert "render-part join" in adv


def test_report_states_the_result_and_what_failed(tmp_path):
    report = fc.study(make_scan(dramatic=False), None)
    fc.write_report(report, tmp_path)
    text = (tmp_path / "CHECK.md").read_text()
    assert "## Result: FAIL" in text
    assert "**Fails the film:** drama:" in text
    assert json.loads((tmp_path / "check.json").read_text())["passed"] is False


# ------------------------------------------------------------------ the command, with Blender replaced
def run_main(monkeypatch, tmp_path, scan, *, reuse=False, write=True):
    film = tmp_path / "song/engine/blender/s99_film.py"
    film.parent.mkdir(parents=True, exist_ok=True)
    film.write_text("# test film\n")
    out = tmp_path / "out"

    def fake_blender(a, mode, extra):
        if write and mode == "scan":
            Path(a.out).mkdir(parents=True, exist_ok=True)
            (Path(a.out) / "scan.json").write_text(json.dumps(scan))

    monkeypatch.setattr(fc, "blender", fake_blender)
    argv = ["filmcheck.py", "check", "--film", str(film), "--out", str(out), "--no-repeat"] + (["--reuse"] if reuse else [])
    monkeypatch.setattr(sys, "argv", argv)
    return out, fc.main


def test_command_exits_2_on_a_failing_film(monkeypatch, tmp_path):
    _, main = run_main(monkeypatch, tmp_path, make_scan(dramatic=False))
    with pytest.raises(SystemExit) as e:
        main()
    assert e.value.code == 2


def test_command_exits_0_on_a_passing_film(monkeypatch, tmp_path, capsys):
    _, main = run_main(monkeypatch, tmp_path, make_scan())
    main()
    assert "RESULT: PASS" in capsys.readouterr().out


def test_an_old_scan_never_stands_in_for_a_new_one(monkeypatch, tmp_path):
    out, main = run_main(monkeypatch, tmp_path, make_scan(), write=False)
    out.mkdir(parents=True)
    (out / "scan.json").write_text(json.dumps(make_scan()))          # a passing scan from an earlier run
    with pytest.raises(SystemExit) as e:
        main()
    assert e.value.code not in (0, None)
    assert "without writing scan.json" in str(e.value.code)
    assert not (out / "scan.json").exists()


def test_reuse_refuses_a_scan_of_another_film(monkeypatch, tmp_path):
    other = make_scan()
    other["meta"]["film"] = "s04_film.py"
    out, main = run_main(monkeypatch, tmp_path, other, reuse=True, write=False)
    out.mkdir(parents=True)
    (out / "scan.json").write_text(json.dumps(other))
    with pytest.raises(SystemExit) as e:
        main()
    assert "not s99_film.py" in str(e.value.code)


def test_camera_positions_that_are_not_numbers_cannot_pass_drama():
    scan = make_scan()
    for r in scan["rows"]:
        if r["t"] > 30:
            r["cam"] = [math.nan, 0.0, 1.0]
    report = fc.study(scan, None)
    assert not report["drama"]["passed"], report["drama"]
    assert not report["passed"]
