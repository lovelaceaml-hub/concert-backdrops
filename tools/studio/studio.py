#!/usr/bin/env python3
"""The scene studio: one command for looking at, checking and starting the concert's Blender films on this computer.

    python3 tools/studio/studio.py doctor                 is everything here that the studio needs?
    python3 tools/studio/studio.py songs                  which films exist and where
    python3 tools/studio/studio.py still 04 --at 65.2     one frame of Song 4, in under a minute
    python3 tools/studio/studio.py sheet 04               small frames across the whole film
    python3 tools/studio/studio.py check 04               the 5-minute check, with no rendering
    python3 tools/studio/studio.py clip 04 --from 60      ten moving seconds with the music
    python3 tools/studio/studio.py open 04 --at 65.2      the real scene, open in Blender to look around
    python3 tools/studio/studio.py new 05 "God Bless You!"    start a new film from the starter
    python3 tools/studio/studio.py fx                     the proof reel of the learned effects
    python3 tools/studio/studio.py rules                  Anthony's standing rules, from the concert bible

The film scripts live on each song's branch. The studio fetches the branch into its own folder under work/studio, so
every command works from any checkout and never touches the folder you are in. Add --here to use the folder you are
in instead. Results go to work/studio/out/<song>/. Nothing is uploaded unless you add --to-drive to clip.

The guide is STUDIO.md at the top of the repository.
"""
import argparse
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "tools" / "film_check"))
import filmcheck  # noqa: E402

DRIVE = Path.home() / "Library/CloudStorage"
ENGINE_FILES = ["engine/blender/kit.py", "engine/blender/passes.py", "engine/blender/particles.py",
                "engine/blender/post.py", "engine/blender/composite_film.py", "engine/blender/motion_pass.py"]


def git(*a, cwd=ROOT, check=True):
    return subprocess.run(["git", *a], cwd=str(cwd), capture_output=True, text=True, check=check).stdout.strip()


def local_ref(branch):
    return branch if re.fullmatch(r"[0-9a-f]{40}", branch) else f"refs/remotes/origin/{branch}"


def fetch_branch(branch, cwd=ROOT):
    ref = local_ref(branch)
    try:
        git("fetch", "-q", "origin", branch if ref == branch else f"refs/heads/{branch}:{ref}", cwd=cwd)
    except subprocess.CalledProcessError as error:
        sys.exit(f"Could not fetch {branch}: {error.stderr.strip()}")
    return ref


def songs():
    out = {k: v for k, v in json.loads((HERE / "songs.json").read_text()).items() if not k.startswith("_")}
    kit = ROOT / "tools" / "kit" / "songs.json"
    if kit.exists():
        for k, v in json.loads(kit.read_text()).items():
            if not k.startswith("_") and v.get("engine", "blender") == "blender":
                out.setdefault(k, {}).update({x: v[x] for x in ("title", "branch", "film") if x in v})
    return out


def catalog(sid):
    """The song's title and the length of its chosen recording, from the production catalog."""
    try:
        data = json.loads((ROOT / "project-docs/production-system/catalogs/songs.json").read_text())
        for song in data.get("songs", []):
            if song.get("id") == f"s{sid}":
                return song.get("title", ""), float(song.get("duration", {}).get("source_seconds_reported") or 0)
    except (OSError, ValueError):
        pass
    return "", 0.0


def song_id(text):
    m = re.search(r"(\d+)", text)
    if not m:
        sys.exit(f"Which song? Give its number, for example 04 (got '{text}').")
    return f"{int(m.group(1)):02d}"


def place(a):
    """The folder holding this song's film script, and the script itself."""
    sid = song_id(a.song)
    info = songs().get(sid)
    if a.here:
        base = Path.cwd()
        film = base / (info["film"] if info else f"engine/blender/s{sid}_film.py")
    else:
        if not info:
            sys.exit(f"Song {sid} has no film listed in tools/studio/songs.json. Add it, or use --here in its checkout.")
        base = ROOT / "work" / "studio" / "songs" / f"s{sid}"
        ref = fetch_branch(info["branch"])
        if not base.exists():
            base.parent.mkdir(parents=True, exist_ok=True)
            git("worktree", "add", "--detach", str(base), ref)
        else:
            git("checkout", "-q", "--detach", ref, cwd=base)
        film = base / info["film"]
    if not film.exists():
        sys.exit(f"No film script at {film}.")
    out = (base if a.here else ROOT) / "work" / "studio" / "out" / f"s{sid}"
    out.mkdir(parents=True, exist_ok=True)
    return sid, base, film, out, (info or {}).get("title") or catalog(sid)[0] or f"Song {int(sid)}"


def busy(a):
    if not a.force and os.getloadavg()[0] > 50:
        sys.exit(f"This computer is busy (load {os.getloadavg()[0]:.0f}). Try later, or add --force.")


def in_blender(a, film, out, mode, extra, window=False):
    cmd = [filmcheck.find_blender()] + ([] if window else ["-b", "--python-exit-code", "1"]) + \
        ["-P", str(ROOT / "tools/film_check/inblender.py"), "--", "--film", str(film), "--mode", mode, "--out", str(out),
         "--fonts", filmcheck.find_fonts(str(film), a.fonts)] + [str(x) for x in extra]
    if window:
        subprocess.Popen(cmd, cwd=str(film.parents[2]), stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        return
    proc = subprocess.run(["nice", "-n", "19"] + cmd, cwd=str(film.parents[2]), capture_output=True, text=True)
    for line in proc.stdout.splitlines():
        if line.startswith("FILMCHECK"):
            print("  " + line[10:])
    if proc.returncode:
        sys.exit("Blender stopped with an error:\n" + "\n".join((proc.stdout + proc.stderr).splitlines()[-25:]))


def recording(sid, base, wanted_seconds):
    """The song's recording in the Drive folder on this Mac. First choice: the very file the film was timed to (the
    Drive id in the song's render request, style_tests/blender/sNN_film.json). Otherwise the 'NN Title' sound file
    whose length is nearest the catalog's. Returns (file, how it was chosen) or None."""
    wanted_id = ""
    try:
        wanted_id = json.loads((base / f"style_tests/blender/s{sid}_film.json").read_text()).get("audio_id", "")
    except (OSError, ValueError):
        pass
    best = None
    for folder in DRIVE.glob("GoogleDrive-*/My Drive/Concert Backdrops - Songs"):
        for f in sorted(folder.glob(f"{sid} *")):
            if f.suffix.lower() not in (".mp3", ".m4a", ".wav"):
                continue
            if wanted_id:
                drive_id = subprocess.run(["xattr", "-p", "com.google.drivefs.item-id#S", str(f)],
                                          capture_output=True, text=True).stdout.strip()
                if drive_id == wanted_id:
                    return f, "the recording named in the film's render request"
            try:
                secs = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0",
                                             str(f)], capture_output=True, text=True).stdout.strip())
            except ValueError:
                continue
            score = abs(secs - wanted_seconds) + (5 if "(" in f.name else 0)
            if best is None or score < best[0]:
                best = (score, f)
    return (best[1], "chosen by length; check it is the recording the film was timed to, or pass --audio") if best else None


# ------------------------------------------------------------------------------------------------ commands
def cmd_doctor(a):
    rows = []

    def row(what, ok, note):
        rows.append((what, "ok" if ok else "MISSING" if ok is False else "note", note))
    try:
        exe = filmcheck.find_blender()
        ver = subprocess.run([exe, "--version"], capture_output=True, text=True).stdout.splitlines()[0]
        pin = json.loads((ROOT / "infra/toolchain.lock.json").read_text())["blender"]["version"]
        series = ".".join(pin.split(".")[:2])
        row("Blender", ver.startswith(f"Blender {series}."), f"{ver} at {exe} (render machines use {pin})")
    except SystemExit:
        row("Blender", False, "install Blender 5.2 from blender.org, or set BLENDER")
    row("ffmpeg", bool(shutil.which("ffmpeg")), shutil.which("ffmpeg") or "brew install ffmpeg")
    try:
        import numpy  # noqa: F401
        import PIL  # noqa: F401
        row("Python pictures (Pillow, numpy)", True, "installed")
    except Exception:
        row("Python pictures (Pillow, numpy)", False, "python3 -m pip install pillow numpy")
    try:
        row("Fonts (Cormorant Garamond, Jost)", True, filmcheck.find_fonts(str(ROOT / "engine/blender/x.py"), ""))
    except SystemExit:
        row("Fonts (Cormorant Garamond, Jost)", False, "python3 tools/setup_fonts.py (see STUDIO.md)")
    drive = list(DRIVE.glob("GoogleDrive-*/My Drive/Concert Backdrops - Songs"))
    row("Drive folder with the recordings", True if drive else None,
        str(drive[0]) if drive else "No desktop Drive mount. Supply a local recording with clip --audio.")
    row("Effects library", (ROOT / "engine/blender/fx.py").exists(), "engine/blender/fx.py")
    row("Film check", (ROOT / "tools/film_check/filmcheck.py").exists(), "tools/film_check")
    row("Concert kit for render machines", None if not (ROOT / "tools/kit/setup.sh").exists() else True,
        "tools/kit" if (ROOT / "tools/kit/setup.sh").exists() else "not on this branch yet (branch claude/concert-kit)")
    listening = subprocess.run(["lsof", "-nP", "-iTCP:9876", "-sTCP:LISTEN"], capture_output=True, text=True).stdout.strip()
    row("Blender connection for Claude (live scene)", None if not listening else True,
        "connected" if listening else "open Blender and start the connection in its side panel to use it; not needed for the studio")
    load = os.getloadavg()[0]
    row("This computer's load", True if load <= 50 else None,
        f"{load:.0f}" + (" (fine)" if load <= 50 else " (busy: the studio waits above 50; try later or add --force)"))
    for sid, info in sorted(songs().items()):
        ref = local_ref(info["branch"])
        have_ref = subprocess.run(["git", "cat-file", "-e", f"{ref}^{{commit}}"], cwd=ROOT, stderr=subprocess.DEVNULL).returncode == 0
        if not have_ref:
            row(f"Song {int(sid)} film script", None, f"{info['branch']} will be fetched when the song opens")
            continue
        have = subprocess.run(["git", "cat-file", "-e", f"{ref}:{info['film']}"],
                              cwd=ROOT, capture_output=True).returncode == 0
        row(f"Song {int(sid)} film script", have, f"{info['branch']}:{info['film']}")
    width = max(len(r[0]) for r in rows)
    for what, state, note in rows:
        print(f"{what.ljust(width)}  {state.ljust(7)}  {note}")
    if any(r[1] == "MISSING" for r in rows):
        sys.exit(1)


def cmd_songs(a):
    for sid, info in sorted(songs().items()):
        print(f"{sid}  {info['title']}\n    branch {info['branch']}\n    film   {info['film']}")
    print("\nSongs not listed have no Blender film script yet. Start one with: studio.py new NN \"Title\"")


def cmd_still(a):
    busy(a)
    sid, base, film, out, title = place(a)
    in_blender(a, film, out / "still", "render", ["--times", f"{a.at:.2f}", "--scale", a.scale, "--samples", a.samples] +
               ([] if a.cpu else ["--gpu"]))
    src = out / "still" / "raw" / f"t{a.at:07.2f}.png"
    dst = out / f"still_{a.at:07.2f}.png"
    shutil.copyfile(src, dst)
    print(f"Song {int(sid)} at {filmcheck.clock(a.at)}: {dst}")


def cmd_check(a, what="check"):
    sid, base, film, out, title = place(a)
    cmd = [sys.executable, str(ROOT / "tools/film_check/filmcheck.py"), what, "--film", str(film), "--out", str(out)]
    for flag in ("force", "cpu", "reuse"):
        if getattr(a, flag, False):
            cmd.append("--" + flag)
    if a.fonts:
        cmd += ["--fonts", a.fonts]
    own = base / "tools/film_check/cues" / f"s{sid}.json"       # a song's branch may carry newer moments than main
    if own.exists():
        cmd += ["--cues", str(own)]
    sys.exit(subprocess.run(cmd, cwd=str(base)).returncode)


def cmd_sheet(a):
    cmd_check(a, "sheet")


def cmd_all(a):
    cmd_check(a, "all")


def cmd_clip(a):
    busy(a)
    sid, base, film, out, title = place(a)
    n = int(round(a.seconds * a.fps))
    times = [a.start + k / a.fps for k in range(n)]
    work = out / f"clip_{int(a.start):04d}"
    shutil.rmtree(work, ignore_errors=True)
    print(f"Rendering {n} frames of Song {int(sid)} from {filmcheck.clock(a.start)} at {a.fps:g} frames a second...")
    in_blender(a, film, work, "render", ["--times", ",".join(f"{t:.4f}" for t in times), "--scale", a.scale,
                                         "--samples", a.samples] + ([] if a.cpu else ["--gpu"]))
    frames = sorted((work / "raw").glob("t*.png"))
    seq = work / "seq"
    seq.mkdir()
    for i, f in enumerate(frames):
        os.link(f, seq / f"{i:05d}.png")
    total = 0.0
    text = film.read_text()
    m = re.search(r"^TOTAL\s*=\s*([0-9.]+)", text, re.M)
    if m:
        total = float(m.group(1))
    audio = Path(a.audio) if a.audio else None
    found = None
    if audio is None:
        found = recording(sid, base, catalog(sid)[1] or max(0.0, total - 15.0))
        audio = found[0] if found else None
    name = f"Song {sid} - {title} - studio clip {filmcheck.clock(a.start).replace(':', 'm')}s for {a.seconds:g}s.mp4"
    dst = out / name
    cmd = ["ffmpeg", "-v", "error", "-y", "-framerate", f"{a.fps:g}", "-i", str(seq / "%05d.png")]
    if audio:
        cmd += ["-ss", f"{a.start:.3f}", "-t", f"{a.seconds:.3f}", "-i", str(audio)]
    cmd += ["-vf", "scale=1280:720:flags=lanczos", "-c:v", "libx264", "-preset", "medium", "-crf", "17", "-pix_fmt", "yuv420p"]
    if audio:
        cmd += ["-c:a", "aac", "-b:a", "192k", "-shortest"]
    subprocess.run(cmd + [str(dst)], check=True)
    took = json.loads((work / "render.json").read_text())
    print(f"Clip: {dst}")
    print(f"  {sum(took['seconds']):.0f} s of rendering, {sum(took['seconds']) / n:.1f} s a frame. A plain small render: no glow pass, "
          "no motion blur, no title or emblem.")
    print(f"  Music: {audio.name if audio else 'none found'}" + (f" ({found[1]})" if found else ""))
    if a.to_drive:
        for folder in DRIVE.glob("GoogleDrive-*/My Drive/Concert Backdrops - Songs"):
            shutil.copyfile(dst, folder / name)
            print(f"  Copied to the top of the Drive folder: {name}")


def cmd_open(a):
    sid, base, film, out, title = place(a)
    in_blender(a, film, out, "open", ["--times", f"{a.at:.2f}"], window=True)
    print(f"Blender is opening Song {int(sid)} at {filmcheck.clock(a.at)}. It is the real scene: turn it, look through the camera, "
          "change a light. Nothing you change there is saved to the film script.")


def cmd_new(a):
    sid = song_id(a.song)
    base = Path.cwd()
    film = base / f"engine/blender/s{sid}_film.py"
    if film.exists():
        sys.exit(f"{film} already exists.")
    missing = [f for f in ENGINE_FILES if not (base / f).exists()]
    if missing:
        ref = fetch_branch(a.engine_from, base)
        tar = subprocess.run(["git", "archive", ref, *missing], cwd=str(base), capture_output=True)
        if tar.returncode:
            sys.exit(f"Could not take the shared engine files from {a.engine_from}: {tar.stderr.decode()[:300]}")
        subprocess.run(["tar", "-x"], cwd=str(base), input=tar.stdout, check=True)
        print(f"Took the shared engine files from {a.engine_from}: " + ", ".join(Path(m).name for m in missing))
    if not (base / "engine/blender/fx.py").exists():
        shutil.copyfile(ROOT / "engine/blender/fx.py", base / "engine/blender/fx.py")
    film.parent.mkdir(parents=True, exist_ok=True)
    text = (HERE / "starter_film.py").read_text().replace("SONG_TITLE", a.title.replace('"', "'")).replace("sNN", f"s{sid}")
    film.write_text(text)
    cue = base / "tools/film_check/cues" / f"s{sid}.json"
    if cue.parent.exists() and not cue.exists():
        cue.write_text(json.dumps({"about": f"Moments in Song {int(sid)} that the audience must be able to see.",
                                   "moments": [{"name": "the light reaches the heart", "t": 9.0, "point": [0.0, 0.0, 0.6],
                                                "note": "from the starter; replace with this song's own moments"}]}, indent=2) + "\n")
    print(f"Started {film.relative_to(base)}.")
    print(f"  Look at it:  python3 {Path(__file__).relative_to(ROOT)} still {sid} --at 9 --here")
    print(f"  Check it:    python3 {Path(__file__).relative_to(ROOT)} check {sid} --here")
    print("  Then replace the starter's scene with this song's own world. STUDIO.md has the steps.")


def cmd_fx(a):
    cmd = [sys.executable, str(ROOT / "tools/fx_demo/make_reel.py"), "--out", str(ROOT / "work/studio/out/fx")]
    if a.still:
        cmd.append("--still")
    if a.only:
        cmd += ["--only", a.only]
    if a.force:
        cmd.append("--force")
    if a.cpu:
        cmd.append("--cpu")
    sys.exit(subprocess.run(cmd, cwd=str(ROOT)).returncode)


def cmd_rules(a):
    """Print the concert bible's first three sections (what the concert needs, the hard rules, the emotional arc)."""
    bible = (ROOT / "project-docs/concert-bible/CONCERT-BIBLE.md").read_text()
    m = re.search(r"^## 1\..*?(?=^## 4\.)", bible, re.M | re.S)
    print((m.group(0).strip() if m else "Sections 1 to 3 were not found in the concert bible.") + "\n")
    print("The rest of the concert bible (project-docs/concert-bible/CONCERT-BIBLE.md):")
    for h in re.findall(r"^## ([4-9]\. .*|1[0-9]\. .*)$", bible, re.M):
        print("  " + h)


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="what", required=True)

    def song(name, fn, **kw):
        q = sub.add_parser(name, **kw)
        q.add_argument("song")
        q.add_argument("--here", action="store_true", help="use the folder you are in, not the song's branch")
        q.add_argument("--force", action="store_true", help="run even when this computer is busy")
        q.add_argument("--fonts", default="")
        q.add_argument("--cpu", action="store_true", help="render on the processor, not the graphics chip")
        q.set_defaults(fn=fn)
        return q

    sub.add_parser("doctor").set_defaults(fn=cmd_doctor)
    sub.add_parser("songs").set_defaults(fn=cmd_songs)
    sub.add_parser("rules").set_defaults(fn=cmd_rules)
    q = song("still", cmd_still)
    q.add_argument("--at", type=float, required=True, help="seconds into the film")
    q.add_argument("--scale", type=float, default=0.5, help="size as a share of 1920 x 1080")
    q.add_argument("--samples", type=int, default=16)
    song("check", cmd_check).add_argument("--reuse", action="store_true", help="write the report again from the last scan")
    song("sheet", cmd_sheet)
    song("all", cmd_all)
    q = song("clip", cmd_clip)
    q.add_argument("--from", dest="start", type=float, required=True, help="seconds into the film")
    q.add_argument("--seconds", type=float, default=10.0)
    q.add_argument("--fps", type=float, default=24.0)
    q.add_argument("--scale", type=float, default=1 / 3)
    q.add_argument("--samples", type=int, default=8)
    q.add_argument("--audio", default="", help="the recording to lay under it (default: found in the Drive folder)")
    q.add_argument("--to-drive", action="store_true", help="also copy the clip to the top of the Drive folder")
    song("open", cmd_open).add_argument("--at", type=float, default=0.0)
    q = sub.add_parser("new")
    q.add_argument("song")
    q.add_argument("title")
    q.add_argument("--engine-from", default=songs()["04"]["branch"], help="the branch to take the shared engine files from")
    q.set_defaults(fn=cmd_new)
    q = sub.add_parser("fx")
    q.add_argument("--still", action="store_true")
    q.add_argument("--only", default="")
    q.add_argument("--force", action="store_true")
    q.add_argument("--cpu", action="store_true", help="on a machine with no graphics chip (a cloud session)")
    q.set_defaults(fn=cmd_fx)
    a = p.parse_args()
    a.fn(a)


if __name__ == "__main__":
    main()
