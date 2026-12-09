#!/usr/bin/env python3
"""The concert kit's song settings and checks. Used by setup.sh, render_part.sh, finish.sh and preview.sh.

    kit.py vars SONG [PART]        shell assignments for the song (and one render part): eval "$(kit.py vars 7 3)"
    kit.py parts SONG              one line per part: index, first frame, end frame (frame order)
    kit.py joins SONG              the first frame of every part after the first, comma separated
    kit.py moments SONG            "STILLS=..." nine still times and "CLIMAX=..." climax centres, in seconds
    kit.py frames VIDEO FPS JOINS  seams, frozen runs and flashes of a finished picture (exit 1 on a fault)
    kit.py final VIDEO D FPS W H   size, rate, frame count, one audio stream, length (exit 1 on a fault)
    kit.py audio VIDEO D           the music is there, not silent, not clipped, as long as the film (exit 1 on a fault)
    kit.py scan SONG               no people or hands (Songs 1 to 9) and no long dashes in the film's on-screen text
    kit.py people DIR              a person detector over the stills in DIR (asks for a look; the scan is the rule)
    kit.py sheet OUT TITLE IMG...  a labelled contact sheet
    kit.py fingerprint TEXT [--content FILE]... [PATH]...
                                   one hash of TEXT, every file under each PATH (named from the repository root, so it is
                                   the same on every machine) and the bytes of each --content FILE (name not counted)

SONG is a number (7, 07, s07). Settings come from tools/kit/songs.json, then the song's request JSON on its branch,
then the request's own "kit" block. Nothing here reads or prints a secret.
"""
from __future__ import annotations

import ast
import hashlib
import io
import json
import math
import re
import shlex
import subprocess
import sys
import tokenize
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
KIT = Path(__file__).resolve().parent


def key(song: str) -> str:
    m = re.fullmatch(r"[sS]?0*(\d{1,2})", str(song).strip())
    if not m:
        sys.exit(f"Song must be a number such as 7 or 07, not {song!r}")
    return f"{int(m.group(1)):02d}"


def settings(song: str) -> dict:
    k = key(song)
    reg = json.loads((KIT / "songs.json").read_text())
    v = {"num": int(k), "key": k}
    v.update(reg.get(k, {}))
    req = v.get("request") or f"style_tests/blender/s{k}_film.json"
    v["request"] = req
    if (ROOT / req).exists():
        r = json.loads((ROOT / req).read_text())
        v.update({x: y for x, y in r.items() if x != "kit"})
        v.update(r.get("kit", {}))
    v.setdefault("engine", "blender")
    v.setdefault("film", f"engine/blender/s{k}_film.py")
    v.setdefault("plan", f"project-docs/concert-bible/songs/s{k}-plan.json")
    v.setdefault("parts_folder", f"Status/Render/S{k} parts")
    v.setdefault("branch_prefix", f"claude/s{k}-film-part-")
    v.setdefault("fps", 60)
    v.setdefault("start", 0)
    if "seconds" not in v:
        plan = load_plan(v)
        if plan.get("song", {}).get("total"):
            v["seconds"] = plan["song"]["total"]
        else:
            sys.exit(f"Song {k}: no request JSON at {req} and no length in the song list")
    v["total"] = round(float(v["seconds"]) * int(v["fps"]))
    return v


def load_plan(v: dict) -> dict:
    p = ROOT / v.get("plan", "")
    return json.loads(p.read_text()) if p.is_file() else {}


def parts(v: dict) -> list[tuple[int, int]]:
    """The render parts, in frame order. "slices" in the request wins; then Song 3 and 4's time budget per part
    ("film_window", "part_seconds", measured seconds per frame in "cost"); then "film_parts" equal parts."""
    total = v["total"]
    if v.get("slices") and not isinstance(v["slices"], str):
        out = [tuple(map(int, s)) for s in v["slices"]]
        # the slices must cover frames 0 to total once, without gaps or overlaps (in any order): a list left from an
        # earlier length would otherwise only show up at the final frame count, after every part had rendered
        edges = sorted(out)
        ok = all(b > a for a, b in edges) and edges[0][0] == 0 and edges[-1][1] == total \
            and all(edges[i][1] == edges[i + 1][0] for i in range(len(edges) - 1))
        if not ok:
            sys.exit(f"Song {v['key']}: \"slices\" {v['slices']} do not cover frames 0 to {total} exactly once "
                     f"({v['seconds']} s at {v['fps']} fps); correct them in {v['request']}")
        return out
    if "part_seconds" in v or "film_window" in v:
        f0, f1 = v.get("film_window", [0, total])
        inside, outside = v.get("cost", [42.0, 6.0])
        target = float(__import__("os").environ.get("KIT_PART_SECONDS") or v.get("part_seconds", 3900))
        out, start, acc = [], 0, 0.0
        for f in range(total):
            acc += inside if f0 <= f < f1 else outside
            if acc >= target or f == total - 1:
                out.append((start, f + 1))
                start, acc = f + 1, 0.0
        return out
    n = int(v.get("film_parts") or v.get("parts") or 1)
    return [(total * i // n, total * (i + 1) // n) for i in range(n)]


def audio_filter(v: dict) -> str:
    """As tools/style_test_vars.py: pad to exactly the film's length; fade only an excerpt."""
    d = float(v["seconds"])
    if v.get("af"):
        af = re.sub(r",?apad$", "", v["af"])
        return af if "whole_dur" in af else f"{af},apad=whole_dur={d}"
    af = f"apad=whole_dur={d}"
    if v.get("fade", True):
        af = f"afade=t=in:d=0.35,afade=t=out:st={d - 1.0}:d=1.0,{af}"
    return af


def features(v: dict) -> str:
    """Features given with the film (the request's "features", or the film's committed data). Empty when there are
    none: then lib.sh song_features makes them from the recording, kept per recording and settings (a file left in
    work/ by an earlier run is never taken, since it may come from another recording)."""
    for p in (v.get("features"), f"engine/songs/s{v['key']}_film_data/features.npz"):
        if p and (ROOT / p).is_file():
            return str(ROOT / p)
    return ""


def cmd_vars(song: str, part: str | None = None) -> None:
    v = settings(song)
    res = v.get("res", "1080p")
    w, h = (3840, 2160) if res == "4k" else (1920, 1080)
    ps = parts(v)
    out = dict(
        KEY=v["key"], NUM=v["num"], TITLE=v.get("title", ""), ROUTE=v.get("route", ""), BRANCH=v.get("branch", ""),
        ENGINE=v["engine"], REQ=v["request"], FILM=v["film"], FLAGS=v.get("flags", ""),
        COMPOSITE=1 if v.get("composite") else 0, RENDER=v.get("render", ""), BK=v.get("song", ""),
        ID=v.get("audio_id", ""), S=v["start"], D=float(v["seconds"]), FPS=int(v["fps"]), TOTAL=v["total"],
        AF=audio_filter(v), NAME=v.get("name", f"{v['key']} film"), FOLDER=v.get("folder", ""), W=w, H=h,
        PARTS=len(ps), PARTS_FOLDER=v["parts_folder"], BRANCH_PREFIX=v["branch_prefix"], FEATURES=features(v),
        PLAN=v.get("plan", ""), FW0=v.get("film_window", [0, v["total"]])[0],
        FW1=v.get("film_window", [0, v["total"]])[1],
        HOLD="" if end_hold(v) is None else f"{end_hold(v):.3f}",
    )
    if part is not None:
        k = int(part)
        if not 0 <= k < len(ps):
            sys.exit(f"Song {v['key']} has parts 0 to {len(ps) - 1}; there is no part {k}")
        a, b = ps[k]
        out.update(PART=k, NN=f"{k:03d}", A=a, B=b)
    print("\n".join(f"{x}={shlex.quote(str(y))}" for x, y in out.items()))


def cmd_parts(song: str) -> None:
    for i, (a, b) in enumerate(parts(settings(song))):
        print(i, a, b)


def cmd_joins(song: str) -> None:
    print(",".join(str(a) for a, b in sorted(parts(settings(song)))[1:]))


def cmd_moments(song: str) -> None:
    """Nine stills at the plan's key moments, and the climaxes for the 10-second clips."""
    v = settings(song)
    d = float(v["seconds"])
    plan = load_plan(v)
    cues = ROOT / "tools/film_check/cues" / f"s{v['key']}.json"
    times = [float(m["t"]) for m in plan.get("big_moments", [])]
    if cues.is_file():
        times += [float(m["t"]) for m in json.loads(cues.read_text()).get("moments", []) if "t" in m]
    times = sorted({round(t, 2) for t in times if 0 <= t < d})
    while len(times) > 9:                      # keep the spread: drop the moment closest to its neighbour
        gaps = [times[i + 1] - times[i] for i in range(len(times) - 1)]
        i = gaps.index(min(gaps))
        times.pop(i + 1 if i + 1 < len(times) - 1 else i)
    music = float(v.get("music_seconds") or plan.get("song", {}).get("duration") or d)   # not the silent end hold
    fill = [min(music, d) * (i + 0.5) / 9 for i in range(9)]
    for t in fill:
        if len(times) >= 9:
            break
        if all(abs(t - x) > d / 30 for x in times):
            times.append(round(t, 2))
    times = sorted(times)[:9]
    # climaxes: the loudest 10-second stretches, at least 25 s apart (plan loudness, else the later big moments)
    loud = plan.get("loudness") or []
    hold = end_hold(v)
    last = (hold if hold is not None else d) - 5          # a climax clip ends before the still end hold
    climax = []
    if loud:
        step = max(loud[1][0] - loud[0][0], 0.1) if len(loud) > 1 else 0.5
        win = max(int(10 / step), 1)
        vals = [x[1] for x in loud]
        score = [(sum(vals[i:i + win]) / win, loud[i][0] + 5) for i in range(0, max(len(vals) - win, 1))]
        for s, c in sorted(score, reverse=True):
            if all(abs(c - x) >= 25 for x in climax) and 5 <= c <= last:
                climax.append(round(c, 2))
            if len(climax) == int(__import__("os").environ.get("KIT_CLIMAXES", 2)):
                break
    if not climax:
        m = hold if hold is not None else d                 # spread over the moving film, not the hold
        climax = [round(min(m * 0.62, last), 2), round(min(m * 0.85, last), 2)]
    print("STILLS=" + shlex.quote(",".join(f"{t:.2f}" for t in times)))
    print("CLIMAX=" + shlex.quote(",".join(f"{t:.2f}" for t in sorted(climax))))


class DecodeError(RuntimeError):
    """ffmpeg could not read the whole file: a check over what it did read would pass a broken video or recording."""


def decode(cmd: list[str], block: int):
    """Yield the raw output of an ffmpeg decode in blocks of `block` bytes (the last may be shorter). Raises
    DecodeError when ffmpeg fails or reports a decoding error, so a check never passes on part of a file."""
    p = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    import threading
    err: list[bytes] = []
    t = threading.Thread(target=lambda: err.append(p.stderr.read()), daemon=True)   # never blocks on a full pipe
    t.start()
    try:
        while True:
            b = p.stdout.read(block)
            if not b:
                break
            yield b
    finally:
        p.stdout.close()
        rc = p.wait()
        t.join()
        p.stderr.close()
    msg = b"".join(err).decode(errors="replace").strip()
    if rc != 0 or msg:
        raise DecodeError(f"ffmpeg could not decode {Path(cmd[cmd.index('-i') + 1]).name} (exit {rc}): "
                          + (msg.splitlines()[-1] if msg else "no message"))


def gray_frames(video: str, w: int = 320, h: int = 180):
    import numpy as np
    for b in decode(["ffmpeg", "-nostdin", "-v", "error", "-i", video, "-vf", f"scale={w}:{h}", "-f", "rawvideo",
                     "-pix_fmt", "gray", "-"], w * h):
        if len(b) < w * h:
            raise DecodeError(f"{Path(video).name} ends inside a frame")
        yield np.frombuffer(b, np.uint8).astype(np.int16)


def end_hold(v: dict) -> float | None:
    """Where the still end hold begins, in seconds: the settled end card holds for the last 15 seconds (concert bible
    section 7). "end_hold" in the song's settings wins; else the end of the music when it is known; else 15 s before
    the end. None for a film too short to have one (a test or an excerpt)."""
    d = float(v["seconds"])
    if v.get("end_hold") is not None:
        return float(v["end_hold"])
    if d < 30:
        return None
    music = v.get("music_seconds") or load_plan(v).get("song", {}).get("duration")
    return min(float(music), d - 15) if music else d - 15


def cmd_frames(video: str, fps: str, joins: str = "", hold: str = "") -> int:
    """The finish checks of tools/style_test_frames.py (seams, frozen runs) plus sudden flashes. Frames from HOLD
    seconds on (the intended still end card) are not counted as frozen."""
    import numpy as np
    fps = int(fps)
    prev, diffs, means = None, [], []
    try:
        for a in gray_frames(video):
            means.append(float(a.mean()))
            if prev is not None:
                diffs.append(float(np.abs(a - prev).mean()))
            prev = a
    except DecodeError as e:
        print(f"FRAMES FAIL: {e} (after {len(means)} frames); a cut-off or damaged picture is never passed")
        print("SEAMS FAIL (not decoded) FROZEN FAIL (not decoded) FLASH FAIL (not decoded)")
        return 1
    n, d = len(means), np.array(diffs)
    if n < 3:
        print("FRAMES FAIL: fewer than 3 frames decoded")
        return 1
    print(f"frames decoded {n}; median step {np.median(d):.4f}; darkest frame mean {min(means):.1f} at {int(np.argmin(means))}")
    stop = min(n - fps, int(float(hold) * fps)) if hold.strip() else n - fps
    runs, run = [], 0
    for i, z in enumerate(d == 0.0):
        run = run + 1 if (z and fps <= i < stop) else 0
        if run == int(fps * 0.5):
            runs.append(i)
    note = f" (the still end hold from {float(hold):.2f} s is not counted)" if hold.strip() else ""
    print(f"identical neighbours {int((d == 0.0).sum())}; frozen runs over 0.5 s {len(runs)} {runs[:10]}{note}")
    bad = []
    for b in [int(x) for x in joins.split(",") if x.strip()]:
        if not 1 <= b < n:
            continue
        around = np.concatenate([d[max(b - 12, 0):b - 1], d[b:b + 11]])
        ratio = d[b - 1] / max(float(np.median(around)) if len(around) else 0.0, 1e-3)
        if ratio > 6.0:
            bad.append((b, round(ratio, 1)))
        print(f"join at frame {b}: step {d[b - 1]:.4f}, ratio to neighbours {ratio:.2f}")
    m = np.array(means)
    flash = [i for i in range(1, n - 1) if m[i] - max(m[i - 1], m[i + 1]) > 40]
    print(f"single-frame flashes {len(flash)} {flash[:10]}")
    ok = not bad and not runs and not flash
    print("SEAMS", "PASS" if not bad else f"FAIL {bad}", "FROZEN", "PASS" if not runs else "FAIL",
          "FLASH", "PASS" if not flash else "FAIL")
    return 0 if ok else 1


def probe(video: str) -> dict:
    return json.loads(subprocess.check_output(
        ["ffprobe", "-v", "error", "-count_frames", "-show_entries",
         "stream=codec_type,width,height,r_frame_rate,nb_read_frames,duration:format=duration", "-of", "json", video]))


def cmd_final(video: str, d: str, fps: str, w: str, h: str) -> int:
    d, fps, w, h = float(d), int(fps), int(w), int(h)
    j = probe(video)
    v = [s for s in j["streams"] if s["codec_type"] == "video"][0]
    a = [s for s in j["streams"] if s["codec_type"] == "audio"]
    want = round(d * fps)
    checks = {
        "size": (v["width"], v["height"]) == (w, h),
        "rate": v["r_frame_rate"] == f"{fps}/1",
        "frames": int(v["nb_read_frames"]) == want,
        "one audio stream": len(a) == 1,
        "length": abs(float(j["format"]["duration"]) - d) < 0.1,
    }
    print(f"LENGTH {'PASS' if all(checks.values()) else 'FAIL'}: {v['width']}x{v['height']} {v['r_frame_rate']} "
          f"{v['nb_read_frames']} frames (want {want}), {len(a)} audio, {float(j['format']['duration']):.2f} s "
          f"(want {d:.2f}); " + ", ".join(k for k, ok in checks.items() if not ok))
    return 0 if all(checks.values()) else 1


def cmd_audio(video: str, d: str, source: str = "") -> int:
    """Not silent, not clipped, as long as the film. Clipping is looked for in SOURCE (the music as it went into the
    film, before AAC, which rounds off the flat tops clipping leaves) when given, else in the film itself."""
    d = float(d)
    out = subprocess.run(["ffmpeg", "-hide_banner", "-i", video, "-map", "0:a", "-af", "volumedetect", "-f", "null", "-"],
                         capture_output=True, text=True).stderr
    mean = re.search(r"mean_volume: (-?[\d.]+|-inf) dB", out)
    peak = re.search(r"max_volume: (-?[\d.]+|-inf) dB", out)
    mean = float(mean.group(1)) if mean and mean.group(1) != "-inf" else -999.0
    peak = float(peak.group(1)) if peak and peak.group(1) != "-inf" else -999.0
    a = [s for s in probe(video)["streams"] if s["codec_type"] == "audio"]
    dur = float(a[0].get("duration") or 0) if a else 0.0
    try:
        runs = clipped_runs(source or video)
    except DecodeError as e:
        print(f"AUDIO FAIL: {e}; clipping cannot be judged on part of the music")
        return 1
    ok = mean > -45 and peak <= 0.0 and runs <= CLIP_RUNS_ALLOWED and abs(dur - d) < 0.15
    print(f"AUDIO {'PASS' if ok else 'FAIL'}: mean {mean:.1f} dB, peak {peak:.1f} dB, "
          f"{runs} clipped stretches (allowed {CLIP_RUNS_ALLOWED}), {dur:.2f} s of sound (want {d:.2f})")
    return 0 if ok else 1


CLIP_RUNS_ALLOWED = 20     # a master may touch full scale now and then; clipping holds it for samples in a row


def clipped_runs(video: str, level: float = 0.998, length: int = 4) -> int:
    """Stretches where a channel stays at full scale (|sample| >= level) for `length` samples or more in a row: the
    flat tops that clipping leaves. A peak reading cannot show them, since clipped audio peaks at exactly 0 dB."""
    import numpy as np
    runs, carry = 0, np.zeros(2, dtype=np.int64)
    for b in decode(["ffmpeg", "-nostdin", "-v", "error", "-i", video, "-map", "0:a:0", "-ac", "2", "-f", "f32le",
                     "-"], 2 * 4 * 48000):
        if len(b) < 8:
            continue          # the last few bytes; the loop still runs to the end so a decode failure is seen
        x = np.abs(np.frombuffer(b[: len(b) // 8 * 8], np.float32).reshape(-1, 2)) >= level
        for c in range(2):
            col = x[:, c].astype(np.int8)
            # run lengths of full-scale samples, carrying a run across the read boundary
            edges = np.diff(np.concatenate(([0], col, [0])))
            starts, ends = np.flatnonzero(edges == 1), np.flatnonzero(edges == -1)
            lens = ends - starts
            if len(lens) and starts[0] == 0:
                lens[0] += carry[c]
            elif carry[c] >= length:
                runs += 1
            open_end = len(lens) and ends[-1] == len(col)
            runs += int(((lens[:-1] if open_end else lens) >= length).sum())
            carry[c] = lens[-1] if open_end else 0
    runs += int((carry >= length).sum())
    return runs


PEOPLE_MODULES = {"figure", "figures", "actor", "body", "crowd", "pairs", "gestures", "acting", "people",
                  "advanced_dance", "concert_dance", "concert_fan"}
PEOPLE_WORDS = re.compile(r"\b(person|people|figure|figures|hand|hands|human|man|woman|child|children|arm|arms|"
                          r"finger|fingers|face|faces|silhouette)\b", re.I)
DASHES = ("\u2013", "\u2014")   # en and em dash


def strings_in(path: Path):
    """(line, text) of every string literal in a Python file: what can reach the screen. Comments are skipped."""
    try:
        for t in tokenize.generate_tokens(io.StringIO(path.read_text()).readline):
            if t.type == tokenize.STRING:
                yield t.start[0], t.string
    except (tokenize.TokenError, SyntaxError, UnicodeDecodeError):
        return


def imports_in(text: str) -> list[tuple[int, str, int]]:
    """(line, dotted name, relative level) of everything a Python file imports, anywhere in it (inside functions
    too), not in comments or docstrings. `from p3d import pairs, acting` gives "p3d", "p3d.pairs" and "p3d.acting",
    so a module brought in by name is seen as well as one named in the `from` part."""
    out: list[tuple[int, str, int]] = []
    try:
        tree = ast.parse(text)
    except (SyntaxError, ValueError):
        tree = None
    if tree is not None:
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                out += [(node.lineno, a.name, 0) for a in node.names]
            elif isinstance(node, ast.ImportFrom):
                base = node.module or ""
                if base:
                    out.append((node.lineno, base, node.level))
                out += [(node.lineno, f"{base}.{a.name}" if base else a.name, node.level)
                        for a in node.names if a.name != "*"]
        return sorted(set(out))
    # a file Python cannot read (a fragment, another version's syntax): the import lines by pattern
    for m in re.finditer(r"^[ \t]*from[ \t]+(\.*)([\w.]*)[ \t]+import[ \t]+\(?([^)#\n]*(?:\n[^)#]*)?)", text, re.M):
        line, base = text[:m.start()].count("\n") + 1, m.group(2)
        if base:
            out.append((line, base, len(m.group(1))))
        for name in re.split(r"[,\s]+", re.sub(r"\bas\s+\w+", "", m.group(3))):
            if re.fullmatch(r"\w+", name):
                out.append((line, f"{base}.{name}" if base else name, len(m.group(1))))
    for m in re.finditer(r"^[ \t]*import[ \t]+([\w.,\t ]+)", text, re.M):
        line = text[:m.start()].count("\n") + 1
        for name in re.split(r"\s*,\s*", re.sub(r"\bas\s+\w+", "", m.group(1)).strip()):
            if re.fullmatch(r"[\w.]+", name):
                out.append((line, name, 0))
    return sorted(set(out))


def module_files(f: Path, dotted: str, level: int) -> list[Path]:
    """Where an import in file f can come from in this checkout: beside f, under engine/, or (relative) above f;
    a module file or a package's __init__.py."""
    rel = dotted.replace(".", "/")
    if level > len(f.parents):
        return []
    bases = [f.parents[level - 1]] if level else [f.parent, ROOT / "engine"]
    return [p for b in bases for p in (b / f"{rel}.py", b / rel / "__init__.py") if p.is_file()]


def cmd_scan(song: str) -> int:
    v = settings(song)
    files = [ROOT / v["film"]] if v["engine"] == "blender" else []
    if v.get("render"):
        files += [ROOT / x for x in v["render"].split() if x.endswith(".py")]
    if v.get("song"):
        files.append(ROOT / "engine/songs" / f"{v['song']}.py")
    files = [f for f in files if f.is_file()]
    if not files:
        print(f"SCAN FAIL: none of the film's source files are in this checkout (is this the song's branch, {v.get('branch')}?)")
        return 1
    # follow the film's own local imports one level (kit.py, the song's kit folder, engine modules and packages,
    # including the modules named in `from p3d import pairs`)
    more = []
    for f in files:
        for _, dotted, level in imports_in(f.read_text()):
            for cand in module_files(f, dotted, level):
                if cand not in files and cand not in more:
                    more.append(cand)
    files += more
    fails, looks = [], []
    people_rule = v["num"] <= 9
    for f in files:
        rel = f.relative_to(ROOT)
        text = f.read_text()
        if people_rule:
            seen = set()
            for line, dotted, _ in imports_in(text):
                for part in dotted.split("."):
                    if part in PEOPLE_MODULES and (line, part) not in seen:
                        seen.add((line, part))
                        fails.append(f"{rel}:{line} loads a people module ({part}): Songs 1 to 9 have no people or hands")
        for line, s in strings_in(f):
            if any(c in s for c in DASHES):
                fails.append(f"{rel}:{line} a long dash in text that can reach the screen: use a comma or a plain hyphen")
            short = not s.lstrip("rbfuRBFU").startswith(('"""', "'''")) and len(s.split()) <= 8   # not a docstring
            if people_rule and short and PEOPLE_WORDS.search(s) \
                    and not re.search(r"symbol|expression|emblem|clock|hand_?le|hand-?(made|shaped)", s, re.I):
                looks.append(f"{rel}:{line} {s[:70]}")
    plan = load_plan(v)
    shown = {k: plan.get(k) for k in ("title_lines", "words", "FILM_CARDS", "ending") if k in plan}
    shown["name"] = v.get("name", "")
    if any(c in json.dumps(shown, ensure_ascii=False) for c in DASHES):
        fails.append(f"{v.get('plan')} or the film name has a long dash in on-screen text (titles, words, cards)")
    print(f"scanned {len(files)} source files: " + ", ".join(str(f.relative_to(ROOT)) for f in files))
    for x in fails:
        print("  FAIL", x)
    for x in looks[:12]:
        print("  LOOK (mentions people or hands; check the stills)", x)
    print("SCAN", "PASS" if not fails else f"FAIL ({len(fails)})", f"looks {len(looks)}")
    return 1 if fails else 0


def cmd_people(sheet_dir: str) -> int:
    """A second opinion on the stills: OpenCV's person detector. Abstract scenes can fool it, so it only asks for a
    look; the source scan above is the rule."""
    try:
        import cv2
        hog = cv2.HOGDescriptor()
    except (ImportError, AttributeError):
        print("PEOPLE skipped: this OpenCV has no person detector (the source scan still applies)")
        return 0
    hog.setSVMDetector(cv2.HOGDescriptor_getDefaultPeopleDetector())
    hits = []
    for p in sorted(Path(sheet_dir).glob("*.png")):
        img = cv2.imread(str(p))
        if img is None:
            continue
        img = cv2.resize(img, (960, int(960 * img.shape[0] / img.shape[1])))
        rects, weights = hog.detectMultiScale(img, winStride=(8, 8), scale=1.05)
        strong = [float(w) for w in (weights.ravel() if len(weights) else []) if w > 1.2]
        if strong:
            hits.append(f"{p.name} ({len(strong)} shape{'s' if len(strong) > 1 else ''}, score {max(strong):.1f})")
    print("PEOPLE", "none seen by the detector" if not hits else "LOOK at: " + "; ".join(hits))
    return 0


def cmd_sheet(out: str, title: str, *images: str) -> int:
    """A labelled contact sheet: 3 pictures across, each with its file name (the time) under it."""
    from PIL import Image, ImageDraw, ImageFont
    imgs = [p for p in images if Path(p).is_file()]
    if not imgs:
        print("SHEET: no pictures")
        return 1
    tw, th, pad, cols = 640, 360, 12, 3
    rows = math.ceil(len(imgs) / cols)
    font_path = ROOT / "fonts/jost-latin-500-normal.ttf"
    font = ImageFont.truetype(str(font_path), 22) if font_path.is_file() else ImageFont.load_default()
    big = ImageFont.truetype(str(font_path), 30) if font_path.is_file() else font
    sheet = Image.new("RGB", (cols * (tw + pad) + pad, 60 + rows * (th + 40 + pad)), (18, 18, 22))
    d = ImageDraw.Draw(sheet)
    d.text((pad, 14), title, fill=(235, 235, 235), font=big)
    for i, p in enumerate(imgs):
        im = Image.open(p).convert("RGB")
        im.thumbnail((tw, th))
        x, y = pad + (i % cols) * (tw + pad), 60 + (i // cols) * (th + 40 + pad)
        sheet.paste(im, (x, y))
        label = re.sub(r"^0+(?=\d)", "", Path(p).stem).replace("s", " s") if Path(p).stem.endswith("s") else Path(p).stem
        d.text((x, y + th + 6), label, fill=(200, 200, 200), font=font)
    sheet.save(out, quality=88)
    print("SHEET", out)
    return 0


# ---------------------------------------------------------------------------------------------- input fingerprints
# What a film's frames are made from, as one hash: render_part.sh keeps a part's frames only while it is unchanged,
# stamps it into every finished part, and finish.sh joins only parts with the same one; lib.sh film_check keeps a
# pass under it. Every file counts (data, pictures, fonts, not only Python), named from the repository root so the
# same inputs give the same hash on every machine. Version 2 (2026-12-09): a part or a film-check pass recorded under
# the older Python-only hash no longer matches, so it is made again rather than trusted.
FINGERPRINT_VERSION = "concert-kit-inputs-2"
FINGERPRINT_SKIP_DIRS = {"__pycache__", "node_modules"}
FINGERPRINT_SKIP_SUFFIXES = {".pyc", ".pyo", ".log", ".tmp", ".part"}


def input_files(path: Path) -> list[Path]:
    """Every file under path (or path itself), leaving out caches and hidden files that running a film creates."""
    if path.is_file():
        return [path]
    if not path.is_dir():
        return []
    out = []
    for f in path.rglob("*"):
        parts = f.relative_to(path).parts
        if any(p in FINGERPRINT_SKIP_DIRS or p.startswith(".") for p in parts):
            continue
        if f.suffix in FINGERPRINT_SKIP_SUFFIXES or not f.is_file():
            continue
        out.append(f)
    return out


def file_digest(f: Path) -> bytes:
    h = hashlib.sha256()
    with f.open("rb") as s:
        for block in iter(lambda: s.read(1 << 20), b""):
            h.update(block)
    return h.digest()


def input_name(f: Path) -> str:
    try:
        return f.resolve().relative_to(ROOT.resolve()).as_posix() if f.is_absolute() else f.as_posix()
    except ValueError:
        return f"outside/{f.name}"       # a file outside the checkout: its place differs between machines


def fingerprint(text: str, paths: list[str] = (), content: list[str] = ()) -> str:
    """The hash of TEXT, every file under each of `paths` (by repository name and bytes; a missing path counts as
    missing), and the bytes alone of each `content` file (for a recording that is a Drive download on one machine
    and KIT_AUDIO on another). A content file that cannot be read is an error, never a silent gap."""
    h = hashlib.sha256(f"{FINGERPRINT_VERSION}\0{text}\0".encode())
    found: dict[str, Path] = {}
    for p in [Path(x) for x in paths if x]:
        a = p if p.is_absolute() else ROOT / p
        files = input_files(a)
        if not files:
            h.update(b"missing\0" + input_name(a).encode() + b"\0")
        for f in files:
            found[input_name(f)] = f
    for name in sorted(found):
        h.update(name.encode() + b"\0" + file_digest(found[name]) + b"\0")
    for i, c in enumerate(x for x in content if x):
        if not Path(c).is_file() or Path(c).stat().st_size == 0:
            raise FileNotFoundError(f"{c} is missing or empty")
        h.update(f"content {i}\0".encode() + file_digest(Path(c)) + b"\0")
    return h.hexdigest()


def cmd_fingerprint(text: str, *args: str) -> int:
    paths, content, it = [], [], iter(args)
    for a in it:
        if a == "--content":
            content.append(next(it, ""))
        else:
            paths.append(a)
    try:
        print(fingerprint(text, paths, content))
    except (FileNotFoundError, OSError) as e:
        print(f"fingerprint: {e}", file=sys.stderr)
        return 1
    return 0


def main() -> None:
    if len(sys.argv) < 3:
        sys.exit(__doc__)
    cmd, args = sys.argv[1], sys.argv[2:]
    fn = {"vars": cmd_vars, "parts": cmd_parts, "joins": cmd_joins, "moments": cmd_moments, "frames": cmd_frames,
          "final": cmd_final, "audio": cmd_audio, "scan": cmd_scan, "people": cmd_people,
          "sheet": cmd_sheet, "fingerprint": cmd_fingerprint}.get(cmd)
    if fn is None:
        sys.exit(__doc__)
    sys.exit(fn(*args) or 0)


if __name__ == "__main__":
    main()
