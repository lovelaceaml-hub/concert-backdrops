"""Two new takes on Song 11's marching stage, cut on the original audio clock."""

from pathlib import Path
import sys
import subprocess as sp
import numpy as np
import moderngl as gl
from PIL import Image
import march as m
from geometry import setu, vec, buffer, writer
from deliver import ff, packets, hashes, audio
from release_tools import publish, require, staging_path

sys.path.append(str(Path(__file__).resolve().parents[2]))
from concert_runtime import require_success

work = Path("/private/tmp/s11-gathering")
work.mkdir(exist_ok=True)
edition = "The Nations Approach"
hd = m.folder / "Almighty God - March of Starlight 1080p60.mp4"
phone = m.folder / "Song 11 - March of Starlight - Phone.mp4"
shots = ((7026, 7560), (8922, 9720))


def smooth(a, b, x):
    u = np.clip((x - a) / (b - a), 0.0, 1.0)
    return u * u * (3.0 - 2.0 * u)


def beat(t):
    return np.interp(t - 0.10, m.song.BEATS, np.arange(len(m.song.BEATS))) * 0.5


def conform(rate):
    source = hd if rate == 60 else phone
    div = 60 // rate
    frames = packets(source)
    known = hashes(source, frames)
    expected = []
    parts = []
    spans = []
    cursor = 0
    for i, (a, b) in enumerate(shots):
        a //= div
        b //= div
        clip = work / f"new-{i}.mp4"
        if rate == 30:
            small = work / f"new-{i}-phone.mp4"
            ff(
                "-hwaccel",
                "videotoolbox",
                "-i",
                clip,
                "-an",
                "-vf",
                "fps=30,scale=960:540:flags=lanczos,setsar=1",
                "-c:v",
                "libx264",
                "-threads",
                3,
                "-preset",
                "veryfast",
                "-crf",
                18,
                "-maxrate",
                "4600k",
                "-bufsize",
                "6900k",
                "-pix_fmt",
                "yuv420p",
                "-profile:v",
                "baseline",
                "-level",
                "3.1",
                "-g",
                60,
                "-bf",
                0,
                "-sc_threshold",
                0,
                small,
            )
            clip = small
        spans.extend([(source, cursor, a - cursor), (clip, 0, b - a)])
        cursor = b
    spans.append((source, cursor, len(frames) - cursor))
    for j, (path, begin, length) in enumerate(spans):
        ps = frames if path == source else packets(path)
        require("K" in ps[begin]["flags"], f"{path.name} has no keyframe at picture {begin}")
        if path != source:
            require(len(ps) == length, f"{path.name} has {len(ps)} pictures, expected {length}")
        expected.extend((known if path == source else hashes(path, ps))[begin : begin + length])
        dst = work / f"part-{rate}-{j}.mp4"
        ff(
            "-ss",
            begin / rate,
            "-i",
            path,
            "-map",
            "0:v:0",
            "-frames:v",
            length,
            "-c:v",
            "copy",
            "-video_track_timescale",
            60000,
            dst,
        )
        parts.append(f"file '{dst}'\nduration {length / rate:.9f}\n")
    manifest = work / f"edit-{rate}.txt"
    manifest.write_text("".join(parts))
    dest = m.folder / (
        f"Almighty God - {edition} 1080p60.mp4"
        if rate == 60
        else f"Song 11 - {edition} - Phone.mp4"
    )
    # Stage beside the destination; the delivery is replaced only after every check passes.
    tmp = staging_path(dest)
    try:
        ps = _join(manifest, tmp, source, expected, known, rate, div)
        publish([(tmp, dest)])
    finally:
        tmp.unlink(missing_ok=True)
    print("Verified", dest, len(ps), "frames and copied side shot", flush=True)


def _join(manifest, tmp, source, expected, known, rate, div):
    ff(
        "-f",
        "concat",
        "-safe",
        0,
        "-i",
        manifest,
        "-i",
        source,
        "-map",
        "0:v",
        "-map",
        "1:a",
        "-c",
        "copy",
        "-video_track_timescale",
        60000,
        "-movflags",
        "+faststart",
        tmp,
    )
    ps = packets(tmp)
    require(len(ps) == rate * 275, f"{len(ps)} pictures, expected {rate * 275}")
    require(hashes(tmp, ps) == expected, "Delivered pictures differ from the edit list")
    require(audio(tmp) == audio(source), "The original soundtrack changed")
    require(
        all(int(p["pts"]) == i * (60000 // rate) for i, p in enumerate(ps)),
        "Picture timestamps are not on the concert clock",
    )
    require(
        hashes(tmp, ps)[8496 // div : 8922 // div] == known[8496 // div : 8922 // div],
        "The copied side shot changed",
    )
    ff("-xerror", "-hwaccel", "videotoolbox", "-i", tmp, "-map", "0:v", "-an", "-f", "null", "-")
    return ps


from registered import original_time, distance
from standards import Standards
from p3d.api import CameraState

# Every environment plate is a moving take from the same Song 11 stage.
# Frame numbers refer to the 60 fps picture master (the soundtrack leads by .10s).
native = m.folder / "Almighty God - Rivers of Starlight 1080p60.mp4"
flag_turn = 7182
join = 9050
arrival = 9274
royal_origin = np.array([0.0, 0.0, -9.0])


def plateframe(n):
    if n < flag_turn:
        return 7862 + n - shots[0][0]
    if n < shots[0][1]:
        return 8496 + n - flag_turn
    return 8689 + n - join


def pull_camera(n):
    t = n / 60
    cycle = beat(t)
    ph = cycle - beat(8496 / 60)
    tr = -ph * pull_camera.step
    t0 = shots[1][0] / 60
    t1 = join / 60
    u = np.clip((t - t0) / (t1 - t0), 0, 1)
    ease = smooth(0, 1, u)
    src = m.song.CAMERA.state(original_time(plateframe(n)))
    close_cam, _, _, _ = m.Film.track(pull_camera.film, 8921, 2)
    base_tr = -(beat(8921 / 60) - beat(8496 / 60)) * pull_camera.step
    anchor = royal_origin + [0, 0, tr]
    if n >= join:
        return src, ph, tr, cycle
    # Orbit the visible back wheel, then release the follow near the front of the team.
    anchor0 = royal_origin + [0, 0, base_tr]
    start = close_cam.pos + royal_origin - anchor0
    end = np.array([-18.1, 5.3, 5.2])
    ang0 = np.arctan2(start[0], start[2])
    ang1 = np.arctan2(end[0], end[2])
    ang = ang0 + (ang1 - ang0) * ease
    rad = (1 - ease) * np.hypot(start[0], start[2]) + ease * np.hypot(end[0], end[2])
    p = anchor + np.array(
        [rad * np.sin(ang), (1 - ease) * start[1] + ease * end[1], rad * np.cos(ang)]
    )
    aim = anchor + close_cam.target + [0, 0, -base_tr]
    aim += np.array([0.0, 0.25, -1.9]) * ease
    return CameraState(p, aim, fov=37.0 + 4 * ease, focus=17, aperture=0.008), ph, tr, cycle


COMPLETE = """#version 330
in vec2 st;out vec4 pixel;
uniform sampler2D present,photograph,night,light,standards,ink,letters;
uniform float t,plateGain,cornerText,royalSection;
void main(){
 vec2 uv=vec2(st.x,1.-st.y);
 vec3 src=texture(present,uv).rgb;
 vec3 film=texture(photograph,uv).rgb;
 vec3 env=pow(max(texture(night,st).rgb,0.),vec3(.78))*.98;
 vec3 e=texture(light,st).rgb;
 vec3 g=textureLod(light,st,2.).rgb*.22+textureLod(light,st,4.).rgb*.19+textureLod(light,st,6.).rgb*.11;
 vec3 ground=mix(env,film,plateGain);
 float density=max(max(g.r,g.g),g.b);
 ground*=1.-royalSection*plateGain*.68*smoothstep(.010,.11,density);
 vec3 pic=ground+(1.-ground)*(1.-exp(-1.50*(e+g)));
 vec4 flag=texture(standards,st);pic=mix(pic,flag.rgb/max(flag.a,.0001),min(flag.a,1.));
 // Retain the original title and event lockup on the original clock.
 vec2 corner=texture(ink,uv).rg;float block=max(corner.r,corner.g*cornerText*smoothstep(.27,.74,min(src.r,min(src.g,src.b))));
 vec2 text=texture(letters,uv).rg;
 float a=text.r*float(t>150.3&&t<154.65);
 float b=text.g*float(t>154.85&&t<160.5);
 // The mask contains the original printed glyph shapes; the original moving frame supplies their light.
 float l=max(src.r,max(src.g,src.b));float roi=smoothstep(.14,.18,uv.x)*(1.-smoothstep(.82,.86,uv.x))*smoothstep(.26,.29,uv.y)*(1.-smoothstep(.45,.485,uv.y));
 float printed=roi*float(t>150.31&&t<154.65)*smoothstep(.18,.51,src.r)*smoothstep(.08,.35,src.g);
 float glyph=royalSection*max(printed,max(a,b)*smoothstep(.23,.74,l));
 pixel=vec4(mix(pic,src,max(glyph,block)),1.);
}"""


def original_lyric_masks():
    from scipy.ndimage import label, maximum_filter, gaussian_filter

    path = work / "glyphs.npy"
    if path.exists():
        return np.load(path)
    masks = np.zeros((1080, 1920, 2), "u1")
    for j, (times, box, threshold) in enumerate(
        [
            ((152.5, 153.6), (330, 310, 1260, 184), 128),
            ((157.3, 158.6), (388, 346, 1140, 127), 146),
        ]
    ):
        x, y, w, h = box
        samples = []
        for seconds in times:
            raw = ff(
                "-ss", seconds, "-i", hd, "-frames:v", 1, "-pix_fmt", "rgb24", "-f", "rawvideo", "-"
            )
            samples.append(np.frombuffer(raw, "u1").reshape(1080, 1920, 3)[y : y + h, x : x + w])
        steady = np.minimum(*samples) @ np.array([0.28, 0.45, 0.27])
        regions, _ = label(steady > threshold)
        letters = np.bincount(regions.ravel()) > 10
        letters[0] = False
        soft = gaussian_filter(maximum_filter(letters[regions].astype("f"), size=11), 2.6)
        masks[y : y + h, x : x + w, j] = np.uint8(soft * 255)
    np.save(path, masks)
    return masks


class FlagLayer:
    def __init__(self, c, bearers, sideflags):
        self.layer = Standards(c, bearers)
        self.side = sideflags
        self.broadside = False
        self.target = c.framebuffer([c.texture(m.dims, 4)])
        self.c = c

    def draw(self, cam, vp, t, cycle, tr, stage):
        self.target.use()
        self.target.clear()
        if self.broadside:
            self.side.draw(cam, vp, t, cycle, tr, stage)
        else:
            self.layer.draw(cam, vp, t, cycle, tr, stage)


class Gathering(m.Film):
    def __init__(self):
        super().__init__()
        pull_camera.step = self.step
        pull_camera.film = self
        c = self.c
        self.photo = c.texture(m.dims, 3)
        self.photo.repeat_x = self.photo.repeat_y = False
        corners = buffer(c, [[-1, -1], [1, -1], [-1, 1], [1, 1]])
        self.finish = c.program(vertex_shader=m.QUAD, fragment_shader=COMPLETE)
        self.q = c.vertex_array(self.finish, [(corners, "2f", "p")])
        self.paper = c.texture(m.dims, 2, original_lyric_masks().tobytes())
        self.native_walkers, _ = m.waves.companies()
        self.flags = FlagLayer(c, self.native_walkers, self.flags)
        self.local_camera = None

    def track(self, n, i):
        if i == 0:
            t = original_time(plateframe(n))
            cam = m.song.CAMERA.state(t)
            cycle = beat(n / 60)
            return cam, cycle, distance(t), cycle
        return pull_camera(n)

    def gather(self, cam, phase, tr, cycle):
        if self.shot == 1:
            # March.gather culls in formation-local coordinates; only the actual
            # coordinates are translated to the native stage for the wide shot.
            local = CameraState(
                cam.pos - royal_origin, cam.target - royal_origin, fov=cam.fov, roll=cam.roll
            )
            groups = super().gather(local, phase, tr, cycle)
            amount = float(self.n < join)
            result = []
            for key, rows, skip in groups:
                if key == "pilgrim" and amount <= 0:
                    continue
                rows = rows.copy()
                rows[:, :3] += royal_origin
                if key == "pilgrim":
                    rows[:, 11] *= amount
                elif self.n >= join and key not in ("horse", "coach", "king") and skip > 5:
                    continue
                result.append((key, rows, skip))
            return result
        # Bearers come from the existing sea of people, at the existing coordinates.
        # Feet, shoulders, pole and flag translate together along each person's path.
        b = self.flags.layer.instances
        x = b[:, 0] + b[:, 2] * tr
        z = b[:, 1] + tr
        xy, d = cam.project(np.c_[x, b[:, 4], z])
        keep = (d > 3) & (d < 74) & np.all((xy > -0.08) & (xy < 1.08), axis=1)
        b = b[keep]
        d = d[keep]
        x = x[keep]
        z = z[keep]
        result = []
        for offsets in ((0.0, 0.0), (-0.92, 0.95), (0.87, 1.65)):
            r = vec(
                np.c_[
                    x + offsets[0],
                    np.zeros(len(x)),
                    z + offsets[1],
                    b[:, 4],
                    cycle + b[:, 3] + offsets[0] * 0.21,
                    np.zeros(len(x)),
                    np.arctan(b[:, 2]),
                    b[:, 3] % 1,
                    np.tile([0.87, 1.18, 1.75, 1.05], (len(x), 1)),
                ]
            )
            for lo, hi, sk in ((3, 24, 1), (24, 43, 3), (43, 75, 6)):
                rr = r[(d >= lo) & (d < hi)]
                if len(rr):
                    result.append(("pilgrim", rr, sk))
        return result

    def render_frame(self, n, i):
        self.n = n
        self.shot = i
        self.flags.broadside = i == 1
        on_plate = i == 0 or n >= join
        stars = self.starva
        if on_plate:
            self.starva = []
        self.scene(n, i)
        self.starva = stars
        self.out.use()
        for k, tex in enumerate(
            [
                self.base,
                self.photo,
                self.sky.color_attachments[0],
                self.em.color_attachments[0],
                self.flags.target.color_attachments[0],
                self.ink,
                self.paper,
            ]
        ):
            tex.use(k)
        setu(
            self.finish,
            present=0,
            photograph=1,
            night=2,
            light=3,
            standards=4,
            ink=5,
            letters=6,
            t=n / 60,
            plateGain=float(on_plate),
            cornerText=float(120.78 < n / 60 < 130.97),
            royalSection=float(i == 1),
        )
        self.q.render(gl.TRIANGLE_STRIP)

    def shoot(self, i, proof):
        a, b = shots[i]
        bounds = [a, flag_turn, b] if i == 0 else [a, arrival, b]
        framesize = 1920 * 1080 * 3
        if not proof:
            enc = writer()
            tmp = work / f"cut{i}.tmp.mp4"
            tmp.unlink(missing_ok=True)
            require_success(enc.startFilm(bytes(tmp), *m.dims), "startFilm")
        simple = self.c.program(
            vertex_shader=m.QUAD,
            fragment_shader="#version 330\nin vec2 st;out vec4 pix;uniform sampler2D plate;void main(){pix=texture(plate,vec2(st.x,1.-st.y));}",
        )
        copy = self.c.vertex_array(
            simple, [(buffer(self.c, [[-1, -1], [1, -1], [-1, 1], [1, 1]]), "2f", "p")]
        )
        for start, end in zip(bounds, bounds[1:]):
            sample = (
                (
                    [8923, 8980, 9023, 9060, 9100, 9142, 9220, 9360]
                    if start == shots[1][0]
                    else [start + 2, (start + end) // 2, end - 2]
                )
                if proof
                else range(start, end)
            )

            def stream(file, frame, count):
                args = [
                    "ffmpeg",
                    "-v",
                    "error",
                    "-ss",
                    f"{frame / 60:.10f}",
                    "-hwaccel",
                    "videotoolbox",
                    "-i",
                    str(file),
                    "-map",
                    "0:v:0",
                ]
                return sp.Popen(
                    args + ["-frames:v", str(count), "-pix_fmt", "rgb24", "-f", "rawvideo", "-"],
                    stdout=sp.PIPE,
                )

            if not proof:
                ref = stream(hd, start, end - start)
                moving = stream(native, plateframe(start), end - start) if start < arrival else None
            for n in sample:
                if proof:
                    ref = stream(hd, n, 1)
                    moving = stream(native, plateframe(n), 1) if start < arrival else None
                raw = ref.stdout.read(framesize)
                assert len(raw) == framesize
                self.base.write(raw)
                if moving:
                    raw = moving.stdout.read(framesize)
                    assert len(raw) == framesize
                    self.photo.write(raw)
                    self.render_frame(n, i)
                else:
                    self.out.use()
                    self.c.disable(gl.BLEND)
                    self.base.use(0)
                    simple["plate"].value = 0
                    copy.render(gl.TRIANGLE_STRIP)
                if proof:
                    im = Image.frombytes("RGB", m.dims, self.out.read(components=3)).transpose(
                        Image.Transpose.FLIP_TOP_BOTTOM
                    )
                    im.thumbnail((768, 432))
                    im.save(work / f"world-{n}.jpg", quality=93)
                    require_success(ref.wait(), "Reference frame reader")
                    if moving is not None:
                        require_success(moving.wait(), "Moving plate reader")
                else:
                    require_success(enc.submitFilmFrame(self.out.glo), "submitFilmFrame")
                    if (n - a) % 120 == 0:
                        print(n, "of", b, flush=True)
            if not proof:
                require_success(ref.wait(), "Reference frame reader")
                if moving is not None:
                    require_success(moving.wait(), "Moving plate reader")
        if not proof:
            require_success(enc.endFilm(), "endFilm")
            tmp.replace(work / f"new-{i}.mp4")


if __name__ == "__main__":
    if sys.argv[1] in ("30", "60"):
        conform(int(sys.argv[1]))
    else:
        film = Gathering()
        for i in (0, 1):
            if str(i) in sys.argv:
                film.shoot(i, "--proof" in sys.argv)
