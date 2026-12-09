#!/usr/bin/env python3
"""Check a concert film before it is rendered, and make a quick sheet of small frames to look at.

    python3 tools/film_check/filmcheck.py check --film PATH/engine/blender/s04_film.py
    python3 tools/film_check/filmcheck.py sheet --film PATH/engine/blender/s04_film.py
    python3 tools/film_check/filmcheck.py all   --film PATH/engine/blender/s04_film.py

"check" builds the film's scene in Blender without rendering and steps through the whole song. It reports, in plain
words: how long each piece of lettering can really be read, whether it stays inside the picture and uncovered,
whether the camera ever stops or cuts, how close things come to the lens, whether the moments named in the cue file
are in view when they happen, whether each expression's lettering carries its own colour, and whether a frame comes
out the same wherever a render part starts. It takes a few minutes and uses no render machines. It exits 2 (FAIL) when
the film fails concert bible section 9: the whole film was not stepped through, the drama test fails, or any
lettering is not fx.Line. Everything else is reported only.

"sheet" renders a few small frames (evenly spaced, plus the middle of every read and every cue) on this computer and
lays them out on one picture, with each frame's brightness and how much of it is near white.

See README.md in this folder. Blender is found through $BLENDER, .tools/blender-*/ or the Blender app.
"""
import argparse
import colorsys
import glob
import json
import math
import os
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
READ_SECONDS = 4.0                # a reading-time guide, reported only (the 4-second rule left the bible on 2026-12-04)
EDGE = 0.03                       # lettering should stay this far inside the picture (3 % of its width and height)
# Anthony, 2026-12-04: "It needs emotion. It needs to be dramatic. There needs to be climax and low moments." (concert bible, sections 3 and 5)
DRAMA_WINDOW = 8.0                # seconds of the quietest and the loudest music that are compared
DRAMA_MOVE = 3.0                  # at the loudest the camera moves at least this many times as much as at the quietest
DRAMA_LIGHT = 2.0                 # and the scene's light is at least this many times as strong
# The campaign site's colours (heavenlymotherslove.org, style.css) with each expression's exact wording.
NINE = {
    "Greeting": ("#FF4B5A", "How are you?"),
    "Gratitude": ("#FFAF4C", "Thank you. It's all thanks to you. You've worked hard."),
    "Apology": ("#FFCD01", "I'm sorry. It must have been hard on you."),
    "Inclusiveness": ("#28BB4A", "It's okay. I understand."),
    "Concession": ("#3DB4FF", "Please, after you."),
    "Respect": ("#637AFF", "I'd love to hear more about your thoughts."),
    "Encouragement": ("#A768FF", "I'll pray (or root) for you. Everything will go well."),
    "Consideration": ("#FF56AA", "Can I give you a hand with anything?"),
    "Compliment": ("#304D9B", "You're amazing. You're doing great!"),
}


# ------------------------------------------------------------------------------------------------ small helpers
def clock(t):
    return f"{int(t // 60)}:{t % 60:04.1f}"


def plain(text):
    for a, b in (("’", "'"), ("‘", "'"), ("“", ""), ("”", ""), ('"', ""), ("\n", " ")):
        text = text.replace(a, b)
    return " ".join(text.split())


def hue_of_hex(h):
    r, g, b = (int(h[i:i + 2], 16) / 255 for i in (1, 3, 5))
    return colorsys.rgb_to_hsv(r, g, b)


def to_srgb(v):
    v = max(0.0, min(1.0, v))
    return 12.92 * v if v <= 0.0031308 else 1.055 * v ** (1 / 2.4) - 0.055


def find_blender():
    root = Path.cwd()
    lock = root / "infra/toolchain.lock.json"
    cands = [os.environ.get("BLENDER", ""), os.environ.get("BLENDER_BIN", "")]
    if lock.is_file():
        spec = json.loads(lock.read_text())["blender"]
        cands.append(str(root / ".tools" / spec["archive"].removesuffix(".tar.xz") / "blender"))
    cands += sorted(glob.glob(str(Path.cwd() / ".tools/blender-*/blender")), reverse=True)
    cands += ["/Applications/Blender.app/Contents/MacOS/Blender", shutil.which("blender") or ""]
    for c in cands:
        if c and Path(c).exists():
            return c
    sys.exit("Blender was not found. Set BLENDER to its program file.")


def find_fonts(film, given):
    if given:
        return given
    root = Path(film).resolve().parents[2]
    for c in (root / "fonts", Path.cwd() / "fonts", *Path.home().glob("Projects/concert-backdrops*/**/fonts")):
        if (Path(c) / "cormorant-garamond-latin-600-italic.ttf").exists():
            return str(c)
    sys.exit("The fonts folder was not found. Make it with tools/setup_fonts.py or pass --fonts.")


def blender(a, mode, extra):
    if not a.force and hasattr(os, "getloadavg") and os.getloadavg()[0] > 50:
        sys.exit(f"This computer is busy (load {os.getloadavg()[0]:.0f}). Try later, or add --force.")
    cmd = ["nice", "-n", "19", find_blender(), "-b", "--python-exit-code", "1", "-P", str(HERE / "inblender.py"), "--",
           "--film", str(Path(a.film).resolve()), "--mode", mode, "--out", str(a.out),
           "--fonts", find_fonts(a.film, a.fonts)] + [str(x) for x in extra]
    proc = subprocess.run(cmd, cwd=str(Path(a.film).resolve().parents[2]), capture_output=True, text=True)
    for line in proc.stdout.splitlines():
        if line.startswith("FILMCHECK"):
            print("  " + line[10:])
    if proc.returncode:
        tail = "\n".join((proc.stdout + proc.stderr).splitlines()[-25:])
        sys.exit(f"Blender stopped with an error while doing '{mode}':\n{tail}")


def runs(flags, times):
    """Stretches of time where flags is true: [(start, end, steps)]."""
    out, start, n = [], None, 0
    for f, t in zip(flags, times):
        if f and start is None:
            start, n = t, 0
        if f:
            n += 1
            last = t
        if not f and start is not None:
            out.append((start, last, n))
            start = None
    if start is not None:
        out.append((start, last, n))
    return out


# ------------------------------------------------------------------------------------------------ the check
def study(scan, repeat):
    meta, rows = scan["meta"], scan["rows"]
    dt = 1.0 / meta["fps"]
    times = [r["t"] for r in rows]
    report = dict(film=meta["film"], length=meta["total"], step=dt, words=[], camera={}, lens={}, cues=[], colours=[],
                  repeat=[], verdicts=[])

    # lettering
    for name, info in meta["texts"].items():
        seen = [(r["t"], r["words"][name]) for r in rows if name in r["words"]]
        if not seen:
            continue
        kinds = info["probes"]
        lights = [[w["values"][i] for _, w in seen] for i, (kind, _) in enumerate(kinds) if kind == "light"]
        light_ref = []
        for vals in lights:
            top = sorted(v for v in vals if v > 1e-6)
            light_ref.append(top[int(0.9 * (len(top) - 1))] if top else 0.0)

        def formed(w):
            li = 0
            for i, (kind, full) in enumerate(kinds):
                v = w["values"][i]
                if kind == "reveal" and v < full - 0.004:
                    return False
                if kind == "alpha" and v < 0.985:
                    return False
                if kind == "light":
                    ref = light_ref[li]
                    li += 1
                    if ref > 1e-6 and v < 0.85 * ref:
                        return False
            return True

        def inside(w, edge=EDGE):
            x0, y0, x1, y1 = w["box"]
            return w["front"] and x0 >= edge and y0 >= edge and x1 <= 1 - edge and y1 <= 1 - edge

        by_t = dict(seen)
        present = [t in by_t for t in times]
        ok_formed = [t in by_t and formed(by_t[t]) for t in times]
        ok_inside = [t in by_t and inside(by_t[t]) for t in times]
        ok_clear = [t in by_t and by_t[t]["crossed"] <= 1 and by_t[t]["facing"] >= 0.34 for t in times]
        readable = [a and b and c for a, b, c in zip(ok_formed, ok_inside, ok_clear)]
        best = max(runs(readable, times), key=lambda r: r[2], default=None)
        formed_best = max(runs(ok_formed, times), key=lambda r: r[2], default=None)
        on = runs(present, times)
        cut_off = [t for t in times if t in by_t and not inside(by_t[t], 0.0) and by_t[t]["front"]
                   and (not lights or by_t[t]["values"][[k for k, _ in kinds].index("light")] > 0.3 * (light_ref[0] or 1))]
        crossed = {}
        for t in times:
            if t in by_t and ok_formed[times.index(t)] and by_t[t]["crossed"] > 1:
                for n in by_t[t]["by"]:
                    crossed[n] = crossed.get(n, 0) + 1
        letters = [by_t[t]["letter"] for t, f in zip(times, readable) if f] or [w["letter"] for _, w in seen]
        entry = dict(
            text=plain(info["body"]), object=name, on_from=on[0][0], on_to=on[-1][1],
            on_seconds=round(sum(n for _, _, n in on) * dt, 2),
            formed_seconds=round(formed_best[2] * dt, 2) if formed_best else 0.0,
            read_seconds=round(best[2] * dt, 2) if best else 0.0,
            read_from=best[0] if best else None, read_to=best[1] if best else None,
            outside_seconds=round(len(cut_off) * dt, 2), outside_from=cut_off[0] if cut_off else None,
            crossed_by=sorted(crossed, key=crossed.get, reverse=True)[:3],
            crossed_seconds=round(max(crossed.values(), default=0) * dt, 2),
            letter_percent=round(100 * min(letters), 2), colours=info.get("colours", []))
        entry["verdict"] = ("ok" if entry["read_seconds"] >= READ_SECONDS else
                            "close" if entry["read_seconds"] >= READ_SECONDS - 2 * dt else "short")
        report["words"].append(entry)
    report["words"].sort(key=lambda w: w["on_from"])

    # camera: does it ever stop, does it cut
    steps, turns = [], []
    for a, b in zip(rows, rows[1:]):
        steps.append(sum((p - q) ** 2 for p, q in zip(a["cam"], b["cam"])) ** 0.5)
        dot = abs(sum(p * q for p, q in zip(a["rot"], b["rot"])))
        turns.append(2 * 57.29578 * __import__("math").acos(min(1.0, dot)))
    mid = sorted(steps)[len(steps) // 2] if steps else 0.0
    still = [s < 0.01 * mid and r < 0.005 for s, r in zip(steps, turns)] if mid > 0 else [False] * len(steps)
    stops = [(a, b + dt, n) for a, b, n in runs(still, times[:-1]) if n * dt >= 1.0]
    cuts = [times[i + 1] for i, (s, r) in enumerate(zip(steps, turns)) if (mid > 0 and s > 25 * mid and s > 0.05) or r > 20]
    gaps = [b - a for a, b in zip([0.0] + cuts, cuts + [meta["end"]])]
    report["camera"] = dict(stops=[dict(start=a, end=b) for a, b, _ in stops], cuts=cuts,
                            shortest_shot=round(min(gaps), 2) if cuts else None,
                            median_speed=round(mid / dt, 4))

    # how near things come to the lens
    near = sorted(((r["near"], r["t"], r["near_ob"]) for r in rows if r["near"] is not None))[:1]
    closest = []
    for d, t, ob in sorted((r["near"], r["t"], r["near_ob"]) for r in rows if r["near"] is not None):
        if all(abs(t - c["t"]) > 5 for c in closest):
            closest.append(dict(t=t, metres=d, object=ob))
        if len(closest) == 3:
            break
    report["lens"] = dict(closest=closest, nearest=near[0][0] if near else None)

    # the moments that must be seen
    for cue in meta["cues"]:
        name, t = cue["name"], cue["t"]
        pts = [(r["t"], r["cues"].get(name)) for r in rows if r["cues"].get(name)]
        if not pts:
            report["cues"].append(dict(name=name, t=t, found=False))
            continue
        vis = [(tt, 0.02 < p[0] < 0.98 and 0.02 < p[1] < 0.98 and p[2] > 0) for tt, p in pts]
        at = min(pts, key=lambda x: abs(x[0] - t))
        seen_at = min(vis, key=lambda x: abs(x[0] - t))[1]
        later = next((tt for tt, v in vis if v and tt >= t), None)
        hold = cue.get("hold", 0.0)
        through = all(v for tt, v in vis if t <= tt <= t + hold) if hold else seen_at
        report["cues"].append(dict(name=name, t=t, found=True, in_view=seen_at and through, where=at[1][:2],
                                   first_seen_after=later, note=cue.get("note", "")))

    # does each expression's lettering carry its own colour
    for w in report["words"]:
        body = w["text"].lower().rstrip(".")
        label = next((k for k, (_, phrase) in NINE.items() if body == k.lower()
                      or (len(body) >= 8 and body in plain(phrase).lower())), None)
        if not label:
            continue
        want = hue_of_hex(NINE[label][0])[0]
        sat = []
        for c in w["colours"]:
            h, s, v = colorsys.rgb_to_hsv(*(to_srgb(x) for x in c))
            if s > 0.25 and v > 0.3:                 # dark ink and cream do not count as a colour
                sat.append(h)
        gap = min((min(abs(h - want), 1 - abs(h - want)) * 360 for h in sat), default=None)
        report["colours"].append(dict(text=w["text"], expression=label, wanted=NINE[label][0],
                                      has_colour=bool(sat), degrees_off=None if gap is None else round(gap)))

    # drama: the loudest moment must look and move very differently from the quietest (concert bible, sections 3 and 5)
    report["drama"] = drama(meta, rows, steps, turns, dt)

    # the lettering library: every piece of lettering made with fx.Line (concert bible, sections 3 and 5)
    plain_made = [plain(i["body"]) for i in meta["texts"].values() if not i.get("fx")]
    report["library"] = dict(pieces=len(meta["texts"]), not_fx=plain_made,
                             passed=bool(meta["texts"]) and not plain_made)

    if repeat:
        report["repeat"] = repeat["checks"]
        report["part_seconds"] = repeat["part_seconds"]
    report["coverage"] = coverage(meta, rows)
    report["gate"] = gate(report)
    report["advisory"] = advisory(report)
    report["passed"] = not report["gate"]
    return report


def coverage(meta, rows):
    """Was the whole film stepped through? A check of part of the film cannot pass the film."""
    start, end, total = float(meta.get("start", 0.0)), float(meta.get("end", meta["total"])), float(meta["total"])
    dt = 1.0 / meta["fps"]
    whole = start <= dt / 2 and end >= total - dt / 2
    expected = int(round((end - start) * meta["fps"])) + 1
    # inblender.scan writes each sample time rounded to four decimal places.
    complete = len(rows) == expected and all(
        abs(row["t"] - (start + i * dt)) <= 0.000050001 for i, row in enumerate(rows)
    )
    out = dict(start=start, end=end, total=total, steps=len(rows), expected_steps=expected, passed=whole and complete,
               reason="")
    if not whole:
        out["reason"] = f"only {clock(start)} to {clock(end)} of the {clock(total)} film was checked"
    elif not complete:
        out["reason"] = f"the scan must contain {expected} consecutive steps at {meta['fps']} fps (read {len(rows)})"
    return out


def gate(report):
    """What fails the film (concert bible, section 9): drama and the lettering library, measured over the whole film."""
    out = []
    if not report["coverage"]["passed"]:
        out.append("coverage: " + report["coverage"]["reason"])
    if not report["drama"]["passed"]:
        out.append("drama: " + (report["drama"]["reason"] or "not measured"))
    lib = report["library"]
    if not lib["passed"]:
        out.append("lettering library: " + ("no lettering was found" if not lib["pieces"] else
                                            f"{len(lib['not_fx'])} of {lib['pieces']} pieces are not fx.Line"))
    return out


def advisory(report):
    """What the check reports but does not gate (concert bible, section 9: "It also reports ...")."""
    out = []
    short = [w for w in report["words"] if w["verdict"] == "short"]
    if short:
        out.append(f"reading time: {len(short)} of {len(report['words'])} pieces under {READ_SECONDS:g} s")
    if report["camera"].get("stops"):
        out.append(f"camera: stops {len(report['camera']['stops'])} times")
    bad = [c["name"] for c in report["cues"] if not c["found"] or not c["in_view"]]
    if bad:
        out.append(f"key moments: {len(bad)} not in view")
    off = [c for c in report["colours"] if not c["has_colour"] or (c["degrees_off"] or 0) > 35]
    if off:
        out.append(f"colours: {len(off)} pieces of expression lettering off their campaign colour")
    differ = [c for c in report.get("repeat", []) if c["differ"]]
    if differ:
        out.append("render-part join: objects differ at " + ", ".join(clock(c["t"]) for c in differ))
    return out


def rank_match(a, b):
    """Spearman's rank match of two lists: +1 together, 0 unrelated, -1 opposite."""
    def rank(v):
        order = sorted(range(len(v)), key=lambda i: v[i])
        r = [0] * len(v)
        for k, i in enumerate(order):
            r[i] = k
        return r
    n = len(a)
    if n < 6:
        return None
    ra, rb = rank(a), rank(b)
    return 1 - 6 * sum((x - y) ** 2 for x, y in zip(ra, rb)) / (n * (n * n - 1))


def drama(meta, rows, steps, turns, dt):
    """Compare the quietest and the loudest DRAMA_WINDOW seconds of the music: camera movement and the scene's light."""
    out = dict(passed=False, reason="", quiet=None, loud=None, move_ratio=None, light_ratio=None, channels={},
               follows_music=None, shown_ratio=None)
    if not rows or "loud" not in rows[0]:
        out["reason"] = "the film script has no loud(t), so the music's quiet and loud moments are unknown"
        return out
    if "scene" not in rows[0]:
        out["reason"] = "the scan is from an older film check; run check again without --reuse"
        return out
    missing = sum(1 for r in rows if "loud" not in r)
    if missing:
        out["reason"] = f"the music's loudness could not be read at {missing} of {len(rows)} steps"
        return out
    if not all(math.isfinite(r["loud"]) for r in rows):
        out["reason"] = "the music's loudness has values that are not numbers"
        return out
    times = [r["t"] for r in rows]
    n = len(rows)
    # movement per step: distance and turn, each measured against its own typical value in this film
    mv = [0.0] + steps
    tn = [0.0] + turns
    med_mv = sorted(mv)[n // 2] or max(mv) or 1.0
    med_tn = sorted(tn)[n // 2] or max(tn) or 1.0
    move = [0.5 * (m / med_mv + r / med_tn) for m, r in zip(mv, tn)]
    # light: every channel that changes during the film, each measured against its own average, then averaged
    keys = ("lamps", "sun", "sky", "glow", "points")
    chans = {}
    for k in keys:
        v = [r["scene"][k] for r in rows]
        mean = sum(v) / n
        if mean > 1e-9 and (max(v) - min(v)) / mean > 0.1:
            chans[k] = [x / mean for x in v]
    light = [sum(c[i] for c in chans.values()) / len(chans) if chans else 1.0 for i in range(n)]
    shown = [r["scene"]["shown"] for r in rows]
    # the music's loudness, smoothed over the window, inside the song (not the opening title or the ending card)
    half = int(round(DRAMA_WINDOW / 2 / dt))
    loud = [r["loud"] for r in rows]
    lo_t, hi_t = 12.0, meta.get("fade_end", meta["total"]) - 12.0
    best_q = best_l = None
    for i in range(half, n - half):
        if not lo_t <= times[i] <= hi_t:
            continue
        m = sum(loud[i - half:i + half + 1]) / (2 * half + 1)
        if best_q is None or m < best_q[0]:
            best_q = (m, i)
        if best_l is None or m > best_l[0]:
            best_l = (m, i)
    if best_q is None or best_q[1] == best_l[1]:
        out["reason"] = "the film is too short to compare a quiet and a loud moment"
        return out

    def avg(v, i):
        part = v[i - half:i + half + 1]
        return sum(part) / len(part)

    q, l = best_q[1], best_l[1]
    out["quiet"] = dict(t=times[q], loudness=round(best_q[0], 3), move=round(avg(move, q), 3), light=round(avg(light, q), 3),
                        speed=round(avg(mv, q) / dt, 3), turn=round(avg(tn, q) / dt, 2), shown=round(avg(shown, q), 1))
    out["loud"] = dict(t=times[l], loudness=round(best_l[0], 3), move=round(avg(move, l), 3), light=round(avg(light, l), 3),
                       speed=round(avg(mv, l) / dt, 3), turn=round(avg(tn, l) / dt, 2), shown=round(avg(shown, l), 1))
    out["move_ratio"] = round(out["loud"]["move"] / max(out["quiet"]["move"], 1e-6), 2)
    out["light_ratio"] = round(out["loud"]["light"] / max(out["quiet"]["light"], 1e-6), 2)
    out["shown_ratio"] = round(out["loud"]["shown"] / max(out["quiet"]["shown"], 1e-6), 2)
    out["channels"] = {k: round(avg(c, l) / max(avg(c, q), 1e-6), 2) for k, c in chans.items()}
    # does the film's intensity follow the music across the whole song (one sample a second)
    every = max(1, int(round(1 / dt)))
    idx = [i for i in range(0, n, every) if lo_t <= times[i] <= hi_t]
    match = rank_match([loud[i] for i in idx], [move[i] + light[i] for i in idx])
    out["follows_music"] = None if match is None else round(match, 2)
    fails = []
    # written as "not at least" so a ratio that is not a number fails instead of slipping through
    if not out["move_ratio"] >= DRAMA_MOVE:
        fails.append(f"the camera moves only {out['move_ratio']:g} times as much (needs {DRAMA_MOVE:g})")
    if not out["light_ratio"] >= DRAMA_LIGHT:
        fails.append(f"the light is only {out['light_ratio']:g} times as strong (needs {DRAMA_LIGHT:g})")
    out["passed"] = not fails
    out["reason"] = "; ".join(fails)
    return out


def words_table(report):
    out = ["| Lettering | On screen | Complete and clear for | Verdict |", "| --- | --- | ---: | --- |"]
    for w in report["words"]:
        why = []
        if w["verdict"] != "ok":
            if w["formed_seconds"] < READ_SECONDS:
                why.append(f"it is complete for only {w['formed_seconds']} s")
            if w["outside_seconds"] > 0:
                why.append(f"partly outside the picture for {w['outside_seconds']} s from {clock(w['outside_from'])}")
            if w["crossed_by"]:
                why.append(f"covered for {w['crossed_seconds']} s by {w['crossed_by'][0]}")
        verdict = {"ok": "OK", "close": "CLOSE", "short": "TOO SHORT"}[w["verdict"]]
        if why:
            verdict += ": " + "; ".join(why)
        text = w["text"] if len(w["text"]) < 58 else w["text"][:55] + "..."
        out.append(f"| {text} | {clock(w['on_from'])} to {clock(w['on_to'])} | {w['read_seconds']} s | {verdict} |")
    return out


def write_report(report, out):
    L = [f"# Film check: {report['film']}", "",
         f"The whole film ({clock(report['length'])}) was stepped through in Blender every {report['step']:.2f} s. "
         "Nothing was rendered. Times are in the film.", ""]
    short = [w for w in report["words"] if w["verdict"] == "short"]
    close = [w for w in report["words"] if w["verdict"] == "close"]
    cam = report["camera"]
    bad_cues = [c for c in report["cues"] if c["found"] and not c["in_view"]]
    by_expr = {}
    for c in report["colours"]:                          # an expression passes if any of its lettering carries the colour
        by_expr.setdefault(c["expression"], []).append(c)
    no_col = []
    for label, items in by_expr.items():
        offs = [c["degrees_off"] for c in items if c["has_colour"]]
        if not offs:
            no_col.append(dict(expression=label, has_colour=False, wanted=items[0]["wanted"], degrees_off=None))
        elif min(offs) > 35:
            no_col.append(dict(expression=label, has_colour=True, wanted=items[0]["wanted"], degrees_off=min(offs)))
    differ = [c for c in report["repeat"] if c["differ"]]
    L += ["## Result: " + ("PASS" if report["passed"] else "FAIL"), "",
          "The film passes when it was stepped through from start to end, the drama test passes and all lettering is "
          "fx.Line (concert bible, section 9). Everything else below is reported for you to judge and does not fail it.", ""]
    L += [f"- **Fails the film:** {g}." for g in report["gate"]]
    L += [f"- Reported only: {x}." for x in report["advisory"]]
    if not report["repeat"]:
        L.append("- Reported only: the render-part join was not tested.")
    L += ["", "## At a glance", ""]
    L.append(f"- **Words readable for {READ_SECONDS:g} seconds:** " + (
        f"{len(short)} of {len(report['words'])} pieces of lettering fall short" + (f", {len(close)} are close" if close else "")
        if short or close else f"all {len(report['words'])} pieces of lettering pass") + ".")
    L.append("- **The camera never stops:** " + (
        "it stops " + ", ".join(f"{clock(s['start'])} to {clock(s['end'])}" for s in cam["stops"][:6]) if cam["stops"]
        else "it keeps moving the whole film") + ".")
    L.append("- **Cuts:** " + (f"{len(cam['cuts'])} (shortest shot {cam['shortest_shot']} s) at "
                               + ", ".join(clock(c) for c in cam["cuts"][:12]) if cam["cuts"] else "none, one unbroken move") + ".")
    if report["cues"]:
        L.append("- **Moments that must be seen:** " + (
            "; ".join(f"**{c['name']}** at {clock(c['t'])} is out of the picture"
                      + (f" (first in view at {clock(c['first_seen_after'])})" if c["first_seen_after"] else " (never in view after it)")
                      for c in bad_cues) if bad_cues else "all in view") + ".")
    if report["colours"]:
        L.append("- **Each expression in its own colour:** " + (
            "; ".join(f"{c['expression']} lettering " + ("has no colour of its own" if not c["has_colour"]
                                                         else f"is {c['degrees_off']} degrees of hue from {c['wanted']}")
                      for c in no_col) if no_col else "every expression's lettering carries its colour") + ".")
    d, lib = report["drama"], report["library"]
    if d["quiet"]:
        L.append(f"- **Drama (concert bible, sections 3 and 5): {'PASS' if d['passed'] else 'FAIL'}.** From the quietest moment "
                 f"({clock(d['quiet']['t'])}) to the loudest ({clock(d['loud']['t'])}) the camera moves "
                 f"{d['move_ratio']:g} times as much (needs {DRAMA_MOVE:g}) and the light is {d['light_ratio']:g} times "
                 f"as strong (needs {DRAMA_LIGHT:g}).")
    else:
        L.append(f"- **Drama (concert bible, sections 3 and 5): FAIL.** Not measured: {d['reason']}.")
    L.append(f"- **Lettering library (concert bible, sections 3 and 5): {'PASS' if lib['passed'] else 'FAIL'}.** " + (
        f"all {lib['pieces']} pieces of lettering are made with fx.Line" if lib["passed"] else
        "no lettering was found" if not lib["pieces"] else
        f"{len(lib['not_fx'])} of {lib['pieces']} pieces are not made with fx.Line: "
        + "; ".join(t[:40] for t in lib["not_fx"][:6])) + ".")
    if report["lens"]["nearest"] is not None:
        c = report["lens"]["closest"][0]
        L.append(f"- **Nearest thing to the lens:** {c['metres']:.2f} m ({c['object']}) at {clock(c['t'])}.")
    if report["repeat"]:
        L.append("- **Same frame wherever a render part starts:** " + (
            "; ".join(f"at {clock(c['t'])}, {c['differ']} of {c['objects']} objects sit somewhere else" for c in differ)
            if differ else "yes at every time tried") + ".")
    L += ["", "## Lettering", ""] + words_table(report) + [
        "", f"\"Complete and clear\" is the longest stretch with every letter formed, the whole text at least "
        f"{EDGE:.0%} inside the picture, turned toward the camera and with nothing in front of it. "
        "Add the forming and fading time if you count those as readable.", ""]
    sizes = sorted(report["words"], key=lambda w: w["letter_percent"])[:3]
    if sizes:
        L += ["Smallest lettering (height of the font as a share of the picture's height): "
              + "; ".join(f"{w['text'][:32]} {w['letter_percent']}%" for w in sizes) + ".", ""]
    if report["cues"]:
        L += ["## Moments that must be seen", "", "| Moment | When | In the picture | Where (0 to 1 across, 0 to 1 up) |",
              "| --- | --- | --- | --- |"]
        for c in report["cues"]:
            if not c["found"]:
                L.append(f"| {c['name']} | {clock(c['t'])} | not found in the scene | |")
                continue
            where = f"{c['where'][0]:.2f}, {c['where'][1]:.2f}"
            seen = "yes" if c["in_view"] else ("no, first at " + clock(c["first_seen_after"]) if c["first_seen_after"] else "no")
            L.append(f"| {c['name']} | {clock(c['t'])} | {seen} | {where} |")
        L.append("")
    if report["colours"]:
        L += ["## Colours of the expressions", "", "| Lettering | Expression | Campaign colour | In the lettering |",
              "| --- | --- | --- | --- |"]
        for c in report["colours"]:
            got = "no colour of its own (cream or white only)" if not c["has_colour"] else f"{c['degrees_off']} degrees of hue away"
            L.append(f"| {c['text'][:40]} | {c['expression']} | {c['wanted']} | {got} |")
        L += ["", "Only the lettering's own material is read here. A colour carried by a glow or by light on the "
              "scene does not show in this table; look at the sheet.", ""]
    if d["quiet"]:
        L += ["## Drama", "",
              "Concert bible (Anthony, 2026-12-04): \"It needs emotion. It needs to be dramatic. There needs to be climax and low "
              "moments.\" The quietest and the loudest " + f"{DRAMA_WINDOW:g} seconds of the music are compared.", "",
              "| | Quietest | Loudest | Loudest / quietest | Needs |", "| --- | ---: | ---: | ---: | ---: |",
              f"| When | {clock(d['quiet']['t'])} | {clock(d['loud']['t'])} | | |",
              f"| Music loudness | {d['quiet']['loudness']:.2f} | {d['loud']['loudness']:.2f} | | |",
              f"| Camera speed (m/s) | {d['quiet']['speed']:.3f} | {d['loud']['speed']:.3f} | | |",
              f"| Camera turn (degrees a second) | {d['quiet']['turn']:.2f} | {d['loud']['turn']:.2f} | | |",
              f"| Camera movement (speed and turn together) | {d['quiet']['move']:.2f} | {d['loud']['move']:.2f} | "
              f"{d['move_ratio']:g} | {DRAMA_MOVE:g} |",
              f"| Scene light | {d['quiet']['light']:.2f} | {d['loud']['light']:.2f} | {d['light_ratio']:g} | {DRAMA_LIGHT:g} |",
              f"| Things shown | {d['quiet']['shown']:.0f} | {d['loud']['shown']:.0f} | {d['shown_ratio']:g} | |", ""]
        if d["channels"]:
            names = dict(lamps="lamps", sun="sun", sky="sky", glow="glowing materials", points="glowing points")
            L.append("Light at the loudest moment against the quietest, by kind: "
                     + ", ".join(f"{names[k]} {v:g} times" for k, v in d["channels"].items()) + ".")
        else:
            L.append("No light in the scene changes during the film.")
        if d["follows_music"] is not None:
            L.append(f"Across the whole song, the film's intensity (camera movement plus light) follows the music's loudness "
                     f"with a rank match of {d['follows_music']:+.2f} (+1 is perfectly together, 0 is unrelated).")
        L += ["", "Speed and turn are each measured against their typical value in this film. The light counts only "
              "what the scene sets (lamp power, sky strength, glow of shown materials, glowing points), not the finished "
              "picture: the sheet's brightness column shows that.", ""]
    L += ["## Camera and lens", "", f"- Typical speed {cam['median_speed']} m/s."]
    for c in report["lens"]["closest"]:
        L.append(f"- {c['metres']:.2f} m from {c['object']} at {clock(c['t'])}.")
    if report["repeat"]:
        L += ["", "## Render parts", "",
              f"Each time below was reached two ways: stepping there over {report['part_seconds']:g} s as the end of a "
              "render part does, and jumping straight there as the start of the next part does.", ""]
        for c in report["repeat"]:
            if not c["differ"]:
                L.append(f"- {clock(c['t'])}: identical.")
            else:
                worst = ", ".join(f"{m['name']} ({m['moved'] * 100:.1f} cm)" for m in c["worst"][:4])
                L.append(f"- {clock(c['t'])}: {c['differ']} of {c['objects']} objects differ. Largest: {worst}. "
                         "A film rendered in parts without rebuilding each frame would jump here.")
    (out / "CHECK.md").write_text("\n".join(L) + "\n")
    (out / "check.json").write_text(json.dumps(report, indent=1))
    return L


def read_result(path, mode):
    if not path.is_file():
        sys.exit(f"Blender finished '{mode}' without writing {path.name}, so the film was not checked.")
    try:
        return json.loads(path.read_text())
    except ValueError as e:
        sys.exit(f"{path} could not be read ({e}), so the film was not checked.")


def do_check(a):
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    extra = ["--fps", a.fps]
    if a.cues:
        extra += ["--cues", str(Path(a.cues).resolve())]
    if a.start or a.end:
        extra += ["--start", a.start, "--end", a.end]
    print("Stepping through the film in Blender (no rendering)...")
    reuse = a.reuse and (out / "scan.json").exists()
    if not reuse:
        # a scan or join test left from an earlier run must never stand in for this one
        for name in ("scan.json", "repeat.json", "check.json", "CHECK.md"):
            (out / name).unlink(missing_ok=True)
        blender(a, "scan", extra)
    scan = read_result(out / "scan.json", "scan")
    if scan["meta"].get("film") != Path(a.film).name:
        sys.exit(f"{out / 'scan.json'} is a scan of {scan['meta'].get('film')}, not {Path(a.film).name}. "
                 "Run check again without --reuse.")
    repeat = None
    if reuse and (out / "repeat.json").exists():
        repeat = read_result(out / "repeat.json", "repeat")
    elif not a.no_repeat:
        total = scan["meta"]["total"]
        times = a.repeat_at or ",".join(f"{total * k:.2f}" for k in (0.37, 0.71))
        print("Checking that render parts join without a jump...")
        (out / "repeat.json").unlink(missing_ok=True)
        blender(a, "repeat", ["--times", times, "--part-seconds", a.part_seconds])
        repeat = read_result(out / "repeat.json", "repeat")
    report = study(scan, repeat)
    lines = write_report(report, out)
    print("\n".join(lines[: lines.index("## Lettering") if "## Lettering" in lines else 12]))
    print("RESULT: " + ("PASS" if report["passed"] else "FAIL (" + "; ".join(report["gate"]) + ")"))
    print(f"Full report: {out / 'CHECK.md'}")
    return report


# ------------------------------------------------------------------------------------------------ the look sheet
def do_sheet(a, report=None):
    from PIL import Image, ImageDraw, ImageFont
    import numpy as np
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    if report is None and (out / "check.json").exists():
        report = json.loads((out / "check.json").read_text())
    notes = {}
    if a.times:
        for t in a.times.split(","):
            notes[round(float(t), 2)] = ""
    else:
        length = a.length or (report["length"] if report else 0)
        if not length:
            sys.exit("Give --length (seconds) or --times, or run 'check' first so the film's length is known.")
        for k in range(a.count):
            notes[round(length * (k + 0.5) / a.count, 2)] = ""
        if report:
            for w in report["words"]:
                if w["read_from"] is not None:
                    notes[round(0.5 * (w["read_from"] + w["read_to"]), 2)] = "reading: " + w["text"][:26]
                else:
                    notes[round(0.5 * (w["on_from"] + w["on_to"]), 2)] = "word: " + w["text"][:26]
            for c in report["cues"]:
                notes[round(c["t"], 2)] = "moment: " + c["name"][:24]
    times = []
    for t in sorted(notes):                              # drop near-duplicates, keeping the ones with a note
        if times and t - times[-1] < 1.2:
            if notes[t] and not notes[times[-1]]:
                times[-1] = t
            continue
        times.append(t)
    print(f"Rendering {len(times)} small frames on this computer...")
    extra = ["--times", ",".join(f"{t:.2f}" for t in times), "--scale", a.scale]
    if a.samples:
        extra += ["--samples", a.samples]
    if not a.cpu:
        extra.append("--gpu")
    shutil.rmtree(out / "raw", ignore_errors=True)
    blender(a, "render", extra)
    took = json.loads((out / "render.json").read_text())

    scan_file = out / "scan.json"
    loud = {}
    if scan_file.exists():
        for r in json.loads(scan_file.read_text())["rows"]:
            if "loud" in r:
                loud[r["t"]] = r["loud"]

    def loud_at(t):
        return loud[min(loud, key=lambda x: abs(x - t))] if loud else None

    frames, stats = [], []
    for t in times:
        im = Image.open(out / "raw" / f"t{t:07.2f}.png").convert("RGB")
        arr = np.asarray(im, dtype=np.float32)
        lum = (0.2126 * arr[..., 0] + 0.7152 * arr[..., 1] + 0.0722 * arr[..., 2]) / 255
        white = float((arr.min(axis=2) > 240).mean() * 100)
        dark = float((lum < 0.02).mean() * 100)
        hsv = np.asarray(im.convert("HSV"), dtype=np.float32)
        strong = (hsv[..., 1] > 90) & (hsv[..., 2] > 70)
        seen = []
        for label, (hexc, _) in NINE.items():
            h = hue_of_hex(hexc)[0] * 255
            d = np.abs(hsv[..., 0] - h)
            d = np.minimum(d, 255 - d)
            if float((strong & (d < 9)).mean() * 100) > 0.15:
                seen.append(label)
        stats.append(dict(t=t, note=notes.get(t, ""), brightness=round(float(lum.mean()), 4), near_white=round(white, 2),
                          near_black=round(dark, 1), hues=seen, loud=loud_at(t)))
        frames.append(im)

    cols = a.columns
    w = 480
    h = int(w * frames[0].size[1] / frames[0].size[0])
    band = 34
    rows_n = (len(frames) + cols - 1) // cols
    sheet = Image.new("RGB", (cols * w, rows_n * (h + band)), (16, 14, 30))
    draw = ImageDraw.Draw(sheet)
    try:
        font = ImageFont.truetype("/System/Library/Fonts/Helvetica.ttc", 15)
    except Exception:
        font = ImageFont.load_default()
    for i, (im, s) in enumerate(zip(frames, stats)):
        x, y = (i % cols) * w, (i // cols) * (h + band)
        sheet.paste(im.resize((w, h), Image.LANCZOS), (x, y))
        label = f"{clock(s['t'])}  {s['note']}" if s["note"] else clock(s["t"])
        draw.text((x + 6, y + h + 2), label[:52], fill=(245, 240, 230), font=font)
        draw.text((x + 6, y + h + 17), f"bright {s['brightness']:.2f}  white {s['near_white']:.1f}%", fill=(170, 166, 198), font=font)
    sheet.save(out / "sheet.jpg", quality=86)

    L = [f"# Look sheet: {Path(a.film).name}", "",
         f"{len(frames)} frames at {frames[0].size[0]} x {frames[0].size[1]}, {took['samples']} samples, "
         f"on the {'graphics chip' if took['device'] == 'GPU' else 'processor'}: "
         f"{sum(took['seconds']):.0f} s in all, {sum(took['seconds']) / len(frames):.1f} s a frame. "
         "These are plain small renders of the film's own scene. The glow pass, motion blur and the title, "
         "corner logo and emblem (added by the other engine) are not in them, so judge layout, colour and light, "
         "not final polish.", "", "![sheet](sheet.jpg)", "",
         "| Time | What | Brightness | Near white | Near black | Campaign colours seen | Music loudness |",
         "| --- | --- | ---: | ---: | ---: | --- | ---: |"]
    for s in stats:
        L.append(f"| {clock(s['t'])} | {s['note']} | {s['brightness']:.2f} | {s['near_white']:.1f}% | {s['near_black']:.0f}% | "
                 f"{', '.join(s['hues']) or 'none'} | {'' if s['loud'] is None else format(s['loud'], '.2f')} |")
    pairs = [(s["loud"], s["brightness"]) for s in stats if s["loud"] is not None]
    summary = {}
    if len(pairs) >= 6:
        def rank(v):
            order = sorted(range(len(v)), key=lambda i: v[i])
            r = [0] * len(v)
            for k, i in enumerate(order):
                r[i] = k
            return r
        ra, rb = rank([p[0] for p in pairs]), rank([p[1] for p in pairs])
        n = len(pairs)
        rho = 1 - 6 * sum((x - y) ** 2 for x, y in zip(ra, rb)) / (n * (n * n - 1))
        summary["brightness_follows_music"] = round(rho, 2)
        L += ["", f"**Does the light rise with the music?** Brightness and loudness move together with a rank "
              f"match of {rho:+.2f} over these frames (+1 is perfectly together, 0 is unrelated, below 0 is opposite). "
              "This is a rough guide from few frames."]
    whitest = max(stats, key=lambda s: s["near_white"])
    L += ["", f"**Whitest frame:** {clock(whitest['t'])} with {whitest['near_white']:.1f}% of the picture near white."]
    every = [k for k in NINE if all(k in s["hues"] for s in stats)]
    never = [k for k in NINE if not any(k in s["hues"] for s in stats)]
    L += ["", "**Campaign colours on screen** (a rough count of strongly coloured pixels near each expression's hue; "
          f"sky and water count too): never seen in these frames: {', '.join(never) or 'none'}."]
    (out / "SHEET.md").write_text("\n".join(L) + "\n")
    (out / "sheet.json").write_text(json.dumps(dict(frames=stats, summary=summary, render=took), indent=1))
    print(f"Sheet: {out / 'sheet.jpg'}  ({sum(took['seconds']):.0f} s of rendering)")
    print(f"Notes: {out / 'SHEET.md'}")


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("what", choices=("check", "sheet", "all"))
    p.add_argument("--film", required=True, help="the film script, for example engine/blender/s04_film.py")
    p.add_argument("--out", default="", help="where to write (default: work/film_check/<song>)")
    p.add_argument("--cues", default="", help="a cue file of moments that must be seen (default: cues/<song>.json here)")
    p.add_argument("--fonts", default="")
    p.add_argument("--force", action="store_true", help="run even when this computer is busy")
    p.add_argument("--fps", type=float, default=10.0, help="check: steps a second (10 gives times to a tenth)")
    p.add_argument("--start", type=float, default=0.0)
    p.add_argument("--end", type=float, default=0.0)
    p.add_argument("--no-repeat", action="store_true", help="check: skip the render-part test")
    p.add_argument("--reuse", action="store_true", help="check: write the report again from the last scan")
    p.add_argument("--repeat-at", default="", help="check: times to test the render-part join, comma separated")
    p.add_argument("--part-seconds", type=float, default=2.0)
    p.add_argument("--count", type=int, default=18, help="sheet: evenly spaced frames")
    p.add_argument("--times", default="", help="sheet: exact times instead, comma separated seconds")
    p.add_argument("--length", type=float, default=0.0)
    p.add_argument("--scale", type=float, default=1 / 3, help="sheet: frame size as a share of 1920 x 1080")
    p.add_argument("--samples", type=int, default=0)
    p.add_argument("--columns", type=int, default=6)
    p.add_argument("--cpu", action="store_true", help="sheet: use the processor, not the graphics chip")
    a = p.parse_args()
    song = Path(a.film).stem.replace("_film", "")
    a.out = Path(a.out or Path.cwd() / "work" / "film_check" / song).resolve()
    if not a.cues and (HERE / "cues" / f"{song}.json").exists():
        a.cues = str(HERE / "cues" / f"{song}.json")
    report = do_check(a) if a.what in ("check", "all") else None
    if a.what in ("sheet", "all"):
        do_sheet(a, report)
    if report is not None and not report["passed"]:
        sys.exit(2)                                  # a film that fails does not go to the render machines (concert bible, sections 3 and 5)


if __name__ == "__main__":
    main()
