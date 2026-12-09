"""The same marching set photographed from a flying camera on Song 11's clock."""

from pathlib import Path
import sys
import numpy as np
import moderngl as gl
from scipy.ndimage import gaussian_filter1d
from PIL import Image, ImageDraw, ImageFont
from stage import m, prepare, root
from pilgrims import Walker, singers_on_the_road, CrowdDepth

sys.path.append(str(Path(__file__).resolve().parents[2]))
from concert_runtime import require_success

work = Path("/private/tmp/s11-golden-way")
work.mkdir(exist_ok=True)
from geometry import setu, vec, buffer, writer
from p3d.api import CameraState
from confluence import companies
from standards import Standards

first_king = 9020
native = m.folder / "Almighty God - Original Handoff.mp4"
previous = m.folder / "Almighty God - Into the Procession 1080p60.mp4"
# The existing reprise is already a side-on walking take with rotating wheels.
# Keep that camera and change only the approach and the first royal entrance.
handles = [(5760, 6000), (6960, 7680), (7800, 8400), (8400, 9720), (11040, 11400)]
edits = [
    (5866, 5972, "native"),
    (7025, 7562, "flags"),
    (7823, 8080, "dive"),
    (8080, 8358, "native"),
    (8495, 9020, "crossing"),
    (9020, 9642, "royal"),
    (11156, 11350, "reprise"),
]
# A smoothed integral of the performed beat rate and orchestral swell drives
# travel. A note attack never moves the horizon or jumps the lens forward.
score = np.load(root / "tools/s11_cloud/inputs/music_fx.npz")
score_times = score["times"] + 0.10
tempo = np.gradient(np.interp(score_times - 0.1, m.song.BEATS, np.arange(len(m.song.BEATS)))) * 60
pace = gaussian_filter1d(np.clip(tempo, 0.7, 3.0) * (0.90 + 0.24 * score["swell"]), 36)
distance_clock = np.cumsum(pace) / 60


def clock(n):
    return float(np.interp(n / 60 - 0.1, m.song.BEATS, np.arange(len(m.song.BEATS))) * 0.5)


def phrase(n, a, b):
    t = np.interp([n / 60, a / 60, b / 60], score_times, distance_clock)
    return float(np.clip((t[0] - t[1]) / (t[2] - t[1]), 0, 1))


def ease(x):
    x = np.clip(x, 0, 1)
    return x * x * (3 - 2 * x)


def lens(eye, target, fov):
    return CameraState(np.array(eye), np.array(target), fov=fov, roll=0.0, aperture=0.002)


def approach(key, u, tr):
    if key == "flags":
        # Stay beside the left-hand bearers, moving with their destination
        # always ahead. Gradually clear the nearest standard to show the aisle.
        eye = np.array([-25.0 + 12.0 * u, 3.3 + 3.6 * ease(u), 35.0 - 36.0 * u + tr])
        return lens(eye, eye + [9.0 - 3.0 * u, 1.0 + 1.2 * u, -28.0], 49.0)
    if key == "dive":
        # Four seconds to see the entering tributary merge with the central road.
        eye = np.array([28.0 - 9.0 * u, 12.0 - 4.3 * ease(u), 31.0 - 11.0 * u + tr])
        return lens(eye, eye + [-11.0 + 3.0 * u, -4.0 + u, -32.0], 52.0)
    # Start with the distant church already in frame. Travel down the aisle
    # alongside the nearest company and give the entrance room to land.
    eye = np.array([-6.8 - 1.7 * u, 4.5 - 0.8 * ease(u), 24.0 - 16.0 * u + tr])
    return lens(eye, eye + [3.5, 1.0, -39.0], 46.0)


def royal_camera(n, tr):
    # Profile on the lyric attack. Round the rear wheel in one direction,
    # then crane behind the team along the gold road toward the church.
    turn = ease(phrase(n, 9134, 9569))
    rise = ease(phrase(n, 9287, 9642))
    angle = -1.54 + 1.39 * turn
    radius = 13.7 + 25.0 * rise
    anchor = np.array([0.0, 0.0, tr - 3.8])
    eye = anchor + [radius * np.sin(angle), 2.95 + 7.8 * rise, radius * np.cos(angle)]
    return lens(eye, anchor + [0, 1.40 + 11.2 * rise, -1.1 - 20.0 * rise], 43.0 + 10.0 * rise)


BUILD_VS = """#version 330
in vec3 pos,color;in float size;uniform mat4 vp;uniform vec3 eye;uniform float t;out vec3 rgb;
void main(){gl_Position=vp*vec4(pos,1.);gl_PointSize=clamp(size*1050./max(gl_Position.w,1.),1.,6.);
vec2 delta=pos.xz-eye.xz;float len=length(delta);vec2 direction=delta/max(.01,len),origin=eye.xz-vec2(0.,-420.);
float proj=dot(origin,direction);float perp=max(0.,dot(origin,origin)-proj*proj);
for(int k=0;k<7;k++){float rad=91.+33.*float(6-k),disc=rad*rad-perp;
 if(disc<=0.)continue;float root=sqrt(disc);float from=max(0.,-proj-root),to=min(len-1.8,-proj+root);
 if(to>from&&min(mix(eye.y,pos.y,from/len),mix(eye.y,pos.y,to/len))<10.*float(k+1)-.55){gl_Position=vec4(4,4,4,1);break;}}
rgb=color*(.92+.08*sin(t*2.+pos.x*7.+pos.y*.79));}"""
BUILD_FS = """#version 330
in vec3 rgb;out vec4 frag;void main(){float r=dot(gl_PointCoord-.5,gl_PointCoord-.5);frag=vec4(rgb*exp(-5.*r),1.);}"""
FINAL = """#version 330
in vec2 st;out vec4 pix;uniform sampler2D sky,em,ink,source,letters;
uniform float time,royal,corner,beatPhase,reprise;uniform mat4 inverseVP;uniform vec3 eye;
// A floor-space version of the original MarchBeat aisle: warm gold dust and
// the same narrow bands of light travelling toward Zion underneath the feet.
vec3 goldRoad(vec2 st){
 vec4 h=inverseVP*vec4(st*2.-1.,.9,1.);vec3 ray=normalize(h.xyz/h.w-eye);
 if(ray.y>=-.0001)return vec3(0.);
 float travel=-eye.y/ray.y;vec3 p=eye+ray*travel;
 float width=fwidth(p.x)+.025;float x=abs(p.x);float lane=1.-smoothstep(3.25-width,4.85+width,x);
 float extent=smoothstep(-146.,-126.,p.z)*(1.-smoothstep(167.,205.,p.z));
 float edge=exp(-pow((abs(p.x)-4.48)/(.065+width),2.));
 float flow=.5+.5*cos(p.z*.15+beatPhase*1.57);
 vec2 uv=p.xz*6.;vec2 cell=floor(uv);float n=fract(sin(dot(cell,vec2(17.17,113.71)))*43758.5);
 vec2 dust=fract(uv)-vec2(.2+.6*n,.2+.6*fract(n*37.3));
 float aa=length(fwidth(uv));
 float flecks=exp(-dot(dust,dust)*30.)*mix(.25,1.25,n)*(.55+.45*cos(time*2.+n*28.));
 flecks=mix(flecks,.055,smoothstep(.32,1.7,aa));
 float river=.5+.5*sin(p.x*9.5+1.5*sin(p.z*.12)+.52*sin(p.z*.51+p.x*2.));
 float ripple=.5+.5*cos(p.z*.64+1.4*sin(p.x*.89));
 float warmth=.10+.12*flow+.23*pow(river,5.)*ripple+.33*exp(-.30*x);
 warmth+=.13*pow(.5+.5*cos(p.z*2.2+.8*sin(p.x*1.9)),7.)*exp(-.4*x);
 return extent*(lane*(vec3(1.,.66,.245)*warmth+vec3(1.1,.91,.55)*flecks*1.35)+vec3(.53,.31,.09)*edge*.55);
}
void main(){vec2 uv=vec2(st.x,1.-st.y);vec3 bg=pow(max(texture(sky,st).rgb,0.),vec3(.78));
vec3 p=texture(em,st).rgb+.23*textureLod(em,st,2.).rgb+.15*textureLod(em,st,4.).rgb+.09*textureLod(em,st,6.).rgb;
vec3 road=goldRoad(st);bg+=road*(1.-bg);vec3 col=bg+(1.-bg)*(1.-exp(-1.6*p));
vec3 src=texture(source,uv).rgb;
if(reprise>.5){float l=max(src.r,max(src.g,src.b));pix=vec4(src+(1.-src)*road*(1.-smoothstep(.08,.42,l)),1.);return;}
vec2 ck=texture(ink,uv).rg;
float mask=ck.r;
float signature=corner*smoothstep(120.78,121.68,time)*(1.-smoothstep(130.07,130.97,time))*texture(letters,uv).b;
col=mix(col,vec3(1.,.96,.89),signature);
vec2 text=texture(letters,uv).rg;
float a=smoothstep(150.32,150.71,time)*(1.-smoothstep(154.34,154.66,time));
float b=smoothstep(154.99,155.38,time)*(1.-smoothstep(160.13,160.57,time));
col=mix(col,vec3(1.,.949,.844),royal*max(a*text.x,b*text.y));
pix=vec4(mix(col,src,mask),1.);}"""


def type_atlas():
    layers = []
    for title, width in [("All kings worship You", 1130), ("to the great Church of God!", 1225)]:
        fontfile = str(root / "tools/mgl/type/cormorant-garamond-latin-600-italic.ttf")
        font = ImageFont.truetype(fontfile, 100)
        font = ImageFont.truetype(fontfile, round(100 * width / font.getlength(title)))
        im = Image.new("L", m.dims)
        ImageDraw.Draw(im).text((960, 188), title, anchor="mm", fill=255, font=font)
        layers.append(np.asarray(im))
    lockup = Image.new("L", m.dims)
    pen = ImageDraw.Draw(lockup)
    for y, title, font, size in [
        (884, "Almighty God Who Knows the Future", "600-normal", 46),
        (937, "The Words of Mother's Love That Bring Peace", "500-italic", 37),
    ]:
        face = root / "tools/mgl/type" / ("cormorant-garamond-latin-" + font + ".ttf")
        pen.text((294, y), title, font=ImageFont.truetype(str(face), size), fill=246, anchor="la")
    layers.append(np.asarray(lockup))
    return np.stack(layers, -1).tobytes()


class Flight(m.Film):
    def __init__(self):
        super().__init__()
        c = self.c
        quad = buffer(c, [(-1, -1), (1, -1), (-1, 1), (1, 1)])
        self.finish = c.program(vertex_shader=m.QUAD, fragment_shader=FINAL)
        self.q = c.vertex_array(self.finish, [(quad, "2f", "p")])
        self.letters = c.texture(m.dims, 3, type_atlas())
        self.plain = c.program(
            vertex_shader=m.QUAD,
            fragment_shader="#version 330\nin vec2 st;out vec4 frag;uniform sampler2D src;void main(){frag=texture(src,vec2(st.x,1.-st.y));}",
        )
        self.quad_copy = c.vertex_array(self.plain, [(quad, "2f", "p")])
        self.build = c.program(vertex_shader=BUILD_VS, fragment_shader=BUILD_FS)
        architecture = np.load(prepare(), mmap_mode="r")
        # Subsample evenly across the full model in its original drawing order.
        lod = max(1, int(np.ceil(len(architecture) / 480000)))
        self.city = c.vertex_array(
            self.build, [(buffer(c, architecture[::lod]), "3f 3f 1f", "pos", "color", "size")]
        )
        self.people, _ = companies()
        native_walk = singers_on_the_road()
        self.walkers = [Walker(c, p, native_walk) for p in native_walk.protos[:3]]
        for j, w in enumerate(self.walkers):
            self.models["nation" + str(j)] = w
        self.depth = CrowdDepth(c)
        self.variants = np.arange(len(self.people)) % len(self.walkers)
        self.flags = Standards(c, self.people)
        self.cached = None

    def track(self, n, i):
        a, b, key = edits[i]
        cy = clock(n)
        if key == "reprise":
            return super().track(n, 3)
        ph = cy - clock(a)
        tr = -self.step * ph
        cam = royal_camera(n, tr) if key == "royal" else approach(key, phrase(n, a, b), tr)
        return cam, ph, tr, cy

    def gather(self, cam, ph, tr, cy):
        c = self.c
        vp = cam.proj() @ cam.view()
        c.enable(gl.PROGRAM_POINT_SIZE)
        setu(self.build, vp=vp, eye=cam.pos, t=self.n / 60)
        self.city.render(gl.POINTS)
        groups = []
        if self.n >= first_king:
            # The inheritance helper only knows the original cast keys.
            for key, rr, skip in self.royal_rows(cam, ph, tr, cy):
                if key == "pilgrim":
                    continue
                rr = rr[np.abs(rr[:, 0]) < 4]
                if len(rr):
                    groups.append((key, rr, skip))
        p = self.people
        pos = np.c_[p[:, 0] + p[:, 2] * tr, p[:, 4], p[:, 1] + tr]
        xy, depth = cam.project(pos)
        d = np.linalg.norm(pos - cam.pos, axis=1)
        visible = (depth > 1.6) & (d < 495) & np.all((xy > -0.13) & (xy < 1.13), axis=1)
        if self.n >= first_king:
            # Leave the camera a clear sightline to the wheels and the footsteps.
            visible &= (d > 15.0) | (np.abs(pos[:, 0]) < 4.0)
        idx = np.flatnonzero(visible)
        p = p[idx]
        dist = d[idx]
        pos = pos[idx]
        # Keep the entire costume made of animated points even at aerial scale.
        # The same seeds select the same points on every stride.
        tint = p[:, 5:8]
        tint = tint / np.maximum(0.01, tint.max(axis=1, keepdims=True))
        tint = 0.68 * tint + 0.32 * np.array([1.0, 0.93, 0.82])
        rows = vec(
            np.c_[
                pos[:, 0],
                np.zeros(len(p)),
                pos[:, 2],
                p[:, 4],
                cy + p[:, 3],
                np.zeros(len(p)),
                np.arctan(p[:, 2]),
                p[:, 3] % 1,
                tint,
                np.ones(len(p)),
            ]
        )
        self.depth.draw(self, cam, rows)
        for lo, hi, skip in [
            (0, 22, 1),
            (22, 48, 3),
            (48, 92, 9),
            (92, 165, 24),
            (165, 300, 53),
            (300, 500, 89),
        ]:
            band = (dist >= lo) & (dist < hi)
            for j in range(len(self.walkers)):
                group = rows[band & (self.variants[idx] == j)]
                if len(group):
                    groups.append(("nation" + str(j), group, skip))
        return groups

    def royal_rows(self, cam, ph, tr, cy):
        all_models = self.models
        self.models = {k: v for k, v in all_models.items() if not k.startswith("nation")}
        try:
            return super().gather(cam, ph, tr, cy)
        finally:
            self.models = all_models

    def frame(self, n, i):
        self.n = n
        cam, _, _, cy = self.track(n, i)
        reprise = edits[i][2] == "reprise"
        if not reprise:
            self.scene(n, i)
        self.out.use()
        for j, tex in enumerate(
            (
                self.sky.color_attachments[0],
                self.em.color_attachments[0],
                self.ink,
                self.base,
                self.letters,
            )
        ):
            tex.use(j)
        setu(
            self.finish,
            inverseVP=np.linalg.inv(cam.proj() @ cam.view()),
            eye=cam.pos,
            beatPhase=cy * 2,
            reprise=float(reprise),
            sky=0,
            em=1,
            ink=2,
            source=3,
            letters=4,
            time=n / 60,
            corner=float(120.78 < n / 60 < 130.97),
            royal=float(n >= first_king),
        )
        self.q.render(gl.TRIANGLE_STRIP)

    def copy(self):
        self.out.use()
        self.c.disable(gl.BLEND)
        self.base.use(0)
        setu(self.plain, src=0)
        self.quad_copy.render(gl.TRIANGLE_STRIP)

    def shoot(self, h, proof=False):
        a, b = handles[h]
        boundary = sorted(set([a, b] + [n for s, e, _ in edits for n in (s, e) if a < n < b]))
        if not proof:
            enc = writer()
            dst = work / f"flight-{h}.tmp.mp4"
            dst.unlink(missing_ok=True)
            require_success(enc.startFilm(bytes(dst), *m.dims), "startFilm")
        for lo, hi in zip(boundary, boundary[1:]):
            i = next((j for j, (s, e, k) in enumerate(edits) if s <= lo < e), None)
            src = native if i is not None and edits[i][2] == "native" else previous
            animated = i is not None and edits[i][2] != "native"
            sample = sorted(set([lo + 2, (lo + hi) // 2, hi - 2])) if proof else range(lo, hi)
            if proof and not animated:
                continue
            source_frame = lo
            if i == 0:
                # The handoff used a conductor here; retain the current cut's
                # destination by borrowing its unobstructed approaching-Zion take.
                src = previous
                source_frame = lo + (int(114.4 * 60) - 5866)
            if not proof:
                pipe = m.reader(src, source_frame, hi - lo, "rgb24")
            for n in sample:
                if proof:
                    pipe = m.reader(src, n, 1, "rgb24")
                raw = pipe.stdout.read(1920 * 1080 * 3)
                assert len(raw) == 1920 * 1080 * 3
                self.base.write(raw)
                if animated:
                    self.frame(n, i)
                else:
                    self.copy()
                if proof:
                    im = Image.frombytes("RGB", m.dims, self.out.read(components=3)).transpose(
                        Image.Transpose.FLIP_TOP_BOTTOM
                    )
                    im.thumbnail((800, 450))
                    im.save(work / f"frame-{n}.jpg")
                    require_success(pipe.wait(), "Frame reader")
                else:
                    require_success(enc.submitFilmFrame(self.out.glo), "submitFilmFrame")
                    if n % 120 == 0:
                        print("frame", n, flush=True)
            if not proof:
                require_success(pipe.wait(), "Frame reader")
        if not proof:
            require_success(enc.endFilm(), "endFilm")
            dst.replace(work / f"flight-{h}.mp4")


if __name__ == "__main__":
    film = Flight()
    for h in map(int, [a for a in sys.argv[1:] if a.isdigit()]):
        film.shoot(h, "--proof" in sys.argv)
