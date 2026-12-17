"""The kit test and tool-proofs workflows must go red when a required check fails.

The gate scripts are taken from the workflow files and run in bash with stand-in tools, as GitHub runs them
(bash -e -o pipefail).
"""
from __future__ import annotations

import os
import re
import shutil
import subprocess
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
WF = ROOT / ".github/workflows"
BASH = shutil.which("bash") or "/bin/bash"


def load(name):
    return yaml.safe_load((WF / name).read_text())


def step(job, name_start):
    for s in job["steps"]:
        if s.get("name", "").startswith(name_start):
            return s
    raise AssertionError(f"no step starting {name_start!r}")


def expr(text, values):
    """Fill in ${{ ... }} expressions the way GitHub would for the given values."""
    return re.sub(r"\$\{\{\s*([^}]+?)\s*\}\}", lambda m: str(values[m.group(1)]), text)


def run(script, cwd, env=None):
    return subprocess.run([BASH, "--noprofile", "--norc", "-eo", "pipefail", "-c", script], cwd=cwd,
                          env={**os.environ, **(env or {})}, capture_output=True, text=True)


# ------------------------------------------------------------------ tool-proofs.yml
PROOF_IDS = ["setup", "doctor", "threejs", "preview", "remotion", "workbench", "blender", "songscene", "mcp"]
OPTIONAL_IDS = ["mcplive"]
DRIVE_IDS = ["songdraft", "shared"]


def proof_gate(outcomes, has_drive):
    job = load("tool-proofs.yml")["jobs"]["tools"]
    gate = job["steps"][-1]
    values = {f"steps.{k}.outcome": v for k, v in outcomes.items()}
    env = {k: expr(v, values) for k, v in gate["env"].items()}
    # YAML folded scalars ">-" join lines with spaces, as GitHub does
    env["HAS_DRIVE"] = "true" if has_drive else "false"
    return run(gate["run"], ROOT, env)


def all_success():
    return {k: "success" for k in PROOF_IDS + OPTIONAL_IDS + DRIVE_IDS}


def test_tool_proofs_gate_is_the_last_step_and_always_runs():
    job = load("tool-proofs.yml")["jobs"]["tools"]
    gate = job["steps"][-1]
    assert gate["name"] == "Required proofs passed"
    assert gate["if"] == "always()"
    assert "continue-on-error" not in gate


def test_every_tolerated_step_is_either_gated_or_declared_optional():
    job = load("tool-proofs.yml")["jobs"]["tools"]
    tolerated = [s["id"] for s in job["steps"] if s.get("continue-on-error")]
    gate_env = " ".join(job["steps"][-1]["env"].values())
    for sid in tolerated:
        if sid in OPTIONAL_IDS:
            assert f"steps.{sid}." not in gate_env
            continue
        assert f"steps.{sid}.outcome" in gate_env, f"{sid} may fail without failing the job"
    assert sorted(tolerated) == sorted(PROOF_IDS + OPTIONAL_IDS + DRIVE_IDS)


def test_tool_proofs_gate_passes_when_every_required_proof_succeeds():
    r = proof_gate(all_success(), has_drive=True)
    assert r.returncode == 0, r.stdout + r.stderr


def test_tool_proofs_gate_fails_on_any_failed_required_proof():
    for sid in PROOF_IDS:
        o = all_success()
        o[sid] = "failure"
        r = proof_gate(o, has_drive=True)
        assert r.returncode == 1, sid
        assert "required proofs failed" in r.stdout


def test_the_optional_live_mcp_check_does_not_fail_the_job():
    o = all_success()
    o["mcplive"] = "failure"
    assert proof_gate(o, has_drive=True).returncode == 0


def test_drive_proofs_are_required_with_the_sign_in_and_skipped_without_it():
    for sid in DRIVE_IDS:
        o = all_success()
        o[sid] = "failure"
        assert proof_gate(o, has_drive=True).returncode == 1
    o = all_success()
    o.update(songdraft="skipped", shared="skipped")
    r = proof_gate(o, has_drive=False)
    assert r.returncode == 0
    assert "not proved" in r.stdout
    # skipped while the sign-in is present means the proof never ran
    assert proof_gate(o, has_drive=True).returncode == 1


def test_drive_steps_skip_only_without_the_sign_in():
    job = load("tool-proofs.yml")["jobs"]["tools"]
    assert "secrets.GOOGLE_DRIVE_SA_KEY" in job["env"]["HAS_DRIVE"]
    for sid in DRIVE_IDS:
        s = next(s for s in job["steps"] if s.get("id") == sid)
        assert s["if"] == "env.HAS_DRIVE == 'true'"


def test_shared_recordings_fail_on_a_missing_recording(tmp_path):
    s = step(load("tool-proofs.yml")["jobs"]["tools"], "Shared recordings download")
    fake = tmp_path / "bin"
    fake.mkdir()
    (fake / "ffprobe").write_text(f"#!{BASH}\nf=\"${{@: -1}}\"; [ -f \"$f\" ] || exit 1; echo 200.5\n")
    (fake / "ffprobe").chmod(0o755)
    (tmp_path / "scripts").mkdir()
    (tmp_path / "scripts/video").write_text("#!/bin/sh\nexit 0\n")
    (tmp_path / "scripts/video").chmod(0o755)
    (tmp_path / "work/proofs").mkdir(parents=True)
    (tmp_path / "work/song-sources").mkdir(parents=True)
    env = {"PATH": f"{fake}:{os.environ['PATH']}"}
    r = run(s["run"], tmp_path, env)
    assert r.returncode != 0, "a missing recording passed"
    for n in ("02", "05", "06", "10"):
        (tmp_path / f"work/song-sources/s{n}.m4a").write_text("x")
    r = run(s["run"], tmp_path, env)
    assert r.returncode == 0, r.stdout + r.stderr


# ------------------------------------------------------------------ kit-test.yml
def preview(tmp_path, song, may_fail, rc, report):
    job = load("kit-test.yml")["jobs"]["preview"]
    script = expr(step(job, "Preview")["run"], {"matrix.range": "0 120", "matrix.song": song,
                                                "matrix.may_fail": "true" if may_fail else "false"})
    kit = tmp_path / "song/tools/kit"
    kit.mkdir(parents=True)
    (tmp_path / "report.md").write_text(report)
    (kit / "preview.sh").write_text(f"mkdir -p work/kit/s{song}/preview\ncp {tmp_path}/report.md "
                                    f"work/kit/s{song}/preview/PREVIEW.md\nexit {rc}\n")
    return run(script, tmp_path)


FAIL_FILM = "# Preview\n\n## PREVIEW FAIL: do not start a render\n\n- the film check failed (film_check/CHECK.md): drama\n\nTotal time 3 s.\n"
FAIL_KIT = "# Preview\n\n## PREVIEW FAIL: do not start a render\n\n- the film check did not finish (film_check.log)\n\nTotal time 3 s.\n"
FAIL_CLIP = "# Preview\n\n## PREVIEW FAIL: do not start a render\n\n- frozen frames or a flash in a.mp4 (see Checks)\n\nTotal time 3 s.\n"


def test_matrix_marks_only_the_real_song_as_allowed_to_fail():
    rows = load("kit-test.yml")["jobs"]["preview"]["strategy"]["matrix"]["include"]
    assert {r["song"]: r["may_fail"] for r in rows} == {"4": True, "98": False}


def test_preview_passes_on_a_clean_preview(tmp_path):
    assert preview(tmp_path, "98", False, 0, "# Preview\n").returncode == 0


def test_stand_in_scene_must_pass_its_preview(tmp_path):
    r = preview(tmp_path, "98", False, 2, FAIL_FILM)
    assert r.returncode != 0
    assert "stand-in scene must pass" in r.stdout


def test_real_song_may_fail_for_its_own_film_faults(tmp_path):
    r = preview(tmp_path, "4", True, 2, FAIL_FILM)
    assert r.returncode == 0, r.stdout + r.stderr


def test_real_song_preview_fails_the_job_for_kit_faults(tmp_path):
    for i, rep in enumerate((FAIL_KIT, FAIL_CLIP)):
        r = preview(tmp_path / str(i), "4", True, 2, rep)
        assert r.returncode != 0
        assert "kit reason" in r.stdout


def test_preview_other_exits_and_unexplained_fails_are_kit_faults(tmp_path):
    assert preview(tmp_path / "a", "4", True, 1, FAIL_FILM).returncode != 0
    assert preview(tmp_path / "b", "4", True, 2, "# Preview\n\nno section\n").returncode != 0


def test_setup_checks_ready_and_the_second_run_is_fast():
    job = load("kit-test.yml")["jobs"]["setup-twice"]
    for name in ("First run", "Second run", "Finishing machine"):
        assert 'grep -q "^KIT READY"' in step(job, name)["run"], name
    assert '[ "$took" -le 60 ]' in step(job, "Second run")["run"]


def test_finish_and_part_runner_assert_their_results():
    jobs = load("kit-test.yml")["jobs"]
    fin = step(jobs["finish"], "Finish")["run"]
    for want in ("SEAMS PASS FROZEN PASS FLASH PASS", "LENGTH PASS", "AUDIO PASS", "checksum not given"):
        assert want in fin
    part = step(jobs["preview"], "Part runner")["run"]
    assert "the resume run rendered frames again" in part
    assert "PART CHECK PASS" in part
